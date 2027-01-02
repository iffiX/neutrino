"""The source a running test reaches, and the prefix that leads to it alone.

The gateway serves each model of a credential with a prefix under one more
name, ``<prefix>/<model>``, and a request for that name reaches no other
credential. The hub gives the tested source the prefix for the length of the
test (hub_components/ai.md, "Reaching one source"). The source is recorded
under the state root, where every render reads it, so the prefix is taken away
again after a hub that stopped in the middle of a test.

Not pure: reads and writes the record.
"""

import json

from neutrino_hub.modules.cliproxyapi.constants import (
    CLIPROXYAPI_TEST_PREFIX,
    CLIPROXYAPI_TESTED_SOURCE_RELATIVE,
)
from neutrino_hub.utils import constants
from neutrino_hub.utils.json_file import write_generated


def marked_name(model: str) -> str:
    """The name that reaches a model on the tested source alone. Pure.

    Args:
        model: The served name.

    Returns:
        The name behind the test's prefix.
    """
    return f"{CLIPROXYAPI_TEST_PREFIX}/{model}"


def is_marked_name(name: str) -> bool:
    """Whether a name of the gateway is one the test's prefix added. Pure.

    Args:
        name: A name the gateway lists or meters.

    Returns:
        True for a name behind the test's prefix.
    """
    return name.startswith(marked_name(""))


def served_name(name: str) -> str:
    """The served name behind a name of the gateway. Pure.

    Args:
        name: A name the gateway lists or meters.

    Returns:
        The name without the test's prefix; any other name as it is.
    """
    return name.removeprefix(marked_name(""))


def read_tested_source() -> "dict | None":
    """The source that has the test's prefix.

    Returns:
        ``{id, is_account}``: ``id`` an account's token file, a provider's id
        or an engine's ``<module>:<device id>``; None while no source has it.
    """
    try:
        held = json.loads(_record_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(held, dict) or not isinstance(held.get("id"), str):
        return None
    return {"id": held["id"], "is_account": held.get("is_account") is True}


def write_tested_source(source: "dict | None") -> None:
    """Record the source that has the test's prefix.

    Args:
        source: As :func:`read_tested_source` gives it; None removes the
            record.

    Raises:
        OSError: If the record cannot be written or removed.
    """
    if source is None:
        _record_path().unlink(missing_ok=True)
        return
    write_generated(_record_path(), json.dumps(source) + "\n", mode=0o600)


def _record_path():
    # Resolved per call, against the state root as it is right now.
    return constants.UTILS_STATE_ROOT / CLIPROXYAPI_TESTED_SOURCE_RELATIVE
