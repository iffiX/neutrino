# The VSCodium module

The `vs_codium` module installs VSCodium, the open-source build of VS Code
that the VSCodium project publishes (MIT), in two components a machine
chooses one by one ([module_install.md](../module_install.md),
"Components"): `web`, VSCodium's web server once per enabled account on
Linux, Windows and macOS, and `desktop`, the desktop program with its
shortcut. Its extensions come from Open VSX, VSCodium's own gallery. It
replaces code-server from 0.7.8 ([code_server.md](code_server.md)). It is a
program run as a person's account ([module_template.md](../module_template.md)):
`agent/neutrino_agent/modules/vs_codium/` holds `config.py`, `constants.py`
and `hooks.py`, and `modules/shared/` does the rest. Its configuration is
`{instances: [{account, secret, password, local_name, cookie_name}]}`, and
the agent takes each instance's port itself from 8111 up
([../../protocol.md](../../protocol.md), "The account layer in the state").

**The files come from its publisher.** `data/manifests/vs_codium.json`
names, per platform, the two artifacts at the tested version, whose
versions and digests come from VSCodium's GitHub releases, each digest the
asset's own, which is the `.sha256` file beside it. Their sources are the
GitHub release, then the TUNA mirror that serves the same files
([module_install.md](../module_install.md), "Sources"). The agent opens
`package {module: vs_codium, artifact, digest}` for each, under
`/var/lib/neutrino/agent/vs_codium/` on Linux,
`%ProgramData%\Neutrino\agent\state\vs_codium` on Windows and
`/Library/Application Support/Neutrino/agent/state/vs_codium` on macOS:

| Artifact | Component | What it is | Where it lands |
| --- | --- | --- | --- |
| `web` | `web` | `vscodium-reh-web-<system>-<arch>-<version>.tar.gz`, the web server with its own Node.js | `web/`, read-only to every account, on no `PATH` |
| `desktop` | `desktop` | the tarball on Linux, the zip on macOS | `desktop/`, read-only to every account; the macOS zip's `VSCodium.app` kept whole |
| `desktop` | `desktop` | on Windows the msi built with its updates off, `VSCodium-x64-updates-disabled-<version>.msi` | kept in `desktop/`; the msi installs the program under `C:\Program Files\VSCodium` |

**The desktop program has one shortcut.** On Linux and macOS the agent makes
it as every module's ([module_template.md](../module_template.md),
"Shortcuts"): `neutrino-vs_codium.desktop` with VSCodium's icon on Linux,
and `/Applications/VSCodium.app` on macOS. On Windows the msi makes its own
Start menu shortcut, so the manifest names no Windows program, and the
msi's uninstall removes it. On Linux the agent makes the program's
`chrome-sandbox` setuid root after the unpack, as VS Code's
([module_template.md](../module_template.md), "Shortcuts"). The `verify` of
`desktop` runs nothing of the program, as VS Code's
([vscode.md](vscode.md)): it tests `desktop/resources/app/package.json` on
Linux, `%ProgramFiles%\VSCodium\VSCodium.exe` on Windows and the bundle's
`Contents/Info.plist` on macOS. The `verify` of `web` tests
`web/out/server-main.js` on every system and runs nothing of the server:
`codium-server --version` run as root writes `.vscodium-server` in root's
home.

| Rule | Reason |
| --- | --- |
| On Windows the module writes the file `package_mark` in its directory before it runs the msi, and drops it when no `%ProgramFiles%\VSCodium\VSCodium.exe` stands afterwards. Where that program stands and no mark does, the module runs no msi, and neither a version change, the desktop component taken off, nor an uninstall removes it. | A VSCodium the person installed from the same msi is the person's ([../../agent.md](../../agent.md), "Parallel, never take over"), as Grok Build Desktop's install is ([grok_build_desktop.md](grok_build_desktop.md)). |
| While the program stands and the desktop component is chosen, `details` carries `has_package_mark`, false for the person's copy. The hub then lists that machine's one version, locked, refuses `version/set` with `version_locked`, and leaves it out of the automatic update, as for a person's Podman ([containers.md](containers.md)). | The module installs no version over a person's copy, so a version offered there would change nothing. |

**Next step: a person's VSCodium is a conflict.** The agent reports a
VSCodium the module did not install, the program on Windows with no
`package_mark` or a system package on Linux, on the module's row as
`conflict {name: VSCodium, version, source}`. Every press on the module is
then refused `module_conflict`, and **Remove the conflicting install** on the
tab removes that copy the way it came, after which the module installs its
own ([../../agent.md](../../agent.md), "Parallel, never take over"). The
panel draws it; the agent's side is not built, and until it is the two rows
above hold.

**The web server listens where only its account reaches it.** The service
runs the server's own Node.js on `out/server-main.js`:

| System | Where it listens |
| --- | --- |
| Linux, macOS | `--socket-path <run-dir>/vs_codium.sock`, `<run-dir>` being `vs_codium/run/<account>/` under the state root, owned by the account, mode 700, so root and the account alone open it |
| Windows | `--host 127.0.0.1 --port <upstream port>`, a loopback port the agent picks and keeps in the record as `upstream_port` |

The socket is the service's stale file, deleted before each start
([module_template.md](../module_template.md), "The run"): the server
leaves it when it stops, and a start on a socket that is there fails with
`EADDRINUSE` and keeps running with nothing listening.

On every system it runs with `--connection-token-file` naming
`vs_codium/tokens/<account>.token`, the account's own file, mode 600, which
holds the connection token the server checks itself: `HMAC-SHA256(secret,
"neutrino vs_codium connection token")` in hexadecimal, `secret` the
instance's. A Windows task signs in with the account's login, as VS Code's.

**The agent's forwarder is in front of it, as in front of code-server.** It
listens on `127.0.0.1` at the instance's port, where the agent's end of a
`connect` stream reaches it, and passes what it admits to the socket, or on
Windows to the upstream port:

| A request | The forwarder |
| --- | --- |
| carries the login cookie with a good signature and expiry | passes it on unchanged, its `?tkn=`, the `vscode-tkn` cookie and WebSocket included |
| carries no good login cookie and `?tkn=<token>` that verifies | sets its own login cookie, named by the instance's `cookie_name`, and the server's `vscode-tkn` cookie holding the connection token, and redirects to the same path without the token |
| carries no good login cookie and `?tkn=<token>` that does not verify, has expired or was spent | 401 |
| carries neither | 401 |

The cookie is read first because the page asks for its own resources, such
as `vscode-remote-resource?path=…&tkn=…`, with `tkn` holding the server's
connection token, which the forwarder would take for a spent login.

The token, the login cookie and the record are code-server's: the hub mints
the token from the instance's secret on every `service` ask, it expires 60
seconds later and works once, and the cookie lasts seven days.

**A component the machine leaves out.** While the recipe's `components`
leaves `web` out, the module runs no instance, and the account rows publish
nothing. A component unchecked is removed by the `remove_component` step,
which stops the instances first; the task's `start` brings back those of a
`web` still chosen.

Each instance a running module serves is published as one app,
`vs_codium_<device id>_<account>`, titled `VSCodium (<account>)`, whose
one entry, `web`, has `is_token_required: true` and `description_code`
`vs_codium_module` ([protocol.md](../../protocol.md), "The services section,
one entry per published service"). `details` names the version the web
server's `package.json` names, else the desktop program's on Linux and
macOS.
