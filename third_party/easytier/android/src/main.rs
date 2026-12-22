//! neutrino-easytier runs EasyTier for the Neutrino Android app as a program
//! of its own beside it: `--socket <path> --state <dir>`. It listens on the
//! socket, takes the app's start message, and runs the network on the TUN
//! device the app builds for it until the app stops it or goes. It exits 0
//! on a stop and 1 otherwise.

mod control_channel;
#[cfg(target_os = "android")]
mod easytier_engine;
mod network_info;

use std::time::Duration;

use control_channel::{ControlChannel, ControlEvent};

/// How long the engine waits for the app's start message.
const START_TIMEOUT: Duration = Duration::from_secs(30);

fn main() {
    let mut socket = String::new();
    let mut state = String::new();
    let mut arguments = std::env::args().skip(1);
    while let Some(argument) = arguments.next() {
        match argument.as_str() {
            "--socket" => socket = arguments.next().unwrap_or_default(),
            "--state" => state = arguments.next().unwrap_or_default(),
            other => {
                eprintln!("engine: an unknown argument {other:?}");
                std::process::exit(2);
            }
        }
    }
    if socket.is_empty() || state.is_empty() {
        eprintln!("engine: --socket and --state are required");
        std::process::exit(2);
    }
    std::process::exit(run(&socket, &state));
}

fn run(socket: &str, state: &str) -> i32 {
    if let Err(error) = std::fs::create_dir_all(state) {
        eprintln!("engine: {error}");
        return 1;
    }
    let (channel, events) = match ControlChannel::accept_app(socket) {
        Ok(accepted) => accepted,
        Err(error) => {
            eprintln!("engine: {error}");
            return 1;
        }
    };
    let start = loop {
        match events.recv_timeout(START_TIMEOUT) {
            Ok(ControlEvent::Start(message)) => break message,
            Ok(ControlEvent::Tun(Some(stray))) => unsafe {
                libc::close(stray);
            },
            Ok(ControlEvent::Tun(None)) | Ok(ControlEvent::Renew) => {}
            Ok(ControlEvent::Stop) => return 0,
            Ok(ControlEvent::Closed) | Err(_) => return 1,
        }
    };
    serve(&channel, &events, &start, state)
}

#[cfg(target_os = "android")]
fn serve(
    channel: &ControlChannel,
    events: &std::sync::mpsc::Receiver<ControlEvent>,
    start: &control_channel::ControlMessage,
    state: &str,
) -> i32 {
    match easytier_engine::run(channel, events, start, state) {
        easytier_engine::Ending::Stopped => 0,
        easytier_engine::Ending::Gone | easytier_engine::Ending::Failed => 1,
    }
}

#[cfg(not(target_os = "android"))]
fn serve(
    channel: &ControlChannel,
    _events: &std::sync::mpsc::Receiver<ControlEvent>,
    _start: &control_channel::ControlMessage,
    _state: &str,
) -> i32 {
    channel.fail("overlay_join_failed", "EasyTier's engine runs on Android only");
    1
}
