# cc-switch-headless

`cc-switch-headless` is the command the client and the agent run to point a
person's AI tools at the hub's gateway. It is the desktop cc-switch
(`farion1231/cc-switch`, MIT) compiled without its window: the desktop's own
provider, MCP and settings services, driven by arguments. It prints, then
exits. It opens no window, no tray icon and no notification, and leaves no
process running.

`third_party/cc_switch_headless/` holds Neutrino's part of it: the driver, its tests and
the link step of the static Linux build.
`packaging/build/build_cc_switch_headless.py` applies that part to a checkout
of the pinned upstream tag and builds one target. What the client and the
agent run it for is in [hub_components/ai.md](../hub_components/ai.md) and
[agent/ai_tools.md](../agent/ai_tools.md).

## What it is

| Rule | Reason |
| --- | --- |
| The driver is a module of the desktop's library crate, `crate::headless`, with its binary `src/bin/cc-switch-headless.rs` beside the desktop's own. It writes no tool file itself: every write goes through the desktop's `ProviderService`, `McpService` and database. | Each of the desktop's 20 apps gets the files the desktop writes for it. The CLI fork `SaladDay/cc-switch-cli` stops at 7 apps on purpose and keeps a provider service of its own, so each further app is a port. |
| Each command opens the store with the window's startup steps that touch providers, in the window's order. It finishes a half-written tool file, takes each tool's live configuration never seen before in as the provider `default`, then reads DeepSeek Harness's profiles, the official providers and the additive apps' live providers. | A store opened any other way lacks the person's own configuration, and a switch back has nothing to return to. |
| The store and the device directory, `settings.json` and `live-state.json` among it, are the directory `CC_SWITCH_CONFIG_DIR` names, and `~/.cc-switch` when the variable is unset. | The client and the agent each keep a store of their own, so the person's own CC Switch app never lists the hub's provider. The desktop keeps the device directory in `~/.cc-switch` even when its database moves. |
| A provider the desktop serves through its local router is refused with `needs_router`: a protocol the tool does not speak, a full URL, an OAuth account. | The router runs inside the desktop's window process, and this command leaves nothing running. |
| After a Claude Code switch away from the hub, the command runs the window's exit step before it exits: the empty values the switch wrote are removed, at most 3 seconds after the switch. | The desktop writes empty values over the hub's for the sessions still open and removes them after 10 seconds. A command that exits sooner leaves them in the file. |
| Error codes are English and stable. A message is English where the desktop gives one. | Some of the desktop's own messages are Chinese only. |

## Its commands

```text
cc-switch-headless [--app <app>] [--json] <command> ...
```

`--app` names one of the desktop's 20 app ids: `claude`, `claude-desktop`,
`codex`, `gemini`, `grokbuild`, `opencode`, `openclaw`, `hermes`, `pi`,
`mcode`, `kimi`, `dsh`, `agy`, `omp`, `copilot`, `workbuddy`, `codebuddy`,
`zcode`, `qoder` and `stepcode`. It is `claude` when left out. The desktop's aliases are
taken too, and the CLI fork's `open-code` and `open-claw`. `--json` prints
one JSON document on standard output and nothing else, and `--version`
prints the version.

