"""The settings a machine's engine runs with, as a test's result stores them.

Pure.
"""

from neutrino_hub.modules.devices.constants import (
    DEVICE_OLLAMA_ANSWERS_KEY,
    DEVICE_OLLAMA_CONTEXT_LENGTH_KEY,
    DEVICE_OLLAMA_GPUS_KEY,
    DEVICE_OLLAMA_KEEP_ALIVE_KEY,
    DEVICE_OLLAMA_MODULE,
)
from neutrino_hub.modules.devices.desired_state import ollama_settings

ENGINE_SETTING_VERSION = "version"


def engine_settings(module: str, *, version: str, stored: dict, gpus: list) -> list:
    """Every setting of one engine, in the order the page shows them.

    Args:
        module: The engine.
        version: The version its machine reports.
        stored: The module's file, as the hub keeps it.
        gpus: The machine's GPUs, ``{vendor, name}`` each, in its report's
            order.

    Returns:
        ``{name, parameter, value}`` each: ``parameter`` the engine's own
        start parameter, empty for a setting that is none, and ``value`` a
        text or a whole number.
    """
    settings = [(ENGINE_SETTING_VERSION, version), *_SETTINGS_OF[module](stored, gpus)]
    return [{"name": name, "parameter": "", "value": value} for name, value in settings]


def _ollama_settings(stored: dict, gpus: list) -> list:
    """Ollama's four settings, the GPUs by the names of those in use."""
    held = ollama_settings(stored)
    ticks = held[DEVICE_OLLAMA_GPUS_KEY] or [{"is_used": True}] * len(gpus)
    used = [gpu.get("name", "") for gpu, tick in zip(gpus, ticks) if tick["is_used"]]
    return [
        (name, held[name])
        for name in (
            DEVICE_OLLAMA_KEEP_ALIVE_KEY,
            DEVICE_OLLAMA_CONTEXT_LENGTH_KEY,
            DEVICE_OLLAMA_ANSWERS_KEY,
        )
    ] + [(DEVICE_OLLAMA_GPUS_KEY, ", ".join(used))]


# The settings of each engine, by module.
_SETTINGS_OF = {DEVICE_OLLAMA_MODULE: _ollama_settings}
