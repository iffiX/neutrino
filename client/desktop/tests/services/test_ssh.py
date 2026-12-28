"""SSH for other programs: the forward of every ``ssh`` entry, and the keys.

Pinned here: each ``ssh`` entry of a hub with a number is forwarded at it,
an entry with no number and an entry of another kind are not, and a
forward that cannot listen answers its code, ``port_taken`` among them. An
account's key is read once for a list that did not change, and read again
and written over when the entry's ``account_key_fingerprint`` changes. Many
rewrites at once all finish and leave the newest list and its keys alone, a
rewrite held by a slow hub never replaces a newer list, a clear during a
rewrite leaves no file behind, a stop waits for a rewrite running and none
runs after it, and many Include edits at once all finish and keep the
person's lines. Each account's instance key is kept under that account's
alias alone, which a ``Match`` block after the machine's ``Host`` block
names, and the system's ``ssh -G`` resolves each account and the default to
its own alias and a name of no account to none. A jump host is one ``Host``
block after the machines' blocks, ``User`` only with an account,
``IdentityFile`` only with a key file, and ``ProxyJump`` its machine's
``<machine>.nt``, which ``ssh -G`` reads as written; a jump host whose
machine no hub lists writes no block, and a change of the jump hosts alone
rewrites the file. ``ProxyCommand`` names the installed ``nclient`` by its
absolute path, quoted for each system and a path with a space among them,
and the bare name in a checkout. ``ssh -G`` reads a program in a folder
with a space as written, and the shell ``ssh`` runs it with runs it on a
``PATH`` that holds no ``nclient``.
"""

import os
import re
import shutil
import subprocess
import threading

import pytest

from neutrino_client.exceptions import LocalPortTakenError
from neutrino_client.services.ssh import (
    SshConfigWriter,
    host_key_alias,
    is_config_account,
    jump_block,
    jump_refusal,
    keep_forwards,
    proxy_command_program,
    ssh_machines,
)

MATERIAL = {"private_key": "key", "host_key": "ssh-ed25519 AAAA"}  # scan: allow
REWRITES_AT_ONCE = 64
INCLUDE_EDITS_AT_ONCE = 16
INCLUDE_EDITS_EACH = 50
# How long a test blocks a rewrite while another thread works.
HELD_REWRITE_WAIT_S = 0.2


class Forwards:
    """A registry that records every forward asked of it."""

    def __init__(self, taken=()):
        self.asked = []
        self._taken = set(taken)

    def ensure(self, *, hub_id, entry_id, kind, own_port=0, protocol="tcp"):
        if own_port in self._taken:
            raise LocalPortTakenError(own_port)
        self.asked.append((hub_id, entry_id, kind, own_port))
        return own_port


def shell(entry_id: str, port) -> dict:
    return {
        "id": entry_id,
        "type": "ssh",
        "app_id": "ssh_server_d1",
        "local_port": port,
    }


def test_each_ssh_entry_with_a_number_is_forwarded_at_it():
    forwards = Forwards()
    page = {"id": "gitea_d1_web", "type": "web", "local_port": 25000}

    outcomes = keep_forwards(
        forwards,
        hub_id="h1",
        entries=[
            shell("ssh_server_d1_iris", 26001),
            page,
            shell("ssh_server_d1_lab", None),
        ],
    )

    assert forwards.asked == [("h1", "ssh_server_d1_iris", "ssh", 26001)]
    assert outcomes == {"ssh_server_d1_iris": {}}


def test_a_taken_number_answers_port_taken():
    forwards = Forwards(taken={26001})

    outcomes = keep_forwards(
        forwards, hub_id="h1", entries=[shell("ssh_server_d1_iris", 26001)]
    )

    assert forwards.asked == []
    assert outcomes == {
        "ssh_server_d1_iris": {"code": "port_taken", "params": {"port": 26001}}
    }


def ssh_entry(fingerprint: str) -> dict:
    return {
        "hub_id": "h1",
        "id": "ssh_server_d1_lab",
        "type": "ssh",
        "app_id": "ssh_server_d1",
        "payload": {
            "account": "lab",
            "host_key_fingerprint": "SHA256:host",
            "account_key_fingerprint": fingerprint,
        },
    }


def run_inline(target) -> None:
    target()