| Command | What it does | `--json` prints |
| --- | --- | --- |
| `apps` | Lists the app ids, and whether each is additive: several providers in one live file, each added on its own. | `{"apps": [{"id", "is_additive"}]}` |
| `provider list` | Lists the app's providers. | `{"app", "current", "providers": [{"id", "name", "category", "is_current"}]}` |
| `provider current` | Names the app's current provider. | `{"app", "id", "name"}`, `id` empty when there is none |
| `provider add --id <id> [--name <name>] [--base-url <url>] [--api-key <key>] [--model <m>] [--opus-model <m>] [--sonnet-model <m>] [--haiku-model <m>] [--api-format <format>] [--config <json>] [--common-config]` | Adds a provider, built as the window's `ccswitch://` import builds it from the same fields, under the given id. An additive app gets it written into its live file at once. `--config` takes the provider's settings whole. CodeBuddy has no link import and gets the one `models.json` entry the window's form writes. | `{"app", "id"}` |
| `provider use <id>`, also `use <id>` | Makes the provider current, or enables it in an additive app. | `{"app", "id", "warnings"}` |
| `provider delete <id> [--yes]` | Deletes the provider and takes it out of the app's live file. Without `--yes` it asks `(y/N)` on standard input, and with no answer there it prints `Cancelled`, changes nothing and exits 0. | `{"app", "id"}` |
| `provider forget <id> [--yes]` | Deletes the provider's row from the store alone, and clears the app's current pointer when it names that provider. Live files are untouched. Without `--yes` it asks as `provider delete` does, and with no answer it prints `Cancelled`, changes nothing and exits 0. | `{"app", "id"}` |
| `provider import-link <url>` | Runs the window's own `ccswitch://` import, past its confirmation. | `{"app", "id"}` |
| `mcp import` | Takes the app's live MCP servers into the store. | `{"app", "count"}` |
| `config common show` | Prints the app's common snippet. | `{"app", "snippet"}` |
| `config common extract --file <file>` | Prints the common part of a live settings payload read from the file. | `{"app", "snippet"}` |
| `config common set --file <file>` | Stores the file's text as the app's common snippet. | `{"app"}` |
| `settings set language <en\|zh\|zh-TW\|ja>` | Sets the language of the desktop's defaults. | `{"key", "value"}` |
| `settings set qoder-edition <global\|cn>` | Sets which Qoder CLI edition the store manages. | `{"key", "value"}` |

| Rule | Reason |
| --- | --- |
| The command shapes are the CLI fork's, `--app`, `provider add`, `use` and `config common`, with `--json` and `--yes` added. | The client's and the agent's sequences keep their steps. |
| With `--json`, a `provider delete` or `provider forget` without `--yes` is refused with `confirmation_needed` and asks nothing. | One JSON document on standard output leaves no room for a question. |
| The client and the agent pass `--yes` to every `provider delete` and `provider forget`. | Without `--json` and `--yes` the command changes nothing and exits 0, so the run reads as a success that deleted nothing. |
| A store with no language set picks one from the system's locale, and Chinese with no locale at all; with Chinese it manages Qoder's China edition. `settings set language en` and `settings set qoder-edition global` set both once per store. | An account run by the agent has no locale, and its Qoder CLI then gets the China edition's settings. |
| `provider forget` exists for Antigravity's switch back on an account that had no provider before. | The desktop's delete of Antigravity's current provider fails, and a switch away needs another provider to switch to. Kimi Code's and Qoder's delete succeeds once the person's files are written back. |

## Failures and exit status

The exit status is 0 on success, 1 when a command fails, and 2 for a command
line it cannot run. With `--json` a failure prints
`{"error": {"code", "message"}}` on standard output; without it, `Error:`,
the message and the code in brackets go to standard error.

| Code | When |
| --- | --- |
| `usage` | An unknown command or flag, or a flag missing its value. Exit 2. |
| `unknown_app` | `--app` names none of the 20 apps. Exit 2. |
| `confirmation_needed` | A delete or a forget with `--json` and no `--yes`. Exit 2. |
| `provider_not_found` | `use`, `delete` or `forget` of an id the app's store lacks. |
| `provider_exists` | `add` of an id the app's store already holds. |
| `provider_in_use` | `delete` of the app's current provider. |
| `needs_router` | `add` or `use` of a provider the desktop serves through its local router. |
| a key of the desktop's own | A refusal the desktop names with a key, its dots written as underscores: `switch_official_blocked_by_proxy`, `agy_switch_unsupported`. |
| `invalid_input`, `config_error`, `conflict`, `io_error`, `json_error`, `toml_error`, `database_error`, `lock_failed`, `mcp_invalid`, `http_error`, `failed` | Every other failure, by the kind of the desktop's error. |

## Where it is built

