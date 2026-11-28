# Integration checks

Checks that need a machine with the hub installed and running on it. Nothing
here is in `hub/tests`, and nothing here runs in CI: every one of them
reconfigures a box's network, installs packages, or both.

## What is here

| File | What it checks |
| --- | --- |
| `test_panel_api_network.py` | Every operation the Network page offers: exposure, the three modes, one interface at a time, VLANs on a trunk, the panel's own port. |
| `test_panel_api_proxy.py` | The exit-node list, the direct lists and the resolvers. |
| `test_declared_services.py` | What the Services page is drawn from, and every action it refuses. |
| `test_panel_api_modules.py` | The Modules page for a device with no agent: the catalog, the tier of every row, the states, and every refusal, the four presses on a module the agent carries among them; and, through the hub's own interpreter, the components a Linux recipe names: `server` and `node` for Codeg, `node` for CloudCLI and DeepSeek Harness. |
| `test_install_a_module.py` | That a module actually installs on a managed machine through the panel — the one check here that runs a package manager; on the same machine, a saved configuration read back as written, its unit's journal, Codeg's page answering with no instance on it, and the refusal a write with no body gets. |
| `test_panel_api_devices.py` | The device register: naming a scan row, renaming by id, forgetting, and fifty at once. |
| `test_install_footprint.py` | That a server or side_gateway install left the machine addressing itself. |
| `test_mode_matrix.py` | Every mode, every ordered switch between them, the one-arm and multi-uplink shapes, and the proxy's behaviour in each — the contract network.md states. |
| `test_reinstall.py` | That installing the same version over a working box keeps every configuration file and restarts what runs the new code. |
| `test_panel_update.py` | That the update unit the panel hands a package to installs it, holds its gate, records the result, and puts the previous package back when the gate cannot pass. |
| `test_agent_channel.py` | The channel end to end: the link's role and hub key, the join through the transport, a link of another key meeting silence on the device, a binding of 0.5 worded until the device joins again, and a TLS hello held and reset by the agent port. |
| `test_agent_removal.py` | That removing the agent's package from a managed machine takes a unit named as a module names its units, leaves one named as the hub names its own, keeps the file share serving its share, and that an install after it reports that share once. |
| `test_device_lifecycle.py` | Every transition of the binding: scan, name, install, self-update, the two protocol refusals, the hub forgetting, the link back, and leaving. |
| `test_enrollment_ticket.py` | That a client link outlives a panel restart: the ticket file holds its hash at mode 0600, and the link joins once through a transport of the check's own and is refused `ticket_spent` the second time. Run as root. |
| `test_client_exec.py` | That a client allowed `exec` alone runs one command on the hub's own agent, else the first online machine, through a transport of its own: `out` on stdout and `err` on stderr with neither on the other, the close's `exit_code` 7, and `hello` sent to `cat` with the input-ended frame coming back with exit 0. |
| `test_relay.py` | That the relay reads `connected` against a server the tester owns, a client link ends with the relay's address, and a client handed only that address joins through it and is told `reached_through: relay`. Needs `NEUTRINO_RELAY_HOST` and `NEUTRINO_RELAY_KEY_FILE`; `../lab/make_vps.sh` builds a server for it. |
| `test_reset_hands_back.py` | That `nhub reset all` gave the network back. |
| `connect_probe.py` | Not a test: run by hand on any machine that reaches a hub's agent port. It joins with a client link read from a file or stdin, opens one `connect` stream to an entry or the panel, sends one DNS query as a datagram when `--udp` names a UDP entry, prints one JSON line, and leaves. |
| `run_on_box.sh` | The single-mode lifecycle, from an uninstalled machine and back to one. |
| `run_mode_matrix.sh` | The matrix lifecycle: install, server, the whole walk, reset. |

`panel_client.py` is the signed-in caller; `machine_state.py` reads the facts
about the box that no API can answer. `test_panel_api_modules.py` and
`test_panel_update.py` run the installed hub's own interpreter,
`/opt/neutrino/hub/python/bin/python3`, for what the hub resolves and no
route shows, so they need a Linux hub installed from its package. No check
here runs a Codeg or CloudCLI instance: the `web` entry a running instance
publishes and the token its `service` ask answers are pinned in `hub/tests`
alone. The VMs the suite runs on are built and driven from `../lab/`.

## Running them

Against a box that is already set up, from the box itself:

```bash
cd packaging/integration
NEUTRINO_PANEL_PASSWORD=... python3 -m pytest test_panel_api_network.py -q
```