def test_a_rotated_account_key_is_read_again_and_written_over(tmp_path):
    asked = []

    def open_service(hub_id, entry_id):
        asked.append(entry_id)
        return {"private_key": f"key-{len(asked)}", "host_key": "ssh-ed25519 AAAA"}

    writer = SshConfigWriter(
        home=str(tmp_path),
        open_service=open_service,
        log=str,
        start_thread=run_inline,
    )
    apps = [{"hub_id": "h1", "id": "ssh_server_d1", "local_name": "ssh.lab.localhost"}]

    writer.refresh(entries=[ssh_entry("SHA256:one")], apps=apps, hub_names={})
    writer.refresh(entries=[ssh_entry("SHA256:one")], apps=apps, hub_names={})
    keys = os.listdir(writer.keys_dir)
    first = [name for name in keys if name != "known_hosts"]
    writer.refresh(entries=[ssh_entry("SHA256:two")], apps=apps, hub_names={})

    assert asked == ["ssh_server_d1_lab", "ssh_server_d1_lab"]
    with open(os.path.join(writer.keys_dir, first[0]), encoding="utf-8") as stream:
        assert stream.read() == "key-2\n"


def machine(name: str) -> dict:
    """The arguments of a refresh that lists one machine."""
    return {
        "entries": [
            dict(
                ssh_entry("SHA256:one"),
                id=f"ssh_server_{name}_lab",
                app_id=f"ssh_server_{name}",
            )
        ],
        "apps": [
            {
                "hub_id": "h1",
                "id": f"ssh_server_{name}",
                "local_name": f"ssh.{name}.localhost",
            }
        ],
        "hub_names": {},
    }


class Rewrites:
    """A ``start_thread`` that runs each rewrite on a thread and keeps what it raises."""

    def __init__(self):
        self.failures = []
        self._threads = []

    def __call__(self, target) -> None:
        thread = threading.Thread(target=self._run, args=(target,))
        self._threads.append(thread)
        thread.start()

    def join(self) -> None:
        for thread in self._threads:
            thread.join(timeout=30)

    def _run(self, target) -> None:
        try:
            target()
        except OSError as error:
            self.failures.append(error)


def test_many_rewrites_at_once_all_finish_and_the_newest_list_stays(tmp_path):
    rewrites = Rewrites()
    writer = SshConfigWriter(
        home=str(tmp_path),
        open_service=lambda hub_id, entry_id: MATERIAL,
        log=str,
        start_thread=rewrites,
    )

    for number in range(REWRITES_AT_ONCE):
        writer.refresh(**machine(f"m{number}"))
    rewrites.join()

    newest = f"m{REWRITES_AT_ONCE - 1}"
    assert rewrites.failures == []
    assert writer.config_text()["text"].startswith(f"Host {newest}.nt\n")
    assert sorted(os.listdir(writer.keys_dir)) == ["known_hosts", f"{newest}_lab"]
    assert sorted(os.listdir(os.path.dirname(writer.config_path))) == [
        "neutrino",
        "neutrino_config",
    ]


def test_a_rewrite_held_by_a_slow_hub_never_replaces_a_newer_list(tmp_path):
    rewrites = Rewrites()
    newer_is_written = threading.Event()

    def open_service(hub_id, entry_id):
        if entry_id == "ssh_server_old_lab":
            newer_is_written.wait(timeout=HELD_REWRITE_WAIT_S)
        return MATERIAL

    writer = SshConfigWriter(
        home=str(tmp_path),
        open_service=open_service,
        log=str,
        on_change=newer_is_written.set,
        start_thread=rewrites,
    )

    writer.refresh(**machine("old"))
    writer.refresh(**machine("new"))
    rewrites.join()

    assert rewrites.failures == []
    assert writer.config_text()["text"].startswith("Host new.nt\n")
    assert sorted(os.listdir(writer.keys_dir)) == ["known_hosts", "new_lab"]


def test_a_clear_during_a_rewrite_leaves_no_file_behind(tmp_path):
    rewrites = Rewrites()
    is_reading = threading.Event()
    is_cleared = threading.Event()

    def open_service(hub_id, entry_id):
        is_reading.set()
        is_cleared.wait(timeout=HELD_REWRITE_WAIT_S)
        return MATERIAL

    writer = SshConfigWriter(
        home=str(tmp_path),
        open_service=open_service,
        log=str,
        start_thread=rewrites,
    )

    def clear() -> None:
        writer.clear()
        is_cleared.set()

    writer.refresh(**machine("lab"))
    is_reading.wait(timeout=5)
    clearing = threading.Thread(target=clear)
    clearing.start()
    rewrites.join()
    clearing.join(timeout=30)

    assert rewrites.failures == []
    assert not os.path.exists(writer.config_path)
    assert not os.path.exists(writer.keys_dir)


