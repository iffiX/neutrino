"""The person's preference store: atomic, 0600, and free of secrets.

What the store keeps is what somebody typed, the language, the theme, the
tool choices, the local port of each forwardable entry and the mount
records, and the one thing it makes itself: the
installation's id, generated on the first read and stable after. Nothing
about a service standing on is in it, a file an older build wrote reads
without the keys it had, and a mount record that names no hub is dropped
on request. Each write takes a temporary name of its own, so many store
objects on one file all finish and a failed write leaves no temporary file.
"""

import json
import os
import threading

import pytest

from neutrino_client.constants import CLIENT_DEFAULT_LANGUAGE, CLIENT_DEFAULT_THEME
import neutrino_client.services.store as store_module
from neutrino_client.services.store import ClientServiceStore

# Store objects writing one file at once, and the writes of each.
STORES_AT_ONCE = 16
STORE_WRITES_EACH = 40
RECORD = {
    "hub_id": "h1",
    "entry_id": "share_media",
    "host": "hub",
    "share": "media",
    "username": "media",
    "path": "/home/alice/nas/media",
}


@pytest.fixture
def store(tmp_path):
    return ClientServiceStore(path=str(tmp_path / "state.json"))


def test_no_language_is_kept_until_one_is_set(store):
    assert store.language() == ""


def test_the_language_round_trips(store, tmp_path):
    store.set_language("zh-CN")

    assert store.language() == "zh-CN"
    assert json.loads((tmp_path / "state.json").read_text())["language"] == "zh-CN"


def test_a_language_the_client_does_not_offer_is_kept_as_the_default(store):
    store.set_language("fr")

    assert store.language() == CLIENT_DEFAULT_LANGUAGE


def test_no_theme_is_kept_until_one_is_set(store):
    assert store.theme() == ""


def test_the_theme_round_trips(store, tmp_path):
    store.set_theme("light")

    assert store.theme() == "light"
    assert json.loads((tmp_path / "state.json").read_text())["theme"] == "light"


def test_a_theme_the_client_does_not_offer_is_kept_as_the_default(store):
    store.set_theme("sepia")

    assert store.theme() == CLIENT_DEFAULT_THEME


def test_the_routes_switch_is_off_until_turned_on_and_round_trips(store, tmp_path):
    assert store.is_overlay_routes_wanted() is False

    store.set_overlay_routes_wanted(True)

    assert store.is_overlay_routes_wanted() is True
    written = json.loads((tmp_path / "state.json").read_text())
    assert written["is_overlay_routes_wanted"] is True


def test_a_routes_switch_already_saved_on_stays_on(tmp_path):
    path = tmp_path / "state.json"
    path.write_text(json.dumps({"is_overlay_routes_wanted": True}))

    assert ClientServiceStore(path=str(path)).is_overlay_routes_wanted() is True


def test_the_0_7_6_routes_key_is_ignored_and_the_switch_starts_off(tmp_path):
    """0.7.6 wrote its default true on every save, so its key says nothing
    the person chose."""
    path = tmp_path / "state.json"
    path.write_text(json.dumps({"is_overlay_routes_accepted": True}))

    assert ClientServiceStore(path=str(path)).is_overlay_routes_wanted() is False


def test_mount_records_round_trip(store):
    store.set_mount("r1", RECORD)

    assert store.mounts() == {"r1": RECORD}

    store.remove_mount("r1")
    assert store.mounts() == {}


def test_a_record_of_this_machine_keeps_its_server_name(store):
    record = dict(RECORD, is_own_machine=True, server="localhost")

    store.set_mount("r1", record)

    assert store.mounts() == {"r1": record}


def test_a_record_keeps_only_the_fields_the_store_holds(store, tmp_path):
    store.set_mount("r1", dict(RECORD, is_enabled=True, is_attached=True))

    assert store.mounts() == {"r1": RECORD}
    assert "is_enabled" not in (tmp_path / "state.json").read_text()


