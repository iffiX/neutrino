"""Starting the enabled overlays and standing the others down, with systemd
and the provisioners replaced by fakes.

Starting and stopping are two calls the converge step keeps apart, so every
peer is handed its new state between them. An engine just started is given a
moment to hold an address, and EasyTier is restarted only when what it would
run changed.
"""

import pytest

from neutrino_hub.modules.easytier import ops as easytier_ops
from neutrino_hub.modules.easytier.config import EasyTierConfig
from neutrino_hub.modules.easytier.ops import EASYTIER_CONFIG_NAME
from neutrino_hub.modules.overlay import ops
from neutrino_hub.modules.overlay.constants import OVERLAY_EASYTIER, OVERLAY_NETBIRD
from neutrino_hub.modules.overlay.routes_config import OverlayRoutesConfig
from neutrino_hub.modules.router.interfaces import RouterNetworkConfig
from neutrino_hub.system.provisioning import ProvisionResult
from neutrino_hub.utils.json_file import write_config
from tests.conftest import unlock_vault

NETBIRD_UNIT = "neutrino_hub_netbird.service"
EASYTIER_UNIT = "neutrino_hub_easytier.service"


class FakeResult:
    def __init__(self, is_success=True):
        self.is_success = is_success
        self.stdout = ""


class FakeProvisioner:
    """Stands in for the engine's own installer."""

    calls: list = []

    def provision(self, *, report=None):
        FakeProvisioner.calls.append("provision")
        return ProvisionResult(is_changed=False, message="already provisioned")


class Units:
    """systemd as the switcher reads and drives it."""

    def __init__(self):
        self.active: set = set()
        self.enabled: set = set()
        self.commands: list = []

    def run(self, command, **kwargs):
        self.commands.append(list(command))
        verb, unit = command[1], command[-1]
        if verb == "is-active":
            return FakeResult(unit in self.active)
        if verb == "is-enabled":
            return FakeResult(unit in self.enabled)
        if verb == "disable":
            self.active.discard(unit)
            self.enabled.discard(unit)
        return FakeResult()

    def changes(self) -> list:
        return [
            command
            for command in self.commands
            if command[1] not in ("is-active", "is-enabled")
        ]


@pytest.fixture
def box(monkeypatch):
    """A machine whose systemd and provisioners only record what was asked."""
    units = Units()
    FakeProvisioner.calls = []
    monkeypatch.setattr(ops, "run", units.run)
    monkeypatch.setattr(ops, "is_dev_root_set", lambda: False)
    monkeypatch.setattr(
        ops,
        "OVERLAY_PROVISIONERS",
        {OVERLAY_NETBIRD: FakeProvisioner, OVERLAY_EASYTIER: FakeProvisioner},
    )
    monkeypatch.setattr(ops, "apply_stored_if_changed", lambda *, hostname: "")
    monkeypatch.setattr(ops, "device_addresses", lambda: {"wt0": "100.64.0.1/16"})
    return units


def network_of(*enabled: str) -> RouterNetworkConfig:
    return RouterNetworkConfig.from_dict(
        {
            "overlays": [
                {"provider": key, "is_enabled": key in enabled}
                for key in (OVERLAY_NETBIRD, OVERLAY_EASYTIER)
            ]
        }
    )


def switcher() -> ops.OverlaySwitcher:
    return ops.OverlaySwitcher(address_wait_s=0.0, address_poll_s=0.0)


def test_a_manual_easytier_range_on_the_boxs_network_is_not_started(box, monkeypatch):
    box.active.add(EASYTIER_UNIT)
    box.enabled.add(EASYTIER_UNIT)
    monkeypatch.setattr(ops, "_is_easytier_console_mode", lambda: False)
    monkeypatch.setattr(ops, "_easytier_subnets", lambda: ["192.168.100.0/24"])
    monkeypatch.setattr(
        ops,
        "device_addresses",
        lambda: {"enp1s0": "192.168.100.1/24", "wt0": "100.64.0.1/16"},
    )
    started = switcher()

    started.start(network_of(OVERLAY_NETBIRD, OVERLAY_EASYTIER))

    assert FakeProvisioner.calls == ["provision"]
    assert ["systemctl", "disable", "--now", EASYTIER_UNIT] in box.commands
    assert {"code": "overlay_range_blocked", "params": {"title": "EasyTier"}} in (
        started.changes
    )


