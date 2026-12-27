# The VS Code module

The `vscode` module installs VS Code in two components a machine chooses
one by one ([module_install.md](../module_install.md), "Components"): `web`,
Microsoft's standalone CLI, whose `code serve-web` runs once per enabled
account on Linux, Windows and macOS ([protocol.md](../../protocol.md),
"The modules section, one entry per module"), and `desktop`, VS Code's
desktop program with its shortcut. A VS Code instance listens on
`127.0.0.1` alone, on every system. A client reaches it through a `connect`
stream ([agent.md](../../agent.md), "The connect stream"), and its token is
what admits a browser.

It is a program run as a person's account ([module_template.md](../module_template.md)):
`agent/neutrino_agent/modules/vscode/` holds `config.py`, `constants.py`
and `hooks.py`, and `modules/shared/` does the rest. The account service
layer, `modules/shared/account_service/`, runs each instance as its account:
the unit `neutrino_vscode@<account>.service` with `User=` on Linux, the
LaunchDaemon `com.neutrino.vscode.<account>` with `UserName` on macOS, and
the task `neutrino_vscode_<account>` registered with the account's login on
Windows, the one its row on the machine page holds. The agent takes each
instance's port itself ([../../protocol.md](../../protocol.md), "The account
layer in the state"). The paths each system uses are the "VS Code" row of the platform
table ([agent.md](../../agent.md), "The platform layer"). Its token is the
instance's connection token, which `code serve-web` checks itself, so the
module names no forwarder rule.

The CLI's versions and digests come from Microsoft's update API, and its
one source is Microsoft's own address
([module_install.md](../module_install.md), "Sources"). The CLI lands in
the module's `cli` directory. The CLI of 0.7.7 and earlier, `code` or
`code.exe` directly in the module's directory, goes at the configure step of
an apply, not at the install: on Windows a server started before the
upgrade holds it open until its account's step starts it from `cli`, and a
file still held stays for the next apply. While the recipe's `components`
leaves `web` out, the module runs no instance.

**The desktop program is Microsoft's archive build.** Its artifact,
`desktop`, comes from the same update API on a `vscode_update` feed of its
own, whose `artifact` names it: `linux-x64` and `linux-arm64`, the tarball;
`win32-x64-archive`, the zip; `darwin-arm64` and `darwin`, the zip. The
agent unpacks it into the module's `desktop` directory, read-only to every
account; the macOS zip's `Visual Studio Code.app` is kept whole, its links
with it. The shortcut is `VS Code` ([module_template.md](../module_template.md),
"Shortcuts"): `neutrino-vscode.desktop` on Linux, running `desktop/code`
with `code.png` as its icon; `VS Code.lnk` in the Start menu of every
account on Windows, running `desktop\Code.exe`; and
`/Applications/VS Code.app` on macOS, a link to the bundle. On Linux the
agent makes `desktop/chrome-sandbox` setuid root after the unpack
([module_template.md](../module_template.md), "Shortcuts"). Its `verify` runs nothing of the program: it tests
`desktop/resources/app/package.json` on Linux, `desktop\Code.exe` on
Windows and the bundle's `Contents/Info.plist` on macOS, since Electron run
as root refuses to start and as SYSTEM takes minutes to answer. Each account's settings and extensions are its
own, under its home.

Its journal on Windows reads the end of `<account>.log` beside the CLI,
which the task's `cmd.exe` appends to; on macOS the LaunchDaemon's
`StandardOutPath` and `StandardErrorPath` name
`/Library/Logs/Neutrino/agent/vscode_<account>.log`.
