# Tailscale

`libtailscale.so` is the program the Android app runs to join a hub's tailnet.
It is Tailscale's own engine and local backend (`tailscale/tailscale`,
BSD-3-Clause) put together by a Go `main` of Neutrino's, started by the app as
a process of its own and handed the phone's TUN device over a unix socket. The
hub and the desktop clients run the same release as `tailscaled`
("tailscaled of the hub and the desktop client").

`third_party/tailscale/windows/` holds one file the Windows build adds to the
hub's and the desktop client's `tailscaled` ("tailscaled on Windows").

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
| The program builds no log uploader and no network flow logger, and sets Tailscale's no-logs switch, `TS_NO_LOGS_NO_SUPPORT`, before it builds the node, as the desktop client's `--no-logs-no-support` does: the node tells the control server it keeps no logs, and a tailnet whose settings require logs stops it. | The phone and the desktop client run Tailscale under one rule, and the program sends no log to Tailscale's log server. |
| A key goes to Tailscale only while the state holds no node of the hub's tailnet: the key the client link carried, else one the hub makes when the app asks with `overlay_key`. A state holding a node of another tailnet is logged out first. With no node and no key the program ends `overlay_key_needed`; a key Tailscale refuses, spent or expired, ends it `overlay_key_refused`. The app then asks the hub once and starts the program again. | The same rule as the desktop client's ([client.md](../client.md), "The client's tailscaled"): a turn of **Use** off and on again needs no key, and a key is worth nothing once used. |
| The status the app reads is the backend's state, the phone's IPv4 address on the tailnet as a `/32`, and the IPv4 address of each online peer, every 10 s and at each change. | The app's line and its round follow the address and the peers. |

## tailscaled of the hub and the desktop client

| Rule | Reason |
| --- | --- |
| The release's build tag `ts_include_cli` puts the CLI into `tailscaled`, and no package holds a second program. | The two programs are 54 MB and the one is 24 MB: they share most of their code. Tailscale keeps the tag for this. |
| `tailscaled` runs as the CLI when it is started under the name `tailscale` or with `TS_BE_CLI=1`. The hub and the client daemon always set the variable. On Linux and macOS a link named `tailscale` lies beside the program, for a person at a terminal and for the removal script of the client's package. | An `.msi` holds no link, and on Windows the program does not know itself under the name `tailscale.exe`. |
| `TAILSCALE_LEFT_OUT` in `packaging/build/build_tailscale.py` lists the features left out, by the name Tailscale's `ts_omit_<name>` tags have: Tailscale's own SSH server, Serve and Funnel, the web client, the file server, Taildrop, the peer relay server, app connectors, the updater, the certificates, and the parts for Kubernetes, AWS, Synology and a desktop's tray. | Each needs a flag or a command that neither the hub nor the client gives, and `tailscale up --reset` turns each off. Taildrop passes files between the devices of one user, and both of Neutrino's are tagged devices. The updater would put a second copy of the program where the package manager keeps its own. |
| Everything else stays, the state's encryption, the system policies, Tailnet Lock and the log uploader among them. | A tailnet's administrator can ask for each. The four are 1.5 MB. |
| The build stops when the source has no feature of a name in the list. | A feature Tailscale renames would otherwise come back into the program unseen. |

## tailscaled on Windows

| Rule | Reason |
| --- | --- |
| `packaging/build/build_tailscale.py` adds `tun_guid_windows.go` to `cmd/tailscaled` as `neutrino_tun_guid_windows.go` through `go build -overlay`, for Windows alone. The unpacked tree stays as the archive holds it, and the CLI and the other systems' builds take nothing. | The cached tree is checked against its digest and shared with the Android build. |
| A tailscaled started with `--tun=<name>` requests the Wintun adapter GUID made from that name: SHA-1 of `neutrino tailscaled tun <name>`, as a version 5 GUID. Without `--tun`, as under the service control manager, it keeps Tailscale's fixed GUID. | Tailscale requests one fixed GUID, `{37217669-42da-4657-a55b-0d995d328250}`, for every adapter, and Wintun refuses a second adapter of a GUID in use: the client's tailscaled beside the hub's retried for 5 minutes with "Cannot create a file when that file already exists". A GUID kept from start to start keeps Windows' network profile of the adapter. |
| The init that sets it runs in package `main`, after `tstun`'s init has set the fixed one. | Go runs every imported package's init before `main`'s. |
