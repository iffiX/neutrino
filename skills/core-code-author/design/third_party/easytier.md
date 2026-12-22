# EasyTier on Android

`libeasytier.so` is the program the Android app runs to join a hub's EasyTier
network. It is EasyTier's own core (`EasyTier/EasyTier`, LGPL-3.0, the
`easytier` crate) run by a small Rust `main` of Neutrino's, started by the app
as a process of its own and handed the phone's TUN device over a unix socket.

`third_party/easytier/android/` holds that program, the crate
`neutrino-easytier`, and its tests. `packaging/build/build_core_easytier.py`
puts the crate into the pinned release's workspace and builds it. The control
channel it speaks is the one the Go engines share (`client/android/engine/`),
written again in Rust in `control_channel.rs`, and what the app does around it
is in [client.md](../client.md), "The Android app's virtual network".

## The build

| Rule | Reason |
| --- | --- |
| The release is EasyTier `v2.6.4` at commit `8428a89d`, pinned in `build_core_easytier.py`. Its archive is checked against its SHA-256 and the commit its header names, and `protoc` is a pinned release checked the same way unless `PROTOC` names one. | One known source, the same on every build machine. |
| The crate is copied into the tree as the workspace member `easytier-contrib/neutrino-easytier`, and nothing of EasyTier's is changed. | The crate then resolves against EasyTier's own lock file, and the core builds as its release does. |
| `easytier` and `tokio` are dependencies of the crate on Android alone, so `cargo test -p neutrino-easytier` on the host builds only the control channel and the network reading. The host tests link with `lld`, in place of the `mold` upstream's `.cargo/config.toml` names. | The tests need no Android core, and a build machine need not carry `mold`. |
| `cargo ndk --platform 26` builds the crate for arm64-v8a and x86_64, linked with `-Wl,-z,max-page-size=16384`. A program under 12 MB fails the build. | A phone with 16 KB pages loads only a program aligned to them, and a program that small holds no core. |
| The program is named `libeasytier.so` and lands in `client/android/app/src/main/jniLibs/<abi>/`, cached under `~/.cache/neutrino/cores/easytier-<commit>-<abi>-<recipe>/`. | Android executes an app's file only from its native library directory. |

## What the program does

| Rule | Reason |
| --- | --- |
| The app renders a manual network's TOML, the network's name and secret, the hub's peer, the phone's name, an address the network gives and no listener, and sends it in `start`. A console network starts EasyTier's web client at the material's `config_server`, which runs the networks the console pushes. | The TOML is the core's own form of a network, and the app holds the hub's material. A phone takes no inbound connection, so it listens on nothing. |
| Once a second the program reads the core's networks. The first with an address gets the device: `tun_request` names the address, its own subnet and the subnets the other members export, with the MTU 1380. A changed address, a changed set of exported subnets, or a `renew` from the app asks for the device again. The app decides which routes the device carries. | EasyTier names no event for these changes, and one place decides the routes for the three engines. |
| The descriptor goes to the core with `set_tun_fd`, and the program closes the previous one. | The core does not close a descriptor it is handed, and each one left open holds an old device. |
| The program hands the app none of its sockets: the core opens them with no hook to protect them. The app keeps every route that holds the peer's or the console's address off the device instead. | A connection to the peer that entered the device would carry the network inside itself. |
| A console that has the phone registered and no network yet is reported `waiting`, and the address with the members' addresses `on`. | The app's line reads the console's wait ([client.md](../client.md), "The virtual network line"). |
