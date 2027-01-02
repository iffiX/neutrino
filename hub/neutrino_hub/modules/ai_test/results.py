"""The stored results of the tests, newest first.

A result has the model, the source, the numbers and the engine's settings. It
has no prompt, no answer and no key. Root alone reads the file.

Not pure: reads and writes the file under the state root.
"""

import json
import threading

from neutrino_hub.modules.ai_test.constants import (
    AI_TEST_RESULTS_KEPT,
    AI_TEST_RESULTS_RELATIVE,
)
from neutrino_hub.utils import constants
from neutrino_hub.utils.json_file import write_generated

# Locked through a read and the write that follows it. A test ends while a
# request removes results.
STORE_LOCK = threading.Lock()


def read_results() -> list:
    """Every stored result.

    Returns:
        The results, newest first; empty when none is stored or the file does
        not read.
    """
    try:
        held = json.loads(_store_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    results = held.get("results") if isinstance(held, dict) else None
    if not isinstance(results, list):
        return []
    return [result for result in results if isinstance(result, dict)]


def add_result(result: dict) -> None:
    """Store a result in front of the others, and drop the oldest past 50.

    Args:
        result: The finished test, with its ``id``.

    Raises:
        OSError: If the file cannot be written.
    """
    with STORE_LOCK:
        _write([result, *read_results()][:AI_TEST_RESULTS_KEPT])


def remove_results(ids: list) -> None:
    """Delete results; an id that is not stored is passed over.

    Args:
        ids: The results' ids.

    Raises:
        OSError: If the file cannot be written.
    """
    with STORE_LOCK:
        _write([result for result in read_results() if result.get("id") not in ids])


def _write(results: list) -> None:
    write_generated(_store_path(), json.dumps({"results": results}) + "\n", mode=0o600)


def _store_path():
    # Resolved per call, against the state root as it is right now.
    return constants.UTILS_STATE_ROOT / AI_TEST_RESULTS_RELATIVE