def test_every_enabled_engine_is_provisioned(box):
    switcher().start(network_of(OVERLAY_NETBIRD, OVERLAY_EASYTIER))

    assert FakeProvisioner.calls == ["provision", "provision"]


def test_starting_stops_nothing(box):
    box.active = {NETBIRD_UNIT, EASYTIER_UNIT}

    switcher().start(network_of(OVERLAY_NETBIRD))

    assert box.changes() == []


def test_an_engine_just_started_is_waited_for_until_it_holds_an_address(box):
    notes = switcher().start(network_of(OVERLAY_NETBIRD))

    assert notes == ["NetBird started"]


def test_an_engine_that_holds_no_address_in_time_is_named(box, monkeypatch):
    monkeypatch.setattr(ops, "device_addresses", lambda: {})

    notes = switcher().start(network_of(OVERLAY_NETBIRD))

    assert notes == ["NetBird started without an address yet"]


def test_an_engine_already_running_is_not_waited_for(box, monkeypatch):
    box.active = {NETBIRD_UNIT}

    def refuse():
        raise AssertionError("waited for a running engine")

    monkeypatch.setattr(ops, "device_addresses", refuse)

    assert switcher().start(network_of(OVERLAY_NETBIRD)) == []


def test_easytier_is_applied_only_when_it_is_enabled(box, monkeypatch):
    applied: list = []
    monkeypatch.setattr(
        ops,
        "apply_stored_if_changed",
        lambda *, hostname: applied.append(hostname) or "applied",
    )
    box.active = {NETBIRD_UNIT, EASYTIER_UNIT}

    switcher().start(network_of(OVERLAY_NETBIRD))
    assert applied == []

    notes = switcher().start(network_of(OVERLAY_EASYTIER))
    assert len(applied) == 1
    assert notes == ["EasyTier: applied"]


def test_stopping_stands_down_only_the_engines_turned_off(box):
    box.active = {NETBIRD_UNIT, EASYTIER_UNIT}
    box.enabled = {NETBIRD_UNIT, EASYTIER_UNIT}

    notes = switcher().stop(network_of(OVERLAY_NETBIRD))

    assert box.changes() == [["systemctl", "disable", "--now", EASYTIER_UNIT]]
    assert notes == ["EasyTier stopped"]


def test_an_engine_already_down_is_left_alone(box):
    assert switcher().stop(network_of()) == []
    assert box.changes() == []


def test_a_development_root_drives_no_units(box, monkeypatch):
    monkeypatch.setattr(ops, "is_dev_root_set", lambda: True)
    box.active = {EASYTIER_UNIT}

    switcher().start(network_of(OVERLAY_NETBIRD))
    switcher().stop(network_of(OVERLAY_NETBIRD))

    assert box.changes() == []


def test_an_engine_this_hub_does_not_run_yet_is_refused(box, monkeypatch):
    monkeypatch.setattr(ops, "OVERLAY_PROVISIONERS", {OVERLAY_NETBIRD: FakeProvisioner})

    with pytest.raises(NotImplementedError):
        switcher().start(network_of(OVERLAY_EASYTIER))


