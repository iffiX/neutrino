//! EasyTier's core run by the engine: a manual network from the TOML the app
//! renders, or a console's web client that runs the networks the console
//! pushes. Once a second the engine reads the core: the first network with an
//! address gets the TUN device, built again when the address or the routed
//! subnets change; a console that has the phone registered and no network yet
//! is reported as waiting; and a change in the other members' addresses is
//! reported.

use std::os::fd::RawFd;
use std::path::PathBuf;
use std::sync::mpsc::{Receiver, RecvTimeoutError};
use std::sync::Arc;
use std::time::Duration;

use easytier::common::config::{ConfigFileControl, TomlConfigLoader};
use easytier::instance_manager::NetworkInstanceManager;

use crate::control_channel::{
    ControlChannel, ControlEvent, ControlMessage, KIND_TUN_REQUEST, PHASE_JOINING, PHASE_ON,
    PHASE_WAITING,
};
use crate::network_info::NetworkInfo;

/// How often the engine reads the core.
const POLL_INTERVAL: Duration = Duration::from_secs(1);
/// How long the engine waits for the app to build the TUN device.
const TUN_TIMEOUT: Duration = Duration::from_secs(15);
/// The MTU of EasyTier's TUN device.
const TUN_MTU: u32 = 1380;

pub const MODE_CONSOLE: &str = "console";
pub const CODE_JOIN_FAILED: &str = "overlay_join_failed";
pub const CODE_CONSOLE_INVALID: &str = "overlay_console_invalid";

/// How the engine's run ended.
pub enum Ending {
    /// The app asked it to stop.
    Stopped,
    /// The app's end is gone.
    Gone,
    /// The engine stopped on a refusal, already reported.
    Failed,
}

/// Run the network the start message names until the app stops it.
pub fn run(
    channel: &ControlChannel,
    events: &Receiver<ControlEvent>,
    start: &ControlMessage,
    state_dir: &str,
) -> Ending {
    let runtime = match tokio::runtime::Builder::new_multi_thread().enable_all().build() {
        Ok(runtime) => runtime,
        Err(error) => {
            channel.fail(CODE_JOIN_FAILED, &error.to_string());
            return Ending::Failed;
        }
    };
    let manager = Arc::new(NetworkInstanceManager::new());
    let is_console = start.overlay["mode"].as_str() == Some(MODE_CONSOLE);
    channel.status(PHASE_JOINING, "", &[]);
    let web_client = if is_console {
        let config_server = start.overlay["config_server"].as_str().unwrap_or_default();
        let is_secure = start.overlay["is_secure_mode"].as_bool().unwrap_or(false);
        let started = runtime.block_on(easytier::web_client::run_web_client(
            config_server,
            easytier::common::MachineIdOptions {
                explicit_machine_id: None,
                state_dir: Some(PathBuf::from(state_dir)),
            },
            Some(start.hostname.clone()),
            is_secure,
            manager.clone(),
            None,
        ));
        match started {
            Ok(client) => Some(client),
            Err(error) => {
                channel.fail(CODE_CONSOLE_INVALID, &error.to_string());
                return Ending::Failed;
            }
        }
    } else {
        let started = TomlConfigLoader::new_from_str(&start.config).and_then(|config| {
            manager.run_network_instance(config, false, ConfigFileControl::STATIC_CONFIG)
        });
        if let Err(error) = started {
            channel.fail(CODE_JOIN_FAILED, &error.to_string());
            return Ending::Failed;
        }
        None
    };

    let mut built: Option<(String, u32, Vec<String>)> = None;
    let mut device: Option<RawFd> = None;
    let mut peers: Option<Vec<String>> = None;
    let mut is_waiting = false;
    let ending = loop {
        match events.recv_timeout(POLL_INTERVAL) {
            Ok(ControlEvent::Stop) => break Ending::Stopped,
            Ok(ControlEvent::Closed) | Err(RecvTimeoutError::Disconnected) => break Ending::Gone,
            Ok(ControlEvent::Tun(Some(stray))) => unsafe {
                libc::close(stray);
            },
            Ok(ControlEvent::Renew) => built = None,
            Ok(_) | Err(RecvTimeoutError::Timeout) => {}
        }
        let infos = match runtime.block_on(manager.collect_network_infos()) {
            Ok(infos) => infos,
            Err(error) => {
                eprintln!("easytier: the core's networks: {error}");
                continue;
            }
        };
        let chosen = infos.iter().find_map(|(id, info)| {
            let value = serde_json::to_value(info).ok()?;
            let parsed = NetworkInfo::parse(&value);
            (!parsed.address.is_empty()).then_some((*id, parsed))
        });
        let Some((instance, info)) = chosen else {
            let is_registered = web_client.as_ref().is_some_and(|client| client.is_connected());
            if is_registered && built.is_none() && !is_waiting {
                is_waiting = true;
                channel.status(PHASE_WAITING, "", &[]);
            }
            continue;
        };
        let address = format!("{}/{}", info.address, info.prefix);
        let wanted = (info.address.clone(), info.prefix, info.proxy_cidrs.clone());
        if built.as_ref() != Some(&wanted) {
            let request = ControlMessage {
                kind: KIND_TUN_REQUEST.into(),
                addresses: vec![address.clone()],
                routes: info.routes(),
                mtu: TUN_MTU,
                ..Default::default()
            };
            let fd = match request_tun(channel, events, &request) {
                TunAnswer::Built(fd) => fd,
                TunAnswer::Refused => continue,
                TunAnswer::Stopped => break Ending::Stopped,
                TunAnswer::Gone => break Ending::Gone,
            };
            if let Err(error) = manager.set_tun_fd(&instance, fd) {
                unsafe { libc::close(fd) };
                channel.fail(CODE_JOIN_FAILED, &error.to_string());
                break Ending::Failed;
            }
            if let Some(previous) = device.replace(fd) {
                unsafe { libc::close(previous) };
            }
            built = Some(wanted);
            peers = Some(info.peers.clone());
            channel.status(PHASE_ON, &address, &info.peers);
            continue;
        }
        if peers.as_ref() != Some(&info.peers) {
            peers = Some(info.peers.clone());
            channel.status(PHASE_ON, &address, &info.peers);
        }
    };

    if let Some(client) = web_client {
        runtime.block_on(async move { drop(client) });
    }
    if let Err(error) = manager.retain_network_instance(Vec::new()) {
        eprintln!("easytier: stopping the networks: {error}");
    }
    if let Some(fd) = device {
        unsafe { libc::close(fd) };
    }
    ending
}

enum TunAnswer {
    Built(RawFd),
    Refused,
    Stopped,
    Gone,
}

fn request_tun(
    channel: &ControlChannel,
    events: &Receiver<ControlEvent>,
    request: &ControlMessage,
) -> TunAnswer {
    if let Err(error) = channel.send(request, None) {
        eprintln!("control: {error}");
        return TunAnswer::Gone;
    }
    loop {
        match events.recv_timeout(TUN_TIMEOUT) {
            Ok(ControlEvent::Tun(Some(fd))) => return TunAnswer::Built(fd),
            Ok(ControlEvent::Tun(None)) | Err(RecvTimeoutError::Timeout) => return TunAnswer::Refused,
            Ok(ControlEvent::Stop) => return TunAnswer::Stopped,
            Ok(ControlEvent::Closed) | Err(RecvTimeoutError::Disconnected) => return TunAnswer::Gone,
            Ok(ControlEvent::Start(_)) | Ok(ControlEvent::Renew) => {}
        }
    }
}
