"""``nclient ssh``: list, open, config and proxy against a scripted client.

A machine's host is the machine part of its apps' local names, ``.nt``
after it in ssh's eyes, and ``<machine>.<hub>`` where two hubs hold a
machine of one slug; its accounts come in the hub's order, the default
first, each with its entry's local address and its key file's path. ``open`` runs the system's ssh with ``-F`` the client's file;
``config install`` and ``uninstall`` are the Settings switch; ``proxy``
carries stdin up and the stream down, exits 0 when it ends and 1 for a
refusal, and writes nothing but the stream to stdout. ``jump`` lists the
jump hosts, adds one through a machine named as ``list`` names it, changes
only what it is given and removes one, each through the page's routes.
"""

import io

import pytest

from neutrino_client.cli import names, ssh, wording

CONFIG = {"path": "/home/alice/.ssh/neutrino_config", "text": "Host lab-gpu.nt\n"}


@pytest.fixture
def config(running):
    running.answers["/api/ssh/config"] = lambda body: (200, dict(CONFIG))
    return running


def test_list_prints_each_machine_and_its_accounts_default_first(running, capsys):
    assert ssh.main_list() == 0
    assert capsys.readouterr().out.strip() == (
        "lab-gpu  iris 127.0.0.1:27001 /home/alice/.ssh/neutrino/lab-gpu_iris"
        "  lab 127.0.0.1:27002 /home/alice/.ssh/neutrino/lab-gpu_lab"
    )


def test_list_prints_an_account_with_no_number_and_its_key_file(running, capsys):
    running.state["services"][3]["local_port"] = None

    assert ssh.main_list() == 0
    assert capsys.readouterr().out.strip() == (
        "lab-gpu  iris 127.0.0.1:27001 /home/alice/.ssh/neutrino/lab-gpu_iris"
        "  lab /home/alice/.ssh/neutrino/lab-gpu_lab"
    )


def test_list_quotes_a_key_file_path_holding_a_space(running, capsys):
    running.state["home"] = "/home/alice smith"

    assert ssh.main_list() == 0
    assert capsys.readouterr().out.strip() == (
        'lab-gpu  iris 127.0.0.1:27001 "/home/alice smith/.ssh/neutrino/lab-gpu_iris"'
        '  lab 127.0.0.1:27002 "/home/alice smith/.ssh/neutrino/lab-gpu_lab"'
    )


def test_two_hubs_holding_one_machine_slug_name_each_by_its_hub(running):
    running.state["apps"].append(
        {
            "hub_id": "h2",
            "id": "ssh_server_d8",
            "title": "SSH",
            "device_id": "d8",
            "device_name": "lab-gpu",
            "local_name": "ssh.lab-gpu.localhost",
        }
    )
    running.state["services"].append(
        {
            "hub_id": "h2",
            "id": "ssh_server_d8_ci",
            "type": "ssh",
            "app_id": "ssh_server_d8",
            "name": "ci",
            "device_id": "d8",
            "device_name": "lab-gpu",
            "payload": {"account": "ci"},
        }
    )

    hosts = [row["host"] for row in names.ssh_hosts(running.state)]

    assert hosts == ["lab-gpu.home", "lab-gpu.office"]


def test_open_runs_ssh_against_the_clients_file(config):
    ran = []

    assert ssh.main_open("lab-gpu", [], run=lambda argv: ran.append(argv) or 0) == 0
    assert ran[0][1:] == [
        "-F",
        CONFIG["path"],
        "iris@lab-gpu.nt",
    ]


def test_open_with_a_command_runs_it_and_returns_its_code(config):
    ran = []

    status = ssh.main_open(
        "lab@lab-gpu.nt", ["nvidia-smi", "-L"], run=lambda argv: ran.append(argv) or 4
    )

    assert status == 4
    assert ran[0][-3:] == ["lab@lab-gpu.nt", "nvidia-smi", "-L"]


def test_an_account_the_machine_does_not_enable_prints_its_accounts(config, capsys):
    assert ssh.main_open("root@lab-gpu", [], run=_never) == 1
    assert capsys.readouterr().err.strip() == (
        "no account named root; there are: iris, lab"
    )


def test_a_machine_with_no_ssh_prints_the_ones_there_are(config, capsys):
    assert ssh.main_open("build", [], run=_never) == 1
    assert capsys.readouterr().err.strip() == (
        "no machine named build; there are: lab-gpu"
    )


def test_config_show_prints_the_path_and_the_text(config, capsys):
    assert ssh.main_config_show() == 0
    assert capsys.readouterr().out == CONFIG["path"] + "\n" + CONFIG["text"]


def test_config_show_of_a_file_not_written_says_so(running, capsys):
    running.answers["/api/ssh/config"] = lambda body: (
        200,
        {"path": CONFIG["path"], "text": ""},
    )

    assert ssh.main_config_show() == 0
    assert "is not written yet" in capsys.readouterr().out