def test_easytier_restarts_once_and_not_again_on_the_same_console(
    box, monkeypatch, tmp_path
):
    """A converge runs on every save anywhere on the page; the engine keeps
    its tunnels unless what it runs changed."""
    unlock_vault(monkeypatch, tmp_path)
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    monkeypatch.setattr("neutrino_hub.utils.json_file.UTILS_CONFIG_DIR", config_dir)
    stored = EasyTierConfig(mode="console", is_secure_mode=True)
    stored.set_config_server("etk_example")  # scan: allow
    write_config(EASYTIER_CONFIG_NAME, stored.to_dict())
    core = tmp_path / "easytier-core"
    core.write_text("")
    monkeypatch.setattr(easytier_ops, "UTILS_GENERATED_DIR", tmp_path / "generated")
    monkeypatch.setattr(easytier_ops, "SYSTEM_SYSTEMD_DIR", tmp_path / "systemd")
    monkeypatch.setattr(easytier_ops, "EASYTIER_CORE_PATH", core)
    monkeypatch.setattr(easytier_ops, "is_dev_root_set", lambda: False)
    monkeypatch.setattr(easytier_ops, "refresh_unit", lambda: None)

    def engine_run(command, **kwargs):
        box.commands.append(list(command))
        if command[1] == "restart":
            box.active.add(command[-1])
        if command[1] == "is-active":
            return FakeResult(command[-1] in box.active)
        return FakeResult()

    monkeypatch.setattr(easytier_ops, "run", engine_run)
    monkeypatch.setattr(
        ops, "apply_stored_if_changed", easytier_ops.apply_stored_if_changed
    )

    switcher().start(network_of(OVERLAY_EASYTIER))
    switcher().start(network_of(OVERLAY_EASYTIER))

    restarts = [command for command in box.commands if command[1] == "restart"]
    assert restarts == [["systemctl", "restart", EASYTIER_UNIT]]
    dropin = tmp_path / "systemd" / "neutrino_hub_easytier.service.d"
    assert "etk_example" not in (dropin / "arguments.conf").read_text()
    environment = tmp_path / "generated" / "easytier_console.env"
    assert environment.read_text() == "ET_CONFIG_SERVER=etk_example\n"


# --- the devices an overlay rides on ----------------------------------------


def network_on(provider: str) -> RouterNetworkConfig:
    return RouterNetworkConfig.from_dict({"overlays": [{"provider": provider}]})


def test_an_easytier_console_rides_on_the_devices_found_by_address(monkeypatch):
    monkeypatch.setattr(ops, "read_easytier", lambda: EasyTierConfig(mode="console"))
    monkeypatch.setattr(ops, "console_device_names", lambda: ["tun0"])

    assert ops.overlay_devices(network_on(OVERLAY_EASYTIER)) == {
        OVERLAY_EASYTIER: ["tun0"]
    }


def test_an_easytier_console_with_no_network_yet_rides_on_nothing(monkeypatch):
    monkeypatch.setattr(ops, "read_easytier", lambda: EasyTierConfig(mode="console"))
    monkeypatch.setattr(ops, "console_device_names", lambda: [])

    assert ops.overlay_devices(network_on(OVERLAY_EASYTIER)) == {OVERLAY_EASYTIER: []}


def test_an_easytier_that_is_off_is_not_looked_up(monkeypatch):
    monkeypatch.setattr(ops, "read_easytier", lambda: EasyTierConfig(mode="console"))

    def refuse():
        raise AssertionError("the engine was asked anyway")

    monkeypatch.setattr(ops, "console_device_names", refuse)
    network = RouterNetworkConfig.from_dict(
        {"overlays": [{"provider": OVERLAY_EASYTIER, "is_enabled": False}]}
    )

    assert ops.overlay_devices(network) == {}


@pytest.mark.parametrize("provider", [OVERLAY_EASYTIER, OVERLAY_NETBIRD])
def test_an_engine_that_names_its_device_is_not_looked_up(monkeypatch, provider):
    monkeypatch.setattr(ops, "read_easytier", lambda: EasyTierConfig(mode="manual"))

    def refuse():
        raise AssertionError("the engine was asked anyway")

    monkeypatch.setattr(ops, "console_device_names", refuse)

    assert ops.overlay_devices(network_on(provider)) == {}


# --- the ranges and the routes switch ----------------------------------------

KERNEL_ROUTES = [
    {"dst": "default", "dev": "wt0", "table": "7120", "type": "unicast"},
    {"dst": "100.64.0.0/16", "dev": "wt0", "protocol": "kernel"},
    {"dst": "192.168.100.0/24", "dev": "enp1s0", "protocol": "kernel"},
    {"dst": "10.126.126.0/24", "dev": "tun0", "protocol": "kernel"},
    {"dst": "10.20.0.0/24", "dev": "tun0"},
    {"dst": "100.64.0.1", "dev": "wt0", "table": "local", "type": "local"},
]