def test_a_stop_waits_for_a_rewrite_running(tmp_path):
    rewrites = Rewrites()
    is_reading = threading.Event()
    may_answer = threading.Event()

    def open_service(hub_id, entry_id):
        is_reading.set()
        may_answer.wait(timeout=5)
        return MATERIAL

    writer = SshConfigWriter(
        home=str(tmp_path),
        open_service=open_service,
        log=str,
        start_thread=rewrites,
    )

    writer.refresh(**machine("lab"))
    assert is_reading.wait(timeout=5)
    stopping = threading.Thread(target=writer.stop)
    stopping.start()
    stopping.join(timeout=HELD_REWRITE_WAIT_S)
    assert stopping.is_alive()

    may_answer.set()
    stopping.join(timeout=5)
    assert not stopping.is_alive()
    assert os.path.exists(writer.config_path)
    rewrites.join()
    assert rewrites.failures == []


def test_a_rewrite_waiting_at_a_stop_and_a_refresh_after_it_write_nothing(tmp_path):
    started = []
    writer = SshConfigWriter(
        home=str(tmp_path),
        open_service=lambda hub_id, entry_id: MATERIAL,
        log=str,
        start_thread=started.append,
    )

    writer.refresh(**machine("waiting"))
    writer.stop()
    writer.stop()
    writer.refresh(**machine("after"))
    for rewrite in started:
        rewrite()

    assert len(started) == 1
    assert not os.path.exists(os.path.dirname(writer.config_path))


def test_many_include_edits_at_once_all_finish_and_keep_the_persons_lines(tmp_path):
    writer = SshConfigWriter(home=str(tmp_path), log=str)
    (tmp_path / ".ssh").mkdir()
    (tmp_path / ".ssh/config").write_text("Host mine\n    User me\n")
    barrier = threading.Barrier(INCLUDE_EDITS_AT_ONCE)
    failures = []

    def edit(is_installed: bool) -> None:
        barrier.wait(timeout=30)
        try:
            for _ in range(INCLUDE_EDITS_EACH):
                writer.set_include(is_installed)
        except OSError as error:
            failures.append(error)

    threads = [
        threading.Thread(target=edit, args=(number % 2 == 0,))
        for number in range(INCLUDE_EDITS_AT_ONCE)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)

    assert failures == []
    assert os.listdir(tmp_path / ".ssh") == ["config"]
    assert (tmp_path / ".ssh/config").read_text().endswith("Host mine\n    User me\n")


def two_accounts() -> dict:
    """The arguments of a refresh that lists one machine with the accounts lab and Iris."""
    return {
        "entries": [
            dict(ssh_entry("SHA256:one")),
            dict(
                ssh_entry("SHA256:one"),
                id="ssh_server_d1_Iris",
                payload={
                    "account": "Iris",
                    "host_key_fingerprint": "SHA256:iris",
                    "account_key_fingerprint": "SHA256:one",
                },
            ),
        ],
        "apps": [
            {"hub_id": "h1", "id": "ssh_server_d1", "local_name": "ssh.lab.localhost"}
        ],
        "hub_names": {},
    }


def instance_keys(hub_id, entry_id):
    """Each account's own key and its instance's own host key."""
    account = entry_id.rsplit("_", 1)[-1]
    return {"private_key": f"key-{account}", "host_key": f"ssh-ed25519 HOST{account}"}


def written_two_accounts(tmp_path) -> SshConfigWriter:
    writer = SshConfigWriter(
        home=str(tmp_path),
        open_service=instance_keys,
        log=str,
        start_thread=run_inline,
    )
    writer.refresh(**two_accounts())
    return writer


def test_an_alias_writes_each_capital_after_a_mark():
    assert host_key_alias("lab", "lab") == "lab@lab.nt"
    assert host_key_alias("lab.home", "Iris") == "+iris@lab.home.nt"
    assert host_key_alias("lab", "iris") != host_key_alias("lab", "Iris")


