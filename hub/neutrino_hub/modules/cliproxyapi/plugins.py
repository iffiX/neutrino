"""The gateway's plugins: the table that declares them, and the names made
from a plugin's key (hub_components/ai.md, "The gateway's plugins").

Pure, and importable with the standard library alone: the packaging reads the
table.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from neutrino_hub.modules.cliproxyapi.constants import (
    CLIPROXYAPI_PLUGIN_DIR,
    CLIPROXYAPI_PLUGIN_SUFFIXES,
    CLIPROXYAPI_PLUGINS_PATH,
)
from neutrino_hub.platforms.detect import hub_os


@dataclass(frozen=True)
class CliproxyApiPlugin:
    """One plugin of the gateway.

    Attributes:
        key: Its name in ``config/``, in the API and in the panel's texts.
        priority: Its place among the others. The gateway asks the higher
            number first.
        is_enabled_by_default: The switch where the stored settings name none.
        configure: Returns the plugin's own settings from the renderer's
            state, :attr:`CliproxyApiConfigRenderer.state`.
    """

    key: str
    priority: int
    is_enabled_by_default: bool
    configure: Callable[[dict], dict]

    @property
    def id(self) -> str:
        """The plugin's id in the gateway."""
        return "neutrino-" + self.key.replace("_", "-")

    @property
    def command(self) -> str:
        """The folder under ``third_party/cliproxyapi/cmd/`` that builds it."""
        return f"neutrino_{self.key}"

    def library(self, os_name: str) -> str:
        """The library's file name on one system.

        Args:
            os_name: ``linux``, ``darwin`` or ``windows``.

        Returns:
            The id with that system's suffix.
        """
        return self.id + CLIPROXYAPI_PLUGIN_SUFFIXES[os_name]

    def route(self, name: str) -> str:
        """The address of a management route the plugin adds.

        Args:
            name: The route's own name.

        Returns:
            The path on the gateway's port.
        """
        return f"{CLIPROXYAPI_PLUGINS_PATH}/{self.id}/{name}"


def no_settings(state: dict) -> dict:
    """The settings of a plugin that has none.

    Args:
        state: The renderer's state.

    Returns:
        An empty dict.
    """
    return {}


CLIPROXYAPI_INCREMENTAL = CliproxyApiPlugin(
    key="incremental",
    priority=100,
    is_enabled_by_default=True,
    configure=no_settings,
)

# Every plugin of the gateway, in the order the panel draws them.
CLIPROXYAPI_PLUGINS = (CLIPROXYAPI_INCREMENTAL,)


def plugin_library_path(plugin: CliproxyApiPlugin) -> Path:
    """Where this hub's package put a plugin's library.

    Args:
        plugin: A row of the table.

    Returns:
        The file under :data:`CLIPROXYAPI_PLUGIN_DIR`.

    Raises:
        RuntimeError: The system is none of the three.
    """
    return CLIPROXYAPI_PLUGIN_DIR / plugin.library(hub_os())