class FakePart:
    """NetBird's part: the routes it offers, and what it was told to take."""

    offered: "list | None" = []
    taken: list = []

    def offered_routes(self):
        return FakePart.offered

    def take_routes(self, accepted, *, is_taking):
        FakePart.taken.append((list(accepted), is_taking))
        return True


class FakeEasyTierReader:
    offered: "list | None" = None

    def offered_routes(self):
        return FakeEasyTierReader.offered


@pytest.fixture
def routed(monkeypatch, tmp_path):
    """NetBird and EasyTier in manual mode running, the kernel holding the
    routes above."""
    commands: list = []
    easytier: dict = {"written": [], "applied": 0, "console": False}

    def run(command, **kwargs):
        commands.append(list(command))
        result = FakeResult()
        if command[:2] == ["ip", "-4"]:
            import json

            result.stdout = json.dumps(KERNEL_ROUTES)
        return result

    def written(routes):
        easytier["written"].append(list(routes))
        return True

    def applied(**kwargs):
        easytier["applied"] += 1
        return "restarted"

    FakePart.offered = []
    FakePart.taken = []
    FakeEasyTierReader.offered = None
    monkeypatch.setattr(ops, "run", run)
    monkeypatch.setattr(ops, "is_dev_root_set", lambda: False)
    monkeypatch.setattr(
        easytier_ops, "EASYTIER_ROUTES_WITHHELD_PATH", tmp_path / "withheld"
    )
    monkeypatch.setattr(ops, "overlay_parts", lambda: {OVERLAY_NETBIRD: FakePart})
    monkeypatch.setattr(ops, "EasyTierStatusReader", FakeEasyTierReader)
    monkeypatch.setattr(ops, "is_engine_active", lambda provider: True)
    monkeypatch.setattr(ops, "write_taken_routes", written)
    monkeypatch.setattr(ops, "apply_stored", applied)
    monkeypatch.setattr(ops, "_is_easytier_console_mode", lambda: easytier["console"])
    monkeypatch.setattr(
        ops,
        "engine_devices",
        lambda provider: ["wt0"] if provider == OVERLAY_NETBIRD else ["tun0"],
    )
    monkeypatch.setattr(
        ops,
        "overlay_subnets",
        lambda providers: {
            key: subnets
            for key, subnets in {
                OVERLAY_NETBIRD: ["100.64.0.0/16"],
                OVERLAY_EASYTIER: ["10.126.126.0/24"],
            }.items()
            if key in providers
        },
    )
    monkeypatch.setattr(
        ops,
        "device_addresses",
        lambda: {"enp1s0": "192.168.100.1/24", "wt0": "100.64.0.1/16"},
    )
    return commands, easytier


def both() -> RouterNetworkConfig:
    return network_of(OVERLAY_NETBIRD, OVERLAY_EASYTIER)


def switches(*accepted: str) -> OverlayRoutesConfig:
    return OverlayRoutesConfig(accepted=list(accepted))


def test_a_default_route_is_deleted(routed):
    commands, _ = routed

    found = ops.OverlayRoutesKeeper().check(both(), switches())

    assert [(c.provider, c.is_withdrawn) for c in found.default_routes] == [
        (OVERLAY_NETBIRD, True)
    ]
    assert ["ip", "route", "del", "0.0.0.0/0", "dev", "wt0", "table", "7120"] in (
        commands
    )


def test_a_switch_off_takes_no_route(routed):
    found = ops.OverlayRoutesKeeper().check(both(), switches())

    assert found.routes[OVERLAY_NETBIRD].state == "off"
    assert FakePart.taken == [([], False)]


def test_a_switch_off_still_records_every_route_offered(routed):
    FakePart.offered = ["10.30.0.0/24", "0.0.0.0/0", "100.64.3.0/24"]

    found = ops.OverlayRoutesKeeper().check(both(), switches())

    assert found.routes[OVERLAY_NETBIRD].offered == ["10.30.0.0/24"]