def test_a_file_an_older_build_wrote_is_read_without_its_keys(tmp_path):
    path = tmp_path / "state.json"
    path.write_text(
        json.dumps(
            {
                "ai": {
                    "is_enabled": True,
                    "granted": {"base_url": "http://hub:8080", "model": "m1"},
                    "tool_configs": {"claude": {"default": "m1"}},
                },
                "mounts": {"r1": dict(RECORD, is_enabled=True)},
            }
        )
    )
    store = ClientServiceStore(path=str(path))

    assert store.ai_tool_configs() == {"claude": {"default": "m1"}}
    assert store.mounts() == {"r1": RECORD}

    store.set_ai_tool_configs({"claude": {"default": "m2"}})

    written = json.loads(path.read_text())
    assert written == {
        "machine_id": "",
        "language": "",
        "theme": "",
        "terminal_font_size": 0,
        "is_overlay_routes_wanted": False,
        "ai": {"tool_configs": {"claude": {"default": "m2"}}},
        "local_ports": {},
        "files_addresses": {},
        "ssh_jump_hosts": [],
        "ssh_forwards": [],
        "mounts": {"r1": RECORD},
    }


def test_the_jump_hosts_are_kept_in_order_and_one_of_another_shape_is_dropped(
    tmp_path,
):
    store = ClientServiceStore(path=str(tmp_path / "state.json"))
    jump = {
        "name": "gpu1",
        "host": "gpu1.example.edu",
        "port": 22,
        "account": "",
        "key_file": "",
        "via_hub_id": "h1",
        "via_device_id": "d1",
    }

    store.set_ssh_jump_hosts([jump, dict(jump, name="gpu2"), {"name": "x"}])

    assert store.ssh_jump_hosts() == [jump, dict(jump, name="gpu2")]
    store.set_ssh_jump_hosts([dict(jump, port="22")])
    assert store.ssh_jump_hosts() == []


def test_the_port_forwards_are_kept_in_order_and_one_of_another_shape_is_dropped(
    tmp_path,
):
    store = ClientServiceStore(path=str(tmp_path / "state.json"))
    forward = {
        "name": "jupyter",
        "local_port": 8888,
        "target_host": "127.0.0.1",
        "target_port": 8888,
        "via_kind": "machine",
        "via_hub_id": "h1",
        "via_device_id": "d1",
        "via_account": "alice",
        "via_jump": "",
        "is_autostart": True,
    }

    store.set_ssh_forwards(
        [forward, dict(forward, name="web", local_port=8080), {"name": "x"}]
    )

    assert store.ssh_forwards() == [
        forward,
        dict(forward, name="web", local_port=8080),
    ]
    store.set_ssh_forwards([dict(forward, local_port="8888"), dict(forward, name="")])
    assert store.ssh_forwards() == []


def test_the_local_ports_are_kept_and_one_of_another_shape_is_dropped(tmp_path):
    path = tmp_path / "state.json"
    path.write_text(
        json.dumps(
            {
                "local_ports": {
                    "h1/a": {"setting": "auto", "port": 20000},
                    "h1/b": {"setting": 9000, "port": 9001},
                    "h1/c": "8000",
                }
            }
        )
    )
    store = ClientServiceStore(path=str(path))

    # A record from before UDP entries names no protocol and reads as TCP.
    assert store.local_ports() == {
        "h1/a": {"setting": "auto", "port": 20000, "protocol": "tcp"}
    }
    store.set_local_port("h1/b", 9000, 9000)
    assert ClientServiceStore(path=str(path)).local_ports()["h1/b"] == {
        "setting": 9000,
        "port": 9000,
        "protocol": "tcp",
    }
    store.set_local_port("h1/u", "auto", 53, "udp")
    assert ClientServiceStore(path=str(path)).local_ports()["h1/u"] == {
        "setting": "auto",
        "port": 53,
        "protocol": "udp",
    }
    with pytest.raises(ValueError):
        store.set_local_port("h1/u", "auto", 53, "sctp")
    with pytest.raises(ValueError):
        store.set_local_port("h1/c", 9000, 9001)


def test_a_record_that_names_no_hub_is_read_and_dropped_on_request(store):
    hubless = {key: value for key, value in RECORD.items() if key != "hub_id"}
    store.set_mount("old", hubless)
    store.set_mount("r1", RECORD)

    assert store.mounts() == {"old": hubless, "r1": RECORD}
    assert store.drop_hubless_mounts() == ["old"]

    assert store.mounts() == {"r1": RECORD}
    assert store.drop_hubless_mounts() == []


