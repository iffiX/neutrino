//! The engine's end of the control channel the Neutrino Android app opens:
//! newline-separated JSON over a unix socket, with a descriptor passed beside
//! a line. The same protocol as the Go engines' `client/android/engine`.

use std::io::{self, Write};
use std::os::fd::{AsRawFd, RawFd};
use std::os::unix::net::{UnixListener, UnixStream};
use std::sync::mpsc::{self, Receiver, Sender};
use std::sync::Mutex;
use std::thread;

use serde::{Deserialize, Serialize};

/// The line the engine prints on its standard output once its socket listens.
pub const ENGINE_READY_LINE: &str = "ready";
/// The longest control line either side sends.
pub const CONTROL_LINE_LIMIT: usize = 64 * 1024;
/// The descriptors one control read takes at most.
const CONTROL_DESCRIPTOR_LIMIT: usize = 4;

pub const KIND_START: &str = "start";
pub const KIND_TUN: &str = "tun";
pub const KIND_RENEW: &str = "renew";
pub const KIND_STOP: &str = "stop";
pub const KIND_TUN_REQUEST: &str = "tun_request";
pub const KIND_STATUS: &str = "status";
pub const KIND_FAILED: &str = "failed";

pub const PHASE_JOINING: &str = "joining";
pub const PHASE_WAITING: &str = "waiting";
pub const PHASE_ON: &str = "on";

/// One line of the control channel, in either direction; a field holds a
/// value only for the kinds that name it.
#[derive(Serialize, Deserialize, Default, Debug, Clone, PartialEq)]
#[serde(default)]
pub struct ControlMessage {
    pub kind: String,
    #[serde(skip_serializing_if = "serde_json::Value::is_null")]
    pub overlay: serde_json::Value,
    #[serde(skip_serializing_if = "String::is_empty")]
    pub hostname: String,
    #[serde(skip_serializing_if = "String::is_empty")]
    pub config: String,
    #[serde(skip_serializing_if = "is_false")]
    pub is_ok: bool,
    #[serde(skip_serializing_if = "Vec::is_empty")]
    pub addresses: Vec<String>,
    #[serde(skip_serializing_if = "Vec::is_empty")]
    pub routes: Vec<String>,
    #[serde(skip_serializing_if = "Vec::is_empty")]
    pub dns_servers: Vec<String>,
    #[serde(skip_serializing_if = "is_zero")]
    pub mtu: u32,
    #[serde(skip_serializing_if = "String::is_empty")]
    pub phase: String,
    #[serde(skip_serializing_if = "String::is_empty")]
    pub address: String,
    #[serde(skip_serializing_if = "Vec::is_empty")]
    pub peers: Vec<String>,
    #[serde(skip_serializing_if = "String::is_empty")]
    pub code: String,
    #[serde(skip_serializing_if = "String::is_empty")]
    pub detail: String,
}

fn is_false(value: &bool) -> bool {
    !*value
}

fn is_zero(value: &u32) -> bool {
    *value == 0
}

/// What the app's end said, in order.
#[derive(Debug)]
pub enum ControlEvent {
    Start(ControlMessage),
    /// The descriptor of the TUN device the app built, or none when it did not.
    Tun(Option<RawFd>),
    /// The app asks for the TUN device again, with the shape the engine holds.
    Renew,
    Stop,
    /// The app's end is gone.
    Closed,
}

/// The engine's end of one accepted connection.
pub struct ControlChannel {
    writer: Mutex<UnixStream>,
}

impl ControlChannel {
    /// Listen on `path`, print the ready line once it listens, and take the
    /// first connection from the engine's own user id, which is the app's.
    ///
    /// Returns the channel and the events its reader delivers.
    pub fn accept_app(path: &str) -> io::Result<(ControlChannel, Receiver<ControlEvent>)> {
        let _ = std::fs::remove_file(path);
        let listener = UnixListener::bind(path)?;
        let mut out = io::stdout();
        writeln!(out, "{ENGINE_READY_LINE}")?;
        out.flush()?;
        let stream = loop {
            let (stream, _) = listener.accept()?;
            match peer_uid(&stream) {
                Ok(uid) if uid == unsafe { libc::getuid() } => break stream,
                Ok(uid) => eprintln!("control: the connecting process is not the app: uid {uid}"),
                Err(error) => eprintln!("control: the peer's credentials: {error}"),
            }
        };
        let _ = std::fs::remove_file(path);
        let reader = stream.try_clone()?;
        let (sender, events) = mpsc::channel();
        thread::spawn(move || read_lines(reader, sender));
        Ok((ControlChannel { writer: Mutex::new(stream) }, events))
    }

