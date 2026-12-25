"""The configuration file the engine is run on.

Pure text in, pure text out. What is pinned here is the shape the engine
prints for the same flags, and the one value nobody chooses: the relay
whitelist, which the engine leaves open to every network unless it is told
otherwise.
"""

import pytest

from neutrino_hub.modules.easytier.config import EasyTierConfig
from neutrino_hub.modules.easytier.renderer import (
    render_arguments,
    render_config,
    render_dropin,
    render_environment,
)


def rendered(**kwargs) -> str:
    config = EasyTierConfig(
        network_name=kwargs.pop("network_name", "neutrino-1234"), **kwargs
    )
    return render_config(config, secret="a-network-secret", hostname="neutrino")


def test_the_network_is_named_with_its_secret():
    text = rendered()

    assert "[network_identity]" in text
    assert 'network_name = "neutrino-1234"' in text
    assert 'network_secret = "a-network-secret"' in text


def test_the_box_answers_on_the_overlay_port():
    text = rendered()

    assert '"tcp://0.0.0.0:11010",' in text
    assert '"udp://0.0.0.0:11010",' in text


def test_this_box_carries_no_other_networks_traffic():
    """The engine relays for everybody unless it is told whom to relay for."""
    assert 'relay_network_whitelist = "neutrino-1234"' in rendered()


def test_the_tunnel_device_is_the_one_the_firewall_names():
    assert 'dev_name = "easytier"' in rendered()


def test_an_address_is_written_and_an_empty_one_is_left_to_the_engine():
    assert 'ipv4 = "10.0.0.1/24"' in rendered(address="10.0.0.1/24")
    assert "ipv4" not in rendered(address="")


def test_every_peer_and_network_gets_its_own_table():
    text = rendered(
        peers=["tcp://198.51.100.7:11010", "txt://network.example.com"],
        exported_networks=["192.168.100.0/24", "10.20.0.0/16"],
    )

    assert text.count("[[peer]]") == 2
    assert 'uri = "txt://network.example.com"' in text
    assert text.count("[[proxy_network]]") == 2
    assert 'cidr = "10.20.0.0/16"' in text


def test_a_peer_at_this_boxs_own_listener_is_left_out():
    """The hub dialled its own address once a second, peer id conflict."""
    config = EasyTierConfig(
        network_name="neutrino-1234",
        peers=[
            "tcp://192.168.122.197:11010",
            "udp://192.168.122.197",
            "tcp://localhost:11010",
            "tcp://192.168.122.197:11011",
            "ws://192.168.122.197:11010",
            "tcp://198.51.100.7:11010",
        ],
    )

    text = render_config(
        config,
        secret="s",
        hostname="hub",
        own_hosts=frozenset({"192.168.122.197", "localhost"}),
    )

    assert [line for line in text.splitlines() if line.startswith("uri")] == [
        'uri = "tcp://192.168.122.197:11011"',
        'uri = "ws://192.168.122.197:11010"',
        'uri = "tcp://198.51.100.7:11010"',
    ]


def test_the_boxs_own_name_is_used_when_the_configuration_names_none():
    assert 'hostname = "neutrino"' in rendered()
    assert 'hostname = "laptop"' in rendered(hostname="laptop")


def test_a_quote_cannot_end_a_value_early():
    config = EasyTierConfig(network_name="neutrino-1234", hostname='a"name')

    text = render_config(config, secret='a"secret\\', hostname="neutrino")

    assert 'hostname = "a\\"name"' in text
    assert 'network_secret = "a\\"secret\\\\"' in text  # scan: allow


def test_a_box_with_no_network_renders_nothing():
    with pytest.raises(ValueError):
        render_config(EasyTierConfig(), secret="", hostname="neutrino")


CONSOLE = "tcp://et-web.console.easytier.net:22020/etk_example"  # scan: allow


def test_manual_mode_starts_the_engine_on_the_file_and_names_the_portal():
    arguments = render_arguments(EasyTierConfig(), config_path="/x/easytier.toml")

    assert arguments == ["-c", "/x/easytier.toml", "--rpc-portal", "127.0.0.1:15888"]


def test_console_mode_carries_no_console_address_on_the_command_line():
    arguments = render_arguments(
        EasyTierConfig(mode="console"), config_path="/x/easytier.toml"
    )

    assert arguments == ["--rpc-portal", "127.0.0.1:15888"]
    assert not any("etk_example" in word for word in arguments)


def test_the_console_address_is_one_environment_line():
    assert render_environment(config_server=CONSOLE) == f"ET_CONFIG_SERVER={CONSOLE}\n"


def test_secure_mode_is_one_more_argument():
    arguments = render_arguments(
        EasyTierConfig(mode="console", is_secure_mode=True), config_path=""
    )

    assert arguments[0] == "--secure-mode=true"


def test_console_mode_with_no_address_renders_nothing():
    with pytest.raises(ValueError):
        render_environment(config_server="")


def test_the_drop_in_names_the_environment_file_before_the_start_line():
    text = render_dropin(
        ["--rpc-portal", "127.0.0.1:15888"],
        core_path="/opt/e/core",
        environment_path="/g/easytier_console.env",
    )

    assert text == (
        "[Service]\n"
        "EnvironmentFile=/g/easytier_console.env\n"
        "ExecStart=\n"
        'ExecStart="/opt/e/core" "--rpc-portal" "127.0.0.1:15888"\n'
    )


def test_the_drop_in_clears_the_units_start_line_and_sets_its_own():
    text = render_dropin(["-c", "/x/easytier.toml"], core_path="/opt/e/core")

    assert text == (
        "[Service]\n" "ExecStart=\n" 'ExecStart="/opt/e/core" "-c" "/x/easytier.toml"\n'
    )


def test_every_word_is_quoted_the_systemd_way():
    text = render_dropin(['a b"c\\d', "50%", "$HOME"], core_path="/core")

    assert text.splitlines()[-1] == ('ExecStart="/core" "a b\\"c\\\\d" "50%%" "$$HOME"')


def test_an_empty_device_name_leaves_the_name_to_the_engine():
    config = EasyTierConfig(network_name="home")

    rendered = render_config(config, secret="s", hostname="hub", device_name="")

    assert "dev_name" not in rendered
    assert 'dev_name = "easytier"' in render_config(config, secret="s", hostname="hub")


def test_the_routes_taken_are_named_and_none_takes_no_peers_route():
    config = EasyTierConfig(network_name="neutrino-1234")

    taken = render_config(
        config, secret="s", hostname="hub", routes=["10.20.0.0/24", "10.30.0.0/24"]
    )
    none = render_config(config, secret="s", hostname="hub")

    assert 'routes = ["10.20.0.0/24", "10.30.0.0/24"]' in taken
    assert "routes = []" in none
    assert none.index("routes = []") < none.index("[network_identity]")
