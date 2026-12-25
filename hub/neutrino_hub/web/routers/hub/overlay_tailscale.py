"""The Tailscale section of the Access page: the OAuth client, joining and
leaving, the routes to approve, and the peers.

The hub joins the tailnet as a device tagged by the OAuth client, with a
key it makes itself; the same client makes every client's one-time key.
The subnet routes the hub offers are approved in Tailscale's console.
"""

import asyncio
import subprocess

from fastapi import APIRouter, Depends, HTTPException, status

from neutrino_hub.exceptions import TailscaleApiError, VaultLockedError
from neutrino_hub.modules.overlay.config import enabled_providers
from neutrino_hub.modules.overlay.constants import OVERLAY_TAILSCALE
from neutrino_hub.modules.tailscale.config import (
    TailscaleConfig,
    checked_client_id,
    checked_tag,
    read_tailscale,
    write_tailscale,
)
from neutrino_hub.modules.tailscale.constants import (
    TAILSCALE_CODE_JOIN_FAILED,
    TAILSCALE_STATE_CONNECTED,
    TAILSCALE_STATE_CONNECTING,
    TAILSCALE_STATE_DISABLED,
    TAILSCALE_STATE_NOT_CONFIGURED,
    TAILSCALE_STATE_OF_CODE,
    TAILSCALE_STATE_VAULT_LOCKED,
)
from neutrino_hub.modules.tailscale.ops import (
    JOIN_RECORD,
    TailscaleSession,
    TailscaleStatus,
    TailscaleStatusReader,
)
from neutrino_hub.modules.tailscale.overlay_part import offered_routes
from neutrino_hub.utils.subprocess_run import command_failure_text
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web.models import (
    OverlayRoutesSetRequest,
    TailscaleOAuthSetRequest,
    TailscalePeerView,
    TailscaleSecretSetRequest,
    TailscaleView,
)
from neutrino_hub.web.panel_runtime import PanelRuntime
from neutrino_hub.web.routers.hub.overlay import routes_view, set_routes

router = APIRouter(
    prefix="/api/hub/overlay", tags=["overlay"], dependencies=[Depends(require_session)]
)


@router.get("/tailscale", response_model=TailscaleView)
def read_status(runtime: PanelRuntime = Depends(get_runtime)) -> TailscaleView:
    """Read where the hub stands on the tailnet.

    Args:
        runtime: The shared runtime.

    Returns:
        The OAuth client as stored, the state, the hub's address and name,
        the peers, and the networks offered as routes.
    """
    config = read_tailscale()
    is_enabled = OVERLAY_TAILSCALE in enabled_providers(runtime.network())
    survey = TailscaleStatusReader().survey() if is_enabled else None
    state = tailscale_state(config, survey, is_enabled=is_enabled)
    outcome = JOIN_RECORD.get()
    is_joined = survey is not None and survey.is_running
    return TailscaleView(
        is_installed=survey is not None and survey.is_installed,
        version=survey.version if survey is not None else "",
        state=state,
        client_id=config.client_id,
        has_client_secret=config.has_client_secret,
        tag=config.tag,
        fqdn=survey.fqdn if is_joined else "",
        address=survey.address if is_joined else "",
        last_error="" if state == TAILSCALE_STATE_CONNECTED else outcome.detail,
        peers=[_peer_view(runtime, peer) for peer in survey.peers] if is_joined else [],
        lan_subnets=offered_routes(),
        routes=routes_view(runtime, OVERLAY_TAILSCALE),
    )