def test_each_account_key_is_kept_under_that_account_alias_alone(tmp_path):
    writer = written_two_accounts(tmp_path)

    with open(os.path.join(writer.keys_dir, "known_hosts"), encoding="utf-8") as file:
        known = file.read()
    text = writer.config_text()["text"]

    assert known == (
        "lab@lab.nt ssh-ed25519 HOSTlab\n" "+iris@lab.nt ssh-ed25519 HOSTIris\n"
    )
    host_block, *match_blocks = text.strip().split("\n\n")
    assert host_block.startswith('Host lab.nt\n    User "lab"\n')
    assert "HostKeyAlias" not in host_block and "ProxyCommand" not in host_block
    assert match_blocks == [
        'Match originalhost lab.nt user "lab"\n    HostKeyAlias lab@lab.nt\n'
        "    ProxyCommand nclient ssh proxy lab@lab.nt",
        'Match originalhost lab.nt user "Iris"\n    HostKeyAlias +iris@lab.nt\n'
        "    ProxyCommand nclient ssh proxy Iris@lab.nt",
        "Match originalhost lab.nt\n    ProxyCommand nclient ssh proxy '#@lab.nt'",
    ]


def resolved_alias(config_path: str, target: str) -> str:
    """The ``hostkeyalias`` the system's ``ssh -G`` resolves for a target."""
    printed = subprocess.run(
        ["ssh", "-G", "-F", config_path, target],
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    ).stdout
    for line in printed.splitlines():
        key, _, value = line.partition(" ")
        if key == "hostkeyalias":
            return value
    return ""


@pytest.mark.skipif(shutil.which("ssh") is None, reason="no ssh on this machine")
def test_ssh_resolves_each_account_to_its_own_alias(tmp_path):
    writer = written_two_accounts(tmp_path)

    assert resolved_alias(writer.config_path, "lab@lab.nt") == "lab@lab.nt"
    assert resolved_alias(writer.config_path, "Iris@lab.nt") == "+iris@lab.nt"
    assert resolved_alias(writer.config_path, "lab.nt") == "lab@lab.nt"
    assert resolved_alias(writer.config_path, "carol@lab.nt") == ""


HOSTILE_ACCOUNTS = [
    'x #"\n    proxycommand touch /tmp/neutrino_test\n#',
    '"x"\n    ProxyCommand touch /tmp/neutrino_test\n#',
    "x$(uname&&id)",
    "x`id`",
    "x'y",
    "lab\u00a0user",
    "lab ",
    "x%r",
    "x\\y",
    "x\ty",
    "../../x",
    "x:y",
    "x*",
    "x?",
    "x<y",
    "x>y",
    "x|y",
    "x.",
    "a,b",
    "!a",
]


def with_account(account: str, index: int = 1) -> dict:
    """Two accounts' refresh, one account's name replaced, the second by default."""
    arguments = two_accounts()
    entry = arguments["entries"][index]
    entry["payload"] = dict(entry["payload"], account=account)
    return arguments


@pytest.mark.parametrize("account", HOSTILE_ACCOUNTS)
def test_an_account_no_config_word_takes_writes_no_line(tmp_path, account):
    """A hub passes on the account names a managed machine reports."""
    writer = SshConfigWriter(
        home=str(tmp_path),
        open_service=instance_keys,
        log=str,
        start_thread=run_inline,
    )

    writer.refresh(**with_account(account))

    text = writer.config_text()["text"]
    assert account not in text
    assert "touch" not in text and "$(" not in text
    assert text.count("\nMatch ") == 2
    assert sorted(os.listdir(writer.keys_dir)) == ["known_hosts", "lab_lab"]


@pytest.mark.skipif(shutil.which("ssh") is None, reason="no ssh on this machine")
@pytest.mark.parametrize("account", HOSTILE_ACCOUNTS[:2])
def test_ssh_reads_only_the_clients_proxy_command(tmp_path, account):
    writer = SshConfigWriter(
        home=str(tmp_path),
        open_service=instance_keys,
        log=str,
        start_thread=run_inline,
    )
    writer.refresh(**with_account(account, index=0))

    printed = subprocess.run(
        ["ssh", "-G", "-F", writer.config_path, "lab.nt"],
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    ).stdout

    assert "proxycommand nclient ssh proxy" in printed
    assert "touch" not in printed


@pytest.mark.parametrize(
    "host_key",
    [
        "ssh-ed25519 AAAAx\n@revoked * ssh-ed25519 AAAAother",
        "ssh-ed25519 AAAAx\r\n* ssh-ed25519 AAAAevil",
        "ssh-ed25519 AAAA x",
    ],
)
def test_a_host_key_of_another_shape_writes_no_known_hosts_line(tmp_path, host_key):
    """A managed machine under another's control reports what it likes."""

    def open_service(hub_id, entry_id):
        return {"private_key": "key", "host_key": host_key}

    writer = SshConfigWriter(
        home=str(tmp_path),
        open_service=open_service,
        log=str,
        start_thread=run_inline,
    )

    writer.refresh(**two_accounts())

    known = os.path.join(writer.keys_dir, "known_hosts")
    assert not os.path.exists(known) or open(known, encoding="utf-8").read() == ""