```text
third_party/cc_switch_headless/
  headless.rs        the driver, crate::headless
  headless_tests.rs  its unit tests, crate::headless::tests
  main.rs            the binary, src/bin/cc-switch-headless.rs
  link/
    pkg_config.sh    finds every GUI library and links none
    musl_linker.sh   the static Linux link
```

```bash
python3 packaging/build/build_cc_switch_headless.py --target linux-amd64 --output-dir dist
```

The script fetches the pinned upstream archive and checks its sha256, then
unpacks it. It applies Neutrino's changes to that checkout and builds the
binary for one target. It checks the binary, then writes
`dist/cc_switch_headless/cc-switch-headless-v<version>-<target>.tar.gz`,
`.zip` for Windows, with the binary at its top and the desktop's licence
beside it as `LICENSE.txt`. `--test` runs the unit tests instead, and
`--upstream-tag` builds another tag, unpinned, for the weekly check.

The changes it makes to the checkout:

1. It copies the driver, its tests and the binary into the crate, and adds
   `pub mod headless;` to `lib.rs`.
1. It makes the link import's provider builder reachable inside the crate.
1. It makes the desktop's app configuration directory follow
   `CC_SWITCH_CONFIG_DIR`.
1. It sends every use of the device directory, `~/.cc-switch`, through one
   function that follows the same variable.
1. It adds the binary's `[[bin]]` entry and an empty `dist/index.html`.
1. For a musl target, it adds OpenSSL built from source.

| Rule | Reason |
| --- | --- |
| Each change looks for the upstream text it changes, and a missing one stops the build with its file and text. | A new upstream tag that moved the text fails the weekly check, and a guessed change never ships. |
| No other upstream file changes. Tauri, GTK and WebKit stay compiled in, and the driver never reaches them. | Removing Tauri from the crate is a port of its own, renewed at every upstream tag. |
| Linux is built for `x86_64-unknown-linux-musl` and `aarch64-unknown-linux-musl` in a `rust:1-bookworm` container, on a machine of the target's own architecture. `link/pkg_config.sh` answers every GUI library as found, with no flags. | A static binary runs on every Linux whatever its C library, and the GTK crates' build scripts need their libraries found. |
| `link/musl_linker.sh` drops each GUI library from the link line, then links. When the link fails it reads each undefined function from the linker's errors. It compiles one that aborts for each of them and links again. A missing name of any other library stops the build. | Only Tauri's cleanup code names those functions, and the proxy service's handle to the window is always empty here. The list follows each upstream tag by itself. |
| macOS is one universal binary of `aarch64-apple-darwin` and `x86_64-apple-darwin`, built with `MACOSX_DEPLOYMENT_TARGET` 12.0 and joined by `lipo`. | The client's `.pkg` serves both machines from one file, and 12.0 is the desktop's own floor. |
| Windows is built for `x86_64-pc-windows-msvc` on `windows-2025` and for `aarch64-pc-windows-msvc` on `windows-11-arm`, with LLVM's `libclang` for the arm64 build. The binary is a console program. | Upstream builds arm64 natively there; `rquickjs` generates its arm64 bindings with libclang. A console program prints to the terminal that started it. |
| The build checks what it made: a Linux binary has no interpreter and no needed library; a macOS binary holds both machines at 12.0; a Windows binary is a console program; each prints its version. | A binary that links a system library, or opens a console of its own, fails the build. |
| The version is `<upstream version>-<recipe>`, the recipe being eight hex digits of the SHA-256 over every file of `third_party/cc_switch_headless/` and the build script, with line endings as LF. | A change to Neutrino's part is a new version, so an agent fetches it again. Windows checks the files out with CRLF. |

## Its tests