@pytest.mark.parametrize("is_installed", [True, False])
def test_config_install_and_uninstall_are_the_settings_switch(running, is_installed):
    assert ssh.main_config_install(is_installed=is_installed) == 0
    assert running.posts("/api/settings/set") == [
        {"is_ssh_include_enabled": is_installed}
    ]


def test_proxy_carries_stdin_up_and_the_stream_down(running):
    running.output = [b"SSH-2.0-neutrino\r\n", b"rest"]
    out = io.BytesIO()

    status = ssh.main_proxy(
        "lab@lab-gpu.nt", stdin=io.BytesIO(b"SSH-2.0-OpenSSH\r\n"), stdout=out
    )

    assert status == 0
    assert out.getvalue() == b"SSH-2.0-neutrino\r\nrest"
    assert running.requests[1] == (
        "UPGRADE",
        "/api/ssh/proxy",
        {"hub_id": "h1", "entry_id": "ssh_server_d1_lab"},
    )
    assert b"".join(running.kept["/api/ssh/proxy"].sent) == b"SSH-2.0-OpenSSH\r\n"


def test_proxy_with_no_account_takes_the_first(running):
    assert ssh.main_proxy("lab-gpu", stdin=io.BytesIO(), stdout=io.BytesIO()) == 0
    assert running.requests[1][2]["entry_id"] == "ssh_server_d1_iris"


def test_proxy_refused_at_the_open_is_exit_1_on_stderr_alone(running, capsys):
    running.upgrades["/api/ssh/proxy"] = (
        403,
        {"code": "permission_denied", "params": {"kind": "ssh"}},
    )
    out = io.BytesIO()

    assert ssh.main_proxy("lab-gpu", stdin=io.BytesIO(), stdout=out) == 1
    assert out.getvalue() == b""
    assert capsys.readouterr().err.strip() == (
        "the hub gives this client no ssh permission"
    )


def test_proxy_whose_stream_the_hub_closed_with_a_code_is_exit_1(running, capsys):
    running.result = {"code": "agent_offline", "params": {"device": "d1"}}

    assert ssh.main_proxy("lab-gpu", stdin=io.BytesIO(), stdout=io.BytesIO()) == 1
    assert capsys.readouterr().err.strip() == "lab-gpu is offline"


def test_proxy_with_no_running_client_is_exit_1(running, capsys):
    running.is_running = False

    assert ssh.main_proxy("lab-gpu", stdin=io.BytesIO(), stdout=io.BytesIO()) == 1
    assert capsys.readouterr().err.strip() == wording.word_code("client_not_running")


@pytest.mark.parametrize(
    "call",
    [
        lambda: ssh.main_list(),
        lambda: ssh.main_open("lab-gpu", [], run=_never),
        lambda: ssh.main_config_show(),
        lambda: ssh.main_config_install(is_installed=True),
    ],
)
def test_no_running_client_is_client_not_running(running, capsys, call):
    running.is_running = False

    assert call() == 1
    assert capsys.readouterr().err.strip() == wording.word_code("client_not_running")


def _never(argv):
    raise AssertionError("ssh ran")


GPU1 = {
    "name": "gpu1",
    "host": "gpu1.example.edu",
    "port": 22,
    "account": "alice",
    "key_file": "",
    "via_hub_id": "h1",
    "via_device_id": "d1",
}


def test_jump_list_prints_each_jump_host_and_its_machine(running, capsys):
    running.state["ssh_jump_hosts"] = [
        GPU1,
        dict(GPU1, name="old", account="", via_device_id="d9"),
    ]

    assert ssh.main_jump_list() == 0
    assert capsys.readouterr().out.splitlines() == [
        "gpu1  alice@gpu1.example.edu:22  lab-gpu.nt",
        "old   gpu1.example.edu:22        its machine is gone",
    ]


def test_jump_add_names_the_machine_by_its_host_and_leaves_out_no_account(running):
    assert ssh.main_jump_add("gpu1", "gpu1.example.edu", via="lab-gpu.nt") == 0
    assert running.posts("/api/ssh/jump/set") == [dict(GPU1, account="", original="")]


def test_jump_edit_changes_only_what_it_is_given(running):
    running.state["ssh_jump_hosts"] = [GPU1]

    assert ssh.main_jump_edit("gpu1", {"port": 2222, "account": "", "via": None}) == 0
    assert running.posts("/api/ssh/jump/set") == [
        dict(GPU1, port=2222, account="", original="gpu1")
    ]


def test_jump_edit_of_a_name_no_jump_host_has_is_refused(running, capsys):
    assert ssh.main_jump_edit("gpu9", {"port": 2222}) == 1
    assert "no jump host is named gpu9" in capsys.readouterr().err