@router.post("/tailscale/route/set", response_model=TailscaleView)
async def set_tailscale_routes(
    request: OverlayRoutesSetRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> TailscaleView:
    """Turn the switch that tries to accept the tailnet's routes on or off.

    Args:
        request: The switch.
        runtime: The shared runtime.

    Returns:
        The state afterwards, with what the switch gave.
    """
    await set_routes(runtime, OVERLAY_TAILSCALE, request)
    return await asyncio.to_thread(read_status, runtime)


def tailscale_state(
    config: TailscaleConfig, survey: "TailscaleStatus | None", *, is_enabled: bool
) -> str:
    """The one word the section's badge shows.

    Args:
        config: The stored OAuth client.
        survey: What the daemon reports; None while Tailscale is off.
        is_enabled: Whether Tailscale is on.

    Returns:
        One of the Tailscale state codes.
    """
    if not is_enabled or survey is None:
        return TAILSCALE_STATE_DISABLED
    if survey.is_running:
        return TAILSCALE_STATE_CONNECTED
    if not survey.is_logged_in and not config.is_configured:
        return TAILSCALE_STATE_NOT_CONFIGURED
    outcome = JOIN_RECORD.get()
    if outcome.code in TAILSCALE_STATE_OF_CODE:
        return TAILSCALE_STATE_OF_CODE[outcome.code]
    if not survey.is_logged_in:
        try:
            config.client_secret()
        except VaultLockedError:
            return TAILSCALE_STATE_VAULT_LOCKED
        except ValueError:
            return TAILSCALE_STATE_NOT_CONFIGURED
    return TAILSCALE_STATE_CONNECTING


def _peer_view(runtime: PanelRuntime, peer) -> TailscalePeerView:
    """One peer, with the round trip the hub measured to a relayed one."""
    view = TailscalePeerView(**vars(peer))
    if view.latency_ms is None and view.is_relayed and view.address:
        measured = runtime.peer_latencies.latency_of(view.address)
        if measured is not None:
            view.latency_ms = max(1, round(measured))
    return view


@router.post("/tailscale/oauth/set", response_model=TailscaleView)
async def set_oauth(
    request: TailscaleOAuthSetRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> TailscaleView:
    """Store the OAuth client, and join the tailnet with a key it makes.

    A new client ID or tag takes the hub off the tailnet first and joins it
    again as the new device; a new secret alone keeps the hub's device.

    Args:
        request: The client ID, the secret, empty to keep the stored one,
            and the tag.
        runtime: The shared runtime.

    Returns:
        The state afterwards; a refusal by Tailscale is its state and its
        words.

    Raises:
        HTTPException: 400 ``tailscale_invalid {field}`` for an ID or a tag
            Tailscale does not take, or with no secret stored or given; 502
            ``tailscale_join_failed {detail}`` when the daemon refuses the
            join, or ``command_failed {detail}`` when the converge step
            fails.
        VaultLockedError: If there is no data key to seal the secret under.
    """
    try:
        client_id = checked_client_id(request.client_id)
        tag = checked_tag(request.tag)
    except ValueError as error:
        raise _invalid(str(error.args[1])) from error
    config = read_tailscale()
    is_new_device = (client_id, tag) != (config.client_id, config.tag)
    if request.client_secret.strip():
        config.set_client_secret(request.client_secret.strip())
    elif not config.has_client_secret:
        raise _invalid("client_secret")
    config.client_id = client_id
    config.tag = tag
    write_tailscale(config)
    JOIN_RECORD.set()
    if OVERLAY_TAILSCALE in enabled_providers(runtime.network()):
        survey = TailscaleStatusReader().survey()
        if is_new_device or not survey.is_logged_in:
            await _join(config, is_fresh=survey.is_logged_in)
    await _converge(runtime)
    return read_status(runtime)


@router.post("/tailscale/client_secret/set", response_model=TailscaleView)
async def set_client_secret(
    request: TailscaleSecretSetRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> TailscaleView:
    """Replace the stored secret, or forget it; the hub stays on the tailnet.

    Args:
        request: The new secret; empty forgets the stored one.
        runtime: The shared runtime.

    Returns:
        The state afterwards.

    Raises:
        VaultLockedError: If there is no data key to seal the secret under.
        HTTPException: 502 ``command_failed {detail}`` when the converge
            step fails.
    """
    config = read_tailscale()
    config.set_client_secret(request.client_secret.strip())
    write_tailscale(config)
    JOIN_RECORD.set()
    await _converge(runtime)
    return read_status(runtime)


@router.post("/tailscale/leave", response_model=TailscaleView)
async def leave(runtime: PanelRuntime = Depends(get_runtime)) -> TailscaleView:
    """Delete the hub's device from the tailnet and forget the OAuth client.

    Args:
        runtime: The shared runtime.

    Returns:
        The state afterwards.

    Raises:
        HTTPException: 502 ``overlay_leave_failed {detail}`` when the daemon
            refuses, or ``command_failed {detail}`` when the converge step
            fails.
    """
    if OVERLAY_TAILSCALE in enabled_providers(runtime.network()):
        try:
            await asyncio.to_thread(TailscaleSession().leave)
        except (subprocess.SubprocessError, OSError) as error:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail={
                    "code": "overlay_leave_failed",
                    "params": {"detail": command_failure_text(error)},
                },
            ) from error
    config = read_tailscale()
    config.forget()
    write_tailscale(config)
    await _converge(runtime)
    return read_status(runtime)


async def _join(config: TailscaleConfig, *, is_fresh: bool) -> None:
    """Join with a new key; a refusal by Tailscale is kept for the view.

    Args:
        config: The stored OAuth client.
        is_fresh: Whether to delete the device the daemon holds first.

    Raises:
        HTTPException: 502 ``tailscale_join_failed {detail}`` when the
            daemon refuses.
    """
    session = TailscaleSession()
    try:
        if is_fresh:
            await asyncio.to_thread(session.leave)
        await asyncio.to_thread(session.join, config, offered_routes())
    except (TailscaleApiError, VaultLockedError, ValueError):
        return
    except (subprocess.SubprocessError, OSError) as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={
                "code": TAILSCALE_CODE_JOIN_FAILED,
                "params": {"detail": JOIN_RECORD.get().detail},
            },
        ) from error


def _invalid(field: str) -> HTTPException:
    """The 400 for one field Tailscale does not take."""
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail={"code": "tailscale_invalid", "params": {"field": field}},
    )


async def _converge(runtime: PanelRuntime) -> None:
    """Converge on the new settings.

    Args:
        runtime: The shared runtime.

    Raises:
        HTTPException: 502 ``command_failed {detail}`` when the converge
            step fails.
    """
    try:
        await runtime.converge_network()
    except (
        subprocess.SubprocessError,
        OSError,
        RuntimeError,
        TimeoutError,
        ValueError,
    ) as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={
                "code": "command_failed",
                "params": {"detail": command_failure_text(error)},
            },
        ) from error
