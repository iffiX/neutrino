# Third-party code

`third_party/` holds Neutrino's own part of a program another project writes:
the code Neutrino builds into that project's pinned release, and the changes it
applies to it. The project's own source is never copied in. The build script
fetches the pinned release, checks it against its SHA-256, and applies the folder
to that checkout.

## Names

| Rule | Example | Reason |
| --- | --- | --- |
| One folder per project, `third_party/<name>/`, `<name>` being what Neutrino ships from it, in `under_score`. | `third_party/netbird/`, `third_party/cc_switch_headless/` | The folder is found by the name the packages and the pages already use. |
| A part that only one platform builds goes in `third_party/<name>/<platform>/`, `<platform>` being one of `linux`, `windows`, `macos`, `android`, `ios`. A part every platform builds stays at the folder's top. | `third_party/netbird/android/` | Two platforms' parts of one project stay apart, and a new platform is one more folder beside them. |
| One design page per folder, `design/third_party/<name>.md`, under the folder's name. | [cc_switch_headless.md](cc_switch_headless.md) | The folder and its page are found from each other by name. |

## The folders

| Folder | What Neutrino ships from it | Page |
| --- | --- | --- |
| `third_party/cc_switch_headless/` | `cc-switch-headless`, the desktop cc-switch without its window, which points a person's AI tools at the hub's gateway | [cc_switch_headless.md](cc_switch_headless.md) |
| `third_party/cliproxyapi/` | `cli-proxy-api`, the hub's AI gateway, in `gateway/`; the gateway's plugins, `neutrino-incremental` in every hub package and `neutrino-schema-guard` in none | [cliproxyapi.md](cliproxyapi.md) |
| `third_party/easytier/` | `libeasytier.so`, the program the Android app runs to join a hub's EasyTier network, in `android/` | [easytier.md](easytier.md) |
| `third_party/netbird/` | `libnetbird.so`, the program the Android app runs to join a hub's NetBird network, in `android/` | [netbird.md](netbird.md) |
| `third_party/tailscale/` | `libtailscale.so`, the program the Android app runs to join a hub's tailnet, in `android/`; the file the Windows build adds to `tailscaled`, in `windows/` | [tailscale.md](tailscale.md) |
