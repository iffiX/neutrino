# The Kimi Code module

The `kimi_code` module makes Kimi Code, Moonshot AI's open source coding
agent (MIT), ready for each enabled account on Linux, macOS and Windows,
each on amd64 and arm64, tested at 2.9.1, in two ways: the command `kimi`
first on the account's `PATH`, as a command line program has it, and
`kimi web`, its page in the browser, once per enabled account. It is a
program run as a person's account
([../module_template.md](../module_template.md), "How a module runs"):
`agent/neutrino_agent/modules/kimi_code/` holds `config.py`, `constants.py`
and `hooks.py`, `modules/shared/instances.py` runs the pages and
`modules/shared/programs.py` the command. Its configuration is
`{instances: [{account, secret, password, local_name, cookie_name}]}`, and
the agent takes each instance's port, the forwarder's, itself from 3200 up
([../../protocol.md](../../protocol.md), "The account layer in the
state"). Its card is in the catalog's `ai_agent` category, and its icon,
`images/icons/modules/kimi_code.svg`, is a line glyph after Kimi's K and
its dot ([../module_template.md](../module_template.md), "Icons").

## The module's copy and the command

`data/manifests/kimi_code.json` names one artifact per platform, of kind
`tar_gz`: `kimi-code-<platform>.tar.gz` of the GitHub release of
`MoonshotAI/kimi-code`, `<platform>` being `linux-x64`, `linux-arm64`,
`darwin-x64`, `darwin-arm64`, `win32-x64` or `win32-arm64`, its digest the
one GitHub's API gives the asset. Each holds one program, `kimi`,
`kimi.exe` on Windows, and the agent unpacks it into `kimi_code/package/`
under the state root. The tarball is 62 MiB for linux-x64 and unpacks to
196 MB, once per machine whatever the number of accounts.

| Rule | Reason |
| --- | --- |
| The artifact's sources are the GitHub release, its tag `@moonshot-ai/kimi-code@<version>` spelled `%40moonshot-ai%2Fkimi-code%40<version>` in the address, then `https://code.kimi.com/kimi-code/binaries/{version}/{file}`. | The publisher's own address answers with a redirect to its CDN in mainland China, which served the same bytes as GitHub on 2026-12-08, the digests of `linux-x64` and `win32-x64` equal. |
| On Linux the program needs glibc 2.28 or later. | It is below the agent's floor of 2.34 ([../../min_support.md](../../general/min_support.md)). |

**The command is the module's copy, first on each enabled account's
`PATH`.** The module writes the launcher `kimi_code/bin/kimi`, `kimi.cmd`
on Windows, which sets `KIMI_CODE_NO_AUTO_UPDATE=1` and starts
`package/kimi` with its arguments, and puts its folder first on each
enabled account's `PATH` and in Neutrino's own sessions, by every rule of a
command line program ([../module_template.md](../module_template.md), "The
launcher and the account's `PATH`"), through the same way in as CodeBuddy
Code's ([codebuddy_code.md](codebuddy_code.md)). The account's `PATH` is set
in its `account` step while the module runs, stays while it is stopped, and
is given back when the account is unchecked and at an uninstall. The record
of each account's `PATH` is `kimi_code/.path_record.json`, a dot file the
instances' record store passes over beside their `<account>.json`.

| Rule | Reason |
| --- | --- |
| One module holds both the command and the page. | They are one program at one version, and a person who checks an account expects `kimi` in that account's shell beside its page. |
| `KIMI_CODE_NO_AUTO_UPDATE=1` is set by the launcher and by every instance. | It is the variable Kimi Code reads to stop its automatic install of a newer version; the hub's version is the one updater. |

**The version moves in the hub.** The tested version, 2.9.1, was the newest
release of Kimi Code's command line on 2026-12-08, and
`https://code.kimi.com/kimi-code/latest` named it. The versions and their
digests come from the `github` feed of the repository with the tag
`@moonshot-ai/kimi-code@{version}`, which leaves the desktop app's
releases and the command line's canary builds out
([../module_install.md](../module_install.md), "Module versions"). On
2026-12-09 the feed's one page of 100 releases held the command line's
releases of the last three months among the desktop app's. `verify` is
`package/kimi` with `--version`, run with the launcher's variable and with
`HOME`, `USERPROFILE` on Windows, set to `kimi_code/verify_home/` under the
state root. The archive holds no `package.json`, so the version the module
reports is the one the program prints, read once for each copy.

## The service

The account service layer runs each instance as its account
([../module_template.md](../module_template.md), "The run"), in the
account's home, under `umask 077`:

```text
<state>/kimi_code/package/kimi web --port <page port> --no-open --allowed-host <local_name>
```

`<page port>` is a free loopback port the agent picks at the instance's
first start, from 15000 up, and keeps in the instance's record, as DeepSeek
Harness's is ([dsh.md](dsh.md), "The service"). `--allowed-host` is left
out while the state carries no `local_name`. The environment is written
from scratch: `KIMI_CODE_NO_AUTO_UPDATE=1`, `HOME`, and `PATH`, the
account's `~/.local/bin` and `~/bin`, then the system's directories; on
Windows the account's own `PATH`. Kimi Code's output is discarded, and its
own log is `~/.kimi-code/logs/kimi-code.log`, which the `journal` verb reads
as the account. The first start of a version unpacks 34 MB, the page's files
and a native helper, into the account's `~/.cache/kimi-code`, and took 11
seconds on Linux amd64 in the lab.

| Rule | Reason |
| --- | --- |
| `kimi web` listens on `127.0.0.1` alone, its own default. | The forwarder is the one way in from the hub ([../../agent.md](../../agent.md), "The connect stream"). |
| `--allowed-host` names the app's `local_name`. | Kimi Code answers 403 to a request whose `Host` is neither a loopback name nor an allowed host. A client on Linux and Windows opens the page at its local name; the hub's app forward and a client on macOS and iOS give `127.0.0.1`. |
| The output is discarded. | Kimi Code prints its address with its token at each start, `Kimi server: http://127.0.0.1:<port>/#token=<token>`, and the journal of a system unit is read by the machine's administrators' groups ([dsh.md](dsh.md), "The service"). |
| The service runs under `umask 077`. | Every file Kimi Code and the commands it runs write is then the account's alone. |

## The token and the fence

Kimi Code's server checks every call of its API, `/api/` and its
WebSocket, against one token, the text of `~/.kimi-code/server.token` in the
account's home, which it reads again whenever the file changes; it requires
the file to be the account's alone, mode 600. A call carries the token as
`Authorization: Bearer <token>`, and the WebSocket as the subprotocol
`kimi-code.bearer.<token>`. Its page takes the token from the address's
fragment, `#token=<token>`, keeps it in the browser's local storage for
seven days, and takes the fragment off the address. The files of the page
answer without the token.

**The agent writes the token.** Before each start of an instance, the agent,
as the account ([../../agent.md](../../agent.md), "Acting for an
account"), writes the instance token into `~/.kimi-code/server.token`, mode
600, when the file holds another text. The instance token is the base64url,
with no padding, of HMAC-SHA256 of the instance's secret over `neutrino
kimi_code token`. The hub generates the secret the first time the account
is enabled and keeps it sealed in `config/devices/<id>/kimi_code.json`.

| Rule | Reason |
| --- | --- |
| The token is derived from the secret, never kept apart. | The agent and the forwarder compute the same token from the record, and a secret the hub keeps is the one thing that changes it. |
| The agent writes the file in place of Kimi Code, which makes a random one when the file is missing. | The forwarder has to hand the page the token the server checks, and Kimi Code's random token reaches no one but its output. |
| Another account of the same machine cannot use the instance. | The token file is readable by its account alone, and the page port answers every API call without the token 401, so another account reaching the page port on loopback loads the page's files and nothing else. The forwarder admits only what the table below admits. |
| A person's own `kimi web` in the same account reads the same file, so its token is the instance's while the module runs. | Kimi Code keeps one token per account. |
| No `KIMI_CODE_PASSWORD` is set. | Kimi Code takes a password as a second login for a page reached over a network; the forwarder is the way in, and a password would be a second secret to keep. |

## The forwarder hands the page its token

The forwarder listens on `127.0.0.1` at the instance's port, where the
agent's end of a `connect` stream reaches it, and passes what it admits to
the page port:

| A request | The forwarder |
| --- | --- |
| holds `?tkn=<token>` that verifies | answers 302 to the same path and query without `tkn`, with `#token=<instance token>` as the fragment, sets its own login cookie `cookie_name`, HttpOnly, SameSite=Lax, for seven days, and sends `Cache-Control: no-store` and `Referrer-Policy: no-referrer` |
| holds `?tkn=<token>` that does not verify, has expired or was spent | 401 |
| holds `Authorization: Bearer <instance token>`, or is a WebSocket upgrade whose subprotocols name `kimi-code.bearer.<instance token>` | passed on |
| holds the cookie `cookie_name` with a login that verifies | passed on |
| holds none of these | 401 |

| Rule | Reason |
| --- | --- |
| The page is handed the instance token in the fragment of the redirect, as Codeg's is ([codeg.md](codeg.md)). | Kimi Code's page reads its token from the fragment alone, and a fragment never reaches a server, a log or a `Referer`. |
| The forwarder's own login cookie admits the page's files, and the instance token admits its API. | The browser asks for the page's files before its script reads the token, and every API call of the page carries the token. |
| The token is the one every program run as an account takes ([../module_template.md](../module_template.md), "The run"). | The hub generates it from the instance's secret on every `service` ask, and the forwarder checks it on the device and spends it once. |

## The entry, the details and the refusals are DeepSeek Harness's

Each instance a running module serves is published as one app,
`kimi_code_<device id>_<account>`, titled `Kimi Code (<account>)`, whose
one entry, `web`, has `is_token_required: true` and `description_code`
`kimi_code_module`. The manifest names `web_share` `{guest_login:
run_account}`. `details` is `{version, instances: [{account, port,
is_running, code}]}`, and an apply refuses what DeepSeek Harness's refuses
([dsh.md](dsh.md)).

**The gateway is the machine's AI tools setting.** The module writes no
settings file beyond the token: the page and the command of each account
read the account's `~/.kimi-code/config.toml`, which the setting writes
while the account's `kimi` row is on ([../ai_tools.md](../ai_tools.md)).
With the row off a person signs in with a Kimi account, or gives it a key,
in Kimi Code itself, which keeps its settings and sessions in the account's
`~/.kimi-code`.

**An uninstall keeps every account's own files.** It removes each
instance's service, `kimi_code/` under the state root, the records, and
each enabled account's line, `env.sh` and Windows entry as
[../module_install.md](../module_install.md), "What an uninstall removes",
says. `~/.kimi-code`, the token the agent wrote among it, stays. Its line in
a first install's Cancel dialog is "Each account's settings and sessions in
~/.kimi-code stay, and so does a copy of Kimi Code installed outside this
module."
