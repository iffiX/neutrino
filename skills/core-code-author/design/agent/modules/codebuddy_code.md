# The CodeBuddy Code module

The `codebuddy_code` module runs CodeBuddy Code, Tencent's coding agent, the
npm package `@tencent-ai/codebuddy-code` tested at 2.190.0 (Tencent's own
license, named in its README): `codebuddy --serve`, its web page, once per
enabled account, and its command `codebuddy` first on each enabled
account's `PATH`, on Linux, macOS (13.5 or later) and Windows, each on amd64
and arm64. It is a program run as a person's account
([../module_template.md](../module_template.md)) that also puts its
command on `PATH` as a command line program does:
`agent/neutrino_agent/modules/codebuddy_code/` holds `config.py`,
`constants.py` and `hooks.py`, and `modules/shared/` does the rest. Its
configuration is `{instances: [{account, secret, password}]}`, and the agent
takes each instance's port, the forwarder's, itself from 3301 up
([../../protocol.md](../../protocol.md), "The account layer in the state").
Its card is in the catalog's `ai_agent` category, and its icon,
`images/icons/modules/codebuddy_code.svg`, is a line glyph after
CodeBuddy's robot face.

## Node.js, and CodeBuddy Code installed per account as DeepSeek Harness is

`data/manifests/codebuddy_code.json` names DeepSeek Harness's Node.js
24.22.3 as `node` and the npm package as `codebuddy_code`, on the `npm` set
with npm's integrity as its digest. Every rule of DeepSeek Harness's install
holds for it with `codebuddy_code` in place of `dsh` ([dsh.md](dsh.md)): the
step `npm {account}` before each `account {account}`, npm run as the
account into `npm/` of the account's CodeBuddy Code directory,
`~/.local/share/neutrino/agent/codebuddy_code` on Linux and its equivalents
on macOS and Windows, and the failures `download_failed {file, sources}`,
`codebuddy_code_npm_install_failed {account, detail}` and
`codebuddy_code_install_out_of_memory {account}`. In the lab the **Start** with
the account's npm took 43 seconds on Linux amd64 and left 542 MB in the
account's directory, and 446 seconds on Windows 11 with Defender on.

| Rule | Reason |
| --- | --- |
| A prefix holds a whole install once it holds npm's `package-lock.json`, `node_modules/@tencent-ai/codebuddy-code/package.json` at the recipe's version and its `bin/codebuddy`. | `bin/codebuddy` is the script the service and the launcher run. |
| No host is named beside the `npm` set, and no native check runs. | node-pty and the sandbox are optional npm packages that hold their binaries; the package runs no install script. |
| The manifest names `web_share: {guest_login: run_account}`. | The page has one user, the account it runs as. |

## The service

The account service layer runs each instance as its account, in the
account's home, under `umask 077`, its environment written from scratch and
root-only:

```text
<state>/codebuddy_code/node/bin/node <codebuddy-dir>/npm/node_modules/@tencent-ai/codebuddy-code/bin/codebuddy --serve --host 127.0.0.1 --port <page port>
```

| Variable | Value | Why |
| --- | --- | --- |
| `CODEBUDDY_GATEWAY_AUTH` | `password` | the page's own login, on |
| `CODEBUDDY_GATEWAY_PASSWORD` | the unpadded base64url of HMAC-SHA256 of the instance's secret over `neutrino codebuddy_code password` | the login's password, which the forwarder derives again and no person types |
| `CODEBUDDY_DISABLE_HOST_VALIDATION` | `1` | the page refuses a `Host` other than its own address, and a client opens it at its local name |
| `CODEBUDDY_CODE_CORS_ORIGINS` | `*` | the page refuses a request whose `Origin` is not its own address, and the browser's is the forward's |
| `DISABLE_AUTOUPDATER` | `1` | CodeBuddy Code's own updater off; the hub's version list is the one updater |
| `PATH` | the module's Node.js directory, then the account's `~/.local/bin` and `~/bin`, then the system's directories; on Windows the module's Node.js directory, then the account's own `PATH` | as every account service's ([../module_template.md](../module_template.md), "The run") |

`<page port>` is a free loopback port the agent picks at the instance's
first start and keeps in its record, as DeepSeek Harness's is.

| Rule | Reason |
| --- | --- |
| Another account of the machine reaches the page's port, and the page answers it only with the instance's password, which no account reads: the service's environment is root's alone, and its output is discarded. | `codebuddy --serve` listens on a TCP port, which any account can connect to, and prints its password at its start. In the lab another account on Linux read `{"authEnabled":true,"authenticated":false}` from `/api/v1/auth/status` with no password and with a wrong one, 403 from `/api/v1/sessions`, `/api/v1/config`, `/api/v1/workspaces` and `/api/v1/files`, 401 from the login with a wrong password, and 401 from the forwarder with no token; the page's process environment refused it. A standard account on Windows 11 read the same status, 403, 401 and 401. |
| The page's password is derived from the instance's secret, which the hub keeps sealed and sends in the state. | The forwarder needs the password at each login, and the secret is already the instance's one secret. |

## The forwarder trades a token for CodeBuddy Code's own login

The forwarder listens on `127.0.0.1` at the instance's port:

| A request | The forwarder |
| --- | --- |
| holds `?tkn=<token>` that verifies | asks the page `GET /api/v1/auth/status` with `Authorization: Bearer <password>`, sets the `gateway_session` cookie the page returns on the browser under the instance's `cookie_name`, and redirects to the same path without the token; 502 when the page sets none |
| holds `?tkn=<token>` that does not verify, has expired or was spent | 401 |
| holds the cookie `cookie_name` | passed on with that cookie renamed `gateway_session` |
| holds neither | 401 |

In the lab the panel's **Open** showed CodeBuddy Code's own sign-in page, past
its login, 3.1 seconds after the press on Linux and 1.2 seconds on Windows 11.

## The command on `PATH`

The module writes the launcher `codebuddy_code/bin/codebuddy`,
`codebuddy.cmd` on Windows, which starts the running account's own
`bin/codebuddy` with the module's Node.js and `DISABLE_AUTOUPDATER=1`, and
puts its folder first on each enabled account's `PATH` as a command line
program does ([../module_template.md](../module_template.md), "The launcher
and the account's `PATH`"). Its record of each account's way in is
`.path_record.json` in the module's directory, apart from the instances'
records, `<account>.json`, since the record store reads every `.json` there
whose name does not start with a dot as an instance. CodeBuddy
Code keeps its settings and sessions in the account's `~/.codebuddy`,
which the page and the command share.

**The gateway is the machine's AI tools setting.** The module writes no
settings file, and the state carries no gateway key for it: the page and
the command of each account read the account's `~/.codebuddy/models.json`
and `settings.json`, which the setting writes while the account's
`codebuddy` row is on, the `CODEBUDDY_API_KEY` in its `env` that opens the
page and the terminal with no Tencent sign-in among it
([../ai_tools.md](../ai_tools.md), "The tools"). A switch or a switch back of
the row restarts the account's instance while it runs, and a conversation
open in the page ends.

**An uninstall keeps every account's own files.** Its line in the uninstall
dialog is "Each account's settings and sessions in ~/.codebuddy stay, and
so does its copy of CodeBuddy Code in {data_dir}."