@pytest.mark.parametrize("account", ["x:y", "x|y", "x."])
def test_one_account_no_file_name_takes_leaves_the_other_machines_written(
    tmp_path, account
):
    """One such name made the key file's write fail for every hub on Windows."""
    lab = dict(ssh_entry("SHA256:one"), device_id="d1", device_name="lab")
    gpu = dict(
        ssh_entry("SHA256:one"),
        id="ssh_server_d2_x",
        app_id="ssh_server_d2",
        device_id="d2",
        device_name="gpu",
        payload={"account": account, "account_key_fingerprint": "SHA256:two"},
    )
    writer = SshConfigWriter(
        home=str(tmp_path),
        open_service=instance_keys,
        log=str,
        start_thread=run_inline,
    )

    writer.refresh(
        entries=[gpu, lab],
        apps=[
            {"hub_id": "h1", "id": "ssh_server_d1", "local_name": "ssh.lab.localhost"},
            {"hub_id": "h1", "id": "ssh_server_d2", "local_name": "ssh.gpu.localhost"},
        ],
        hub_names={},
    )

    text = writer.config_text()["text"]
    assert text.startswith('Host lab.nt\n    User "lab"\n')
    assert "gpu" not in text and account not in text
    assert sorted(os.listdir(writer.keys_dir)) == ["known_hosts", "lab_lab"]


def test_a_machine_whose_host_is_no_config_word_is_left_out():
    arguments = two_accounts()
    arguments["apps"][0]["local_name"] = "ssh.lab#x.localhost"

    assert ssh_machines(**arguments) == []


# --- the jump hosts ---

JUMP = {
    "name": "gpu1",
    "host": "gpu1.example.edu",
    "port": 22,
    "account": "alice",
    "key_file": "~/.ssh/id_ed25519",
    "via_hub_id": "h1",
    "via_device_id": "d1",
}


def lab_machine() -> dict:
    """The arguments of a refresh that lists the machine lab, device d1."""
    return {
        "entries": [dict(ssh_entry("SHA256:one"), device_id="d1", device_name="lab")],
        "apps": [
            {"hub_id": "h1", "id": "ssh_server_d1", "local_name": "ssh.lab.localhost"}
        ],
        "hub_names": {},
    }


def written_jumps(tmp_path, jumps) -> SshConfigWriter:
    writer = SshConfigWriter(
        home=str(tmp_path),
        open_service=instance_keys,
        log=str,
        start_thread=run_inline,
    )
    writer.refresh(**lab_machine(), jumps=tuple(jumps))
    return writer


def test_a_jump_host_is_a_host_block_whose_proxyjump_is_its_machine():
    assert jump_block(JUMP, "lab") == (
        "Host gpu1\n"
        "    HostName gpu1.example.edu\n"
        "    Port 22\n"
        "    User alice\n"
        '    IdentityFile "~/.ssh/id_ed25519"\n'
        "    ProxyJump lab.nt\n"
        "\n"
    )


def test_a_jump_host_without_an_account_or_a_key_file_writes_neither_line():
    block = jump_block(dict(JUMP, account="", key_file=""), "lab")

    assert block == (
        "Host gpu1\n"
        "    HostName gpu1.example.edu\n"
        "    Port 22\n"
        "    ProxyJump lab.nt\n"
        "\n"
    )


def test_the_jump_blocks_follow_the_machines_and_a_gone_machine_writes_none(
    tmp_path,
):
    gone = dict(JUMP, name="old", via_device_id="d9")
    writer = written_jumps(tmp_path, [JUMP, gone])

    text = writer.config_text()["text"]

    assert text.index("Host lab.nt\n") < text.index("Host gpu1\n")
    assert text.endswith(jump_block(JUMP, "lab"))
    assert "Host old" not in text


def test_a_change_of_the_jump_hosts_alone_rewrites_the_file(tmp_path):
    writer = written_jumps(tmp_path, [])
    assert "Host gpu1" not in writer.config_text()["text"]

    writer.refresh(**lab_machine(), jumps=(JUMP,))
    assert "Host gpu1\n" in writer.config_text()["text"]

    writer.refresh(**lab_machine(), jumps=())
    assert "Host gpu1" not in writer.config_text()["text"]


