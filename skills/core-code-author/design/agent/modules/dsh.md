# The DeepSeek Harness module

The `dsh` module runs DeepSeek Harness, the npm package `@deepseek-ai/dsh`
tested at 0.3.0-rc.4 (MIT): `dsh web`, a web page for coding sessions with
DeepSeek's own agent, once per enabled account on Linux (amd64 and arm64),
macOS (arm64 and amd64, macOS 13.5 or later) and Windows (amd64 and arm64).
It is a program run as a person's account
([module_template.md](../module_template.md)):
`agent/neutrino_agent/modules/dsh/` holds `config.py`, `constants.py` and
`hooks.py`, and `modules/shared/` does the rest. Its configuration is
`{instances: [{account, secret, gateway_key, password}], gateway_url,
models, context_lengths}`, and the agent takes each instance's port, the
forwarder's, itself from 3080 up ([../../protocol.md](../../protocol.md),
"The account layer in the state"). Its card is in the catalog's `ai_agent`
category, and its icon, `images/icons/modules/dsh.svg`, is a line glyph
after DeepSeek's whale ([module_template.md](../module_template.md),
"Icons").

## Node.js, and DSH installed per account as CloudCLI is

`data/manifests/dsh.json` names three artifacts on every platform and a
fourth on Windows:

| Artifact | `kind` | What it is | Where it lands |
| --- | --- | --- | --- |
| `node` | `tar_gz` on Linux and macOS, `zip` on Windows | the nodejs.org build of Node.js 24.22.3 for the platform, its digest from `SHASUMS256.txt`, its sources nodejs.org and then npmmirror's copy | `dsh/node/` in the state root, without the archive's top directory, read and run by every account, as CloudCLI's Node.js ([cloudcli.md](cloudcli.md)) |
| `pnpm` | `tar_gz`, `source_set` `npm` | npm's tarball of `pnpm` 11.28.5, `pnpm/-/pnpm-11.28.5.tgz`, its digest npm's `integrity` | `dsh/pnpm/` in the state root, without the tarball's `package/` directory, read and run by every account with the module's Node.js |
| `vc_runtime`, on Windows alone | `zip`, `member` `msvc_runtime-14.51.36231.data/data/Scripts` | PyPI's `msvc-runtime` wheel 14.51.36231 for the platform, `cp313-cp313-win_amd64` or `win_arm64`, its digest PyPI's sha256 | the files of that folder, the Visual C++ runtime's 12 DLLs, in `dsh\vc_runtime\` in the state root |
| `dsh` | `npm`, `package` `@deepseek-ai/dsh`, `source_set` `npm` | the package at the module's version, its digest npm's `integrity` | `npm/` in each enabled account's DSH directory, installed by npm run as the account |

**DSH is installed per account, by CloudCLI's rules.** The step
`npm {account}` runs before each `account {account}`, and every rule of
CloudCLI's install holds for it with `dsh` in place of `cloudcli`
([cloudcli.md](cloudcli.md)): npm runs as the account with the module's
Node.js first on `PATH`, `npm install @deepseek-ai/dsh@<version> --prefix
<npm-dir> --registry <registry>`, on the first ranked registry of the `npm`
set whose `dist.integrity` equals the artifact's digest; the one npm layout,
`npm/`, `npm_cache/` and `npmrc` in the account's DSH directory,
`~/.local/share/neutrino/agent/dsh` on Linux, `~/Library/Application
Support/Neutrino/agent/dsh` on macOS and `%LOCALAPPDATA%\Neutrino\agent\dsh`
on Windows; a clean prefix at each attempt; `RES_OPTIONS` and the transient
service `neutrino_dsh_install_<account>.service` on Linux, and the install
task under the account's login on Windows; the `installing` state until the
install ends; what an **Uninstall** or a **Cancel** does during npm; and the
version the records report. Its failures are `download_failed {file,
sources}`, `dsh_npm_install_failed {account, detail}` and
`dsh_install_out_of_memory {account}`, as CloudCLI's are. In the lab the
install of 0.3.0-rc.4 over 0.2.2-rc.5 took 61 seconds on Linux amd64 and
left a prefix of 842 MB in the account.