def test_jump_add_through_a_machine_with_no_ssh_lists_the_ones_there_are(
    running, capsys
):
    assert ssh.main_jump_add("gpu1", "gpu1.example.edu", via="nas") == 1
    assert running.posts("/api/ssh/jump/set") == []
    assert "lab-gpu" in capsys.readouterr().err


def test_jump_remove_posts_the_name(running):
    assert ssh.main_jump_remove("gpu1") == 0
    assert running.posts("/api/ssh/jump/remove") == [{"name": "gpu1"}]


JUPYTER = {
    "name": "jupyter",
    "local_port": 8888,
    "target_host": "127.0.0.1",
    "target_port": 8888,
    "via_kind": "machine",
    "via_hub_id": "h1",
    "via_device_id": "d1",
    "via_account": "iris",
    "via_jump": "",
    "is_autostart": False,
}


def test_forward_list_prints_each_forward_its_way_and_its_state(running, capsys):
    running.state["ssh_jump_hosts"] = [GPU1]
    running.state["ssh_forwards"] = [
        dict(JUPYTER, state="running", code="", params={}),
        dict(
            JUPYTER,
            name="pg",
            local_port=5432,
            target_port=5432,
            state="failing",
            code="ssh_forward_port_in_use",
            params={"port": 5432},
        ),
        dict(
            JUPYTER,
            name="web",
            local_port=8080,
            target_host="10.0.0.5",
            target_port=80,
            via_kind="jump",
            via_hub_id="",
            via_device_id="",
            via_account="",
            via_jump="gpu1",
            state="stopped",
            code="",
            params={},
        ),
        dict(JUPYTER, name="old", via_jump="gone", via_kind="jump", state="stopped"),
    ]

    assert ssh.main_forward_list() == 0
    assert capsys.readouterr().out.splitlines() == [
        "jupyter  lab-gpu.nt:8888 -> 127.0.0.1:8888  iris@lab-gpu.nt  running",
        "pg       lab-gpu.nt:5432 -> 127.0.0.1:5432  iris@lab-gpu.nt  local port 5432 is in use",
        "web      10.0.0.5:80 -> 127.0.0.1:8080      gpu1             stopped",
        "old      127.0.0.1:8888 -> 127.0.0.1:8888   gone             the jump host gone is gone",
    ]


def test_forward_add_names_a_machine_with_its_default_account(running):
    assert ssh.main_forward_add("jupyter", 8888, 8888, via="lab-gpu") == 0
    assert running.posts("/api/ssh/forward/set") == [dict(JUPYTER, original="")]


def test_forward_add_takes_a_jump_host_by_its_name_first(running):
    running.state["ssh_jump_hosts"] = [GPU1]

    assert (
        ssh.main_forward_add(
            "web", 8080, 80, via="gpu1", host="10.0.0.5", is_autostart=True
        )
        == 0
    )
    assert running.posts("/api/ssh/forward/set") == [
        dict(
            JUPYTER,
            name="web",
            local_port=8080,
            target_host="10.0.0.5",
            target_port=80,
            via_kind="jump",
            via_hub_id="",
            via_device_id="",
            via_account="",
            via_jump="gpu1",
            is_autostart=True,
            original="",
        )
    ]


def test_forward_edit_changes_only_what_it_is_given(running):
    running.state["ssh_forwards"] = [dict(JUPYTER, state="stopped")]

    assert (
        ssh.main_forward_edit(
            "jupyter", {"local_port": 8889, "account": "lab", "name": None}
        )
        == 0
    )
    assert running.posts("/api/ssh/forward/set") == [
        dict(JUPYTER, local_port=8889, via_account="lab", original="jupyter")
    ]


def test_forward_edit_naming_nothing_or_no_forward_is_refused(running, capsys):
    assert ssh.main_forward_edit("jupyter", {"local_port": None}) == 1
    assert ssh.main_forward_edit("gpu9", {"local_port": 9000}) == 1
    err = capsys.readouterr().err
    assert "name at least one of" in err
    assert "no port forward is named gpu9" in err


@pytest.mark.parametrize("verb", ["start", "stop", "remove"])
def test_forward_presses_post_the_name(running, verb):
    assert ssh.main_forward_press(verb, "jupyter") == 0
    assert running.posts(f"/api/ssh/forward/{verb}") == [{"name": "jupyter"}]


def test_forward_start_of_one_whose_way_is_gone_is_refused(running, capsys):
    running.answers["/api/ssh/forward/start"] = lambda body: (
        400,
        {"code": "ssh_forward_via_gone", "params": {}},
    )

    assert ssh.main_forward_press("start", "jupyter") == 1
    assert "the machine it goes through is gone" in capsys.readouterr().err
