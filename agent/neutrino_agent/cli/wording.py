"""The shared voice of the ``nagent`` commands.

The agent answers with typed ``{"code", "params"}`` refusals and state
tokens; every surface words them itself, and this file is where the terminal
surface keeps its tables. The completeness test holds them to the codes the
agent's own source emits, so a code the agent can answer with cannot go
silent here. The one way these commands ask the running agent lives here
too: over the control socket, with the honest line when nothing answers.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import getpass
import re
import sys

from neutrino_agent.constants import (
    AGENT_REINSTALL_INSTALLED_CODES,
    AGENT_CONTROL_ACTION_TIMEOUT_S,
    AGENT_CONTROL_REQUEST_TIMEOUT_S,
    AGENT_LOCK_CONTAINERS,
    AGENT_LOCK_PACKAGE_MANAGER,
    AGENT_LOCK_SYSTEM_ACCOUNTS,
)
from neutrino_agent.control import client
from neutrino_agent.exceptions import PlatformUnsupportedError
from neutrino_agent.platforms.detect import detect_platform
from neutrino_agent.modules.remote_desktop.rdp.constants import (
    RDP_STATE_NOT_SHARED,
    RDP_STATE_SHARING,
    RDP_STATE_STARTING,
)

AGENT_NOT_RUNNING = (
    "the agent is not running, so there is nothing to ask; start it: {hint}"
)
NO_CONTROL_SOCKET = "this platform has no control socket"

# What each typed refusal or failure code says on this surface. The channel's
# transport failures are worded by ``status.py``, which is the surface that
# shows them; the hub's refusals are worded here.
CLI_CODE_WORDS = {
    "protocol_too_old": (
        "this agent speaks protocol {peer}; the hub accepts {min} and up, "
        "so update this agent"
    ),
    "protocol_too_new": (
        "this agent speaks protocol {peer}; the hub speaks {hub}, "
        "so update the hub first"
    ),
    "channel_refused": "the hub turned this machine's hello away without a reason",
    "hello_invalid": "the hub could not read this agent's hello; update the agent",
    "binding_unknown": "the hub no longer knows this machine",
    "replaced": "another session holds this machine's binding; this one stopped",
    "frame_unreadable": "the hub sent a {type} frame this agent cannot read",
    "hub_untrusted": (
        "what answers is not the hub this link names; generate a fresh link on "
        "the hub's Agents page"
    ),
    "hub_key_missing": (
        "this binding is from 0.5 and the hub no longer moves it; join the hub "
        "again with a new link"
    ),
    "transport_unavailable": "the agent's transport did not start: {detail}",
    "control_unavailable": "the agent did not answer its transport in time",
    "port_not_published": "this machine publishes nothing on port {port}",
    "ticket_spent": (
        "the hub refused this link; it may have expired, so generate a fresh "
        "one on the Agents page"
    ),
    "role_mismatch": "the hub says this binding is not a device's",
    "link_not_for_agent": (
        "that link is for a client, not for a device; generate one on the "
        "hub's Agents page"
    ),
    "kind_unknown": "the hub opened a stream this agent does not know",
    "verb_unknown": "the hub asked for a verb this agent does not know",
    "result_too_large": "the answer was larger than the {limit} bytes one record holds",
    "no_platform_build": "no version of this exists for this machine",
    "install_failed": "the install failed: {detail}",
    "uninstall_failed": "the uninstall failed: {detail}",
    "install_unconfirmed": "the install finished, but the software cannot be found",
    "uninstall_unconfirmed": (
        "the uninstall finished, but the software is still there"
    ),
    "module_missing": "install the {module} module first",
    "package_digest_mismatch": "what arrived did not match the hub's checksum",
    "download_failed": "no source served {file}: {sources}",
    "module_fetch_too_large": "the download is larger than the hub's {limit_mb} MB",
    "module_make_failed": "the hub could not make the module file from {file}: {detail}",
    "verify_failed": "this machine could not tell whether the software is there",
    "runner_unknown": "this agent has no {runner} runner; update the agent",
    "method_unknown": "this agent does not install by {method}; update the agent",
    "shell_failed": "the shell could not start: {detail}",
    "shell_unknown": "no shell stream {shell} is open",
    "path_invalid": "{path} is not a path this agent can act on",
    "path_missing": "{path} is not there",
    "file_exists": "something already stands at {path}",
    "write_failed": "{path} could not be written: {detail}",
    "op_failed": "the file operation failed: {detail}",
    "process_missing": "no process {pid} is running",
    "kill_failed": "process {pid} could not be ended: {detail}",
    "product_unknown": "{product} is not a remote desktop this agent reads",
    "state_not_settled": "{module} is still applying its configuration; try again",
    "unsupported_platform": "this machine cannot do this",
    "no_target_user": "that account does not exist on this machine",
    "rdp_takeover_failed": "RustDesk could not be taken over ({step}): {detail}",
    "rdp_restore_failed": "RustDesk could not be given back ({step}): {detail}",
    "rdp_nobody_seated": "nobody is signed in at that machine's screen",
    "rdp_screen_not_allowed": "allow screen sharing once at that machine's screen",
    "agent_internal": "the agent hit an unexpected error; check its log",
    "reinstall_failed": "the reinstall this agent came from ended with status {exit_code}",
    "unknown_request": "the agent does not know this request",
    "module_not_orderable": "the {module} module is the agent's own; nothing installs it",
    "unknown_module": "the agent has no {module} module to configure",
    "apply_failed": "the configuration could not be applied: {detail}",
    "version_switch_failed": (
        "version {version} did not take, so the version before it runs again: "
        "{detail}"
    ),
    "validate_failed": "the configuration could not be checked: {detail}",
    "command_failed": "the command failed: {detail}",
    "samba_missing": "Samba is not installed on this machine",
    "samba_config_rejected": "Samba rejected the configuration: {detail}",
    "share_name_invalid": "share name {name} is not usable",
    "share_name_reserved": "{name} is a name Samba reserves for itself",
    "share_name_duplicate": "two shares are both named {name}",
    "share_path_relative": "share {name} needs an absolute path",
    "share_user_unknown": "share {name} names {user}, which is not a configured user",
    "share_users_unknown": "the shares {shares} admit no user of the module's and are not served",
    "share_path_missing": "there is no folder {path} on this machine for the share {name}",
    "share_path_link": "the folder {path} of the share {name} is a link, or is reached through one; choose the folder it leads to",
    "share_not_served": "this machine's SMB server refused the share {name}: {detail}",
    "user_name_invalid": "user name {user} is not a unix name",
    "user_name_duplicate": "user {user} is listed twice",
    "user_unknown": "{user} is not a configured user",
    "account_invalid": "{account} is not a usable account name",
    "account_duplicate": "{account} is named for two servers",
    "account_unknown": "this machine has no account {account}",
    "account_no_login": (
        "{account} cannot log in on this machine: it has no login shell or no home"
    ),
    "account_no_profile": (
        "{account} has never signed in on this machine; sign in as {account} "
        "once, then try again"
    ),
    "terminal_account_missing": (
        "no account is enabled for the terminal on this machine; enable one "
        "on the machine page"
    ),
    "account_not_enabled": "{account} is not enabled for the terminal",
    "shell_program_unusable": "{path} is not a program this machine can run",
    "config_invalid": "the configuration's {field} is not usable",
    "op_unknown": "the agent lists directories alone, not {op}",
    "port_duplicate": "port {port} is named for two servers",
    "token_missing": "the hub sent no token for the server of {account}",
    "credential_missing": "the hub sent no login for {account}",
    "credential_invalid": "Windows does not accept this password for {account}; type the right one and try again",
    "account_not_signed_in": "{account} is not signed in at this machine's desktop",
    "account_logon_refused": "Windows refused the logon of {account}: {detail}",
    "session_unknown": "this machine keeps no terminal session {session_id}",
    "share_name_taken": "the machine already has a share named {name} that this module did not make; rename that share",
    "samba_hosts_allow_no_loopback": "Samba's hosts allow on this machine leaves out 127.0.0.1, so the module's shares cannot answer",
    "samba_interfaces_no_loopback": "Samba binds to interfaces without lo on this machine, so the module's shares cannot answer",
    "samba_domain_member": "Samba on this machine is a domain member, which the module's local users cannot sign in to",
    "user_name_taken": "an account named {user} exists that this module did not make",
    "gitea_git_missing": (
        "Gitea found no git after Apple's Command Line Tools were installed: "
        "install the developer tools or Homebrew's git"
    ),
    "user_create_failed": "the system would not make the account {user}: {detail}",
    "user_record_unusable": (
        "macOS holds a leftover record named {user} that cannot be used as "
        "an account and did not let the agent remove it ({detail}); choose "
        "another user name for the share; the other users and the shares "
        "are applied"
    ),
    "port_invalid": "{port} is not a port",
    "port_reserved": "port {port} already belongs to the hub",
    "root_url_invalid": "the root URL must start with http:// or https://",
    "secrets_missing": "the hub sent no secrets for the git server",  # scan: allow
    "username_invalid": "username {username} is not usable",
    "admin_exists": "an administrator already exists; add more in Gitea",
    "admin_unknown": "{username} is not an administrator",
    "container_name_invalid": "container name {name} is not usable",
    "container_name_duplicate": "two containers are both named {name}",
    "container_unknown": "{name} is not a container podman knows",
    "image_invalid": "container {name} needs an image reference with no spaces",
    "port_mapping_invalid": "port {port} on {name} is not host:container",
    "service_invalid": (
        "the service of port {port} on {name} names a port the container does "
        "not publish, names it twice, or has an unknown kind, scheme or protocol"
    ),
    "service_protocol_none": "port {port} needs TCP, UDP or both",
    "volume_invalid": "volume {volume} on {name} is not source:destination",
    "environment_invalid": "environment entry {entry} on {name} is not KEY=value",
    "command_invalid": "the command on {name} cannot span lines",
    "mirror_invalid": "mirror {mirror} is not a registry host",
    "volume_not_shared": (
        "volume {volume} on {name} names a folder the Podman machine cannot "
        "reach; use a folder on a drive on Windows, or under /Users, /private "
        "or /var/folders on a Mac"
    ),
    "udp_not_forwarded": (
        "port {port} on {name} is UDP, and WSL forwards TCP alone; on Windows "
        "publish it on TCP"
    ),
    "reboot_required": (
        "restart this computer to finish turning on WSL; the install goes on "
        "after it"
    ),
    "windows_feature_failed": (
        "Windows could not turn on {feature}; dism exited {exit_code}"
    ),
    "podman_install_failed": "the {artifact} installer exited {exit_code}",
    "machine_account_missing": "choose the account whose Podman machine runs the containers",
    "machine_cpus_invalid": "CPUs must be between 0 and {max}, not {cpus}",
    "machine_memory_invalid": (
        "memory must be between 0 and {max} GiB, not {memory_gib} GiB"
    ),
    "machine_disk_shrink": (
        "the Podman machine's disk is {current_gib} GiB; it can grow but not "
        "shrink to {disk_gib} GiB"
    ),
    "machine_disk_invalid": (
        "the disk limit {disk_gib} GiB is not valid; on Windows it is 1 GiB or more"
    ),
    "machine_image_missing": "the Podman machine image is missing; install Containers again",
    "machine_init_failed": "the Podman machine could not be made: {detail}",
    "machine_set_failed": "the Podman machine could not be changed: {detail}",
    "machine_unreachable": "the Podman machine does not answer: {detail}",
    "containers_not_applied": (
        "Containers did not apply this module's containers; fix Containers, "
        "then start this module again"
    ),
    "page_silent": "the page at port {port} does not respond; check what else listens on that port",
    "image_pull_failed": (
        "the image {image} of {name} could not be pulled; check its tag and the "
        "registry mirrors"
    ),
    "container_start_failed": (
        "the container {name} did not start from {image}; its journal names "
        "the reason"
    ),
    "waiting_for_lock": "waiting for {lock}, held by {module}",
    "waiting_for_package_manager": (
        "waiting for the system's package manager, held by {holder}"
    ),
    "waiting_for_module": "waiting for {module} to be ready",
    "waiting_for_check": "checking every {seconds} seconds",
    "module_needed": (
        "this module needs {module} running, and {module} is {state}; press "
        "Install on a module not yet installed, or Start on an installed one, "
        "to try both again"
    ),
    "package_manager_busy": (
        "the system's package manager stayed busy for 5 minutes, held by "
        "{holder}; try again later"
    ),
}

# What each step lock is called where a code names it.
CLI_LOCK_WORDS = {
    AGENT_LOCK_CONTAINERS: "the container engine",
    AGENT_LOCK_PACKAGE_MANAGER: "the package manager",
    AGENT_LOCK_SYSTEM_ACCOUNTS: "the system accounts",
}

# Where a shared desktop stands, plus the word for a machine that has not
# reported.
CLI_STATE_WORDS = {
    RDP_STATE_NOT_SHARED: "not shared",
    RDP_STATE_SHARING: "shared",
    RDP_STATE_STARTING: "starting",
    "unknown": "waiting for the agent",
}


def word_code(code: str, params: "dict | None" = None) -> str:
    """One typed code's wording on this surface.

    Args:
        code: The code the agent or the channel answered with.
        params: The code's own parameters.

    Returns:
        The words to print; a code with no entry prints as itself.
    """
    if not code:
        return ""
    word = CLI_CODE_WORDS.get(code)
    if not word:
        return code
    filled = dict(params or {})
    lock = filled.get("lock")
    if isinstance(lock, str) and lock in CLI_LOCK_WORDS:
        filled["lock"] = CLI_LOCK_WORDS[lock]
    sources = filled.get("sources")
    if isinstance(sources, list):
        filled["sources"] = _sources_text(sources)
    return _fill(word, filled)


def _sources_text(sources: list) -> str:
    """Each source a download tried and why it failed, as one line.

    Args:
        sources: ``[{source, reason, detail}]``.

    Returns:
        ``<source> (<reason>)`` for each, comma-separated; ``none`` for an
        empty list.
    """
    named = [
        f"{entry.get('source', '')} ({entry.get('reason', '')})"
        for entry in sources
        if isinstance(entry, dict)
    ]
    return ", ".join(named) or "none"


def word_state(state: str) -> str:
    """One state token's wording; a token outside the table reads as unknown.

    Args:
        state: The token a row reported.

    Returns:
        The words to print.
    """
    return CLI_STATE_WORDS.get(state, CLI_STATE_WORDS["unknown"])


def word_reinstall(result: dict) -> str:
    """One reinstall record's wording on this surface.

    Args:
        result: What the install's own unit wrote: ``{"exit_code",
            "finished_at", ...}``.

    Returns:
        The words to print.
    """
    exit_code = result.get("exit_code")
    outcome = (
        "ok"
        if exit_code in AGENT_REINSTALL_INSTALLED_CODES
        else f"failed, exit {exit_code}"
    )
    return f"{outcome} at {result.get('finished_at', '')}"


def read_state() -> "dict | None":
    """The running agent's state.

    Returns:
        The state payload, or None after the honest line was printed.
    """
    answer = request("GET", "/api/state")
    if answer is None:
        return None
    status, state = answer
    if status != 200:
        print(word_code(str(state.get("code", ""))), file=sys.stderr)
        return None
    return state


def act(path: str, body: dict) -> "dict | None":
    """One posted action, refusals worded here.

    Args:
        path: The request path.
        body: The action's own fields.

    Returns:
        The fresh state payload, or None after the refusal was printed.
    """
    answer = request("POST", path, body, timeout_s=AGENT_CONTROL_ACTION_TIMEOUT_S)
    if answer is None:
        return None
    _, reply = answer
    if reply.get("code"):
        print(
            word_code(str(reply.get("code")), reply.get("params")),
            file=sys.stderr,
        )
        return None
    return reply


def request(
    method: str,
    path: str,
    body: "dict | None" = None,
    *,
    timeout_s: int = AGENT_CONTROL_REQUEST_TIMEOUT_S,
):
    """One request to the running agent over its control socket.

    Args:
        method: The HTTP method.
        path: The request path.
        body: Sent as JSON when given.
        timeout_s: How long to wait for the answer.

    Returns:
        ``(status, reply)``, or None after the honest line was printed —
        no platform socket, or nothing answering on it.
    """
    try:
        platform = detect_platform()
        socket_path = platform.control_socket_path()
    except PlatformUnsupportedError:
        print(NO_CONTROL_SOCKET, file=sys.stderr)
        return None
    try:
        return client.request(
            socket_path=socket_path,
            method=method,
            path=path,
            body=body,
            timeout_s=timeout_s,
        )
    except (OSError, ValueError):
        hint = platform.agent_service_start_hint()
        print(AGENT_NOT_RUNNING.format(hint=hint), file=sys.stderr)
        return None


def ask_secret(prompt: str) -> str:
    """A password from the person, never from the command line.

    At a terminal it is asked without echo. From a pipe it is one line of
    stdin, which is what a script has.

    Args:
        prompt: What to ask at a terminal.

    Returns:
        The secret, without its line ending.
    """
    stream = sys.stdin
    if stream is None or not stream.isatty():
        return (stream.readline() if stream is not None else "").rstrip("\r\n")
    return getpass.getpass(prompt)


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


def ai_tools_lines(results: list) -> list:
    """Each account's switch-back result as one line of a command's output.

    Args:
        results: ``[{account, state, code, params}]``.

    Returns:
        ``ai tools   <account>: <state> <code>``, one per account.
    """
    return [
        f"ai tools   {result['account']}: {result['state']} {result['code']}".rstrip()
        for result in results
    ]
