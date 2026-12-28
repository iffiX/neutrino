"""A module's own local account on Windows, with the PowerShell host, the policy and the logon faked.

What these pin: a missing account is made with a new password, written to
its file first and the file left to SYSTEM and the administrators; it is
granted the batch logon right and denied the console, RDP and the network;
each setting read back, a disabled, shown, expiring, changeable or grouped
account and a missing right refused ``user_create_failed``; an account
whose kept password checks keeps it, and one whose kept password Windows
refuses, or with none kept, takes a new one; an account of the name that is
not the agent's is refused and never written; the removal takes the rights,
tries the profile again while it stays, and deletes the password file once
the account is gone; a profile Windows keeps loaded past the last try is
left to a task of SYSTEM's at the next start, the account and the password
file gone; an account that is not the agent's is never removed.
"""

import os
from types import SimpleNamespace

import pytest

from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.platforms.windows_service_account import (
    WindowsServiceAccount,
    make_password,
)

SID = "S-1-5-21-11-22-33-1008"
RIGHTS = {
    "SeBatchLogonRight",
    "SeDenyInteractiveLogonRight",
    "SeDenyRemoteInteractiveLogonRight",
    "SeDenyNetworkLogonRight",
}


class FakeHost:
    """The machine's local accounts, as the PowerShell host reads and writes them."""

    def __init__(self, account=None, *, profile_stays=0):
        self.account = account
        self.calls: list = []
        self.profile_stays = profile_stays
        self.groups_kept = False

    def call(self, op, request):
        self.calls.append((op, dict(request)))
        if op == "service_account_read":
            if self.account is None:
                return {"is_present": False}
            return {"is_present": True, **self.account}
        if op == "service_account_write":
            held = self.account or {
                "sid": SID,
                "is_enabled": False,
                "groups": ["S-1-5-32-545"],
            }
            held.update(
                {
                    "full_name": request["full_name"],
                    "description": request["description"],
                    "is_enabled": True,
                    "is_password_expiring": False,
                    "can_change_password": False,
                    "is_hidden": True,
                }
            )
            if not self.groups_kept:
                held["groups"] = []
            if request["password"]:
                held["password"] = request["password"]
            self.account = held
            return {}
        if op == "service_account_remove":
            if self.profile_stays:
                self.profile_stays -= 1
                if request["is_deferred"]:
                    self.account = None
                return {"is_profile_left": True, "detail": "in use"}
            self.account = None
            return {"is_profile_left": False, "detail": ""}
        raise AssertionError(op)


class FakeRights:
    def __init__(self, *, is_refused=False):
        self.held: dict = {}
        self.calls: list = []
        self.is_refused = is_refused

    def add(self, sid, names):
        self.calls.append(("add", sid, tuple(names)))
        if not self.is_refused:
            self.held.setdefault(sid, set()).update(names)

    def read(self, sid):
        return set(self.held.get(sid, set()))

    def remove_all(self, sid):
        self.calls.append(("remove_all", sid))
        self.held.pop(sid, None)


class Commands:
    def __init__(self):
        self.commands: list = []

    def run(self, argv, *, is_checked=True):
        self.commands.append(list(argv))
        return SimpleNamespace(exit_code=0)


def make(tmp_path, host, rights=None, commands=None):
    passwords = iter(["first-password", "second-password"])

    def check(account, password):
        held = host.account or {}
        if held.get("password") != password:
            raise ModuleApplyError("credential_invalid", {"account": account})

    return WindowsServiceAccount(
        name="neutrino_comfyui",
        full_name="Neutrino ComfyUI",
        state_dir=str(tmp_path),
        powershell=host,
        rights=rights if rights is not None else FakeRights(),
        check=check,
        password_maker=lambda: next(passwords),
        run_command=(commands or Commands()).run,
        sleep=lambda seconds: None,
        join=os.path.join,
    )


def password_file(tmp_path):
    return tmp_path / "service_accounts" / "neutrino_comfyui.password"


def test_a_new_password_is_long_and_meets_the_complexity_rule():
    password = make_password()
    assert len(password) >= 32
    assert any(c.isupper() for c in password) and any(c.islower() for c in password)
    assert any(c.isdigit() for c in password)
    assert make_password() != password