| Rule | Reason |
| --- | --- |
| A prefix holds a whole install of DSH once it holds npm's `package-lock.json` and `node_modules/@deepseek-ai/dsh/package.json` at the recipe's version. | It is CloudCLI's test less CloudCLI's own native modules: DSH's native parts are optional packages that hold their prebuilt binaries. |
| `verify` is the module's Node.js with `--version`, as CloudCLI's is. | The install of each account is that account's step, and the module is present once its Node.js is. |
| The module holds its own Node.js 24, never CloudCLI's or Codeg's Node.js 22. | The package names `engines.node` `^24.22.3 || >=26.13.1`, which the module's 24.22.3 meets, and two modules that need one runtime each hold it ([../module_install.md](../module_install.md), "Dependencies"). |
| The macOS entries name `min_version` 13.5. The Linux entries name none. | Node.js 24's builds run on macOS 13.5 or later and on glibc 2.28 or later (`BUILDING.md` of v24.22.3), and the agent's own floor is glibc 2.34. |
| Each entry names the npm feed of `@deepseek-ai/dsh` with `is_prerelease_listed` and `min_release` 0.3.0, so the machine page lists the package's versions from 0.3.0 up, alphas and release candidates among them, none above npm's `latest`, and a machine installs any of them by the rules of every listed version ([../module_install.md](../module_install.md), "Module versions"). The tested version is 0.3.0-rc.4, and the module's automatic update follows the `ai_agent` default. | The publisher has released 55 versions, each an alpha or a release candidate, and names one of them `latest`. The agent's gateway patch is the one of 0.3.0, which differs from 0.2.x's, and the session store moves only forward, so a machine on 0.3.0 cannot go back to 0.2.x. |
| The Windows entries name one Windows-only artifact, `vc_runtime`. | The package's tree carries Windows' own parts, `dsh-pwsh-local` and `dsh-sandbox-windows-acl`. Its native `node-addon-system` has builds for Linux and macOS alone and is loaded there alone: on Windows the session store locks a session with a Win32 semaphore through Koffi, whose package holds `win32-x64` and `win32-arm64` builds. The office engine is the one part that needs the system's Visual C++ runtime (below). |
| DSH's plugin manager finds pnpm on the service's `PATH`, where the module puts its own: the agent writes the launcher `bin/pnpm`, `bin\pnpm.cmd` on Windows, in the module's directory, root's and read by every account, and it runs `pnpm/bin/pnpm.mjs` with the module's Node.js. | The **Add plugin** of DSH's **Plugins** page and its on-demand plugins, the Codex sub-agent among them, run `pnpm view` and `pnpm add`, and with no pnpm on the `PATH` both failed on 0.6.4, `'pnpm' is not recognized` on Windows. `dsh-plugin-manager` of 0.3.0-rc.4 runs its entry's `pnpmCommand`, `pnpm` unless set, through the `PATH`. An account cannot `npm i -g pnpm` into the module's Node.js, which is root's. The `PATH` is where the module already puts its Node.js, and `pnpmCommand` would be one more key the agent writes into each profile's patch and takes out again. |
| pnpm's version is the one DSH's repository names in `packageManager`, and it moves with DSH's version. | `pnpm@11.28.5` at the tag `dsh-v0.3.0-rc.4`, the pnpm the plugin manager is built and tested with. |
| pnpm is npm's tarball run by the module's Node.js, never one of pnpm's standalone builds. | pnpm 11.28.5 publishes no standalone build for macOS on Intel, and each build is 37 to 52 MB, where the one tarball, 5.7 MB, serves every platform. Its `engines.node` is `>=22.13`. |
| On Windows the service's `PATH` names `vc_runtime\`, the DLLs of PyPI's `msvc-runtime` wheel ComfyUI also takes ([comfyui.md](comfyui.md)), and nothing is installed for the system. | DSH's office engine, `dsoffice.exe` of `@deepseek-ai/libreoffice-kit-win32-x64`, needs the Visual C++ v14 runtime of Node's architecture and does not carry it (`README.md` of libreoffice-kit 0.2.3). On a Windows with none it exited `0xC0000135` under 0.6.4, and the office recalculation, conversion and Word and PowerPoint preview failed. The engine inherits DSH's `PATH`, and Windows looks in the system folder before the `PATH`, so a system with the runtime runs its own. Microsoft's `vc_redist.x64.exe` installs for the whole system and publishes no hash. The wheel's `data/Scripts/` holds the 12 DLLs; its `data/` lacks `vcruntime140.dll` and `vcruntime140_1.dll`, which a Python carries. |
| On Linux the office engine is the package's own `libreoffice-kit-linux-x64-glibc` or `libreoffice-kit-linux-arm64-glibc`, which needs glibc 2.28 and zlib alone. Its previews draw text with the system's fonts, and the module installs no font. | DSH's office tools and its document preview render with the LibreOffice engine its npm tree carries (`README.md` of libreoffice-kit 0.2.5). In the lab, on Ubuntu 22.04 with no Chinese font, a `.docx`'s Chinese text previewed blank, and with `fonts-noto-cjk` installed it previewed whole. Windows and macOS carry Chinese fonts. |
| An installed module whose recipe names an archive that is not in its directory installs it at the module's next apply, and the archives in place stay as they are. | A hub release that adds an archive, as 0.6.5 added `pnpm` and `vc_runtime`, reaches a module installed before it, and on Windows Node.js's files, open while an instance runs, are not replaced. |