@pytest.mark.parametrize(
    "change, field",
    [
        ({"name": "gpu 1"}, "name"),
        ({"name": "gpu1.nt"}, "name"),
        ({"name": ""}, "name"),
        ({"host": ""}, "host"),
        ({"host": "a b"}, "host"),
        ({"port": 0}, "port"),
        ({"port": 65536}, "port"),
        ({"port": "22"}, "port"),
        ({"account": "a b"}, "account"),
        ({"key_file": 'a"b'}, "key_file"),
    ],
)
def test_a_jump_host_value_it_does_not_take_names_its_field(change, field):
    assert jump_refusal(dict(JUMP, **change), []) == {
        "code": "ssh_jump_invalid",
        "params": {"field": field},
    }


def test_a_jump_host_name_another_holds_is_refused_and_an_empty_account_taken():
    assert jump_refusal(JUMP, ["gpu1"]) == {
        "code": "ssh_jump_name_taken",
        "params": {"name": "gpu1"},
    }
    assert jump_refusal(dict(JUMP, account="", key_file=""), ["gpu2"]) == {}


def resolved(config_path: str, target: str) -> dict:
    """What the system's ``ssh -G`` resolves for a target, by option."""
    printed = subprocess.run(
        ["ssh", "-G", "-F", config_path, target],
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    ).stdout
    options = {}
    for line in printed.splitlines():
        key, _, value = line.partition(" ")
        options.setdefault(key, value)
    return options


@pytest.mark.skipif(shutil.which("ssh") is None, reason="no ssh on this machine")
def test_ssh_reads_a_jump_host_as_written(tmp_path):
    bare = dict(JUMP, name="gpu2", host="gpu2.example.edu", account="", key_file="")
    writer = written_jumps(tmp_path, [dict(JUMP, port=2222), bare])

    full = resolved(writer.config_path, "gpu1")
    plain = resolved(writer.config_path, "gpu2")

    assert full["hostname"] == "gpu1.example.edu"
    assert full["port"] == "2222"
    assert full["user"] == "alice"
    assert full["identityfile"].endswith("/.ssh/id_ed25519")
    assert full["proxyjump"] == "lab.nt"
    assert plain["hostname"] == "gpu2.example.edu"
    assert plain["port"] == "22"
    assert plain["proxyjump"] == "lab.nt"
    assert plain["user"] != "alice"
    assert resolved(writer.config_path, "lab.nt")["user"] == "lab"


# --- the program ProxyCommand runs ---

LINUX_NCLIENT = "/opt/neutrino/client/nclient"
DARWIN_NCLIENT = "/Applications/Neutrino Client.app/Contents/MacOS/nclient"
WINDOWS_NCLIENT = "C:\\Program Files\\Neutrino\\client\\nclient.exe"
WINDOWS_NCLIENTW = "C:\\Program Files\\Neutrino\\client\\nclientw.exe"


def proxy_line(writer: SshConfigWriter) -> str:
    """The ``ProxyCommand`` line of the one account of the one machine the writer wrote."""
    with open(writer.config_path, encoding="utf-8") as stream:
        lines = [line for line in stream if "ProxyCommand" in line]
    assert len(lines) == 2
    return lines[0].rstrip("\n")


def written_with_program(
    tmp_path, proxy_program: str, *, is_windows: bool = False
) -> SshConfigWriter:
    writer = SshConfigWriter(
        home=str(tmp_path),
        open_service=instance_keys,
        log=str,
        proxy_program=proxy_program,
        is_windows=is_windows,
        start_thread=run_inline,
    )
    writer.refresh(**lab_machine())
    return writer


@pytest.mark.parametrize(
    ("programs", "is_windows", "line"),
    [
        (
            [LINUX_NCLIENT],
            False,
            "    ProxyCommand /opt/neutrino/client/nclient ssh proxy lab@lab.nt",
        ),
        (
            [DARWIN_NCLIENT],
            False,
            "    ProxyCommand '/Applications/Neutrino Client.app/Contents/MacOS/nclient'"
            " ssh proxy lab@lab.nt",
        ),
        (
            [WINDOWS_NCLIENT, WINDOWS_NCLIENTW],
            True,
            '    ProxyCommand "C:\\Program Files\\Neutrino\\client\\nclient.exe"'
            ' ssh proxy "lab@lab.nt"',
        ),
        ([], False, "    ProxyCommand nclient ssh proxy lab@lab.nt"),
        ([], True, '    ProxyCommand nclient.exe ssh proxy "lab@lab.nt"'),
        (
            [WINDOWS_NCLIENTW],
            True,
            '    ProxyCommand nclient.exe ssh proxy "lab@lab.nt"',
        ),
    ],
    ids=["linux", "macos", "windows", "checkout", "windows_checkout", "windowed_only"],
)
def test_proxycommand_names_the_installed_nclient_by_its_absolute_path(
    tmp_path, programs, is_windows, line
):
    program = proxy_command_program(programs, is_windows=is_windows)

    assert (
        proxy_line(written_with_program(tmp_path, program, is_windows=is_windows))
        == line
    )