def test_a_missing_account_is_made_hidden_with_its_rights_and_a_kept_password(
    tmp_path,
):
    host = FakeHost()
    rights = FakeRights()
    commands = Commands()
    account = make(tmp_path, host, rights, commands)

    assert account.ensure() is True

    write = [request for op, request in host.calls if op == "service_account_write"][0]
    assert write["account"] == "neutrino_comfyui"
    assert write["full_name"] == "Neutrino ComfyUI"
    assert write["password"] == "first-password"
    assert password_file(tmp_path).read_text() == "first-password"
    assert account.password() == "first-password"
    sealed = commands.commands[0]
    assert sealed[0] == "icacls.exe" and "/inheritance:r" in sealed
    assert sealed[sealed.index("/grant:r") + 1 :] == [
        "*S-1-5-18:F",
        "*S-1-5-32-544:F",
    ]
    assert rights.read(SID) == RIGHTS
    assert host.account["groups"] == []


def test_an_account_whose_kept_password_checks_keeps_it(tmp_path):
    host = FakeHost()
    make(tmp_path, host).ensure()
    host.calls.clear()

    assert make(tmp_path, host).ensure() is False

    write = [request for op, request in host.calls if op == "service_account_write"][0]
    assert write["password"] == ""
    assert password_file(tmp_path).read_text() == "first-password"


def test_a_refused_or_lost_password_is_replaced(tmp_path):
    host = FakeHost()
    make(tmp_path, host).ensure()
    host.account["password"] = "changed-by-hand"
    make(tmp_path, host).ensure()
    assert host.account["password"] == "first-password"
    assert password_file(tmp_path).read_text() == "first-password"

    password_file(tmp_path).unlink()
    account = make(tmp_path, host)
    with pytest.raises(OSError):
        account.password()
    account.ensure()
    assert host.account["password"] == password_file(tmp_path).read_text()


def test_an_account_of_the_name_that_is_not_the_agent_s_is_refused(tmp_path):
    host = FakeHost(
        {"sid": SID, "description": "neutrino:", "groups": [], "password": "x"}
    )
    with pytest.raises(ModuleApplyError) as raised:
        make(tmp_path, host).ensure()

    assert raised.value.code == "user_create_failed"
    assert [op for op, _request in host.calls] == ["service_account_read"]
    assert not password_file(tmp_path).exists()


@pytest.mark.parametrize(
    "field, value, words",
    [
        ("is_hidden", False, "the sign-in screen shows it"),
        ("is_enabled", False, "it is disabled"),
        ("is_password_expiring", True, "its password expires"),
        ("can_change_password", True, "it can change its password"),
    ],
)
def test_a_setting_that_does_not_read_back_is_refused(tmp_path, field, value, words):
    host = FakeHost()
    original = host.call

    def call(op, request):
        answer = original(op, request)
        if op == "service_account_write":
            host.account[field] = value
        return answer

    host.call = call
    with pytest.raises(ModuleApplyError) as raised:
        make(tmp_path, host).ensure()
    assert words in raised.value.params["detail"]


def test_an_account_left_in_a_group_or_without_its_rights_is_refused(tmp_path):
    host = FakeHost()
    host.groups_kept = True
    with pytest.raises(ModuleApplyError) as raised:
        make(tmp_path, host).ensure()
    assert "S-1-5-32-545" in raised.value.params["detail"]

    with pytest.raises(ModuleApplyError) as raised:
        make(tmp_path / "x", FakeHost(), FakeRights(is_refused=True)).ensure()
    assert "SeDenyNetworkLogonRight" in raised.value.params["detail"]


def test_the_removal_takes_the_rights_the_profile_the_account_and_the_password(
    tmp_path,
):
    host = FakeHost()
    rights = FakeRights()
    make(tmp_path, host, rights).ensure()
    host.profile_stays = 2

    assert make(tmp_path, host, rights).remove() is False

    removals = [request for op, request in host.calls if op == "service_account_remove"]
    assert [request["is_deferred"] for request in removals] == [False, False, True]
    assert {request["sid"] for request in removals} == {SID}
    assert ("remove_all", SID) in rights.calls
    assert host.account is None
    assert not password_file(tmp_path).exists()
    make(tmp_path, host, rights).remove()


def test_a_profile_windows_keeps_loaded_is_left_to_a_task_at_the_next_start(
    tmp_path,
):
    host = FakeHost()
    make(tmp_path, host).ensure()
    host.profile_stays = 100

    assert make(tmp_path, host).remove() is True

    last = [request for op, request in host.calls if op == "service_account_remove"][-1]
    assert last["is_deferred"] is True
    assert last["task_prefix"] == "neutrino_profile_removal_"
    assert host.account is None
    assert not password_file(tmp_path).exists()


def test_an_account_that_is_not_the_agent_s_is_never_removed(tmp_path):
    host = FakeHost({"sid": SID, "description": "neutrino:", "groups": []})
    rights = FakeRights()
    make(tmp_path, host, rights).remove()
    assert [op for op, _request in host.calls] == ["service_account_read"]
    assert rights.calls == []