## The data is the account's own `~/.dsh`

Each instance runs with `DSH_HOME` unset, so DSH keeps its files in the
account's `~/.dsh`, `%USERPROFILE%\.dsh` on Windows: `.env`,
`.credentials.yaml` (the secret its cookies are signed with, and keys a
person saves in its **Models** page), `profiles/<profile>/cordis.patch.yml`
and `sessions/`. A `dsh` the person runs from a shell reads the same
folder, so both share settings and sessions. The module's own DSH
directory of each account holds the npm install alone.

| Rule | Reason |
| --- | --- |
| The manifest names `is_data_forward_only`. | DSH's session store keeps each format generation of a session as its own file, from `session.jsonl` up to `session.v4.jsonl.zstd`, and a write opens the newest generation it knows and publishes a newer one beside it. Every build opens the highest generation present, and one that does not know it refuses it; the store states no downgrade (`dsh-session-persistence-jsonl` of 0.3.0-rc.4). A machine that has run 0.3.0-rc.4 therefore never installs 0.2.2-rc.5 again ([../module_install.md](../module_install.md), "Module versions"). |
| An uninstall keeps `~/.dsh`, after it takes the gateway out of the account's files ("The gateway"), and deletes the account's DSH directory only where the Uninstall dialog checks it ([../module_install.md](../module_install.md), "What an uninstall removes"). Its line in a first install's Cancel dialog names both. | The sessions and the settings are the person's, and the person's own `dsh` keeps using them; the next install's first attempt cleans `npm/`, as CloudCLI's does. |

## The service

The account service layer runs each instance as its account
([module_template.md](../module_template.md), "The run"), on Windows in the
account's own desktop session, in the account's home, under `umask 077`:

```text
<state>/dsh/node/bin/node <dsh-dir>/npm/node_modules/@deepseek-ai/dsh/lib/bin.js web --host 127.0.0.1 --port <page port> --no-open --trusted-host <local_name>
```

