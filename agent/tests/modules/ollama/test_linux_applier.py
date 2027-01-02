"""Ollama on Linux: the unit, the account, the data directory, a person's copy.

What these pin: the unit runs ``ollama serve`` as ``neutrino_ollama`` with
``HOME``, ``OLLAMA_HOST``, ``OLLAMA_MODELS`` and ``OLLAMA_NO_CLOUD``, and
``OOMPolicy=continue``, which a person's drop-in never carries; an
apply writes it only when it differs, enables and starts it, restarts it
only on a change, and under ``stopped`` writes it alone; a stop disables it;
an uninstall removes the unit and the program and keeps the data directory;
the account is made as a system account with no login shell in the GPU
groups the machine has, and a data directory another uid owns is handed
over. The settings' variables go into the unit, the default context length
among them, and a change of them restarts it. A person's copy is found by
its unit or its program, a package's by the package database and the
install script's by none; its removal stops its unit, moves its models into
the module's, and removes a package through the package manager, or the
script's unit, program, libraries, account and home, with the module's old
drop-in.
"""

import os
from types import SimpleNamespace

from neutrino_agent.modules.ollama import linux_applier
from neutrino_agent.modules.ollama.config import OllamaConfig
from neutrino_agent.modules.ollama.linux_applier import (
    OllamaLinuxApplier,
    render_unit,
)


class Result:
    def __init__(self, exit_code=0, stdout=""):
        self.exit_code = exit_code
        self.stdout = stdout
        self.stderr = ""

    @property
    def is_success(self):
        return self.exit_code == 0


class FakeSystem:
    """The commands an applier runs, answered from a table of states."""

    def __init__(self):
        self.commands: list = []
        self.units = {}
        self.missing = set()

    def run(self, command, *, is_checked=True, **kwargs):
        self.commands.append(list(command))
        if command[:2] == ["systemctl", "is-active"]:
            return Result(0, self.units.get(command[2], "inactive") + "\n")
        if command[:2] == ["systemctl", "is-enabled"]:
            return Result(0, "enabled\n" if command[2] in self.units else "disabled\n")
        if command[0] == "id":
            return Result(1 if command[1] in self.missing else 0)
        if command[:2] == ["getent", "group"]:
            return Result(0 if command[2] == "render" else 2)
        return Result(0)


class PackagePlatform:
    """The platform's package manager, recording each removal."""

    def __init__(self):
        self.removed: list = []

    def remove_system_packages(self, names):
        self.removed.append(list(names))
        return ""


def _applier(tmp_path, system, monkeypatch, *, packages=None, platform=None):
    monkeypatch.setattr(
        linux_applier,
        "unit_state",
        lambda unit: system.units.get(unit, "inactive"),
    )
    systemd = tmp_path / "systemd"
    systemd.mkdir()
    owned = dict(packages or {})
    applier = OllamaLinuxApplier(
        state_dir=str(tmp_path / "state"),
        platform=platform,
        run_command=system.run,
        systemd_dir=str(systemd),
        person_unit_paths=(str(tmp_path / "etc" / "ollama.service"),),
        person_programs=(str(tmp_path / "bin" / "ollama"),),
        person_libraries=str(tmp_path / "lib" / "ollama"),
        package_reader=lambda path, run: owned.get(path, ("", "")),
    )
    monkeypatch.setattr(applier, "_prepare_data", lambda account: None)
    return applier


def test_the_unit_runs_ollama_serve_with_the_module_s_environment(tmp_path):
    text = render_unit(
        "/var/lib/neutrino/agent/ollama/ollama/bin/ollama", "/data", 11434
    )
    assert "User=neutrino_ollama\n" in text
    assert "ExecStart=/var/lib/neutrino/agent/ollama/ollama/bin/ollama serve\n" in text
    assert "Environment=HOME=/data\n" in text
    assert "Environment=OLLAMA_HOST=127.0.0.1:11434\n" in text
    assert "Environment=OLLAMA_MODELS=/data/models\n" in text
    assert "Environment=OLLAMA_NO_CLOUD=1\n" in text
    assert "Restart=always\n" in text
    assert "OOMPolicy=continue\n" in text
    assert "WantedBy=multi-user.target\n" in text


def test_an_apply_writes_the_unit_starts_it_and_restarts_only_on_a_change(
    tmp_path, monkeypatch
):
    system = FakeSystem()
    applier = _applier(tmp_path, system, monkeypatch)
    assert applier.apply(port=11434, is_started=False) == "written"
    assert [
        "systemctl",
        "enable",
        "--now",
        "neutrino_ollama.service",
    ] not in system.commands
    assert applier.apply(port=11434, is_started=True) == "started"
    assert system.commands[-1] == [
        "systemctl",
        "enable",
        "--now",
        "neutrino_ollama.service",
    ]
    system.units["neutrino_ollama.service"] = "active"
    system.commands.clear()
    assert applier.apply(port=11434, is_started=True) == "unchanged"
    assert system.commands == []
    (tmp_path / "systemd" / "neutrino_ollama.service").write_text("old")
    assert applier.apply(port=11434, is_started=True) == "restarted"
    assert system.commands[-1] == ["systemctl", "restart", "neutrino_ollama.service"]


