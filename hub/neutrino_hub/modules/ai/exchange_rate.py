"""The exchange rate of CNY to USD, for sorting rows by cost.

Read once a day from a public currency list that several hosts serve, each
asked in turn until one answers with a list that passes the checks. The last
one that did is kept under the state root. No amount is converted for display
(hub_components/ai.md, "Cost").

The checks are pure, and the download is :func:`download_rates`.
"""

import json
import logging
import math
import urllib.request
from datetime import date, datetime, timezone

from neutrino_hub.modules.ai.constants import (
    AI_RATE_CNY_MAX,
    AI_RATE_CNY_MIN,
    AI_RATE_LIMIT_BYTES,
    AI_RATE_READ_TIMEOUT_S,
    AI_RATE_URLS,
)
from neutrino_hub.modules.ai.model_prices import (
    PRICES_FAILED,
    PRICES_WRITTEN,
    TIME_FORMAT,
)
from neutrino_hub.modules.cliproxyapi.constants import (
    CLIPROXYAPI_EXCHANGE_RATE_RELATIVE,
)
from neutrino_hub.utils import constants
from neutrino_hub.utils.constants import UTILS_FETCH_HEADERS
from neutrino_hub.utils.json_file import write_generated
from neutrino_hub.utils.tls_trust import public_ssl_context

LOGGER = logging.getLogger(__name__)


def checked_rate(body: bytes) -> tuple:
    """The rate a currency list names, or why the list is refused.

    Args:
        body: The download, up to one byte past the limit.

    Returns:
        ``(rate, reason)``: how many CNY one USD is and an empty reason, or
        None and the reason.
    """
    if len(body) > AI_RATE_LIMIT_BYTES:
        return None, f"larger than {AI_RATE_LIMIT_BYTES} bytes"
    try:
        held = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return None, "not JSON"
    if not isinstance(held, dict) or not isinstance(held.get("usd"), dict):
        return None, "no list of USD"
    try:
        date.fromisoformat(held.get("date"))
    except (TypeError, ValueError):
        return None, "no date"
    rate = held["usd"].get("cny")
    if not _is_rate(rate):
        return None, f"no CNY from {AI_RATE_CNY_MIN} to {AI_RATE_CNY_MAX}"
    return float(rate), ""


def read_exchange_rate() -> "dict | None":
    """The last rate that passed the checks.

    Returns:
        ``{fetched_at, cny_per_usd}``; None while none is stored or the file
        does not read as one.
    """
    try:
        held = json.loads(_stored_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(held, dict) or not _is_rate(held.get("cny_per_usd")):
        return None
    return {
        "fetched_at": str(held.get("fetched_at", "") or ""),
        "cny_per_usd": float(held["cny_per_usd"]),
    }


def download_rates(url: str) -> bytes:
    """Read the currency list from one host, as the hub's own connection.

    Args:
        url: Where the list is served.

    Returns:
        The answer's bytes, at most one byte past the limit.

    Raises:
        OSError: If the list could not be read.
    """
    request = urllib.request.Request(url, headers=dict(UTILS_FETCH_HEADERS))
    with urllib.request.urlopen(
        request, timeout=AI_RATE_READ_TIMEOUT_S, context=public_ssl_context()
    ) as response:
        return response.read(AI_RATE_LIMIT_BYTES + 1)


def refresh_exchange_rate(*, download=download_rates, now=None) -> str:
    """Read the rate once, host after host, and store the first that passes the checks.

    Args:
        download: Reads the list at a URL, as :func:`download_rates`.
        now: The moment of the read; None is the real clock.

    Returns:
        ``written``, or ``failed`` when no host gave one or the store was not
        written, which keeps the stored rate.
    """
    moment = now or datetime.now(timezone.utc)
    for url in AI_RATE_URLS:
        try:
            rate, reason = checked_rate(download(url))
        except OSError as error:
            rate, reason = None, str(error)
        if rate is None:
            LOGGER.info("the exchange rate was not read from %s: %s", url, reason)
            continue
        document = {"fetched_at": moment.strftime(TIME_FORMAT), "cny_per_usd": rate}
        try:
            write_generated(_stored_path(), json.dumps(document) + "\n", mode=0o600)
        except OSError as error:
            LOGGER.warning("the exchange rate was not stored: %s", error)
            return PRICES_FAILED
        return PRICES_WRITTEN
    return PRICES_FAILED


def _is_rate(value) -> bool:
    """Whether a JSON value is a number of CNY one USD can be."""
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and AI_RATE_CNY_MIN <= value <= AI_RATE_CNY_MAX
    )


def _stored_path():
    # Resolved per call, against the state root as it is right now.
    return constants.UTILS_STATE_ROOT / CLIPROXYAPI_EXCHANGE_RATE_RELATIVE