The whole lifecycle, from a machine with no hub on it, as root. It installs
the distribution's pytest if the box has none:

```bash
./run_on_box.sh /path/to/neutrino-hub_0.4.0_amd64.deb side_gateway
```

The package file keeps its release name, `neutrino-hub_<version>_<arch>.deb`
for a deb, because `nhub update --package` reads the version off the name and
rejects any other name with `package_name_mismatch`. When the folder holding
it also holds `install.sh` and a `SHA256SUMS` naming it, both lifecycle
scripts install it through `install.sh`, as a person does; `run_lab.py` lays
the folder out that way.

## Installing from a folder of packages

Every lab install goes through the one-command script, pointed at a folder
that holds the packages, `SHA256SUMS` and the scripts. The release
workflow's `release_dist` artifact is such a folder for the `intl` edition and
`release_dist_cn` for the `cn` edition;
a folder of local builds becomes one with:

```bash
cp packaging/install/install.sh packaging/install/install.ps1 dist/
python3 packaging/build/build_checksums.py --output-dir dist
```

The script installs from the folder with nothing downloaded. `hub`, `agent` or
`client` names the package; `hub` when none is given.

| System | Command |
| --- | --- |
| Linux, as a person with sudo, or as root | `NEUTRINO_ASSET_DIR=/path/to/dist sh /path/to/dist/install.sh agent` |
| macOS, as a person who may use sudo | `NEUTRINO_ASSET_DIR=/path/to/dist sh /path/to/dist/install.sh client` |
| Windows, in any PowerShell | `$env:NEUTRINO_ASSET_DIR = 'C:\dist'; & 'C:\dist\install.ps1' hub` |
| Windows, as SYSTEM or from another shell | `powershell -NoProfile -ExecutionPolicy Bypass -Command "$env:NEUTRINO_ASSET_DIR='C:\dist'; & 'C:\dist\install.ps1' client"` |

A person's run asks for administrator rights once: the `sudo` password on
Linux and macOS, before anything is installed, or one Windows elevation
prompt, after which the script goes on in the administrator window Windows
opens. The script's last line names the next command. A hub installed from a
terminal is set up in the same run, and that setup installs the hub's own
agent.

Options, each also readable from the environment:

| Option | Environment | What it says |
| --- | --- | --- |
| `--panel` | `NEUTRINO_PANEL_URL` | Where the panel answers. Default: loopback, by the scheme and port in the box's `web/settings.json`; an `https` panel is trusted by the box's own authority. |
| `--password` | `NEUTRINO_PANEL_PASSWORD` | Its password. Without it every check skips. |
| `--before` | `NEUTRINO_BEFORE_STATE` | The machine's state from before the install, written by `machine_state.write_snapshot()`. |
| `--mode` | `NEUTRINO_SETUP_MODE` | Which mode the box was set up in. |
| `--package` | `NEUTRINO_PACKAGE` | The package file, for the checks that install it a second time. |

Without a password the suite skips rather than fails, so a `pytest` from the
repository root walks past it instead of taking a workstation's network apart.

## The mini network

The matrix wants a machine with three ports and a neighbour to serve.
`../lab/setup_vms.sh` builds exactly that on a libvirt host, and
`../lab/run_lab.py` builds it, pushes this suite and a package into the hub,
and runs the matrix there:

```bash
export NEUTRINO_VM_LAB=/var/lib/neutrino_vm_lab
sg libvirt -c "python3 packaging/lab/run_lab.py neutrino-hub_0.5.0_amd64.deb"
sg libvirt -c "python3 packaging/lab/run_lab.py neutrino-hub_0.5.0_amd64.deb --distro ubuntu --version 22.04 --lifecycle"
```

`id_lab` is the key `setup_vms.sh` generated for the `lab` account on both
VMs, and `run_lab.py` copies it beside the suite; it is what the lifecycle
walks in `run_on_box.sh` reach the client with. They fail naming it when it
is not beside them: a walk that passed by skipping is a walk that tested
nothing.

The distro and version name the exact cloud image, so a behaviour seen on
`debian 12` is pinned to that release rather than to whatever the lab had
lying around. `--client` turns the client VM's lease from a skipped check
into an assertion. The matrix also runs on any lesser machine — the checks
that need a port the box does not have skip and say so.

The file order is the run order. `test_panel_api_network.py` and
`test_mode_matrix.py` each walk a box from one shape to the next, and each
check starts from where the last left it.
