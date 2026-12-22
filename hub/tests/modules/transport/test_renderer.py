"""What the transport opens: the agent port, a loopback listener for each
way in through another server's program on the hub, and the local channel."""

from neutrino_hub.modules.transport.renderer import TransportConfigRenderer


def test_every_way_in_through_a_program_on_the_hub_has_its_loopback_listener():
    document = TransportConfigRenderer(
        listen_port=8443, control_socket="/run/neutrino/hub/transport.sock"
    ).render()

    assert document == {
        "listen_port": 8443,
        "frp_listeners": [
            {"port": 18443, "listener": "sakurafrp"},
            {"port": 18444, "listener": "openfrp"},
            {"port": 18445, "listener": "chmlfrp"},
            {"port": 18446, "listener": "frps"},
            {"port": 18447, "listener": "cloudflare"},
        ],
        "control_socket": "/run/neutrino/hub/transport.sock",
    }