def test_the_machine_id_is_made_once_and_kept(store, tmp_path):
    made = store.machine_id()

    assert len(made) == 32 and int(made, 16) >= 0
    assert store.machine_id() == made
    assert ClientServiceStore(path=str(tmp_path / "state.json")).machine_id() == made
    assert json.loads((tmp_path / "state.json").read_text())["machine_id"] == made


def test_two_installs_have_two_machine_ids(tmp_path):
    first = ClientServiceStore(path=str(tmp_path / "one.json")).machine_id()
    second = ClientServiceStore(path=str(tmp_path / "two.json")).machine_id()

    assert first != second


def test_a_machine_id_of_another_shape_is_replaced(tmp_path):
    path = tmp_path / "state.json"
    path.write_text(json.dumps({"machine_id": 42}))
    store = ClientServiceStore(path=str(path))

    made = store.machine_id()

    assert len(made) == 32
    assert json.loads(path.read_text())["machine_id"] == made


def test_passwords_never_reach_the_file(store, tmp_path):
    store.set_mount("r1", dict(RECORD, password="s3cret"))  # scan: allow

    text = (tmp_path / "state.json").read_text()
    assert "s3cret" not in text  # scan: allow
    assert "password" not in text
    assert "password" not in store.mounts()["r1"]


def test_the_file_is_written_0600_and_atomically(tmp_path):
    path = tmp_path / "folder" / "state.json"

    ClientServiceStore(path=str(path)).set_mount("r1", RECORD)

    assert oct(path.stat().st_mode & 0o777) == "0o600"
    assert os.listdir(path.parent) == ["state.json"]


def test_an_unreadable_file_reads_as_empty(tmp_path):
    path = tmp_path / "state.json"
    path.write_text("not json")
    store = ClientServiceStore(path=str(path))

    assert store.ai_tool_configs() == {}
    assert store.mounts() == {}

    store.set_mount("r1", RECORD)
    assert store.mounts() == {"r1": RECORD}
    assert isinstance(json.loads(path.read_text()), dict)


def test_tool_configs_survive_the_round_trip(store):
    store.set_ai_tool_configs(
        {"claude": {"default": "m1"}, "codex": {"model_reasoning_effort": "low"}}
    )

    assert store.ai_tool_configs() == {
        "claude": {"default": "m1"},
        "codex": {"model_reasoning_effort": "low"},
    }


def test_no_write_path_serializes_a_secret(store, tmp_path):
    store.set_ai_tool_configs({"claude": {"default": "m1"}, "codex": {"model": "m2"}})
    store.set_mount(
        "r1", dict(RECORD, password="leak-pw", api_key="leak-key")  # scan: allow
    )

    raw = (tmp_path / "state.json").read_bytes()
    assert b"leak-key" not in raw and b"leak-pw" not in raw

    def keys_of(node):
        if isinstance(node, dict):
            for key, value in node.items():
                yield key
                yield from keys_of(value)
        elif isinstance(node, list):
            for value in node:
                yield from keys_of(value)

    forbidden = {"password", "api_key", "key", "token"}
    assert forbidden.isdisjoint(set(keys_of(json.loads(raw.decode()))))


def test_no_terminal_font_size_is_kept_until_one_is_set(store):
    assert store.terminal_font_size() == 0


def test_the_terminal_font_size_round_trips_held_to_its_range(store, tmp_path):
    store.set_terminal_font_size(16)
    assert store.terminal_font_size() == 16

    store.set_terminal_font_size(200)
    assert store.terminal_font_size() == 32
    store.set_terminal_font_size(1)
    assert json.loads((tmp_path / "state.json").read_text())["terminal_font_size"] == 8