`<page port>` is a free loopback port the agent picks at the instance's
first start, from 15000 up past the ports any module keeps, and keeps in the
instance's record, as SiYuan's kernel port is ([siyuan.md](siyuan.md), "The
service"). `--trusted-host` is left out while the state carries no
`local_name`. The environment is written from scratch: `PATH` is the
module's Node.js directory, then the module's `bin/` with pnpm's launcher,
then the account's `~/.local/bin` and `~/bin`, then the system's directories
as CloudCLI lists them, and on Windows the module's Node.js directory, its
`bin\` and its `vc_runtime\`, then the account's own `PATH`. DSH's output goes
where every account service's goes: the unit's journal on Linux, and the
instance's log file on macOS and Windows. On Linux the environment also
names `XDG_DOCUMENTS_DIR`, the account's `~/Documents`. In the lab an idle
instance of 0.3.0-rc.4 held 460 MB.

| Rule | Reason |
| --- | --- |
| On Windows each instance runs in its account's desktop session, a task started at the account's logon with its interactive token, and runs only while the account is signed in there. With no desktop sign-in its instance reads `account_not_signed_in`, the client shows its entry unhealthy, and the account's next sign-in starts it. On Linux and macOS it is the system service every account service is. | DSH's computer use drives the desktop of the session DSH runs in. As a task under the account's login DSH ran in session 0, where the Windows helper failed at its first step, `GraphicsCaptureSession.IsSupported()` throwing "The specified service does not exist as an installed service" (`0x80070424`), and the helper names its pipe after the user and the session (`SharedRuntime.cs` of `dsh-cua-windows` 0.3.0-rc.4), so a DSH in another session cannot reach a helper in the person's. On macOS the helper is an application LaunchServices opens in the GUI session of the account signed in, and from the LaunchDaemon computer use typed a line into TextEdit in the lab, so the instance runs with nobody signed in as every service does. DSH 0.3.0-rc.4 has no computer use on Linux: `dsh-cua-windows` refuses "ordinary Linux" and serves WSL alone, and `dsh-cua-macos` is macOS's. |
| On macOS computer use needs two of the system's permissions, which the person grants at the screen while signed in: Accessibility, a switch in System Settings that asks the account's password, and Screen Recording, given by dragging the helper from DSH's guide into the list, after which macOS asks to quit and reopen it. | macOS grants both per application and to the person at the screen alone, and no agent can grant them. In the lab the person granted both in DSH's own guide. |
| `--trusted-host` names the app's `local_name` with no port. | DSH answers 403 to an API request whose `Host` is not loopback, its bind address or a trusted host, and a trusted host named with no port matches any port. A client on Linux and Windows opens the page at its local name; the hub's app forward and a client on macOS and iOS give `127.0.0.1`, which is loopback. |
| On Linux the environment names `XDG_DOCUMENTS_DIR` as `~/Documents`. A `~/.config/user-dirs.dirs` that names the Documents folder outranks it. | DSH makes its first workspace, `deepseek-harness/default-workspace`, in the folder `xdg-user-dir DOCUMENTS` prints, and refuses the home folder (`dsh-api-workspace-controller` of 0.3.0-rc.4). Without `user-dirs.dirs`, as on a machine where the account never signed in to a desktop, the command prints the home folder unless the variable is set, and the page then showed 无法创建默认工作区. A system without `xdg-user-dir` still shows it. |
| The service runs under `umask 077`. | `.env` and `.credentials.yaml` hold keys, and every file DSH and the commands it runs write is then the account's alone. |
| The working folder is the account's home, so a `.env` there is DSH's project `.env`. DSH refuses to start while that file sets a name that decides how a process starts or reaches the network, and the instance then reads `page_silent {port}`. | DSH reads the `.env` of its working folder above `~/.dsh/.env` (`dsh-launch-environment` of 0.3.0-rc.4), and a person's own `dsh` started in the home reads the same file. |
| The forwarder reads DSH's launch token from that output: on Linux the unit's journal since the unit's current start, on macOS and Windows the instance's log file, the last line that starts `dsh web:` and holds `token=`. | DSH makes a random token at each start, prints it once, `dsh web: http://127.0.0.1:<port>/?token=<token>`, and takes it from no flag or variable (`dsh-client-connection` of 0.3.0-rc.4). Codeg's way, a token the agent gives and the output discarded ([codeg.md](codeg.md)), cannot reach a token DSH makes itself. |
| On Linux an account in a group that reads the system journal, `adm`, `systemd-journal` or `wheel` on the usual distributions, can read a running instance's launch token there and sign in to that instance. On macOS and Windows the log file is the account's alone ([../module_template.md](../module_template.md), "Disk layout"). | The journal keeps a system unit's lines for those groups, and the account service layer has no other place for a unit's output on Linux. |
| A journal that no longer holds the current start's line makes the exchange answer 502 until the instance starts again. | journald drops its oldest lines once its files reach their size limit. |
| The `journal` verb masks the token, as it masks every token in a URL's query ([../../agent.md](../../agent.md), "Which modules each system runs"). | The person reads DSH's own lines and never its token. |

## The forwarder trades a token for DSH's own login

DSH admits a browser by its launch token: `GET /?token=<launch token>`
answers 303 with a cookie, `dsh-auth-` and the base64url of the SHA-256 of
the request's `Host` with its port, HttpOnly, SameSite=Strict, for 30 days,
and the token works again while the process lives. The forwarder listens on
`127.0.0.1` at the instance's port, where the agent's end of a `connect`
stream reaches it, and passes what it admits to the page port:

| A request | The forwarder |
| --- | --- |
| holds `?tkn=<token>` that verifies | reads the launch token ("The service"), sends `GET /?token=<launch token>` to DSH with the browser's `Host` and no `Cookie` or `Origin`, answers 200 with a page that sets the cookie DSH returns on the browser under the instance's `cookie_name`, with SameSite=Lax in place of DSH's SameSite=Strict, and goes on to the same path without the token from the page itself, `location.replace`, with `Cache-Control: no-store` and `Referrer-Policy: no-referrer` |
| holds `?tkn=<token>` that does not verify, has expired or was spent | 401 |
| holds the cookie `cookie_name` | passed on with that cookie renamed to DSH's name for the request's `Host` and every `dsh-auth-` cookie of the browser's dropped, `Host` and `Origin` as the browser sent them, the WebSocket `/api/remote.mux` included; a `dsh-auth-` cookie DSH sets in a response is renamed `cookie_name` |
| holds a `token=` query on any path, or asks for `/connect` | 401 |
| holds neither | 401 |

| Rule | Reason |
| --- | --- |
| The forwarder renames DSH's cookie both ways, by SiYuan's rule ([module_template.md](../module_template.md), "The run"), with DSH's name for the request's `Host` in place of SiYuan's fixed `siyuan`. | A browser sends every cookie of a host to each of its ports, and on macOS and iOS, and at the hub's app forwards, every page shares one host. The forwarders take out only `neutrino_` cookies, so under its own name this account's DSH cookie reaches another account's DSH page. That account runs its DSH as itself, can read what its process receives, through Node's inspector or a plugin in its own `~/.dsh`, and can replay the cookie at this forwarder, which DSH then admits as this account. Under `cookie_name` the other forwarders take it out. |
| The cookie the browser keeps is SameSite=Lax, as every other forwarder's login cookie is, and the page after the token goes on from itself, as CloudCLI's and Codeg's pages do ([cloudcli.md](cloudcli.md), [codeg.md](codeg.md)). | Android's Chrome takes a page the Android app's **Open** hands it as a request from another site, and a redirect keeps that: it sent no SameSite=Strict cookie after the redirect, and DSH answers 403 to every request whose `Sec-Fetch-Site` is `cross-site`, the page itself included. In the lab the 302 of 0.7.4 read 401 on Android, a Lax cookie with the 302 read 403, and the page that goes on from itself opened DSH. A browser on a desktop sends the token's request as no other site's, and opened the 302 and opens the page. DSH sets its cookie only at the launch token's exchange and at `/connect`, which the forwarder makes itself or refuses, so no cookie DSH sets reaches the browser through the relay. |
| A browser's `token=` query and `/connect` are never passed on. | Both are DSH's own logins by its launch token, `/connect` the one that makes an API login, and the launch token is the forwarder's alone to spend: a request that names it comes from no browser the forwarder signed in. |
| The launch token is read at each exchange, never kept. | DSH makes a new token at each start, and the last line of the current start is the running process's. |
| The exchange waits up to 30 seconds for DSH; the forwarder's other requests to DSH wait 10 seconds, as every forwarder's do. | The exchange is one request at each open, and right after DSH starts or on a busy machine it can take longer than 10 seconds: in the lab it timed out on Windows while Windows Update held the processor and the browser read 502, and the same request answered in 1.1 seconds on the idle machine. |
| An exchange that DSH answers with no `dsh-auth-` cookie, or with one whose name is not DSH's name for the browser's `Host`, answers the browser 502. | The rename rests on DSH's name for a `Host`, which was read from 0.3.0-rc.4; a version that names its cookie otherwise fails at once in the lab. |
| The token is the one every program run as an account takes ([module_template.md](../module_template.md), "The run"). | The hub generates it from the instance's secret on every `service` ask, and the forwarder checks it on the device and spends it once. |

In the lab a prototype of this rule on the agent's `InstanceForwarder` of
0.6.3 answered 401 to no token, to a bad token, to a token used twice and to
DSH's own token query, 302 to a good token, and 200 to the page with the
cookie; Chromium through it loaded the page in 7.1 seconds with its
WebSocket open, and after a restart of DSH the forwarder read the new launch
token.

## The gateway

Each instance's DSH calls the hub's AI gateway with a key of its own while
its account's DeepSeek Harness row is on, as SiYuan's does with its own
([../accounts.md](../accounts.md), "The AI tools and what follows them"). The
row is the `dsh` row of the account's **Coding agent** tab. The
hub generates the key while the account is enabled and its row is on,
seals it in `config/devices/<id>/dsh.json`, registers it under the device,
the module and the account, and voids it when the account is disabled or
removed, when its row turns off, and at the module's uninstall
([../../hub_components/ai.md](../../hub_components/ai.md), "A key per device
as well as per client"). `gateway_url`, `models` and `context_lengths` are
SiYuan's, `context_lengths` in the `ai_tools` section's shape,
`{<name>: {context_length, input_limit, output_limit}}`
([siyuan.md](siyuan.md), "The gateway").

cc-switch-headless manages DSH too, but on a managed machine the agent
writes DSH's files itself, for what cc-switch's way would lose: the
instance's own key and its usage row, `.env` and the restart a new key
needs, and a provider the person saves on DSH's **Models** page while the
row is on, which the AI tools' byte-for-byte switch back would delete. A
client on a person's computer has no module and lets cc-switch write the
same provider ([../../hub_components/ai.md](../../hub_components/ai.md),
"How a client points its tools at the gateway"). The agent writes the files as the account ([../../agent.md](../../agent.md), "Acting for an
account"), as it writes SiYuan's `conf.json`:

| File | What the agent writes |
| --- | --- |
| `~/.dsh/.env` | the line `NEUTRINO_GATEWAY_KEY=<gateway_key>`, added, or put in place of the line of that name, with every other line as it was |
| `~/.dsh/profiles/<profile>/cordis.patch.yml` for the profiles `web`, `headless`, `acp` and `desktop` | the provider `neutrino` under `config.providers` of the entry whose `id` is `llm-pi-ai`: `{displayName: Neutrino, api: openai-completions, baseURL: <gateway_url>/v1, apiKeyEnv: NEUTRINO_GATEWAY_KEY, compat: {supportsDeveloperRole: false, maxTokensField: max_tokens}, models}`, one `{id, contextWindow, maxTokens}` per name of `models` with every other key the model held in the provider before; a file with no such entry gains one that holds the provider alone |

| Rule | Reason |
| --- | --- |
| The provider goes into the entry the person's own providers are in, and every other provider, key and comment of the file stays as it was. | A patch entry replaces its row's whole `config`, so a second `llm-pi-ai` entry would hide the person's providers. The **Models** page writes the active profile's patch, and DSH's home patch outranks a profile's and refuses the page's writes under it. The base row of 0.3.0-rc.4 holds no `config`, so an entry with the provider alone loses nothing. |
| The patch files are edited by a script the module's Node.js runs as the account, with the `yaml` package of the account's DSH install, the library DSH's config editor writes these files with. The script's text is in the module's `constants.py`, and the hook writes it as `patch.mjs` in the module's directory, root's and read by every account as `node/` is. `.env` is written by the agent itself. | The agent's own code is the standard library alone, which reads no YAML, and DSH has no command that edits its patch files. The account runs a script it cannot change, and the edit is the app's own library's, as the agent edits Hermes's `config.yaml` with Hermes's own `config set` ([hermes_webui.md](hermes_webui.md), "The gateway"). |
| The four profiles are the ones cc-switch's desktop app writes DSH's provider into. | A `dsh` the person runs as `headless` or `acp` reads the provider too, and cc-switch writes the same shape on a person's computer. |
| Each model's `contextWindow` is the model's one number, and `maxTokens` OpenCode's `output` ([../../hub_components/ai.md](../../hub_components/ai.md), "What each tool and app is given"). | pi-ai takes both from a model's entry, else `defaultContextWindow` 1000000 and `defaultMaxTokens` 128000 (`dsh-llm-pi-ai` of 0.3.0-rc.4). |
| `compat` sends the system prompt as `system` and the answer's limit as `max_tokens`. | pi-ai sends `developer` and `max_completion_tokens` to an address it does not recognize, and many OpenAI-compatible gateways refuse both. |
| The script refuses a patch whose `llm-pi-ai` entry holds a `config`, `config.providers` or `config.providers.neutrino` that is no map, or a `models` there that is no list, and the step fails `dsh_gateway_failed {account, detail}`, `detail` naming the file and the key; the script prints its message alone, and leaves the file it refused and the files after it as they were. | A version other than the tested one can shape its patch otherwise, and a write over a shape the script does not know would lose the person's settings or leave DSH with no provider and no word of it. The panel shows the code on the module, and the journal holds the line. |
| The files hold the provider while the instance has a key and `models` holds a name, and the key line while it has a key. | pi-ai refuses a custom route with no models where it is written. |
| `.env` is set to mode 600 as the account after each write; on Windows a profile's files are its owner's by their access list, and no mode is set. | It holds the gateway key, as the AI tools' files that hold it are 600 ([../ai_tools.md](../ai_tools.md)). |
| The hook writes the files before the instance's first start, and again whenever the key, `gateway_url`, `models` or `context_lengths` differ from what the account's record holds. A write or a take-out that changes `.env` stops and starts a running instance; one of the patch files alone restarts nothing. | DSH reads `.env` at its start, and its loader reads a changed patch file again and applies it while it runs. |
| The module's `configure` writes or takes out the gateway in each enabled account's files, the module stopped or running, once the account's prefix holds a whole install of the recipe's version; an account with no whole install has its files written at its `npm` step. | The row is the one control over the account's files, and the person's own `dsh` reads them with the module stopped. In the lab a row turned on while the module was stopped wrote nothing until the next **Start**. The patch script loads the `yaml` package of the account's install. |
| The agent writes no default model. | A model picked in DSH's picker becomes its default for new sessions, and DSH keeps it in its own settings. |
| Of each model the agent writes `id`, `contextWindow` and `maxTokens`. Every other key a model of the `neutrino` provider holds, such as `input: [text, image]` ticked in DSH's **Models** page, stays on it while the hub serves the model, and a model the hub no longer serves goes with its keys. | The page saves a model's options, its input types, display name and reasoning, on the model's entry in the provider, and a write of the whole provider at a new key, address, model or length dropped them on 0.6.4. |
| The agent writes no `input`. | The hub keeps no record of which models take images: its table of known models and the gateway's catalog read hold lengths alone ([../../hub_components/ai.md](../../hub_components/ai.md), "Each model's context length"). |

**The gateway comes out as SiYuan's provider does.** When the account's
row turns off, when the account is disabled or removed, and at the
module's uninstall, the agent, as the account, takes the `neutrino`
provider out of each profile patch and the `NEUTRINO_GATEWAY_KEY` line out
of `.env`, and changes nothing else in them, as SiYuan's hook takes its
provider out of `conf.json` ([siyuan.md](siyuan.md), "The gateway"). The
account's record, root's alone in `dsh/records/<account>.json` under the
state root, keeps the files and the folders the agent made; one that the
take-out leaves holding nothing else goes too, as the AI tools' switch back
takes away a file that was absent and a directory it made
([../ai_tools.md](../ai_tools.md), "The account's own files come back byte
for byte"). Each model's keys other than the agent's three leave the files
with the provider and stay in the record, as `model_fields` by file and
model, and the next write puts them back on each model the hub still
serves.

| Rule | Reason |
| --- | --- |
| Only what the agent put in comes out, whatever else changed in the file since. | The module's own page writes the `web` patch, and a provider the person saved there while the row was on is the person's. A byte-for-byte restore of the text before the first write would delete it. |
| The person's keys of the provider's models are kept in the record, never in the files, while the row is off. | The provider cannot stay in a file without the key it calls the gateway with, and a switch off and on took the ticked image input away with it on 0.6.4. |
| A write or a take-out that cannot run fails the step with `dsh_gateway_failed {account, detail}`. A failed take-out keeps the record, and the module's next apply tries it again. At an uninstall it fails the `uninstall` step and removes nothing, and the next **Uninstall** tries again; an account the machine no longer has is passed over. | The record is the one list of what the agent made in the account's files, and an uninstall that went on would delete it with the module's directory. An account the system deleted has no files left to take the gateway out of. |

A disabled account's files lose the provider with its voided key, and the
next enable writes a new one.

## The entry, the details and the refusals are code-server's

Each instance a running module serves is published as one app,
`dsh_<device id>_<account>`, titled `DeepSeek Harness (<account>)`, whose
one entry, `web`, has `is_token_required: true` and `description_code`
`dsh_module`. The manifest names `web_share` `{guest_login: run_account}`.
`details` is `{version, instances: [{account, port, is_running, code}]}`,
and an apply refuses `account_invalid`, `account_duplicate` and
`secret_missing`, each naming the `account`, `account_unknown {account}`
for an account the machine does not have, and on Windows
`account_no_profile {account}` for an account that never signed in,
`credential_missing {account}` and `credential_invalid {account}`, as
Codeg's does ([../../protocol.md](../../protocol.md), "The modules section,
one entry per module").

DSH has no updater for an npm install, and a machine moves to another
listed version by the machine page or the module's automatic update.