def test_routes_apart_from_every_network_are_all_taken(routed):
    FakePart.offered = ["10.30.0.0/24", "0.0.0.0/0"]

    found = ops.OverlayRoutesKeeper().check(both(), switches(OVERLAY_NETBIRD))

    assert found.routes[OVERLAY_NETBIRD].state == "accepted"
    assert FakePart.taken == [(["10.30.0.0/24"], True)]


def test_one_route_onto_the_lan_holds_every_route_back(routed):
    FakePart.offered = ["10.30.0.0/24", "192.168.100.0/24"]

    found = ops.OverlayRoutesKeeper().check(both(), switches(OVERLAY_NETBIRD))

    choice = found.routes[OVERLAY_NETBIRD]
    assert choice.state == "held"
    assert [(o.subject, o.name) for o in choice.overlaps] == [
        ("192.168.100.0/24", "enp1s0")
    ]
    assert FakePart.taken == [([], False)]


def test_a_route_onto_another_virtual_networks_range_holds_the_routes_back(routed):
    FakePart.offered = ["10.126.126.0/25"]

    found = ops.OverlayRoutesKeeper().check(both(), switches(OVERLAY_NETBIRD))

    assert [(o.network, o.name) for o in found.routes[OVERLAY_NETBIRD].overlaps] == [
        ("10.126.126.0/24", "EasyTier")
    ]


def test_routes_not_read_are_left_as_they_are_and_reported_unread(routed):
    FakePart.offered = None

    found = ops.OverlayRoutesKeeper().check(both(), switches(OVERLAY_NETBIRD))

    assert found.routes[OVERLAY_NETBIRD].state == "unread"
    assert found.routes[OVERLAY_NETBIRD].accepted == []
    assert FakePart.taken == []


def test_a_manual_easytier_names_the_routes_it_takes_in_its_file(routed):
    _, easytier = routed
    FakeEasyTierReader.offered = ["10.40.0.0/24"]

    ops.OverlayRoutesKeeper().check(both(), switches(OVERLAY_EASYTIER))

    assert easytier["written"] == [["10.40.0.0/24"]]
    assert easytier["applied"] == 1


def test_a_manual_easytier_held_back_names_no_route(routed):
    _, easytier = routed
    FakeEasyTierReader.offered = ["192.168.100.0/24"]

    ops.OverlayRoutesKeeper().check(both(), switches(OVERLAY_EASYTIER))

    assert easytier["written"] == [[]]


def test_a_console_easytier_taking_none_has_its_routes_deleted_then_restarts(
    routed,
):
    commands, easytier = routed
    easytier["console"] = True
    keeper = ops.OverlayRoutesKeeper()

    keeper.check(both(), switches())

    assert ["ip", "route", "del", "10.20.0.0/24", "dev", "tun0"] in commands
    assert ["ip", "route", "del", "10.126.126.0/24", "dev", "tun0"] not in commands
    assert easytier["applied"] == 0

    FakeEasyTierReader.offered = ["10.20.0.0/24"]
    keeper.check(both(), switches(OVERLAY_EASYTIER))

    assert easytier["applied"] == 1


def test_a_console_easytiers_deleted_routes_come_back_after_a_panel_restart(
    routed,
):
    _, easytier = routed
    easytier["console"] = True
    ops.OverlayRoutesKeeper().check(both(), switches())

    FakeEasyTierReader.offered = ["10.20.0.0/24"]
    restarted = ops.OverlayRoutesKeeper()
    restarted.check(both(), switches(OVERLAY_EASYTIER))
    restarted.check(both(), switches(OVERLAY_EASYTIER))

    assert easytier["applied"] == 1


def test_each_range_is_compared_with_the_box_and_the_other_networks(
    routed, monkeypatch
):
    monkeypatch.setattr(
        ops,
        "device_addresses",
        lambda: {
            "enp1s0": "192.168.100.1/24",
            "enp2s0": "100.64.9.7/24",
            "wt0": "100.64.0.1/16",
        },
    )

    found = ops.OverlayRoutesKeeper().check(both(), switches())

    netbird, easytier = found.ranges
    assert (netbird.provider, netbird.ranges) == (OVERLAY_NETBIRD, ["100.64.0.0/16"])
    assert [(o.network, o.name) for o in netbird.overlaps] == [
        ("100.64.9.0/24", "enp2s0")
    ]
    assert not netbird.is_blocked
    assert easytier.overlaps == []


