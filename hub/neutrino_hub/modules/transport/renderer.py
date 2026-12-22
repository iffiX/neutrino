"""Rendering what the transport opens: ``generated/transport.json``.

Pure: the settings come in, the document goes out, and nothing here reads a
file or starts a process (architecture.md, "render, validate, apply").
"""

from neutrino_hub.modules.transport.constants import (
    TRANSPORT_LISTENER_MAIN,
    TRANSPORT_LOOPBACK_PORTS,
)


class TransportConfigRenderer:
    """Composes the transport's configuration from the hub's settings."""

    def __init__(
        self,
        *,
        listen_port: int,
        control_socket: str,
        frp_ports: "dict | None" = None,
    ):
        """
        Args:
            listen_port: The agent port.
            control_socket: The local channel's listener the transport opens.
            frp_ports: Way in to its loopback port; None is every way in's
                that has one.
        """
        self._listen_port = int(listen_port)
        self._control_socket = control_socket
        self._frp_ports = dict(
            TRANSPORT_LOOPBACK_PORTS if frp_ports is None else frp_ports
        )

    def render(self) -> dict:
        """The document the transport reads at its start.

        Returns:
            ``{listen_port, frp_listeners, control_socket}``,
            ``frp_listeners`` one ``{port, listener}`` per way in with a
            loopback listener.
        """
        return {
            "listen_port": self._listen_port,
            "frp_listeners": [
                {"port": int(port), "listener": vendor}
                for vendor, port in self._frp_ports.items()
                if vendor != TRANSPORT_LISTENER_MAIN
            ],
            "control_socket": self._control_socket,
        }
