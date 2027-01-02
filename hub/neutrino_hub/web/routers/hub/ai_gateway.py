"""The gateway block of the AI page: its status, keys, usage, and applying.

The upstream providers themselves are edited on the same page, against
``/api/hub/ai``; a change there takes effect when this block's apply runs, which
re-renders the YAML and restarts the service. Usage answers come from the
store the panel's collector fills — never from the gateway directly, whose
queue hands every record out exactly once.
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status

from neutrino_hub.modules.cliproxyapi.accounts import (
    LOGIN_COMPLETE,
    CliproxyApiAccount,
    CliproxyApiAccountClient,
    account_levels,
    forget_quota_read,
    has_quota_read,
    merged_windows,
    read_quota_store,
    store_quota_read,
)
from neutrino_hub.modules.cliproxyapi.config import CliproxyApiClientKey
from neutrino_hub.modules.cliproxyapi.constants import CLIPROXYAPI_LOGIN_KINDS
from neutrino_hub.modules.cliproxyapi.management_key import resolve_management_key
from neutrino_hub.modules.cliproxyapi.ops import (
    CliproxyApiConfigApplier,
    carried_plugins,
    load_config,
    load_module_keys,
    save_config,
)
from neutrino_hub.modules.cliproxyapi.thread_turns import (
    CLAUDE_PROVIDER,
    forget_thread_turns,
    read_thread_turns,
)
from neutrino_hub.modules.cliproxyapi.usage_store import (
    USAGE_RANGE_BUCKETS,
    CliproxyApiUsageStore,
    zero_counters,
)
from neutrino_hub.modules.ai.exchange_rate import read_exchange_rate
from neutrino_hub.modules.ai.registry import AiProviderRegistry
from neutrino_hub.exceptions import (
    AgentOfflineError,
    AiAccountRefusedError,
    StreamRefusedError,
    VaultLockedError,
)
from neutrino_hub.modules.channel.constants import CHANNEL_ROLE_CLIENT
from neutrino_hub.modules.clients.ai_keys import gateway_models
from neutrino_hub.modules.clients.registry import ClientRegistry
from neutrino_hub.modules.devices.ayakaleaf import has_default_model_follower
from neutrino_hub.modules.devices.desired_state import DesiredStateStore
from neutrino_hub.modules.devices.registry import DeviceRegistry
from neutrino_hub.platforms.detect import process_controller
from neutrino_hub.utils.json_file import CONFIG_WRITE_LOCK
from neutrino_hub.web import channel_state
from neutrino_hub.web.constants import WEB_JOURNAL_LINE_LIMIT
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web.panel_runtime import PanelRuntime
from neutrino_hub.web.models import (
    AiSourceLevelsUpdate,
    ApplyChange,
    ApplyResult,
    CliproxyApiAccountRequest,
    CliproxyApiAccountsView,
    CliproxyApiAccountView,
    CliproxyApiHealthBucket,
    CliproxyApiQuotaWindowView,
    CliproxyApiJournalView,
    CliproxyApiKeyCreate,
    CliproxyApiKeyRequest,
    CliproxyApiKeyView,
    CliproxyApiLoginCode,
    CliproxyApiLoginRequest,
    CliproxyApiLoginStart,
    CliproxyApiLoginStateView,
    CliproxyApiLoginView,
    CliproxyApiPluginView,
    CliproxyApiSettingsUpdate,
    CliproxyApiStatusView,
    CliproxyApiThreadTurnsView,
    CliproxyApiUsageBucket,
    CliproxyApiUsageKey,
    CliproxyApiUsageModel,
    CliproxyApiUsageProvider,
    CliproxyApiUsageRates,
    CliproxyApiUsageTotals,
    CliproxyApiUsageView,
)

router = APIRouter(
    prefix="/api/hub/ai",
    tags=["ai"],
    dependencies=[Depends(require_session)],
)

# What each management API refusal answers with. Anything else is the gateway
# failing to answer at all, which is a 502.
ACCOUNT_ERROR_STATUS = {
    "unknown_account": status.HTTP_404_NOT_FOUND,
    "login_expired": status.HTTP_404_NOT_FOUND,
    "unsupported_kind": status.HTTP_400_BAD_REQUEST,
    "quota_read_unsupported": status.HTTP_400_BAD_REQUEST,
    "account_level_mismatch": status.HTTP_400_BAD_REQUEST,
}


@router.get("/gateway", response_model=CliproxyApiStatusView)
def read_status() -> CliproxyApiStatusView:
    """Read the AI gateway's state, probing it when it should be up.

    Returns:
        Install state, service state, keys, and what the probe found. The
        client keys are unsealed here, in full, for the panel that asked.

    Raises:
        VaultLockedError: If there is no data key to unseal them with.
    """
    return _status()


@router.get("/gateway/usage", response_model=CliproxyApiUsageView)
def usage(
    range_name: str = Query(default="day", alias="range"),
    key_id: str | None = None,
) -> CliproxyApiUsageView:
    """Read accumulated usage: rates, totals, the series, keys, providers, models.

    Args:
        range_name: ``day`` answers in 24 hourly buckets; ``week``, ``month``
            and ``year`` in 7, 30 and 365 daily ones.
        key_id: Narrow the totals, rates, series and providers to one client
            key; ``keys`` always lists every key, because the filter's own
            options are built from it.

    Returns:
        The usage view. Providers come in serving order, then the accounts the
        gateway is still holding a token file for; an account it no longer
        lists keeps its stored cells and gets no row, as a deleted provider
        does. A gateway that cannot be asked contributes no account rows.
        Models are one row per served name with a request in the range, by
        name. Every counter set carries its cost, its API value and its
        requests with no price. ``cny_per_usd`` is the exchange rate the
        page sorts by cost with, None while the hub has none.

    Raises:
        HTTPException: 400 with ``invalid_range`` for an unknown range, 404
            with ``unknown_key`` for a key neither stored nor ever seen.
    """
    if range_name not in USAGE_RANGE_BUCKETS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "invalid_range", "params": {"range": range_name}},
        )
    store = CliproxyApiUsageStore()
    key_rows = store.key_rows(range_name)
    if key_id is not None:
        known = (
            {row["key_id"] for row in key_rows}
            | {key.id for key in load_config().gateway_keys()}
            | {key.id for _, _, key in load_module_keys()}
        )
        if key_id not in known:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "unknown_key", "params": {"key": key_id}},
            )
    client_names = _client_names()
    device_names = _device_names()
    hub_key = load_config().hub_key
    provider_rows = store.provider_rows(range_name, key_id=key_id)
    return CliproxyApiUsageView(
        range=range_name,
        generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        rates=CliproxyApiUsageRates(**store.rates(key_id=key_id)),
        totals=CliproxyApiUsageTotals(**store.totals(range_name, key_id=key_id)),
        series=[
            CliproxyApiUsageBucket(**entry)
            for entry in store.series(range_name, key_id=key_id)
        ],
        keys=[
            CliproxyApiUsageKey(
                **row,
                client_name=client_names.get(row["key_id"]),
                device_name=device_names.get(row["key_id"]),
                is_hub=hub_key is not None and row["key_id"] == hub_key.id,
            )
            for row in key_rows
        ],
        providers=[
            _usage_provider(
                record, provider_rows.get(record.id) or store.empty_provider_row()
            )
            for record in AiProviderRegistry().list_records()
        ]
        + [
            _usage_account(
                account, provider_rows.get(account.name) or store.empty_provider_row()
            )
            for account in _accounts_quietly()
        ],
        models=[
            CliproxyApiUsageModel(**row)
            for row in store.model_rows(range_name, key_id=key_id)
        ],
        cny_per_usd=(read_exchange_rate() or {}).get("cny_per_usd"),
    )


@router.get("/gateway/journal", response_model=CliproxyApiJournalView)
def journal(
    lines: int = Query(default=200, ge=1, le=WEB_JOURNAL_LINE_LIMIT),
) -> CliproxyApiJournalView:
    """Read the tail of the gateway's journal.

    Args:
        lines: How many lines to return, at most :data:`WEB_JOURNAL_LINE_LIMIT`.

    Returns:
        The journal lines, most recent last.
    """
    text = process_controller().journal("cliproxyapi", line_count=lines)
    return CliproxyApiJournalView(lines=text.splitlines())


@router.post("/gateway/key/add", response_model=CliproxyApiStatusView)
def generate_key(request: CliproxyApiKeyCreate) -> CliproxyApiStatusView:
    """Generate a client key and put it into service immediately.

    Args:
        request: What the key is for.

    Returns:
        The state after the change.

    Raises:
        VaultLockedError: If there is no data key to seal the new key under.
    """
    with CONFIG_WRITE_LOCK:
        config = load_config()
        config.client_keys.append(CliproxyApiClientKey.generated(request.name))
        save_config(config)
    _apply_quietly()
    return _status()


@router.post("/gateway/key/remove", response_model=CliproxyApiStatusView)
def delete_key(
    request: CliproxyApiKeyRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> CliproxyApiStatusView:
    """Revoke a client key; whatever used it stops working now.

    A key a client program holds is minted again and handed to it, so
    revoking one here rotates it: the client holding it is pushed its state
    at once, and its tools ask for the next key on that push.

    Args:
        request: The key to revoke.
        runtime: The shared runtime, whose client sockets are told.

    Returns:
        The state after the change.

    Raises:
        HTTPException: 404 for an unknown key.
    """
    key_id = request.key_id
    with CONFIG_WRITE_LOCK:
        config = load_config()
        remaining = [key for key in config.client_keys if key.id != key_id]
        if len(remaining) == len(config.client_keys):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "unknown_key", "params": {"key": key_id}},
            )
        config.client_keys = remaining
        save_config(config)
    _apply_quietly()
    _push_key_holder(runtime, key_id)
    return _status()


def _push_key_holder(runtime: PanelRuntime, key_id: str) -> None:
    """Push its state to the client that held the key; one offline waits."""
    for client in ClientRegistry().all():
        if client.ai_key_id != key_id:
            continue
        try:
            channel_state.push_state(runtime, CHANNEL_ROLE_CLIENT, client.id)
        except (AgentOfflineError, StreamRefusedError):
            return


@router.post("/gateway/set", response_model=CliproxyApiStatusView)
def update_settings(
    request: CliproxyApiSettingsUpdate, runtime: PanelRuntime = Depends(get_runtime)
) -> CliproxyApiStatusView:
    """Change the listen port, the plugins' switches and the default model.

    A new port renders and restarts the gateway. A switch that moved is read
    by the running gateway. A new default model restarts nothing: every online
    machine whose state changes is handed its state, and the published list is
    composed again, whose ``ai`` entry carries the model to the clients.

    Args:
        request: The settings sent; one left out keeps what is stored.
        runtime: The shared runtime, whose machines and clients are told.

    Returns:
        The state after the change.

    Raises:
        HTTPException: 400 when the settings do not validate,
            ``plugin_unknown`` for a plugin the table does not have, and
            ``model_not_served`` for a default model the gateway does not
            serve.
    """
    model = request.default_model
    if model and model not in gateway_models(runtime.served_models):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "model_not_served", "params": {"model": model}},
        )
    with CONFIG_WRITE_LOCK:
        config = load_config()
        is_port_moved = request.listen_port not in (None, config.listen_port)
        if is_port_moved:
            config.listen_port = request.listen_port
        try:
            is_switch_moved = config.switch_plugins(
                {plugin.key: plugin.is_enabled for plugin in request.plugins or []}
            )
        except KeyError as error:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "plugin_unknown", "params": {"key": error.args[0]}},
            ) from error
        if model is not None:
            config.default_model = model
        try:
            config.validate()
        except ValueError as error:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "code": "gateway_settings_refused",
                    "params": {"detail": str(error)},
                },
            ) from error
        save_config(config)
    if is_port_moved:
        _apply_quietly()
    elif is_switch_moved:
        _apply_plugins_quietly()
    if model is not None:
        runtime.hand_on_gateway_change()
    return _status()


@router.post("/gateway/apply", response_model=ApplyResult)
def apply(runtime: PanelRuntime = Depends(get_runtime)) -> ApplyResult:
    """Re-render the YAML from current state and restart the gateway.

    Args:
        runtime: The shared runtime, whose open panels are told.

    Returns:
        ``gateway_not_installed`` among the changes when there was nothing
        to restart.

    Raises:
        HTTPException: 400 when the stored settings do not validate.
    """
    applier = CliproxyApiConfigApplier()
    try:
        applier.apply()
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "gateway_settings_refused",
                "params": {"detail": str(error)},
            },
        ) from error
    runtime.publish_ai_usage()
    if applier.is_installed:
        return ApplyResult(is_applied=True)
    return ApplyResult(
        is_applied=True, changes=[ApplyChange(code="gateway_not_installed")]
    )


@router.get("/gateway/account", response_model=CliproxyApiAccountsView)
def read_accounts() -> CliproxyApiAccountsView:
    """List the subscription accounts the gateway is serving with.

    Returns:
        The accounts in serving order, their levels, and the flows this
        gateway can start.

    Raises:
        HTTPException: 502 with ``gateway_unreachable`` when the gateway does
            not answer, which includes it not running yet.
    """
    accounts = _account_call(lambda client: client.list_accounts())
    reads = read_quota_store()
    turns = _thread_turns(accounts)
    return CliproxyApiAccountsView(
        accounts=[
            _account_view(account, reads.get(account.name), turns.get(account.name))
            for account in accounts
        ],
        levels=account_levels(accounts),
        login_kinds=list(CLIPROXYAPI_LOGIN_KINDS),
    )


@router.post("/gateway/account/remove", response_model=CliproxyApiAccountsView)
def delete_account(
    request: CliproxyApiAccountRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> CliproxyApiAccountsView:
    """Sign an account out; whatever it was serving stops now.

    The gateway's catalog is read again for the context lengths.

    The account's stored quota read and its counted turns go with it.

    Args:
        request: The account's token file, as the list reports it.
        runtime: The shared runtime, whose catalog reader is woken.

    Returns:
        The accounts after the change.

    Raises:
        HTTPException: 404 with ``unknown_account``, 502 with
            ``gateway_unreachable``.
    """
    _account_call(lambda client: client.delete_account(request.name))
    forget_quota_read(request.name)
    forget_thread_turns(request.name)
    runtime.model_catalog.wake()
    return read_accounts()


@router.post("/gateway/account/level/set", response_model=CliproxyApiAccountsView)
def set_account_levels(
    request: AiSourceLevelsUpdate, runtime: PanelRuntime = Depends(get_runtime)
) -> CliproxyApiAccountsView:
    """Serve the accounts in new levels, at once and with no restart.

    The gateway's catalog is read again, since the prices follow the levels.

    Args:
        request: Every account's token file once, the first level first.
        runtime: The shared runtime, whose catalog reader is woken.

    Returns:
        The accounts after the change.

    Raises:
        HTTPException: 400 with ``account_level_mismatch`` when the names are
            not the signed-in accounts, 502 with ``gateway_unreachable``.
    """
    _account_call(lambda client: client.set_levels(request.levels))
    runtime.model_catalog.wake()
    return read_accounts()


@router.post("/gateway/account/quota/scan", response_model=CliproxyApiAccountsView)
def scan_account_quota(request: CliproxyApiAccountRequest) -> CliproxyApiAccountsView:
    """Read an account's windows from its vendor through the gateway, and keep the read.

    The gateway sends the request with the account's token, through the
    account's own proxy; the hub never holds the token.

    Args:
        request: The account's token file, as the list reports it.

    Returns:
        The accounts, the read among their windows.

    Raises:
        HTTPException: 404 with ``unknown_account``, 400 with
            ``quota_read_unsupported {provider}`` for a login with no read,
            502 with ``quota_read_failed {status}`` and
            ``quota_read_unparsed``, each keeping the stored read, and 502
            with ``gateway_unreachable``.
    """

    def scan(client: CliproxyApiAccountClient) -> list:
        for account in client.list_accounts():
            if account.name == request.name:
                return client.read_quota(account)
        raise AiAccountRefusedError("unknown_account", name=request.name)

    store_quota_read(request.name, _account_call(scan))
    return read_accounts()


@router.post("/gateway/account/disable", response_model=CliproxyApiAccountsView)
def pause_account(request: CliproxyApiAccountRequest) -> CliproxyApiAccountsView:
    """Pause an account: the gateway stops serving it at once and keeps its token.

    Args:
        request: The account's token file, as the list reports it.

    Returns:
        The accounts after the change.

    Raises:
        HTTPException: 404 with ``unknown_account``, 502 with
            ``gateway_unreachable``.
    """
    _account_call(lambda client: client.set_disabled(request.name, is_disabled=True))
    return read_accounts()


@router.post("/gateway/account/enable", response_model=CliproxyApiAccountsView)
def resume_account(request: CliproxyApiAccountRequest) -> CliproxyApiAccountsView:
    """Resume a paused account.

    Args:
        request: The account's token file, as the list reports it.

    Returns:
        The accounts after the change.

    Raises:
        HTTPException: 404 with ``unknown_account``, 502 with
            ``gateway_unreachable``.
    """
    _account_call(lambda client: client.set_disabled(request.name, is_disabled=False))
    return read_accounts()


@router.post("/gateway/account_login/start", response_model=CliproxyApiLoginView)
def start_login(request: CliproxyApiLoginStart) -> CliproxyApiLoginView:
    """Begin a login and answer with what the person has to open.

    Args:
        request: Which flow to start.

    Returns:
        The flow, carrying the URL and the handle to poll.

    Raises:
        HTTPException: 400 with ``unsupported_kind`` for a flow this gateway
            does not carry, 502 with ``gateway_unreachable``.
    """
    login = _account_call(lambda client: client.start_login(request.kind))
    return CliproxyApiLoginView(**vars(login))


@router.get("/gateway/account_login", response_model=CliproxyApiLoginStateView)
def read_login(
    state: str, runtime: PanelRuntime = Depends(get_runtime)
) -> CliproxyApiLoginStateView:
    """Ask where a login has got to.

    A login that completed has the gateway's catalog read again for the
    context lengths.

    Args:
        state: The handle the start returned.
        runtime: The shared runtime, whose catalog reader is woken.

    Returns:
        ``pending`` while it is open, then ``complete`` or ``failed``.

    Raises:
        HTTPException: 404 with ``login_expired`` when the gateway's session
            for the flow ended first, 502 with ``gateway_unreachable``.
    """
    login = _account_call(lambda client: client.read_login(state))
    if login.status == LOGIN_COMPLETE:
        runtime.model_catalog.wake()
    return CliproxyApiLoginStateView(**vars(login))


@router.post(
    "/gateway/account_login/code/set", response_model=CliproxyApiLoginStateView
)
def submit_login_code(
    request: CliproxyApiLoginCode, runtime: PanelRuntime = Depends(get_runtime)
) -> CliproxyApiLoginStateView:
    """Hand back the code a redirect flow's browser came away with.

    The gateway exchanges it behind the call, so the answer is the flow's
    state as it stands and the outcome arrives on a later poll.

    Args:
        request: The handle the start returned, and the code, or the whole
            address the browser was sent to.
        runtime: The shared runtime, as :func:`read_login` takes it.

    Returns:
        Where the login has got to right now.

    Raises:
        HTTPException: 404 with ``login_expired`` when the gateway no longer
            holds the flow, 502 with ``gateway_unreachable``.
    """
    _account_call(lambda client: client.submit_code(request.state, request.code))
    return read_login(request.state, runtime)


@router.post("/gateway/account_login/stop", status_code=status.HTTP_204_NO_CONTENT)
def cancel_login(request: CliproxyApiLoginRequest) -> None:
    """Drop a login nobody finished.

    Args:
        request: The handle the start returned.

    Raises:
        HTTPException: 404 with ``login_expired`` when the gateway has already
            forgotten it, 502 with ``gateway_unreachable``.
    """
    _account_call(lambda client: client.cancel_login(request.state))


def _account_client() -> CliproxyApiAccountClient:
    """A client aimed at this box's gateway, with the key it was rendered with.

    Resolving rather than reading: a box whose working copy is gone still has
    the sealed key beside its configuration, and a panel that refuses until
    somebody runs an apply is a panel refusing over a file it can write
    itself.
    """
    return CliproxyApiAccountClient(
        port=load_config().listen_port, management_key=resolve_management_key()
    )


def _account_call(action):
    """Run one management API call, wording its refusal as the panel's own.

    Args:
        action: What to do with the client.

    Returns:
        Whatever the action returned.

    Raises:
        HTTPException: Carrying ``{code, params}``; 404 for an account or a
            login the gateway does not have, 400 for a flow it cannot start,
            502 for a gateway that does not answer.
    """
    try:
        return action(_account_client())
    except AiAccountRefusedError as error:
        raise HTTPException(
            status_code=ACCOUNT_ERROR_STATUS.get(
                error.code, status.HTTP_502_BAD_GATEWAY
            ),
            detail={"code": error.code, "params": error.params},
        ) from error


def _accounts_quietly() -> list[CliproxyApiAccount]:
    """Every signed-in account, empty where the gateway cannot be asked.

    Returns:
        The accounts. A page that is mostly about something else does not fail
        because the gateway is down, so the refusal is swallowed here.
    """
    try:
        return _account_client().list_accounts()
    except AiAccountRefusedError:
        return []


def _account_count() -> int:
    """How many accounts are signed in, 0 when the gateway cannot say."""
    return len(_accounts_quietly())


def _apply_quietly() -> None:
    """Apply after a key or settings change; the status reflects failures."""
    try:
        CliproxyApiConfigApplier().apply()
    except ValueError:
        return


def _apply_plugins_quietly() -> None:
    """Hand the gateway the plugins' switches; the status reflects failures."""
    try:
        CliproxyApiConfigApplier().apply_plugins()
    except ValueError:
        return