def test_a_percent_in_the_program_path_is_written_doubled():
    assert proxy_command_program(["/opt/a%b/nclient"], is_windows=False) == (
        "/opt/a%%b/nclient"
    )
    assert proxy_command_program(["C:\\a%b c\\nclient.exe"], is_windows=True) == (
        '"C:\\a%%b c\\nclient.exe"'
    )


def expanded(command: str, account: str, host: str) -> str:
    """A ``ProxyCommand`` with ``%r``, ``%h`` and ``%%`` expanded as ``ssh`` expands them."""
    tokens = {"r": account, "h": host, "%": "%"}
    pieces = re.split(r"%(.)", command)
    for index in range(1, len(pieces), 2):
        pieces[index] = tokens[pieces[index]]
    return "".join(pieces)


@pytest.mark.skipif(shutil.which("ssh") is None, reason="no ssh on this machine")
@pytest.mark.skipif(os.name == "nt", reason="the line runs through a POSIX shell")
def test_ssh_reads_a_program_in_a_folder_with_a_space_and_its_shell_runs_it(tmp_path):
    folder = tmp_path / "Neutrino Client.app" / "Contents" / "MacOS"
    folder.mkdir(parents=True)
    called = tmp_path / "called"
    program = folder / "nclient"
    program.write_text(f'#!/bin/sh\nprintf "%s\\n" "$@" > "{called}"\n')
    program.chmod(0o755)
    writer = written_with_program(
        tmp_path / "home", proxy_command_program([str(program)], is_windows=False)
    )

    command = resolved(writer.config_path, "lab@lab.nt")["proxycommand"]
    subprocess.run(
        ["/bin/sh", "-c", "exec " + expanded(command, "lab", "lab.nt")],
        stdin=subprocess.DEVNULL,
        timeout=30,
        check=True,
        env={"PATH": "/bin:/usr/bin"},
    )

    assert called.read_text().splitlines() == ["ssh", "proxy", "lab@lab.nt"]


# --- an account whose name holds a space ---


def written_spaced(tmp_path, proxy_program: str = "nclient") -> SshConfigWriter:
    """A refresh whose machine lab has the default account ``John Smith`` and ``lab``."""
    arguments = with_account("John Smith", index=0)
    arguments["entries"][0]["id"] = "ssh_server_d1_JohnSmith"
    writer = SshConfigWriter(
        home=str(tmp_path),
        open_service=instance_keys,
        log=str,
        proxy_program=proxy_program,
        start_thread=run_inline,
    )
    writer.refresh(**arguments)
    return writer


def test_a_spaced_account_is_quoted_in_every_line_and_its_alias_has_no_space(
    tmp_path,
):
    writer = written_spaced(tmp_path)

    text = writer.config_text()["text"]
    assert '    User "John Smith"\n' in text
    assert 'Match originalhost lab.nt user "John Smith"\n' in text
    assert "    HostKeyAlias +john+-+smith@lab.nt\n" in text
    assert "    ProxyCommand nclient ssh proxy 'John Smith@lab.nt'\n" in text
    assert os.path.isfile(os.path.join(writer.keys_dir, "lab_John Smith"))
    with open(os.path.join(writer.keys_dir, "known_hosts"), encoding="utf-8") as file:
        assert (
            "+john+-+smith@lab.nt ssh-ed25519 HOSTJohnSmith" in file.read().splitlines()
        )


def test_a_spaced_account_on_windows_is_one_double_quoted_argument(tmp_path):
    arguments = with_account("John Smith", index=0)
    writer = SshConfigWriter(
        home=str(tmp_path),
        open_service=instance_keys,
        log=str,
        proxy_program='"C:\\Program Files\\Neutrino\\client\\nclient.exe"',
        is_windows=True,
        start_thread=run_inline,
    )
    writer.refresh(**arguments)

    assert (
        '    ProxyCommand "C:\\Program Files\\Neutrino\\client\\nclient.exe"'
        ' ssh proxy "John Smith@lab.nt"\n' in writer.config_text()["text"]
    )


