# NetBird on Android

`libnetbird.so` is the program the Android app runs to join a hub's NetBird
network. It is NetBird's own client (`netbirdio/netbird`, BSD-3-Clause,
`client/android`) driven by a small Go `main` of Neutrino's, started by the
app as a process of its own and handed the phone's TUN device over a unix
socket.

`third_party/netbird/android/` holds that `main` and its tests.
`packaging/build/build_core_netbird.py` puts the folder into the pinned
release's tree and builds it. The control channel it speaks is the shared
engine module `client/android/engine/`, and what the app does around it is in
[client.md](../client.md), "The Android app's virtual network".

## The build

| Rule | Reason |
| --- | --- |
| The release is NetBird `v0.78.1` at commit `23a1487`, pinned in `build_core_netbird.py`. Its archive is checked against its SHA-256 and the commit its header names before anything is built. | One known source, the same on every build machine. |
| The folder is copied into the unpacked tree as the package `neutrinoengine`, and NetBird's `go.mod` gets a `require` and a `replace` of the engine module. The folder has no `go.mod` of its own. | NetBird's `go.mod` carries `replace` directives that hold only inside its own module. A module of Neutrino's that imports NetBird would resolve other versions of those packages. |
| The program's tests, `go vet` and the build run in that tree: `go test ./neutrinoengine` on the host, then one `go build` per machine, arm64-v8a and x86_64. | The tests run against the NetBird the program links. |
| The build uses cgo against NDK 27.2 at API 26, with `-checklinkname=0`, `-extldflags=-Wl,-z,max-page-size=16384`, and WireGuard's socket directory set to the app's cache. | Go links an android/amd64 program only with cgo. NetBird's interface code reaches into the standard library by linkname. A phone with 16 KB pages loads only a program aligned to them. |
| The program is named `libnetbird.so` and lands in `client/android/app/src/main/jniLibs/<abi>/`, cached under `~/.cache/neutrino/cores/netbird-<commit>-<abi>-<recipe>/`. | Android executes an app's file only from its native library directory, and installs only files named `lib*.so` there. |

## What the program does

| Rule | Reason |
| --- | --- |
| It registers with the hub's setup key only when its state folder holds no configuration, or holds one made with another key: the folder keeps the key's SHA-256 in `setup_key.sha256`, never the key. Every later start runs from the kept configuration with no login. | A setup key can be single-use or expire, and a peer that registers again at every start is a new peer each time. |
| The management address is the hub material's `management_url`, NetBird's own service when it is empty. | A hub may run its own NetBird management. |
| NetBird's `ConfigureInterface` becomes the app's `tun_request`: the address, the MTU, the resolvers, the search domains and every route NetBird names, its own network, its routes to subnets and the two blocks its DNS routes use (`240.0.0.0/8`, `100::/64`). The app decides which routes the device carries. | One place decides the routes for the three engines. |
| When NetBird's routes or search domains change, and at each `renew` from the app, the program asks for the device again and hands the new descriptor to NetBird. | Android builds a new device for every change of a VPN's routes. |
| Each socket NetBird opens to the outside is handed to the app to protect; NetBird's interface list is the app's answer to `interfaces`; the phone's resolvers reach NetBird at start and at each `host_dns`. | The program runs as the app's user but is not the VPN service, so it cannot protect a socket itself, and Android refuses Go's own interface call. |
| The status the app reads is NetBird's state, the phone's address and the IP of each connected peer. | The app's line and its round follow the address and the peers. |