def test_the_files_addresses_are_kept_and_one_of_another_shape_is_dropped(tmp_path):
    """A record an earlier client kept names no user and reads with an empty
    one; a user of another type drops the record."""
    path = tmp_path / "state.json"
    path.write_text(
        json.dumps(
            {
                "files_addresses": {
                    "198.19.255.2": {"hub_id": "h1", "machine": "d1"},  # scan: allow
                    "198.19.255.3": {"hub_id": "h1"},  # scan: allow
                    "198.19.255.4": {"hub_id": "", "machine": "d2"},  # scan: allow
                    "198.19.255.5": "d3",  # scan: allow
                    "198.19.255.6": {  # scan: allow
                        "hub_id": "h1",
                        "machine": "d4",
                        "user": 7,
                    },
                    "198.19.255.7": {  # scan: allow
                        "hub_id": "h1",
                        "machine": "d1",
                        "user": "neutrino_bob",
                    },
                }
            }
        )
    )
    store = ClientServiceStore(path=str(path))

    assert store.files_addresses() == {
        "198.19.255.2": {"hub_id": "h1", "machine": "d1", "user": ""},  # scan: allow
        "198.19.255.7": {  # scan: allow
            "hub_id": "h1",
            "machine": "d1",
            "user": "neutrino_bob",
        },
    }

    store.set_files_address("198.19.255.3", "h2", "nas.lan", "nas-user")  # scan: allow
    store.remove_files_addresses(["198.19.255.2", "198.19.255.7"])  # scan: allow

    assert store.files_addresses() == {
        "198.19.255.3": {  # scan: allow
            "hub_id": "h2",
            "machine": "nas.lan",
            "user": "nas-user",
        }
    }
    assert os.stat(path).st_mode & 0o777 == 0o600


def test_a_files_address_names_a_hub_and_a_machine(tmp_path):
    store = ClientServiceStore(path=str(tmp_path / "state.json"))

    with pytest.raises(ValueError):
        store.set_files_address("198.19.255.2", "h1", "", "u")  # scan: allow


def test_a_replace_the_system_refuses_while_the_file_is_held_is_tried_again(
    tmp_path, monkeypatch
):
    """On Windows a replace fails while any handle holds the file open."""
    real = os.replace
    refusals = [PermissionError(5, "Access is denied")] * 3
    monkeypatch.setattr(store_module.time, "sleep", lambda seconds: None)

    def replace(source, target):
        if refusals:
            raise refusals.pop()
        real(source, target)

    monkeypatch.setattr(store_module.os, "replace", replace)
    store = ClientServiceStore(path=str(tmp_path / "state.json"))

    store.set_mount("r1", RECORD)

    assert refusals == []
    assert store.mounts() == {"r1": RECORD}


def test_a_file_held_past_every_try_fails_the_write(tmp_path, monkeypatch):
    monkeypatch.setattr(store_module.time, "sleep", lambda seconds: None)

    def replace(source, target):
        raise PermissionError(5, "Access is denied")

    monkeypatch.setattr(store_module.os, "replace", replace)
    path = tmp_path / "folder" / "state.json"
    store = ClientServiceStore(path=str(path))

    with pytest.raises(PermissionError):
        store.set_mount("r1", RECORD)

    assert os.listdir(path.parent) == []


def test_each_write_takes_a_temporary_name_of_its_own(tmp_path, monkeypatch):
    path = str(tmp_path / "state.json")
    names = []
    real_replace = store_module.os.replace

    def replace(source, target):
        names.append(source)
        real_replace(source, target)

    monkeypatch.setattr(store_module.os, "replace", replace)

    ClientServiceStore(path=path).set_language("en")
    ClientServiceStore(path=path).set_language("zh-CN")

    assert len(set(names)) == 2


def test_many_stores_on_one_file_all_finish_and_leave_no_temporary_file(tmp_path):
    folder = tmp_path / "many"
    path = folder / "state.json"
    failures = []

    def write(number: int) -> None:
        store = ClientServiceStore(path=str(path))
        for count in range(STORE_WRITES_EACH):
            try:
                store.set_ai_tool_configs({"claude": {"default": f"{number}_{count}"}})
            except OSError as error:
                failures.append(error)

    writers = [
        threading.Thread(target=write, args=(number,))
        for number in range(STORES_AT_ONCE)
    ]
    for writer in writers:
        writer.start()
    for writer in writers:
        writer.join(timeout=60)

    assert failures == []
    assert sorted(os.listdir(folder)) == ["state.json"]
    assert "claude" in json.loads(path.read_text())["ai"]["tool_configs"]


def test_a_read_waits_for_a_write_in_progress(tmp_path):
    """No read of the resident holds the file open while a write replaces it."""
    store = ClientServiceStore(path=str(tmp_path / "state.json"))
    store.set_mount("r1", RECORD)
    read = threading.Event()
    seen = []

    def reader():
        seen.append(store.mounts())
        read.set()

    with store._lock:
        thread = threading.Thread(target=reader)
        thread.start()
        assert not read.wait(0.2)
    thread.join(timeout=5)

    assert seen == [{"r1": RECORD}]
