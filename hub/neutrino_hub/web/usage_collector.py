"""Polling the AI gateway's usage queue into the persisted store.

The gateway's management API hands out per-request usage records exactly
once — reading the queue empties it — so one collector in the panel process
is the whole pipeline. Each poll maps the records' client key, upstream key
and credential handle to the ids the panel knows, prices each record at the
prices in force at that poll, folds them into the store, and everything that
shows usage reads the store rather than the gateway. The same records give
each Claude account's count of Claude Code turns.
"""

import logging
import threading

import httpx

from neutrino_hub.modules.ai.model_prices import (
    AiPriceTable,
    AiRecordPricer,
    prices_in_force,
    read_set_prices,
)
from neutrino_hub.modules.ai.registry import AiProviderRegistry
from neutrino_hub.modules.ai.vendors import load_vendors, vendor_endpoints
from neutrino_hub.exceptions import AiAccountRefusedError
from neutrino_hub.modules.cliproxyapi.accounts import CliproxyApiAccountClient
from neutrino_hub.modules.cliproxyapi.constants import (
    CLIPROXYAPI_COMPATIBLE_PROVIDER_PREFIX,
    CLIPROXYAPI_USAGE_POLL_INTERVAL_S,
    CLIPROXYAPI_USAGE_QUEUE_COUNT,
    CLIPROXYAPI_USAGE_QUEUE_PATH,
)
from neutrino_hub.modules.cliproxyapi.management_key import read_management_key
from neutrino_hub.modules.cliproxyapi.ops import (
    load_config,
    load_module_keys,
    serving_engines,
)
from neutrino_hub.modules.cliproxyapi.renderer import (
    engine_entry_name,
    engine_provider_id,
)
from neutrino_hub.modules.cliproxyapi.tested_source import served_name
from neutrino_hub.modules.cliproxyapi.thread_turns import (
    add_thread_turns,
    claude_code_turns,
)
from neutrino_hub.modules.cliproxyapi.usage_store import CliproxyApiUsageStore
from neutrino_hub.utils.monotonic_wait import MonotonicEvent

LOGGER = logging.getLogger(__name__)

POLL_TIMEOUT_S = 10