def test_a_manual_easytier_range_on_the_lan_is_blocked(routed, monkeypatch):
    monkeypatch.setattr(
        ops,
        "overlay_subnets",
        lambda providers: {
            OVERLAY_NETBIRD: [],
            OVERLAY_EASYTIER: ["192.168.100.0/24"],
        },
    )

    found = ops.OverlayRoutesKeeper().check(both(), switches())

    assert [row.is_blocked for row in found.ranges] == [False, True]


def test_a_running_manual_easytier_a_new_network_overlaps_is_stopped_not_restarted(
    routed, monkeypatch
):
    commands, easytier = routed
    FakeEasyTierReader.offered = ["10.40.0.0/24"]
    monkeypatch.setattr(
        ops,
        "device_addresses",
        lambda: {
            "enp1s0": "192.168.100.1/24",
            "enp2s0": "10.126.126.9/24",
            "wt0": "100.64.0.1/16",
        },
    )

    found = ops.OverlayRoutesKeeper().check(both(), switches(OVERLAY_EASYTIER))

    assert ["systemctl", "disable", "--now", EASYTIER_UNIT] in commands
    assert found.routes[OVERLAY_EASYTIER].state == "off"
    assert easytier["written"] == []
    assert easytier["applied"] == 0


def test_an_easytier_consoles_own_device_is_not_a_network_of_the_box(
    routed, monkeypatch
):
    monkeypatch.setattr(
        ops,
        "device_addresses",
        lambda: {"enp1s0": "192.168.100.1/24", "tun0": "10.126.126.4/24"},
    )

    found = ops.OverlayRoutesKeeper().check(network_of(OVERLAY_EASYTIER), switches())

    assert found.ranges[0].overlaps == []


# --- the networks each overlay's addresses come from ------------------------


class NetbirdAt:
    """NetBird's part, its daemon reporting one address."""

    address_held = ""

    def address(self):
        return NetbirdAt.address_held


@pytest.fixture
def netbird_part(monkeypatch):
    monkeypatch.setattr(ops, "overlay_parts", lambda: {OVERLAY_NETBIRD: NetbirdAt})
    NetbirdAt.address_held = ""
    return NetbirdAt


def test_netbirds_network_is_the_one_its_address_names(netbird_part, monkeypatch):
    monkeypatch.setattr(ops, "is_engine_active", lambda provider: True)
    netbird_part.address_held = "100.88.12.3/16"

    assert ops.overlay_subnets([OVERLAY_NETBIRD]) == {
        OVERLAY_NETBIRD: ["100.88.0.0/16"]
    }


def test_netbird_holding_no_address_has_no_network_to_compare(
    netbird_part, monkeypatch
):
    monkeypatch.setattr(ops, "is_engine_active", lambda provider: True)

    assert ops.overlay_subnets([OVERLAY_NETBIRD]) == {OVERLAY_NETBIRD: []}


def test_a_netbird_that_is_not_running_is_not_asked(monkeypatch):
    def refuse():
        raise AssertionError("the daemon was asked anyway")

    monkeypatch.setattr(ops, "is_engine_active", lambda provider: False)
    monkeypatch.setattr(ops, "overlay_parts", refuse)

    assert ops.overlay_subnets([OVERLAY_NETBIRD]) == {OVERLAY_NETBIRD: []}


def test_easytiers_manual_network_is_the_stored_addresss(monkeypatch):
    monkeypatch.setattr(
        ops,
        "read_easytier",
        lambda: EasyTierConfig(mode="manual", address="100.88.5.1/24"),
    )

    assert ops.overlay_subnets([OVERLAY_EASYTIER]) == {
        OVERLAY_EASYTIER: ["100.88.5.0/24"]
    }