def test_a_stop_disables_and_an_uninstall_keeps_the_data(tmp_path, monkeypatch):
    system = FakeSystem()
    applier = _applier(tmp_path, system, monkeypatch)
    applier.apply(port=11434, is_started=True)
    applier.stop()
    assert system.commands[-1] == [
        "systemctl",
        "disable",
        "--now",
        "neutrino_ollama.service",
    ]
    data = tmp_path / "state" / "ollama_data" / "models"
    data.mkdir(parents=True)
    os.makedirs(os.path.dirname(applier.program_path))
    open(applier.program_path, "w").close()
    applier.uninstall()
    assert not (tmp_path / "systemd" / "neutrino_ollama.service").exists()
    assert not os.path.exists(applier.module_dir)
    assert data.is_dir()


def test_the_account_is_a_system_account_in_the_gpu_groups(tmp_path, monkeypatch):
    system = FakeSystem()
    system.missing.add("neutrino_ollama")
    applier = _applier(tmp_path, system, monkeypatch)
    me = SimpleNamespace(pw_uid=os.getuid(), pw_gid=os.getgid())
    monkeypatch.setattr(linux_applier, "pwd", SimpleNamespace(getpwnam=lambda name: me))
    assert applier.ensure_account() is False
    made = [command for command in system.commands if command[0] == "useradd"][0]
    assert made[:4] == ["useradd", "--system", "--no-create-home", "--home-dir"]
    assert made[4] == applier.data_dir
    assert "neutrino ollama" in made and made[-1] == "neutrino_ollama"
    assert ["usermod", "-a", "-G", "render", "neutrino_ollama"] in system.commands


def test_a_data_directory_another_uid_owns_is_handed_over(tmp_path, monkeypatch):
    system = FakeSystem()
    applier = _applier(tmp_path, system, monkeypatch)
    os.makedirs(applier.data_dir)
    other = SimpleNamespace(pw_uid=os.getuid() + 1, pw_gid=os.getgid())
    monkeypatch.setattr(
        linux_applier, "pwd", SimpleNamespace(getpwnam=lambda name: other)
    )
    given = []
    monkeypatch.setattr(
        linux_applier,
        "give_tree",
        lambda path, uid, gid: given.append((path, uid, gid)) or [],
    )
    assert applier.ensure_account() is True
    assert given == [(applier.data_dir, os.getuid() + 1, os.getgid())]


def test_the_settings_variables_go_into_the_unit_and_restart_it(tmp_path, monkeypatch):
    text = render_unit(
        "/p/ollama",
        "/data",
        11434,
        environment={"OLLAMA_KEEP_ALIVE": "-1", "CUDA_VISIBLE_DEVICES": "0,2"},
    )
    assert "Environment=OLLAMA_KEEP_ALIVE=-1\n" in text
    assert "Environment=CUDA_VISIBLE_DEVICES=0,2\n" in text
    system = FakeSystem()
    applier = _applier(tmp_path, system, monkeypatch)
    applier.apply(port=11434, environment={"OLLAMA_KEEP_ALIVE": "30m"}, is_started=True)
    system.units["neutrino_ollama.service"] = "active"
    assert (
        applier.apply(port=11434, environment={"OLLAMA_KEEP_ALIVE": "30m"})
        == "unchanged"
    )
    assert (
        applier.apply(port=11434, environment={"OLLAMA_KEEP_ALIVE": "5m"})
        == "restarted"
    )
    unit = (tmp_path / "systemd" / "neutrino_ollama.service").read_text()
    assert "Environment=OLLAMA_KEEP_ALIVE=5m\n" in unit


def test_the_default_context_length_reaches_the_unit():
    environment = OllamaConfig.from_dict({}).environment("linux")
    text = render_unit("/p/ollama", "/data", 11436, environment=environment)
    assert "Environment=OLLAMA_HOST=127.0.0.1:11436\n" in text
    assert "Environment=OLLAMA_CONTEXT_LENGTH=65536\n" in text
    assert "Environment=OLLAMA_KEEP_ALIVE=30m\n" in text
    assert "OLLAMA_NUM_PARALLEL" not in text


def test_two_answers_at_once_restart_the_server_and_one_leaves_the_unit(
    tmp_path, monkeypatch
):
    system = FakeSystem()
    applier = _applier(tmp_path, system, monkeypatch)
    applier.apply(
        port=11434, environment=OllamaConfig.from_dict({}).environment("linux")
    )
    system.units["neutrino_ollama.service"] = "active"
    answers = [
        OllamaConfig.from_dict({"answers": count}).environment("linux")
        for count in (1, 2)
    ]
    assert applier.apply(port=11434, environment=answers[0]) == "unchanged"
    assert applier.apply(port=11434, environment=answers[1]) == "restarted"
    unit = (tmp_path / "systemd" / "neutrino_ollama.service").read_text()
    assert "Environment=OLLAMA_NUM_PARALLEL=2\n" in unit


