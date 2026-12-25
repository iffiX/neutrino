"""EasyTier's tables, read as root by the client daemon.

A scripted ``easytier-cli`` stands in for the CLI. Pinned here: each table
is one run against the daemon's own portal, as JSON, a ``peer`` or
``route`` table by its instance's name; a table or an instance name of
another shape, a ``node`` table with an instance and another table without
one run nothing; a row keeps only the fields the client reads, so a node's
configuration and its secret never leave the daemon; a lone node reads as
one instance by the name its configuration gives; a CLI that timed out,
failed or printed no table is not read, and an instance the core does not
run is missing; an install without the CLI is ``bundle_missing``.
"""

import json
import subprocess

import pytest

from neutrino_client.constants import CLIENT_EASYTIER_RPC_PORTAL
from neutrino_client.core import easytier_status
from neutrino_client.core.easytier_status import EasytierStatusReader
from tests.conftest import completed

CLI = "/opt/neutrino/client/easytier/easytier-cli"
SECRET = "s3cret-of-the-network"  # scan: allow
INVALID = {"code": "overlay_request_invalid", "params": {}}
UNREAD = {"easytier": {"is_read": False, "is_instance_missing": False, "rows": []}}


class Cli:
    """A scripted ``easytier-cli``: every run recorded, one answer for all."""

    def __init__(self, result=None):
        self.runs = []
        self.result = result

    def __call__(self, command, timeout_s):
        self.runs.append(list(command))
        return self.result


def reader_over(result=None):
    cli = Cli(result)
    return EasytierStatusReader(cli_path=CLI, run=cli), cli


def rows_of(answer) -> list:
    assert answer["easytier"]["is_read"] is True
    assert answer["easytier"]["is_instance_missing"] is False
    return answer["easytier"]["rows"]


def test_a_peer_table_is_one_run_against_the_portal_by_the_instances_name():
    peers = [
        {
            "cost": "Local",
            "ipv4": "10.144.144.5/24",
            "hostname": "box",
            "id": "1",
            "tunnel_proto": "tcp",
        },
        {"cost": "p2p", "ipv4": "10.144.144.1/24", "hostname": "hub", "nat_type": "x"},
    ]
    reader, cli = reader_over(completed(stdout=json.dumps(peers)))

    answer = reader.read(
        {"verb": "easytier_status", "table": "peer", "instance": "home"}
    )

    assert cli.runs == [
        [CLI, "-p", CLIENT_EASYTIER_RPC_PORTAL, "-o", "json", "-n", "home", "peer"]
    ]
    assert rows_of(answer) == [
        {"cost": "Local", "ipv4": "10.144.144.5/24", "hostname": "box"},
        {"cost": "p2p", "ipv4": "10.144.144.1/24", "hostname": "hub"},
    ]


def test_a_route_table_keeps_the_path_and_the_offered_networks():
    routes = [
        {"ipv4": "10.144.144.1/24", "proxy_cidrs": "10.80.0.0/24", "path_len": 1},
        "not a row",
    ]
    reader, cli = reader_over(completed(stdout=json.dumps(routes)))

    answer = reader.read({"table": "route", "instance": "home"})

    assert cli.runs[0][-3:] == ["-n", "home", "route"]
    assert rows_of(answer) == [
        {"path_len": 1, "ipv4": "10.144.144.1/24", "proxy_cidrs": "10.80.0.0/24"}
    ]


def test_a_node_table_names_each_instance_and_carries_no_configuration():
    nodes = [
        {"instance_name": "home", "config": f'network_secret = "{SECRET}"'},
        {"instance_name": "", "config": "x"},
        {"instance_name": "etk-console", "peer_id": 7},
    ]
    reader, cli = reader_over(completed(stdout=json.dumps(nodes)))

    answer = reader.read({"table": "node"})

    assert cli.runs == [[CLI, "-p", CLIENT_EASYTIER_RPC_PORTAL, "-o", "json", "node"]]
    assert rows_of(answer) == [
        {"instance_name": "home"},
        {"instance_name": "etk-console"},
    ]
    assert SECRET not in json.dumps(answer)


def test_a_lone_node_is_one_instance_by_the_name_its_configuration_gives():
    node = {"config": f'instance_name = "home"\nnetwork_secret = "{SECRET}"\n'}
    reader, _cli = reader_over(completed(stdout=json.dumps(node)))

    answer = reader.read({"table": "node"})

    assert rows_of(answer) == [{"instance_name": "home"}]
    assert SECRET not in json.dumps(answer)


@pytest.mark.parametrize(
    "request_",
    [
        {},
        {"table": "config"},
        {"table": "connector", "instance": "home"},
        {"table": ["peer"], "instance": "home"},
        {"table": "peer"},
        {"table": "peer", "instance": ""},
        {"table": "peer", "instance": 7},
        {"table": "peer", "instance": "-p"},
        {"table": "peer", "instance": "--rpc-portal=10.0.0.1:1"},
        {"table": "peer", "instance": " home"},
        {"table": "peer", "instance": "ho\nme"},
        {"table": "peer", "instance": "h" * 129},
        {"table": "node", "instance": "home"},
    ],
)
def test_a_request_of_another_shape_runs_nothing(request_):
    reader, cli = reader_over(completed(stdout="[]"))

    assert reader.read(request_) == INVALID
    assert cli.runs == []


@pytest.mark.parametrize(
    "result",
    [
        None,
        completed(returncode=1, stderr="Error: failed to get peer manager client"),
        completed(stdout="not a table"),
        completed(stdout='{"a": 1}'),
        completed(stdout=""),
    ],
)
def test_a_table_the_cli_does_not_give_is_not_read(result):
    reader, _cli = reader_over(result)

    assert reader.read({"table": "peer", "instance": "home"}) == UNREAD


def test_an_instance_the_core_does_not_run_is_missing():
    result = completed(
        returncode=1, stderr="Error: No instance matches the selector: home"
    )
    reader, _cli = reader_over(result)

    assert reader.read({"table": "peer", "instance": "home"}) == {
        "easytier": {"is_read": False, "is_instance_missing": True, "rows": []}
    }


def test_an_answer_carries_no_more_rows_than_its_limit():
    peers = [{"cost": "p2p", "ipv4": f"10.0.{n // 250}.{n % 250}"} for n in range(1100)]
    reader, _cli = reader_over(completed(stdout=json.dumps(peers)))

    rows = rows_of(reader.read({"table": "peer", "instance": "home"}))

    assert len(rows) == easytier_status.EASYTIER_ROWS_LIMIT


def test_an_install_without_the_cli_is_bundle_missing():
    cli = Cli()
    reader = EasytierStatusReader(cli_path="", run=cli)

    assert reader.read({"table": "node"}) == {
        "code": "bundle_missing",
        "params": {"binary": "easytier-cli"},
    }
    assert cli.runs == []


def test_a_cli_that_cannot_start_or_runs_out_its_time_is_not_read(monkeypatch):
    def refuse(command, **keywords):
        raise subprocess.TimeoutExpired(command, keywords["timeout"])

    monkeypatch.setattr(easytier_status.subprocess, "run", refuse)
    reader = EasytierStatusReader(cli_path=CLI)

    assert reader.read({"table": "node"}) == UNREAD

    def missing(command, **keywords):
        raise FileNotFoundError(2, "No such file or directory")

    monkeypatch.setattr(easytier_status.subprocess, "run", missing)

    assert reader.read({"table": "node"}) == UNREAD