def _plugin_views(config, *, is_active: bool) -> list[CliproxyApiPluginView]:
    """Each plugin whose library this hub has, with its switch and its fault."""
    loaded = _account_client().loaded_plugins() if is_active else None
    views = []
    for plugin in carried_plugins():
        view = CliproxyApiPluginView(
            key=plugin.key, is_enabled=config.is_plugin_enabled(plugin)
        )
        if view.is_enabled and loaded is not None and not loaded.get(plugin.id):
            view.fault = ApplyChange(code="plugin_not_loaded")
        views.append(view)
    return views


def _status() -> CliproxyApiStatusView:
    applier = CliproxyApiConfigApplier()
    config = load_config()
    service = process_controller().status("cliproxyapi")
    keys = [_key_view(key) for key in config.client_keys]
    is_reachable = False
    probe: dict | None = None
    served_models: list[str] = []
    if service.is_active:
        is_reachable, probe, served_models = applier.probe(
            port=config.listen_port, client_key=config.probe_key()
        )
    providers = AiProviderRegistry().list_records()
    today = CliproxyApiUsageStore().today_counters()
    return CliproxyApiStatusView(
        is_installed=applier.is_installed,
        is_active=service.is_active,
        listen_port=config.listen_port,
        client_keys=keys,
        is_reachable=is_reachable,
        probe_code="" if probe is None else probe["code"],
        probe_params={} if probe is None else probe["params"],
        served_models=served_models,
        enabled_provider_count=sum(
            1 for p in providers if p.is_enabled and p.secret_id
        ),
        is_serving_stale=applier.is_serving_stale,
        requests_today=today["requests"],
        tokens_today=today["input_tokens"] + today["output_tokens"],
        cost_today=today["cost"],
        api_value_today=today["api_value"],
        account_count=_account_count() if service.is_active else 0,
        default_model=config.default_model,
        has_ayakaleaf_on_default=has_default_model_follower(
            DesiredStateStore(),
            [device.id for device in DeviceRegistry().all_stored()],
        ),
        plugins=_plugin_views(config, is_active=service.is_active),
    )