| Test | Runs |
| --- | --- |
| The unit tests in `headless_tests.rs`: the flags, the codes, the JSON of every command, `add`, `use`, `delete` and `forget` on a store in a temporary home, and the device directory following `CC_SWITCH_CONFIG_DIR`. `rustfmt --check` over the two `.rs` files of the driver. | `build_cc_switch_headless.py --test`, in a Debian container with the GTK headers on Linux, in the `test` job of `cc_switch_headless.yml`. |
| `packaging/ci/check_cc_switch.py <archive>`: the client's command shapes for all 20 apps in a throwaway home, as `--json`. Each live file names the hub after `add` and `use`, and the person's files come back after the switch back. Nothing is written under `~/.cc-switch`. In a second home, each app's `add` and `use` write the same files as `import-link` and `use`, the made-up ids aside. CodeBuddy and Qoder have no link import, and OpenCode's provider goes in whole as `--config`. | The `prove` job of `cc_switch_headless.yml`, on the Linux amd64 build. |

## How it ships

| Rule | Reason |
| --- | --- |
| `packaging/shared/constants.py` pins the upstream tag, `PACKAGING_CC_SWITCH_*`: its version, its commit and its archive's sha256. Nothing pins a built file. | The release builds every file from its own tree, so no digest exists before the release. |
| `release.yml` builds the five targets in its `cc_switch_headless` jobs, as it builds the Go programs, and each job keeps its archive as the artifact `cc_switch_headless_<target>`. The client's jobs and the hub's jobs of both editions wait for them and download the archives into `dist/cc_switch_headless/`. | Every package of a release carries or names the binary its own run built. |
| The `draft` job collects the five archives with the other release files, so the release on both sites holds them. | The hubs of both editions fetch them from their own release sites. |
| The client's packages carry the binary of their target as `bin/cc-switch-headless`, `bin\cc-switch-headless.exe` on Windows, `Resources/bin/cc-switch-headless` on macOS, from the one archive of the target under `dist/cc_switch_headless/`. The client's **About** card credits cc-switch at its upstream tag. | Neutrino's part is in this repository's source, under its MIT licence. |
| The hub's `data/manifests/cc_switch.json` names each platform's file and `{release}/{file}`, and no version and no digest. The hub's build reads the archives under `dist/cc_switch_headless/` and stamps their version and each file's sha256 into `_version.py` as `HUB_BUILT_TOOLS`, and the hub's loader fills the manifest from it ([agent/module_install.md](../agent/module_install.md), "The manifest"). | Packaging knowledge reaches the running hub through the build's stamp alone. The agent's package carries no copy, and an agent fetches the one its hub serves ([agent/ai_tools.md](../agent/ai_tools.md)). |
| A hub with no stamp, a checkout, holds no cc-switch-headless, and a platform whose file the stamp does not name is left out. | A hub serves only a file whose digest it was built with. |
| `licenses/cc_switch.txt` is the desktop's MIT licence with the version and the source address above it. Each archive carries it as `LICENSE.txt`, the client's packages carry it with the other licences, and the source archive's `third_party/` holds the desktop's archive at the pinned tag. | The licence goes with every copy of the binary. |

## Taking a new upstream tag

The weekly run of `cc_switch_headless.yml` builds the newest upstream tag for
Linux amd64 and runs the unit tests and the check on it. A failure there
says what a new tag breaks before a release depends on it. A run by hand
builds all five targets of the pinned tag, or of the tag it is given, and
keeps them as the run's artifacts; it publishes nothing.

To pin a tag:

1. Run `cc_switch_headless.yml` by hand with the tag, and see the five
   targets build and the check pass.
1. Write the tag's version, commit and archive sha256 into
   `PACKAGING_CC_SWITCH_*`, and the version above `licenses/cc_switch.txt`.
   `build_sources.py` takes the tag's archive from the same pin.
1. When the build stops at fewer device directory sites, read where the tag
   builds `~/.cc-switch` now. If every use still reaches one of the sites
   the build changes, write the new count into `HEADLESS_DEVICE_DIR_SITES`
   in the build script. 4.0.66 builds it in one function of `config.rs`
   that the settings, the backups and the live store call, and has 7
   sites.

The next release builds the binary from the new pin. A change to
`third_party/cc_switch_headless/` or to the build script changes the recipe, and so the
version the next release builds.
