"""The shared voice of the client's commands, in English.

The resident answers with typed ``{"code", "params"}`` refusals and state
tokens; every surface words them itself, and this file is where the
terminal surface keeps its tables, in English whatever language the
client's window speaks. The one way these commands ask the resident lives
here too: over the control socket, as whoever ran them, with
``client_not_running`` when nothing answers.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# client still imports on Python 3.9.
from __future__ import annotations

import getpass
import os
import re
import sys
import time

from neutrino_client.constants import (
    CLIENT_HOLD_TIMEOUT_S,
)
from neutrino_client.control import client
from neutrino_client.control.daemon_socket import ask_client_daemon
from neutrino_client.core.client_hold import VERB_HOLD, VERB_HOLDER
from neutrino_client.exceptions import PlatformUnsupportedError
from neutrino_client.platforms.detect import detect_platform

# How often a command looks again at a job it started, and how long it
# waits for one.
CLIENT_JOB_POLL_S = 0.2
CLIENT_JOB_WAIT_S = 300

# What each typed refusal or failure code says on this surface.
CLIENT_CODE_WORDS = {
    "en": {
        "client_not_running": ("The client is not running; start it with nclient gui."),
        "resident_not_running": (
            "The client is not running; start it with nclient gui."
        ),
        "busy": "the client is still handling the last request",
        "crashed": "the last request failed on this machine",
        "root_refused": "nclient runs as a person, never as root",
        "bundle_missing": "this install carries no {binary}; reinstall the client",
        "unknown_terminal": "the hub offers no terminal on {device_id}",
        "permission_denied": "the hub gives this client no {kind} permission",
        "agent_offline": "{device} is offline",
        "connect_failed": "the hub could not reach that service ({reason})",
        "connect_limit": (
            "this client has too many connections open through the hub ({limit})"
        ),
        "port_not_published": "that machine does not publish port {port} now",
        "admission_paused": (
            "the hub has paused new joins; this client tries again in "
            "{retry_after_s} s"
        ),
        "control_unavailable": "The hub is busy and did not answer; try again.",
        "shell_unknown": "the hub no longer has that terminal open",
        "terminal_input_failed": (
            "the client ended this terminal: its keys could not be read ({detail})"
        ),
        "terminal_account_missing": (
            "No account is enabled for this machine's terminal; enable one on its "
            "machine page."
        ),
        "account_not_enabled": (
            "{account} is not enabled for this machine's terminal."
        ),
        "key_missing": (
            "The SSH server of {account} has no key from the hub; apply the module "
            "again."
        ),
        "op_unknown": "This agent cannot do {op} on files.",
        "session_not_owned": "this session belongs to someone else and is not shared",
        "session_unknown": "the machine no longer keeps this session",
        "account_unknown": "that machine has no account {account}",
        "shell_program_unusable": "that machine cannot run {path}",
        "kind_unknown": "the hub is too old to open this; update the hub",
        "overlay_daemon_down": (
            "the virtual network service is not running on this machine; "
            "reinstall the client"
        ),
        "overlay_not_authorized": (
            "joining the virtual network was not authorized on this machine"
        ),
        "overlay_other_network": (
            "this machine is on another virtual network; leave it first to join "
            "{network}"
        ),
        "overlay_join_failed": "joining the virtual network failed: {detail}",
        "overlay_leave_failed": "leaving the virtual network failed: {detail}",
        "overlay_routes_failed": "applying the subnet routes failed: {detail}",
        "overlay_key_failed": (
            "the hub gave no key to join {provider}; connect to the hub another "
            "way and try again"
        ),
        "overlay_key_refused": "Tailscale refused the key: {detail}",
        "overlay_unknown": "this hub runs no {provider} that makes keys",
        "tailscale_oauth_refused": "Tailscale refused the hub's OAuth client: {detail}",
        "tailscale_tag_refused": "the hub's OAuth client may not give its tag: {detail}",
        "tailscale_unreachable": "the hub could not reach Tailscale: {detail}",
        "tailscale_not_configured": "the hub stores no Tailscale OAuth client",
        "overlay_network_invalid": (
            "the hub named a virtual network this client cannot use"
        ),
        "overlay_peer_invalid": (
            "the hub named an address this client cannot connect to"
        ),
        "overlay_secret_missing": (
            "the virtual network's secret did not arrive; try again"
        ),
        "overlay_restart_failed": (
            "the virtual network service could not be restarted"
        ),
        "overlay_console_invalid": (
            "the hub named an EasyTier console this client cannot use"
        ),
        "overlay_request_invalid": (
            "the virtual network service did not understand the request; update "
            "the client"
        ),
        "overlay_missing": "this hub publishes no virtual network",
        "overlay_no_address": (
            "the virtual network gave this machine no address in time"
        ),
        "overlay_hub_unreachable": (
            "the hub did not answer through the virtual network in time"
        ),
        "overlay_engine_stopped": "the virtual network stopped",
        "overlay_withdrawn": "the hub no longer offers {network}",
        "overlay_auto_connect_other": (
            "{hub} already uses its virtual network at start"
        ),
        "overlay_running_here": "{engine} already runs on this machine",
        "overlay_range_overlap": (
            "the virtual network's range {range} overlaps {network} on {name}"
        ),
        "bench_busy": "the hub is already running a test; try again when it ends",
        "path_last": "at least one path stays on",
        "test_missing": "this hub has no finished test yet",
        "export_failed": "the report could not be saved: {detail}",
        "config_unwritable": "the client's settings could not be written: {detail}",
        "clipboard_unreadable": "the clipboard could not be read: {detail}",
        "clipboard_unwritable": "the clipboard could not be written: {detail}",
        "web_token_missing": "the hub sent no token for this page; try again",
        "port_taken": (
            "local port {port} is in use; give this entry another with nclient "
            "app set"
        ),
        "local_port_invalid": "give a port from 1024 to 65535, not {port}",
        "app_in_use": "stop the app first: nclient app stop",
        "app_not_in_use": "use the app first: nclient app use",
        "app_no_page": "this app has no web page to open",
        "unknown_app": "this client has no such app",
        "setting_value_unknown": (
            "{name} does not take {value}; see nclient settings show"
        ),
        "ticket_spent": (
            "the hub refused this link; it was used already or has expired, "
            "so leave this hub and join with a fresh link"
        ),
        "mount_not_authorized": "mounting was not authorized on this machine",
        "mount_timed_out": (
            "the system did not finish the mount in ten minutes; mount again"
        ),
        "mount_tooling_missing": "the mount tooling is missing on this machine",
        "mount_request_invalid": "the mount was refused: its {field} cannot be used",
        "control_peer_refused": "the running client belongs to another account",
        "control_quit_only": (
            "the running client belongs to another account; an administrator "
            "of another account may only ask it to quit"
        ),
        "control_socket_unavailable": (
            "this session has no place for the client's socket"
        ),
        "control_channel_closed": "the client stopped answering; open it again",
        "client_internal": "the client hit an unexpected error; check its log",
        "client_disabled": "the hub has switched this client off",
        "link_missing": "paste the link from the hub's Clients page",
        "link_unreadable": (
            "that is not an enrollment link; copy the whole line from the hub"
        ),
        "link_incomplete": "that link carries no hub address and token",
        "link_not_for_client": "that link is for a device agent, not for a client",
        "enroll_refused": (
            "the hub refused this link; it may have expired, so generate a fresh one"
        ),
        "enroll_no_token": "the hub sent no token back",
        "hub_refused": "the hub refused this client's token",
        "hub_untrusted": (
            "The hub's key does not match; if it was reset, join it again."
        ),
        "hub_key_missing": (
            "This binding is from 0.5 and the hub no longer moves it; join the hub "
            "again with a new link."
        ),
        "binding_unknown": (
            "this hub no longer knows this client; join it again with a new link"
        ),
        "role_mismatch": "the hub says this binding is not a client's",
        "hello_invalid": (
            "the hub could not read this client's hello; update the client"
        ),
        "unknown_hub": "this client has not joined that hub",
        "ambiguous_hub": (
            "this client has joined several hubs; name one with --hub: {hubs}"
        ),
        "no_exit_hub": "the AI tools can only point at a connected hub",
        "hub_unreachable": "the hub cannot be reached",
        "hub_reply_unreadable": "the hub sent a reply this client could not read",
        "protocol_too_old": (
            "this client speaks protocol {peer}; the hub accepts {min} and up, "
            "so update the client"
        ),
        "protocol_too_new": (
            "this client speaks protocol {peer}; the hub speaks {hub}, "
            "so update the hub first"
        ),
        "no_endpoint": "the hub has not granted this client a key yet",
        "ai_tools_managed": (
            "This is a managed device: set its AI tools on the hub's panel, "
            "on its machine page."
        ),
        "mountpoint_not_empty": "that folder is not empty",
        "share_login_rejected": (
            "the share rejected the user name or password; mount it again and "
            "enter them again"
        ),
        "share_hub_login_rejected": (
            "the share refused the login the hub gave; check this machine's "
            "file share in the panel"
        ),
        "share_access_denied": (
            "the share refused this login: the password is wrong, or this "
            "account may not use the share"
        ),
        "share_not_found": "the host has no share by this name",
        "share_unreachable": (
            "the host cannot be reached; mounting is tried again shortly"
        ),
        "share_session_conflict": (
            "Windows already holds a connection to this server under another "
            "login; disconnect it first"
        ),
        "mountpoint_in_use": "another share is already set to mount at {path}",
        "credentials_missing": (
            "the saved login is gone; mount the share again and enter it"
        ),
        "fs_refused": "this account may not use that folder",
        "client_held": (
            "{account}'s client is running on this machine; one person's client "
            "runs at a time"
        ),
        "client_binary_invalid": (
            "this program is not the installed client, so the client's system "
            "service does not serve it"
        ),
        "client_not_holder": (
            "the client's system service did not accept this client; quit the "
            "client and open it again"
        ),
        "files_adapter_unavailable": (
            "the files adapter could not start: {detail}; check the "
            "NeutrinoClientDaemon service"
        ),
        "folder_open_failed": "the file manager could not open {path}",
        "share_not_mounted": "mount the share first: nclient file mount",
        "mountpoint_invalid": "give a folder under your home, like ~/remote/share",
        "mountpoint_not_drive_letter": "give an unused drive letter, like N:",
        "service_unknown": "the hub no longer publishes that service",
        "rdp_not_shared": "that desktop is not shared any more",
        "vault_locked": (
            "the hub's vault is locked, so it cannot open this client's key"
        ),
        "rdp_no_desktop": "this session has no screen to open a viewer on",
        "rdp_launch_failed": "the RustDesk viewer could not be started: {detail}",
        "rdp_no_address": "that machine published no address to connect to",
        "rdp_viewer_open": ("a viewer is already open on this desktop; close it first"),
        "unsupported_platform": "this machine cannot do this",
        "update_not_packaged": (
            "this client was not built as a release package, so it does not "
            "update itself"
        ),
        "update_no_package": "the newest release has no client package for {os} {arch}",
        "update_declined": (
            "the administrator's consent was not given; nothing was installed"
        ),
        "update_install_failed": "the system's installer ended with error {exit_code}",
        "update_pkexec_missing": (
            "this machine has no pkexec, which an update goes through; install "
            "pkexec, or install the new client by hand"
        ),
        "download_failed": "no release site served {file}; try again later",
        "gui_webkitgtk_missing": (
            "the window needs WebKitGTK; install it: sudo apt install {packages}"
        ),
        "gui_webview2_missing": (
            "the window needs {runtime}; install it and try again"
        ),
        "gui_wkwebview_missing": (
            "the window needs pyobjc; install it: pip install {packages}"
        ),
        "ssh_entry_unknown": "{machine} offers no SSH for {account}",
        "ssh_jump_invalid": "the jump host's {field} is not one it takes",
        "ssh_jump_name_taken": "another jump host is named {name}",
        "ssh_jump_unknown": "no jump host is named {name}",
        "ssh_jump_via_unknown": "no connected hub lists that machine with SSH",
        "ssh_key_unwritable": "the SSH key for {machine} could not be written: {detail}",
        "transport_missing": (
            "this install carries no neutrino_transport; reinstall the client"
        ),
        "transport_unavailable": (
            "the client's transport is not running; quit the client and start it "
            "again"
        ),
        "rdp_nobody_seated": "nobody is at that machine's screen",
        "rdp_screen_not_allowed": "that machine does not let its screen be shared yet",
        "unknown_request": "the client does not know this request",
    },
}

# Codes worded through their params' own detail text when they carry one.
CLIENT_DETAIL_CODES = (
    "switch_failed",
    "reconcile_failed",
    "mount_failed",
    "unmount_failed",
    "forward_failed",
)

# The state tokens a row reports.
CLIENT_STATE_WORDS = {
    "en": {
        "installed": "ready",
        "absent": "not installed",
        "failed": "failed",
        "unknown": "waiting for the client",
        "replaced": "another client took this connection",
        "on": "on",
        "joining": "joining",
        "leaving": "leaving",
    },
}

# Where a mount record stands; a failed record is worded by
# its code.
CLIENT_MOUNT_STATE_WORDS = {
    "en": {
        "queued": "waiting for the client",
        "mounting": "mounting",
        "pending": "waiting to mount",
        "mounted": "mounted",
        "unmounting": "unmounting",
        "detached": "not mounted",
        "failed": "failed",
    },
}

# Every other line a command prints.
CLIENT_LINES = {
    "en": {
        "not_joined": "this client has joined no hub",
        "quit_asked": "asked the client to quit",
        "nothing_changed": "nothing changed",
        "no_terminal": (
            "error: no terminal to answer on; run it again with --yes to go "
            "ahead without asking"
        ),
        "exec_command_missing": (
            "name the command after --, like: nclient terminal exec <machine> -- "
            "uptime"
        ),
        "session_ambiguous": (
            "several sessions on {machine} start with {prefix}; give more of the id:"
        ),
        "joined": "joined {url}; connecting",
        "link_prompt": "paste the enrollment link: ",
        "leave_question": "leave {hub}? Its forwards, mounts and viewers end [y/N] ",
        "left": "left {hub}",
        "panel_opening": "opening the panel of {hub}",
        "unknown_name": "no {what} named {name}; there are: {names}",
        "unknown_name_none": "no {what} named {name}; there are none",
        "ambiguous_name": "{name} names more than one {what}; say which: {names}",
        "what_machine": "machine",
        "what_hub": "hub",
        "what_app": "app",
        "what_share": "share",
        "what_entry": "entry",
        "what_account": "account",
        "what_setting": "setting",
        "opening": "opening {address}",
        "forwarding": "forwarding {address}",
        "stopped": "stopped {app}",
        "port_value_invalid": "give --port as <entry>=<port>, not {value}",
        "port_missing": "name at least one --port <entry>=<port>",
        "in_use": "in use",
        "not_in_use": "not in use",
        "yes": "yes",
        "no": "no",
        "none": "-",
        "source_module": "module",
        "source_declared": "declared",
        "source_manual": "manual",
        "kind_web": "web",
        "kind_port": "port",
        "kind_ssh": "ssh",
        "kind_file": "file",
        "unhealthy": "not reachable now",
        "ask_user": "User name for {share}: ",
        "ask_password": "Password for {share}: ",  # scan: allow
        "user_missing": "a declared share needs a user name",
        "ai_hub": "the hub's",
        "ai_own": "its own",
        "ai_switching": "switching the tools",
        "ai_none": "no hub publishes an AI gateway to this client",
        "ai_set": "the tools point at {address}",
        "rdp_open": "viewer open",
        "rdp_opening": "opening the viewer on {machine}",
        "rdp_nobody": "nobody at the screen",
        "on": "on",
        "off": "off",
        "ssh_config_absent": "{path} is not written yet",
        "ssh_jump_via_gone": "its machine is gone",
        "ssh_jump_saved": "saved {name}",
        "ssh_jump_removed": "removed {name}",
        "ssh_jump_unchanged": "name at least one of --name, --host, --port, --via, --account, --key",
        "ssh_installed": "added Include ~/.ssh/neutrino_config to ~/.ssh/config",
        "ssh_uninstalled": ("took Include ~/.ssh/neutrino_config out of ~/.ssh/config"),
        "session_flags_missing": "name --persist on|off, --share on|off, or both",
        "terminal_none": "{machine} keeps no session",
        "terminal_session": "SESSION",
        "terminal_account": "ACCOUNT",
        "terminal_open_for": "OPEN",
        "terminal_persistent": "PERSISTENT",
        "terminal_shared": "SHARED",
        "terminal_attached": "ATTACHED",
        "see_help": "see {command} -h",
        "update_newer": "this client is {current}; {version} is out",
        "update_on_newest": "this client is {current}, the newest version",
        "update_question": (
            "update this client from {current} to {version}? The installer "
            "closes it and starts the new one [y/N] "
        ),
        "update_downloading": "downloading {version}",
        "update_handed_over": (
            "the system's installer took {version}; the client starts again "
            "once it is installed"
        ),
        "hub_flags_missing": "name --path <path>=on|off, --auto-connect on|off, or both",
        "path_value_invalid": "give --path as <path>=on|off, not {value}",
        "what_path": "path",
        "hub_saved": "saved the switches of {hub}",
        "test_exported": "wrote the report to {path}",
    },
}

# Whether the commands print to a Windows console, and what they print there
# in place of two characters of the window's words, which a console reading
# in code page 437 garbles.
CLIENT_IS_WINDOWS_CONSOLE = os.name == "nt"
CLIENT_WINDOWS_CONSOLE_TEXT = str.maketrans({"·": "-", "…": "..."})


def console_text(text: str) -> str:
    """A line as this system's console shows it.

    Args:
        text: The line.

    Returns:
        The line; on Windows with ``-`` for ``·`` and ``...`` for ``…``.
    """
    if not CLIENT_IS_WINDOWS_CONSOLE:
        return text
    return text.translate(CLIENT_WINDOWS_CONSOLE_TEXT)


def word_code(code: str, params: "dict | None" = None) -> str:
    """One typed code's wording on this surface.

    Args:
        code: The code the resident or the channel answered with.
        params: The code's own parameters.

    Returns:
        The words to print; a code with no entry prints as itself.
    """
    if not code:
        return ""
    values = dict(params or {})
    if code in CLIENT_DETAIL_CODES:
        return str(values.get("detail", "")) or word_state("failed")
    if code == "hub_unreachable" and values.get("detail"):
        return str(values["detail"])
    word = CLIENT_CODE_WORDS["en"].get(code)
    return _fill(word, values) if word else code


def word_state(state: str) -> str:
    """One state token's wording; a token outside the table reads as unknown.

    Args:
        state: The token a row reported.

    Returns:
        The words to print.
    """
    table = CLIENT_STATE_WORDS["en"]
    return table.get(state, table["unknown"])


def word_mount_state(state: str) -> str:
    """One mount record state's wording; empty for a state outside the table.

    Args:
        state: The record's state.

    Returns:
        The words to print.
    """
    return CLIENT_MOUNT_STATE_WORDS["en"].get(state, "")


def line(key: str, **params) -> str:
    """One of the commands' own lines.

    Args:
        key: The line's key in ``CLIENT_LINES``.
        **params: What its ``{name}`` holes take.

    Returns:
        The filled line; a key no table carries reads as itself.
    """
    word = CLIENT_LINES["en"].get(key)
    return _fill(word, params) if word else key


def say(text: str, *, is_error: bool = False) -> None:
    """Print one line as this system's console shows it.

    Args:
        text: The line.
        is_error: Whether it goes to stderr.
    """
    print(console_text(text), file=sys.stderr if is_error else sys.stdout)


def print_table(rows: list) -> None:
    """Print rows of cells in columns two spaces apart."""
    widths = [max(len(row[column]) for row in rows) for column in range(len(rows[0]))]
    for row in rows:
        say("  ".join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip())


def refuse(code: str, params: "dict | None" = None) -> None:
    """Print one refusal's words on stderr.

    Args:
        code: The refusal's code.
        params: Its parameters.
    """
    say(word_code(code, params), is_error=True)


def refusal_of(reply) -> "dict | None":
    """The refusal one answer carries, when it carries one.

    Args:
        reply: What the resident answered.

    Returns:
        ``{"code", "params"}``, or None when the answer is no refusal.
    """
    if not isinstance(reply, dict):
        return None
    nested = reply.get("error")
    if isinstance(nested, dict) and nested.get("code"):
        reply = nested
    code = str(reply.get("code", "") or "")
    if not code:
        return None
    params = reply.get("params")
    return {"code": code, "params": params if isinstance(params, dict) else {}}


def hub_name(row: dict) -> str:
    """What one hub is called on this surface.

    Args:
        row: A hub of the resident's state.

    Returns:
        The hub's name, or its address while it has not said one.
    """
    return str(row.get("hub_name") or row.get("gateway_url") or "")


def choose_hub(rows: list, needle: str) -> "dict | None":
    """The one hub a command acts on.

    Args:
        rows: The hubs joined, as the resident's state lists them.
        needle: The hub's name, its id, its binding's id or its ordinal in
            ``hub list``; empty names the one hub joined.

    Returns:
        The hub, or None after the refusal was printed: no hub joined,
        several joined and none named, or a name nobody joined.
    """
    if not rows:
        say(line("not_joined"), is_error=True)
        return None
    if not needle:
        if len(rows) == 1:
            return rows[0]
        refuse("ambiguous_hub", {"hubs": ", ".join(hub_name(row) for row in rows)})
        return None
    if needle.isdigit() and 1 <= int(needle) <= len(rows):
        return rows[int(needle) - 1]
    for row in rows:
        if needle in (
            row.get("hub_name"),
            row.get("hub_id"),
            row.get("binding_id"),
            row.get("id"),
        ):
            return row
    unknown_name("what_hub", needle, [hub_name(row) for row in rows])
    return None


def unknown_name(what: str, name: str, names: list) -> None:
    """Say on stderr that a name matches nothing, with the names there are.

    Args:
        what: The line key of what was named, such as ``what_machine``.
        name: What the person typed.
        names: The names there are.
    """
    if names:
        say(
            line("unknown_name", what=line(what), name=name, names=", ".join(names)),
            is_error=True,
        )
    else:
        say(line("unknown_name_none", what=line(what), name=name), is_error=True)


def ambiguous_name(what: str, name: str, names: list) -> None:
    """Say on stderr that a name matches several, with the ones it matches.

    Args:
        what: The line key of what was named, such as ``what_app``.
        name: What the person typed.
        names: The full names it matches.
    """
    say(
        line("ambiguous_name", what=line(what), name=name, names=", ".join(names)),
        is_error=True,
    )


def ask_hold(verb: str) -> dict:
    """One ``hold`` or ``holder`` asked of the client daemon.

    Args:
        verb: ``hold`` or ``holder``.

    Returns:
        The daemon's answer; empty when this platform runs no daemon or
        none answers.
    """
    try:
        address = detect_platform().client_daemon_address()
    except PlatformUnsupportedError:
        return {}
    try:
        return ask_client_daemon(
            address, {"verb": verb}, timeout_s=CLIENT_HOLD_TIMEOUT_S
        )
    except (OSError, ValueError):
        return {}


def other_holder() -> str:
    """The account whose client holds this machine, when it is another's.

    Returns:
        That account; empty when this account holds it, nobody does, or no
        daemon answers.
    """
    answer = ask_hold(VERB_HOLDER)
    if answer.get("is_holder"):
        return ""
    return str(answer.get("holder", "") or "")


def hold_machine() -> str:
    """Ask the client daemon to hold this machine for this process.

    Returns:
        The account whose client holds it instead; empty when this process
        holds it, the daemon refused its program, or no daemon answers.
    """
    answer = ask_hold(VERB_HOLD)
    if answer.get("code") != "client_held":
        return ""
    return str((answer.get("params") or {}).get("account", "") or "")


def read_state() -> "dict | None":
    """The running client's state, as this person.

    Returns:
        The state payload, or None after the refusal was printed.
    """
    answer = request("GET", "/api/state")
    if answer is None:
        return None
    status, state = answer
    if status != 200:
        refusal = refusal_of(state) or {"code": "unknown_request", "params": {}}
        refuse(refusal["code"], refusal["params"])
        return None
    return state


def request(method: str, path: str, body: "dict | None" = None):
    """One request to the running client over its control socket.

    Args:
        method: The HTTP method.
        path: The request path.
        body: Sent as JSON when given.

    Returns:
        ``(status, reply)``, or None after the refusal was printed: no
        platform socket, or nothing answering on it.
    """
    try:
        socket_path = detect_platform().control_socket_path()
    except PlatformUnsupportedError as error:
        refuse(error.code)
        return None
    try:
        return client.request(
            socket_path=socket_path, method=method, path=path, body=body
        )
    except (OSError, ValueError):
        refuse("client_not_running")
        return None


def post(path: str, body: dict) -> "dict | None":
    """One POST to the running client, its refusal printed here.

    Args:
        path: The request path.
        body: The JSON body.

    Returns:
        The answer, or None after the refusal was printed.
    """
    answer = request("POST", path, body)
    if answer is None:
        return None
    _status, reply = answer
    refusal = refusal_of(reply)
    if refusal is not None:
        refuse(refusal["code"], refusal["params"])
        return None
    return reply


def settled_state(is_settled, timeout_s: float = CLIENT_JOB_WAIT_S) -> "dict | None":
    """The running client's state once a job it runs has ended.

    Args:
        is_settled: ``is_settled(state)`` says whether the job has ended.
        timeout_s: How long to wait; the last state read is returned then.

    Returns:
        The state payload, or None after the refusal was printed.
    """
    deadline = time.monotonic() + timeout_s
    while True:
        state = read_state()
        if state is None or is_settled(state) or time.monotonic() >= deadline:
            return state
        time.sleep(CLIENT_JOB_POLL_S)


def ask_secret(prompt: str) -> str:
    """A password from the person, never from the command line.

    At a terminal it is asked without echo. From a pipe it is one line of
    stdin.

    Args:
        prompt: What to ask at a terminal.

    Returns:
        The secret, without its line ending.
    """
    stream = sys.stdin
    if stream is None or not stream.isatty():
        return (stream.readline() if stream is not None else "").rstrip("\r\n")
    return getpass.getpass(prompt)


def ask_text(prompt: str) -> str:
    """One line from the person: at a terminal with the prompt, else from stdin.

    Args:
        prompt: What to ask at a terminal.

    Returns:
        The line, stripped; empty at the end of the input.
    """
    stream = sys.stdin
    if stream is None or not stream.isatty():
        return (stream.readline() if stream is not None else "").strip()
    try:
        return input(prompt).strip()
    except EOFError:
        return ""


def is_confirmed(question: str) -> bool:
    """Ask one yes-or-no question on the terminal.

    With no terminal on stdin nothing is asked: one line on stderr says that
    ``--yes`` goes ahead without asking.

    Args:
        question: The question, ending in ``[y/N]``.

    Returns:
        True only for ``y`` or ``yes``; no input and no terminal are a no.
    """
    if sys.stdin is None or not sys.stdin.isatty():
        say(line("no_terminal"), is_error=True)
        return False
    try:
        answer = input(question)
    except EOFError:
        print()
        return False
    return answer.strip().lower() in ("y", "yes")


def _fill(template: str, params: dict) -> str:
    """A template with its ``{name}`` holes filled from the params.

    Args:
        template: The wording, with ``{name}`` holes.
        params: The code's parameters; a missing name fills as empty.

    Returns:
        The filled wording.
    """

    def _value(match) -> str:
        return str(params.get(match.group(1), ""))

    return re.sub(r"\{(\w+)\}", _value, template)