def _key_view(key: CliproxyApiClientKey) -> CliproxyApiKeyView:
    """One client key, unsealed for the panel that asked for it.

    Args:
        key: The stored record.

    Returns:
        The view. A record whose seal does not open still gets a row, without
        key material, so the page can name it and revoke it.

    Raises:
        VaultLockedError: If there is no data key on this box.
    """
    try:
        material = key.open_key()
    except VaultLockedError:
        raise
    except ValueError:
        material = ""
    return CliproxyApiKeyView(
        id=key.id, name=key.name, key=material, created_at=key.created_at
    )


def _client_names() -> dict[str, str]:
    """Client key id to the name of the client holding it, as of now."""
    return {
        client.ai_key_id: client.name
        for client in ClientRegistry().all()
        if client.ai_key_id
    }


def _device_names() -> dict[str, str]:
    """Device key id, or a device's container module key id, to the name of the device holding it, as of now."""
    registry = DeviceRegistry()
    held = [*load_config().device_keys.items()]
    held += [(device_id, key) for device_id, _, key in load_module_keys()]
    names = {}
    for device_id, key in held:
        device = registry.get(device_id)
        names[key.id] = (device.name if device is not None else "") or device_id
    return names


def _thread_turns(accounts: list[CliproxyApiAccount]) -> dict:
    """The Claude accounts' counted turns by token file, empty while the incremental plugin is off."""
    held = read_thread_turns()
    turns = {
        account.name: held[account.name]
        for account in accounts
        if account.provider.lower() == CLAUDE_PROVIDER and account.name in held
    }
    if turns and _account_client().continued_requests() is None:
        return {}
    return turns