def _place(path, text="x"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as stream:
        stream.write(text)


def test_no_copy_of_the_person_s_is_none(tmp_path, monkeypatch):
    applier = _applier(tmp_path, FakeSystem(), monkeypatch)
    assert applier.person_copy() == {}


def test_the_install_script_s_copy_is_found_by_its_unit_and_its_program(
    tmp_path, monkeypatch
):
    applier = _applier(tmp_path, FakeSystem(), monkeypatch)
    _place(str(tmp_path / "bin" / "ollama"))
    _place(str(tmp_path / "etc" / "ollama.service"))

    copy = applier.person_copy()

    assert copy == {
        "program": str(tmp_path / "bin" / "ollama"),
        "unit": str(tmp_path / "etc" / "ollama.service"),
        "package": "",
        "version": "",
    }
    assert applier.copy_source(copy) == "script"


def test_a_package_s_copy_names_the_package_and_its_version(tmp_path, monkeypatch):
    program = str(tmp_path / "bin" / "ollama")
    applier = _applier(
        tmp_path, FakeSystem(), monkeypatch, packages={program: ("ollama", "0.5.7")}
    )
    _place(program)

    copy = applier.person_copy()

    assert (copy["package"], copy["version"]) == ("ollama", "0.5.7")
    assert applier.copy_source(copy) == "package"


def test_the_package_database_is_read_again_only_once_the_file_changes(
    tmp_path, monkeypatch
):
    program = str(tmp_path / "bin" / "ollama")
    reads: list = []
    applier = _applier(tmp_path, FakeSystem(), monkeypatch)
    applier._package_of = lambda path, run: reads.append(path) or ("", "")
    _place(program)

    applier.person_copy()
    applier.person_copy()
    assert reads == [program]
    _place(program, "longer program")
    applier.person_copy()
    assert reads == [program, program]


def test_the_script_s_copy_goes_with_its_files_account_and_home_its_models_moved(
    tmp_path, monkeypatch
):
    system = FakeSystem()
    applier = _applier(tmp_path, system, monkeypatch)
    home = tmp_path / "usr_share_ollama"
    _place(str(home / ".ollama" / "models" / "blobs" / "sha256-a"), "model")
    _place(str(home / ".ollama" / "id_ed25519"), "key")
    _place(str(tmp_path / "bin" / "ollama"))
    _place(str(tmp_path / "etc" / "ollama.service"))
    _place(str(tmp_path / "lib" / "ollama" / "libggml.so"))
    _place(str(tmp_path / "systemd" / "ollama.service.d" / "neutrino.conf"))
    monkeypatch.setattr(applier, "_person_home", lambda: str(home))
    monkeypatch.setattr(applier, "_data_owner", lambda: None)
    lines: list = []

    applier.remove_person_copy(applier.person_copy(), log=lines.append)

    moved = tmp_path / "state" / "ollama_data" / "models" / "blobs" / "sha256-a"
    assert moved.read_text() == "model"
    for gone in ("bin/ollama", "etc/ollama.service", "lib/ollama", "usr_share_ollama"):
        assert not (tmp_path / gone).exists(), gone
    assert not (tmp_path / "systemd" / "ollama.service.d").exists()
    assert ["systemctl", "disable", "--now", "ollama.service"] in system.commands
    assert ["userdel", "ollama"] in system.commands
    assert ["groupdel", "ollama"] in system.commands
    assert applier.person_copy() == {}


def test_a_package_s_copy_goes_through_the_package_manager(tmp_path, monkeypatch):
    program = str(tmp_path / "bin" / "ollama")
    platform = PackagePlatform()
    system = FakeSystem()
    applier = _applier(
        tmp_path,
        system,
        monkeypatch,
        packages={program: ("ollama", "0.5.7")},
        platform=platform,
    )
    _place(program)
    monkeypatch.setattr(applier, "_person_home", lambda: "")

    applier.remove_person_copy(applier.person_copy(), log=lambda line: None)

    assert platform.removed == [["ollama"]]
    assert os.path.exists(program)
    assert ["userdel", "ollama"] not in system.commands


def test_the_unit_s_own_models_folder_is_the_one_moved(tmp_path, monkeypatch):
    system = FakeSystem()
    models = tmp_path / "big" / "models"
    _place(str(models / "manifests" / "m"), "manifest")
    real = system.run

    def run(command, **kwargs):
        if command[:2] == ["systemctl", "show"]:
            return Result(0, f"Environment=HOME=/x OLLAMA_MODELS={models}\n")
        return real(command, **kwargs)

    system.run = run
    applier = _applier(tmp_path, system, monkeypatch)
    _place(str(tmp_path / "etc" / "ollama.service"))
    monkeypatch.setattr(applier, "_person_home", lambda: "")
    monkeypatch.setattr(applier, "_data_owner", lambda: None)

    applier.remove_person_copy(applier.person_copy(), log=lambda line: None)

    moved = tmp_path / "state" / "ollama_data" / "models" / "manifests" / "m"
    assert moved.read_text() == "manifest"
    assert not models.exists()
