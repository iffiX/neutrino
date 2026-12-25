"""Each virtual network's switch "Try to accept this network's routes", as
``config/overlay/routes.json`` stores it.

One switch per engine, off until the person turns it on. What the switch
does on the box is :mod:`neutrino_hub.modules.overlay.ops`.
"""

from dataclasses import dataclass, field

from neutrino_hub.modules.overlay.constants import (
    OVERLAY_ENGINES,
    OVERLAY_ROUTES_CONFIG_NAME,
)
from neutrino_hub.utils.json_file import read_config, write_config


@dataclass
class OverlayRoutesConfig:
    """The routes switch of every engine.

    Attributes:
        accepted: The engines whose switch is on, in the engine table's
            order.
    """

    accepted: list = field(default_factory=list)

    def is_accepted(self, provider: str) -> bool:
        """Whether one engine's switch is on.

        Args:
            provider: A key of :data:`OVERLAY_ENGINES`.

        Returns:
            True when it is on.
        """
        return provider in self.accepted

    def set_accepted(self, provider: str, is_accepted: bool) -> None:
        """Turn one engine's switch on or off.

        Args:
            provider: A key of :data:`OVERLAY_ENGINES`.
            is_accepted: The switch.

        Raises:
            KeyError: For a key the engine table does not name.
        """
        if provider not in OVERLAY_ENGINES:
            raise KeyError(provider)
        kept = set(self.accepted) - {provider}
        if is_accepted:
            kept.add(provider)
        self.accepted = [key for key in OVERLAY_ENGINES if key in kept]

    @classmethod
    def from_dict(cls, data: dict) -> "OverlayRoutesConfig":
        """Read the stored file's object.

        Args:
            data: The parsed file: engine key to ``{"is_routes_accepted"}``;
                a key the engine table does not name is dropped.

        Returns:
            The switches.
        """
        accepted = [
            key
            for key in OVERLAY_ENGINES
            if isinstance(data.get(key), dict)
            and data[key].get("is_routes_accepted") is True
        ]
        return cls(accepted=accepted)

    def to_dict(self) -> dict:
        """The object the file stores.

        Returns:
            Every engine's key to ``{"is_routes_accepted": bool}``.
        """
        return {
            key: {"is_routes_accepted": key in self.accepted} for key in OVERLAY_ENGINES
        }


def read_routes() -> OverlayRoutesConfig:
    """The stored switches.

    Returns:
        The switches, every one off on a hub with no file or a file that
        does not read.
    """
    try:
        return OverlayRoutesConfig.from_dict(read_config(OVERLAY_ROUTES_CONFIG_NAME))
    except (FileNotFoundError, ValueError):
        return OverlayRoutesConfig()


def write_routes(config: OverlayRoutesConfig) -> None:
    """Store the switches.

    Args:
        config: The switches.
    """
    write_config(OVERLAY_ROUTES_CONFIG_NAME, config.to_dict())
