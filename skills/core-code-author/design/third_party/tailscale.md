# Tailscale on Android

`libtailscale.so` is the program the Android app runs to join a hub's tailnet.
It is Tailscale's own engine and local backend (`tailscale/tailscale`,
BSD-3-Clause) put together by a Go `main` of Neutrino's, started by the app as
a process of its own and handed the phone's TUN device over a unix socket. The
hub and the desktop clients run the same release as `tailscaled`.

`third_party/tailscale/android/` holds that program, its own Go module and its
tests. `packaging/build/build_core_tailscale.py` builds it against the pinned
release. The control channel it speaks is the shared engine module
`client/android/engine/`, and what the app does around it is in
[client.md](../client.md), "The Android app's virtual network".

## The build

| Rule | Reason |
| --- | --- |
| The release is the one `neutrino_hub.modules.tailscale.constants` pins for the hub and the desktop client, `TAILSCALE_VERSION` with `TAILSCALE_SOURCE_SHA256`. The archive is checked against its SHA-256 before anything is built. | The phone, the hub and the desktop run one Tailscale. |
| The program is a module of its own, `github.com/iffiX/neutrino/third_party/tailscale/android`. The build points its `replace` of `tailscale.com` at the unpacked tree and of the engine module at `client/android/engine/`. | Tailscale's `go.mod` has no `replace` the program would lose, so the program can stay outside the tree, and its tests run without one. |
| `go test .` runs on the host, then one `go build` per machine, arm64-v8a and x86_64, with cgo against NDK 27.2 at API 26 and `-extldflags=-Wl,-z,max-page-size=16384`. | Go links an android/amd64 program only with cgo, and a phone with 16 KB pages loads only a program aligned to them. |
| With cgo, Tailscale registers no interface list for Android, so `interface_fallback.go` registers one: the source addresses the kernel picks for an outbound UDP socket, which sends nothing. | Android refuses an app's process the netlink calls Go's interface list makes. |
| The program is named `libtailscale.so` and lands in `client/android/app/src/main/jniLibs/<abi>/`, cached under `~/.cache/neutrino/cores/tailscale-<version>-<abi>-<recipe>/`. | Android executes an app's file only from its native library directory. |

## What the program does

| Rule | Reason |
| --- | --- |
| The engine runs on Tailscale's userspace WireGuard and netstack, its state in `tailscaled.state` in the state folder the app names, with `HOME` under it. | The app's files are the only place the program may write. |
| Its router and DNS configurator is `VpnFacade`: it keeps the addresses, the routes and the resolvers Tailscale sets, and at each flush that changes them, and at each `renew` from the app, asks the app for a device of that shape. `TunSwitch` carries the engine from the old device to the new one. | Android builds a new device for every change of a VPN's routes, and the engine is built once on one device. |
| The prefs are `RouteAll` and `CorpDNS` on, with the phone's name as the hostname. The routes the tailnet hands out reach the app in `tun_request`, and the app decides which the device carries. | One place decides the routes for the three engines ([client.md](../client.md), "The Android app's virtual network"). |
| A key goes to Tailscale only while the state holds no node of the hub's tailnet: the key the client link carried, else one the hub makes when the app asks with `overlay_key`. A state holding a node of another tailnet is logged out first. With no node and no key the program ends `overlay_key_needed`; a key Tailscale refuses, spent or expired, ends it `overlay_key_refused`. The app then asks the hub once and starts the program again. | The same rule as the desktop client's ([client.md](../client.md), "The client's tailscaled"): a turn of **Use** off and on again needs no key, and a key is worth nothing once used. |
| The status the app reads is the backend's state, the phone's IPv4 address on the tailnet as a `/32`, and the IPv4 address of each online peer, every 10 s and at each change. | The app's line and its round follow the address and the peers. |