    /// Write one message, with a descriptor beside it when `fd` is given.
    pub fn send(&self, message: &ControlMessage, fd: Option<RawFd>) -> io::Result<()> {
        let mut line = serde_json::to_vec(message).map_err(io::Error::other)?;
        line.push(b'\n');
        let writer = self.writer.lock().unwrap();
        send_with_fd(writer.as_raw_fd(), &line, fd)
    }

    /// Report the phase, this phone's address with its prefix length, and the
    /// other members.
    pub fn status(&self, phase: &str, address: &str, peers: &[String]) {
        let message = ControlMessage {
            kind: KIND_STATUS.into(),
            phase: phase.into(),
            address: address.into(),
            peers: peers.to_vec(),
            ..Default::default()
        };
        if let Err(error) = self.send(&message, None) {
            eprintln!("control: {error}");
        }
    }

    /// Report the refusal the engine stops on.
    pub fn fail(&self, code: &str, detail: &str) {
        let message = ControlMessage {
            kind: KIND_FAILED.into(),
            code: code.into(),
            detail: detail.into(),
            ..Default::default()
        };
        if let Err(error) = self.send(&message, None) {
            eprintln!("control: {error}");
        }
    }
}

fn peer_uid(stream: &UnixStream) -> io::Result<u32> {
    let mut credentials = libc::ucred { pid: 0, uid: 0, gid: 0 };
    let mut length = std::mem::size_of::<libc::ucred>() as libc::socklen_t;
    let result = unsafe {
        libc::getsockopt(
            stream.as_raw_fd(),
            libc::SOL_SOCKET,
            libc::SO_PEERCRED,
            &mut credentials as *mut libc::ucred as *mut libc::c_void,
            &mut length,
        )
    };
    if result != 0 {
        return Err(io::Error::last_os_error());
    }
    Ok(credentials.uid)
}

fn read_lines(stream: UnixStream, events: Sender<ControlEvent>) {
    let mut pending: Vec<u8> = Vec::new();
    let mut descriptors: Vec<RawFd> = Vec::new();
    let mut buffer = vec![0u8; CONTROL_LINE_LIMIT];
    loop {
        let read = recv_with_fds(stream.as_raw_fd(), &mut buffer, &mut descriptors);
        let count = match read {
            Ok(count) if count > 0 => count,
            _ => break,
        };
        pending.extend_from_slice(&buffer[..count]);
        while let Some(end) = pending.iter().position(|byte| *byte == b'\n') {
            let line: Vec<u8> = pending.drain(..=end).collect();
            match serde_json::from_slice::<ControlMessage>(&line[..line.len() - 1]) {
                Ok(message) => {
                    let event = event_of(message, &mut descriptors);
                    if let Some(event) = event {
                        if events.send(event).is_err() {
                            return;
                        }
                    }
                }
                Err(error) => eprintln!("control: a line that is not JSON: {error}"),
            }
        }
        if pending.len() > CONTROL_LINE_LIMIT {
            eprintln!("control: a control line is too long");
            break;
        }
    }
    for fd in descriptors {
        unsafe { libc::close(fd) };
    }
    let _ = events.send(ControlEvent::Closed);
}

/// The event one line of the app's is, taking the descriptor a tun line carries.
pub fn event_of(message: ControlMessage, descriptors: &mut Vec<RawFd>) -> Option<ControlEvent> {
    match message.kind.as_str() {
        KIND_START => Some(ControlEvent::Start(message)),
        KIND_TUN => {
            let fd = if message.is_ok && !descriptors.is_empty() {
                Some(descriptors.remove(0))
            } else {
                None
            };
            Some(ControlEvent::Tun(fd))
        }
        KIND_RENEW => Some(ControlEvent::Renew),
        KIND_STOP => Some(ControlEvent::Stop),
        other => {
            eprintln!("control: an unknown kind {other:?}");
            None
        }
    }
}

fn send_with_fd(socket: RawFd, data: &[u8], fd: Option<RawFd>) -> io::Result<()> {
    let mut iov = libc::iovec {
        iov_base: data.as_ptr() as *mut libc::c_void,
        iov_len: data.len(),
    };
    let space = unsafe { libc::CMSG_SPACE(std::mem::size_of::<RawFd>() as u32) } as usize;
    let mut control = vec![0u8; space];
    let mut header: libc::msghdr = unsafe { std::mem::zeroed() };
    header.msg_iov = &mut iov;
    header.msg_iovlen = 1;
    if let Some(fd) = fd {
        header.msg_control = control.as_mut_ptr() as *mut libc::c_void;
        header.msg_controllen = space as _;
        unsafe {
            let cmsg = libc::CMSG_FIRSTHDR(&header);
            (*cmsg).cmsg_level = libc::SOL_SOCKET;
            (*cmsg).cmsg_type = libc::SCM_RIGHTS;
            (*cmsg).cmsg_len = libc::CMSG_LEN(std::mem::size_of::<RawFd>() as u32) as _;
            std::ptr::write_unaligned(libc::CMSG_DATA(cmsg) as *mut RawFd, fd);
        }
    }
    let sent = unsafe { libc::sendmsg(socket, &header, libc::MSG_NOSIGNAL) };
    if sent < 0 {
        return Err(io::Error::last_os_error());
    }
    if sent as usize != data.len() {
        return Err(io::Error::other("a control line was cut short"));
    }
    Ok(())
}