def _account_view(
    account: CliproxyApiAccount, read: "dict | None", turns: "dict | None"
) -> CliproxyApiAccountView:
    """One account's row: the gateway's record, its windows from the signals and its stored read, and its counted turns."""
    return CliproxyApiAccountView(
        name=account.name,
        provider=account.provider,
        label=account.label,
        email=account.email,
        account_type=account.account_type,
        status=account.status,
        status_message=account.status_message,
        is_disabled=account.is_disabled,
        is_unavailable=account.is_unavailable,
        next_retry_after=account.next_retry_after,
        plan=account.plan,
        subscription_ends_at=account.subscription_ends_at,
        has_quota_read=has_quota_read(account.provider),
        windows=[
            CliproxyApiQuotaWindowView(**window)
            for window in merged_windows(account.signal_windows, read)
        ],
        thread_turns=turns and CliproxyApiThreadTurnsView(**turns),
        failed_count=account.failed_count,
        success_count=account.success_count,
        created_at=account.created_at,
        updated_at=account.updated_at,
    )


def _usage_provider(record, row: dict) -> CliproxyApiUsageProvider:
    """One provider's usage row, from a stored or an empty row."""
    return CliproxyApiUsageProvider(
        provider_id=record.id,
        name=record.name,
        kind=record.kind,
        first_seen_at=row["first_seen_at"],
        last_seen_at=row["last_seen_at"],
        health=[CliproxyApiHealthBucket(**bucket) for bucket in row["health"]],
        **{field: row[field] for field in zero_counters()},
    )


def _usage_account(account: CliproxyApiAccount, row: dict) -> CliproxyApiUsageProvider:
    """One account's usage row, named the way the Sources panel names it."""
    return CliproxyApiUsageProvider(
        provider_id=account.name,
        name=account.label or account.email or account.name,
        kind=account.provider,
        is_account=True,
        first_seen_at=row["first_seen_at"],
        last_seen_at=row["last_seen_at"],
        health=[CliproxyApiHealthBucket(**bucket) for bucket in row["health"]],
        **{field: row[field] for field in zero_counters()},
    )