def test_only_a_space_inside_an_account_is_taken():
    assert is_config_account("John Smith")
    assert not is_config_account(" John")
    assert not is_config_account("John ")
    assert not is_config_account("John\tSmith")
    assert not is_config_account("John\u3000Smith")


def test_an_alias_keeps_a_space_and_a_mark_apart():
    assert host_key_alias("lab", "John Smith") == "+john+-+smith@lab.nt"
    assert host_key_alias("lab", "a+b") == "a++b@lab.nt"
    assert host_key_alias("lab", "a b") != host_key_alias("lab", "a+-b")


@pytest.mark.skipif(shutil.which("ssh") is None, reason="no ssh on this machine")
@pytest.mark.parametrize("target", ["lab.nt", "John Smith@lab.nt"])
def test_ssh_reads_a_spaced_account_as_written(tmp_path, target):
    writer = written_spaced(tmp_path)

    options = resolved(writer.config_path, target)

    assert options["user"] == "John Smith"
    assert options["hostkeyalias"] == "+john+-+smith@lab.nt"
    assert options["proxycommand"] == "nclient ssh proxy 'John Smith@lab.nt'"


@pytest.mark.skipif(shutil.which("ssh") is None, reason="no ssh on this machine")
@pytest.mark.skipif(os.name == "nt", reason="the line runs through a POSIX shell")
def test_the_shell_hands_a_spaced_account_to_nclient_as_one_argument(tmp_path):
    called = tmp_path / "called"
    program = tmp_path / "bin" / "nclient"
    program.parent.mkdir()
    program.write_text(f'#!/bin/sh\nprintf "%s\\n" "$@" > "{called}"\n')
    program.chmod(0o755)
    writer = written_spaced(
        tmp_path / "home", proxy_command_program([str(program)], is_windows=False)
    )

    command = resolved(writer.config_path, "lab.nt")["proxycommand"]
    subprocess.run(
        ["/bin/sh", "-c", "exec " + expanded(command, "John Smith", "lab.nt")],
        stdin=subprocess.DEVNULL,
        timeout=30,
        check=True,
        env={"PATH": "/bin:/usr/bin"},
    )

    assert called.read_text().splitlines() == ["ssh", "proxy", "John Smith@lab.nt"]


@pytest.mark.skipif(shutil.which("ssh") is None, reason="no ssh on this machine")
def test_an_account_the_machine_has_no_entry_for_falls_to_the_last_block(tmp_path):
    writer = written_spaced(tmp_path)

    options = resolved(writer.config_path, "carol@lab.nt")

    assert options["proxycommand"] == "nclient ssh proxy '#@lab.nt'"
    assert "hostkeyalias" not in options


@pytest.mark.skipif(shutil.which("ssh") is None, reason="no ssh on this machine")
@pytest.mark.parametrize("user", ["$(touch x)", "x`id`", "a;b"])
def test_a_user_no_entry_holds_gets_a_proxy_command_with_none_of_its_name(
    tmp_path, user
):
    """A submodule's URL can name any user, and an older ssh hands it to sh.

    This ssh refuses such a user on its command line, so a file of the
    person's names it before the Include line.
    """
    writer = written_spaced(tmp_path)
    persons = tmp_path / "config"
    persons.write_text(
        f'Host lab.nt\n    User "{user}"\n\nInclude {writer.config_path}\n',
        encoding="utf-8",
    )

    printed = subprocess.run(
        ["ssh", "-G", "-F", str(persons), "lab.nt"],
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    options = {}
    for line in printed.stdout.splitlines():
        key, _, value = line.partition(" ")
        options.setdefault(key, value)

    assert options["user"] == user
    assert options["proxycommand"] == "nclient ssh proxy '#@lab.nt'"
    assert resolved(writer.config_path, "lab.nt")["proxycommand"] == (
        "nclient ssh proxy 'John Smith@lab.nt'"
    )


def test_no_proxy_command_line_holds_a_token_of_the_user(tmp_path):
    writer = SshConfigWriter(
        home=str(tmp_path),
        open_service=instance_keys,
        log=str,
        is_windows=True,
        start_thread=run_inline,
    )
    writer.refresh(**two_accounts())

    lines = [
        line
        for line in writer.config_text()["text"].splitlines()
        if "ProxyCommand" in line
    ]
    assert lines[-1] == '    ProxyCommand nclient ssh proxy "#@lab.nt"'
    assert not any("%r" in line for line in lines)


@pytest.mark.parametrize("account", ["a,b", "!a", "a!b"])
def test_a_comma_or_a_bang_in_an_account_is_refused(account):
    assert not is_config_account(account)