fn recv_with_fds(socket: RawFd, buffer: &mut [u8], descriptors: &mut Vec<RawFd>) -> io::Result<usize> {
    let mut iov = libc::iovec {
        iov_base: buffer.as_mut_ptr() as *mut libc::c_void,
        iov_len: buffer.len(),
    };
    let space = unsafe {
        libc::CMSG_SPACE((std::mem::size_of::<RawFd>() * CONTROL_DESCRIPTOR_LIMIT) as u32)
    } as usize;
    let mut control = vec![0u8; space];
    let mut header: libc::msghdr = unsafe { std::mem::zeroed() };
    header.msg_iov = &mut iov;
    header.msg_iovlen = 1;
    header.msg_control = control.as_mut_ptr() as *mut libc::c_void;
    header.msg_controllen = space as _;
    let received = unsafe { libc::recvmsg(socket, &mut header, libc::MSG_CMSG_CLOEXEC) };
    if received < 0 {
        return Err(io::Error::last_os_error());
    }
    unsafe {
        let mut cmsg = libc::CMSG_FIRSTHDR(&header);
        while !cmsg.is_null() {
            if (*cmsg).cmsg_level == libc::SOL_SOCKET && (*cmsg).cmsg_type == libc::SCM_RIGHTS {
                let data = libc::CMSG_DATA(cmsg) as *const RawFd;
                let bytes = (*cmsg).cmsg_len as usize - libc::CMSG_LEN(0) as usize;
                for index in 0..bytes / std::mem::size_of::<RawFd>() {
                    descriptors.push(std::ptr::read_unaligned(data.add(index)));
                }
            }
            cmsg = libc::CMSG_NXTHDR(&header, cmsg);
        }
    }
    Ok(received as usize)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_status_line_names_only_its_fields() {
        let message = ControlMessage {
            kind: KIND_STATUS.into(),
            phase: PHASE_ON.into(),
            address: "10.126.126.7/24".into(),
            peers: vec!["10.126.126.1".into()],
            ..Default::default()
        };
        let text = serde_json::to_string(&message).unwrap();
        assert_eq!(
            text,
            r#"{"kind":"status","phase":"on","address":"10.126.126.7/24","peers":["10.126.126.1"]}"#
        );
    }

    #[test]
    fn a_tun_line_takes_its_descriptor() {
        let mut descriptors = vec![7, 9];
        let message: ControlMessage = serde_json::from_str(r#"{"kind":"tun","is_ok":true}"#).unwrap();
        match event_of(message, &mut descriptors) {
            Some(ControlEvent::Tun(Some(7))) => {}
            other => panic!("event {other:?}"),
        }
        assert_eq!(descriptors, vec![9]);
        let refused: ControlMessage = serde_json::from_str(r#"{"kind":"tun"}"#).unwrap();
        assert!(matches!(event_of(refused, &mut descriptors), Some(ControlEvent::Tun(None))));
    }

    #[test]
    fn a_renew_line_is_an_ask_for_the_device() {
        let mut descriptors = vec![];
        let message: ControlMessage = serde_json::from_str(r#"{"kind":"renew"}"#).unwrap();
        assert!(matches!(event_of(message, &mut descriptors), Some(ControlEvent::Renew)));
    }

    #[test]
    fn a_descriptor_crosses_the_socket() {
        let (left, right) = UnixStream::pair().unwrap();
        let (reader, writer) = UnixStream::pair().unwrap();
        send_with_fd(left.as_raw_fd(), b"{\"kind\":\"tun\",\"is_ok\":true}\n", Some(writer.as_raw_fd()))
            .unwrap();
        let mut buffer = vec![0u8; CONTROL_LINE_LIMIT];
        let mut descriptors = Vec::new();
        let count = recv_with_fds(right.as_raw_fd(), &mut buffer, &mut descriptors).unwrap();
        assert_eq!(&buffer[..count], b"{\"kind\":\"tun\",\"is_ok\":true}\n");
        assert_eq!(descriptors.len(), 1);
        let written = unsafe { libc::write(descriptors[0], b"x".as_ptr() as *const libc::c_void, 1) };
        assert_eq!(written, 1);
        let mut byte = [0u8; 1];
        let read = unsafe { libc::read(reader.as_raw_fd(), byte.as_mut_ptr() as *mut libc::c_void, 1) };
        assert_eq!((read, byte[0]), (1, b'x'));
        unsafe { libc::close(descriptors[0]) };
    }
}