def test_easytiers_console_networks_are_the_running_instances(monkeypatch):
    class Reader:
        def addresses(self):
            return ["10.126.126.4/24", "10.0.0.2/24"]

    monkeypatch.setattr(ops, "read_easytier", lambda: EasyTierConfig(mode="console"))
    monkeypatch.setattr(ops, "EasyTierStatusReader", Reader)

    assert ops.overlay_subnets([OVERLAY_EASYTIER]) == {
        OVERLAY_EASYTIER: ["10.126.126.0/24", "10.0.0.0/24"]
    }


# --- macOS and Windows: each engine a child of the hub's service ------------


class NoUnits:
    """systemd, which no test here may reach."""

    def run(self, command, **kwargs):
        raise AssertionError(f"ran {command}")


@pytest.fixture
def supervised(elsewhere, box, monkeypatch, fake_controller):
    """The switcher's box, its engines run by the process controller."""
    monkeypatch.setattr(ops, "run", NoUnits().run)
    monkeypatch.setattr(ops, "engine_devices", lambda provider: ["utun4"])
    monkeypatch.setattr(ops, "device_addresses", lambda: {"utun4": "100.64.0.1/16"})
    return fake_controller


def test_elsewhere_an_engine_running_is_asked_of_the_controller(supervised):
    supervised.active.add("netbird")

    assert switcher().start(network_of(OVERLAY_NETBIRD)) == []
    assert ("is_active", "netbird") in supervised.calls


def test_elsewhere_an_engine_just_started_is_waited_for_by_address(
    supervised, monkeypatch
):
    readings = iter([False, True])
    monkeypatch.setattr(ops, "is_engine_active", lambda provider: next(readings))

    assert switcher().start(network_of(OVERLAY_NETBIRD)) == ["NetBird started"]


def test_elsewhere_an_engine_the_stopped_service_will_start_is_not_waited_for(
    supervised, monkeypatch
):
    monkeypatch.setattr(
        ops, "device_addresses", lambda: pytest.fail("no address is waited for")
    )

    assert switcher().start(network_of(OVERLAY_NETBIRD)) == []
    assert FakeProvisioner.calls == ["provision"]


def test_elsewhere_the_engines_turned_off_are_disabled(supervised):
    supervised.active.add("easytier")
    supervised.enabled.add("easytier")

    notes = switcher().stop(network_of(OVERLAY_NETBIRD))

    assert notes == ["EasyTier stopped"]
    assert supervised.verbs() == [("disable", "easytier")]


def test_elsewhere_an_engine_already_down_is_left_alone(supervised):
    assert switcher().stop(network_of()) == []
    assert supervised.verbs() == []


@pytest.mark.feature("proxy")
def test_elsewhere_netbird_rides_on_the_device_holding_its_address(
    elsewhere, monkeypatch
):
    class Reader:
        def address(self):
            return "100.92.10.4"

    def parts():
        return {OVERLAY_NETBIRD: Reader}

    monkeypatch.setattr(ops, "overlay_parts", parts)
    monkeypatch.setattr(
        ops,
        "device_addresses",
        lambda: {"en0": "192.168.1.20/24", "utun4": "100.92.10.4/16"},
    )
    monkeypatch.setattr(ops, "console_device_names", lambda: ["utun5"])

    assert ops.engine_devices(OVERLAY_NETBIRD) == ["utun4"]
    assert ops.engine_devices(OVERLAY_EASYTIER) == ["utun5"]
    assert ops.overlay_devices(network_of(OVERLAY_NETBIRD, OVERLAY_EASYTIER)) == {
        OVERLAY_NETBIRD: ["utun4"],
        OVERLAY_EASYTIER: ["utun5"],
    }


def test_elsewhere_the_kernel_routes_are_not_read(elsewhere, routed):
    commands, _ = routed
    FakePart.offered = ["10.30.0.0/24"]

    found = ops.OverlayRoutesKeeper().check(
        network_of(OVERLAY_NETBIRD), switches(OVERLAY_NETBIRD)
    )

    assert found.default_routes == []
    assert commands == []
    assert FakePart.taken == [(["10.30.0.0/24"], True)]