class PanelUsageCollector:
    """Pops the usage queue on an interval and folds it into the store."""

    def __init__(
        self,
        *,
        store: CliproxyApiUsageStore | None = None,
        poll_interval_s: float = CLIPROXYAPI_USAGE_POLL_INTERVAL_S,
        served_models=None,
        on_change=None,
        on_served_change=None,
    ):
        """
        Args:
            store: The store polls land in; None uses the state-root store.
            poll_interval_s: Seconds between polls.
            served_models: The shared
                :class:`neutrino_hub.modules.cliproxyapi.ops.CliproxyApiServedModelCache`,
                so a tick also notices what the gateway serves; None watches
                only the counters.
            on_change: Called with nothing when a tick moved the counters,
                the served list or whether the probe succeeded; None tells
                nobody.
            on_served_change: Called with nothing after ``on_change`` when a
                tick moved the served list; None tells nobody.
        """
        self._store = store or CliproxyApiUsageStore()
        self._poll_interval_s = poll_interval_s
        self._served_models = served_models
        self._on_change = on_change
        self._on_served_change = on_served_change
        # Whether the probe succeeded and the served list, at the last tick.
        # None until the first tick, so starting the panel is not itself a
        # change anybody is told about.
        self._served: "tuple | None" = None
        self._is_stopped = MonotonicEvent()
        self._thread: threading.Thread | None = None
        # The last resolvable upstream-key map, kept across a locked vault so
        # records keep landing on their providers instead of on nothing. The
        # account map is kept across an unreachable gateway for the same
        # reason.
        self._provider_ids: dict[str, str] = {}
        self._account_ids: dict[str, str] = {}
        self._account_logins: dict[str, str] = {}

    def start(self) -> None:
        """Run the poll loop on a daemon thread; a second start is a no-op."""
        if self._thread is not None:
            return
        self._thread = threading.Thread(
            target=self._loop, name="cliproxyapi_usage", daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        """Stop the loop; the poll in flight finishes."""
        self._is_stopped.set()

    def poll_once(self) -> int:
        """Pop the queue once and fold what it held into the store.

        Returns:
            How many records were folded. Zero covers every quiet failure —
            no management key, a locked vault, the gateway down or refusing,
            nothing queued — because the next poll simply tries again.
        """
        management_key = read_management_key()
        if not management_key:
            return 0
        try:
            config = load_config()
            keys = [*config.gateway_keys(), *(key for _, _, key in load_module_keys())]
            key_ids = {key.open_key(): key.id for key in keys}
        except ValueError:
            return 0
        try:
            response = httpx.get(
                f"http://127.0.0.1:{config.listen_port}{CLIPROXYAPI_USAGE_QUEUE_PATH}",
                params={"count": CLIPROXYAPI_USAGE_QUEUE_COUNT},
                headers={"authorization": f"Bearer {management_key}"},
                timeout=POLL_TIMEOUT_S,
            )
        except httpx.HTTPError:
            return 0
        if not response.is_success:
            return 0
        try:
            records = response.json()
        except ValueError:
            return 0
        if not isinstance(records, list) or not records:
            return 0
        records = [_as_served(record) for record in records]
        self._refresh_provider_ids()
        self._refresh_account_ids(
            port=config.listen_port, management_key=management_key
        )
        folded = self._store.ingest(
            records,
            key_ids=key_ids,
            key_names={key.id: key.name for key in keys},
            provider_ids=self._provider_ids,
            account_ids=self._account_ids,
            engine_ids=_engine_ids(),
            pricer=self._pricer(),
        )
        self._count_thread_turns(
            records, port=config.listen_port, management_key=management_key
        )
        return folded

    def _count_thread_turns(
        self, records: list, *, port: int, management_key: str
    ) -> None:
        """Count the records' Claude Code turns while the incremental plugin is on."""
        turns = claude_code_turns(records, self._account_ids)
        if not turns:
            return
        # Read after the queue. The plugin lists a request before the gateway
        # queues its record.
        continued = CliproxyApiAccountClient(
            port=port, management_key=management_key
        ).continued_requests()
        if continued is not None:
            add_thread_turns(turns, continued)

    def _pricer(self) -> AiRecordPricer:
        """The records' pricer, at the prices in force now and the prices a person set now."""
        try:
            providers = {
                record.id: record for record in AiProviderRegistry().list_records()
            }
        except ValueError:
            providers = {}
        return AiRecordPricer(
            table=AiPriceTable(prices_in_force()["providers"]),
            set_prices=read_set_prices(),
            providers=providers,
            accounts=self._account_logins,
            endpoints=vendor_endpoints(load_vendors()),
            engine_providers=_engine_ids(),
            engine_names=[
                name for engine in serving_engines() for name in engine["models"]
            ],
        )

    def _refresh_provider_ids(self) -> None:
        registry = AiProviderRegistry()
        mapping = {}
        for record in registry.list_records():
            if not record.is_enabled or not record.secret_id:
                continue
            try:
                value = registry.open_api_key(record)
            except ValueError:
                return
            if value:
                mapping[value] = record.id
        self._provider_ids = mapping

    def _refresh_account_ids(self, *, port: int, management_key: str) -> None:
        """Map each account's credential handle to the token file naming it.

        Args:
            port: Where the gateway listens.
            management_key: The key that unlocks the auth-file list.
        """
        try:
            accounts = CliproxyApiAccountClient(
                port=port, management_key=management_key
            ).list_accounts()
        except AiAccountRefusedError:
            return
        self._account_ids = {
            account.auth_index: account.name
            for account in accounts
            if account.auth_index and account.name
        }
        self._account_logins = {
            account.name: account.provider for account in accounts if account.name
        }

    def sample_once(self) -> bool:
        """Fold one poll in, and say when the AI page's numbers moved.

        Returns:
            True when this tick moved the counters, the served list or
            whether the probe succeeded.
        """
        is_changed = False
        is_served_changed = False
        try:
            is_changed = self.poll_once() > 0
        except Exception:  # noqa: BLE001 - the loop must outlive one poll
            LOGGER.exception("usage poll failed")
        try:
            is_served_changed = self._note_served_models()
        except Exception:  # noqa: BLE001 - the loop must outlive one read
            LOGGER.exception("served model read failed")
        is_changed = is_changed or is_served_changed
        if is_changed and self._on_change is not None:
            self._on_change()
        if is_served_changed and self._on_served_change is not None:
            self._on_served_change()
        return is_changed

    def _loop(self) -> None:
        while not self._is_stopped.wait(self._poll_interval_s):
            self.sample_once()

    def _note_served_models(self) -> bool:
        """Whether the probe's success or the served list moved since the last tick."""
        if self._served_models is None:
            return False
        served = self._read_served_models()
        if self._served is None or served == self._served:
            self._served = served
            return False
        self._served = served
        return True

    def _read_served_models(self) -> tuple:
        """Whether the probe succeeded and the served list, probed with the hub's own key.

        Returns:
            ``(is_answered, names)``; ``(False, [])`` while no key opens.
        """
        try:
            config = load_config()
        except ValueError:
            return False, []
        key = config.probe_key()
        if not key:
            return False, []
        is_answered, names = self._served_models.served(
            port=config.listen_port, client_key=key
        )
        return is_answered, list(names)


def _as_served(record):
    """A record whose name is the served one, with no prefix of a test's source."""
    if not isinstance(record, dict):
        return record
    return {**record, "alias": served_name(str(record.get("alias", "") or ""))}


def _engine_ids() -> dict[str, str]:
    """Each serving engine's provider name in the usage records, lowercased, to its id in the serving order."""
    return {
        (
            CLIPROXYAPI_COMPATIBLE_PROVIDER_PREFIX
            + engine_entry_name(engine["module"], engine["device_id"])
        ).lower(): engine_provider_id(engine["module"], engine["device_id"])
        for engine in serving_engines()
    }
