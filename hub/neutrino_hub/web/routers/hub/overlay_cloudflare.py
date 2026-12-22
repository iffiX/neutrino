"""The Cloudflare Tunnel section of the Access page.

The person's API token is checked with Cloudflare and stored sealed in
``config/overlay/cloudflare.json``; the apply creates the tunnel, its ingress
and the hostname's record; forgetting the token deletes the record and the
tunnel. The view reads the file, the running cloudflared and the zones the
token listed, and lists them from Cloudflare once after the hub starts.
"""

import asyncio
import subprocess

from fastapi import APIRouter, Depends, HTTPException, status

from neutrino_hub.exceptions import CloudflareApiError
from neutrino_hub.modules.cloudflare.api import CloudflareApi
from neutrino_hub.modules.cloudflare.config import (
    CloudflareConfig,
    read_cloudflare,
    write_cloudflare,
)
from neutrino_hub.modules.cloudflare.constants import (
    CLOUDFLARE_CODE_API_FAILED,
    CLOUDFLARE_CODE_HOSTNAME_TAKEN,
    CLOUDFLARE_CODE_NO_TOKEN,
    CLOUDFLARE_CODE_TOKEN_REFUSED,
    CLOUDFLARE_CODE_UNREACHABLE,
    CLOUDFLARE_CODE_ZONE_UNKNOWN,
    CLOUDFLARE_STATE_HOSTNAME_TAKEN,
    CLOUDFLARE_STATE_TOKEN_REFUSED,
)
from neutrino_hub.modules.cloudflare.ops import checked_subdomain, set_up, tear_down
from neutrino_hub.utils.subprocess_run import command_failure_text
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web.identity import hub_name
from neutrino_hub.web.models import (
    CloudflareSetRequest,
    CloudflareTokenSetRequest,
    CloudflareView,
)
from neutrino_hub.web.panel_runtime import PanelRuntime

router = APIRouter(
    prefix="/api/hub/overlay", tags=["overlay"], dependencies=[Depends(require_session)]
)

# The status each coded refusal answers with; any other is 400.
CLOUDFLARE_STATUS_OF = {
    CLOUDFLARE_CODE_HOSTNAME_TAKEN: status.HTTP_409_CONFLICT,
    CLOUDFLARE_CODE_NO_TOKEN: status.HTTP_409_CONFLICT,
    CLOUDFLARE_CODE_API_FAILED: status.HTTP_502_BAD_GATEWAY,
    CLOUDFLARE_CODE_UNREACHABLE: status.HTTP_502_BAD_GATEWAY,
}


@router.get("/cloudflare", response_model=CloudflareView)
async def read_state(runtime: PanelRuntime = Depends(get_runtime)) -> CloudflareView:
    """Read Cloudflare Tunnel's settings and where it stands.

    Args:
        runtime: The shared runtime.

    Returns:
        The view.
    """
    return await asyncio.to_thread(cloudflare_view, runtime)


@router.post("/cloudflare/set", response_model=CloudflareView)
async def set_tunnel(
    request: CloudflareSetRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> CloudflareView:
    """Keep a token and set the tunnel up at a hostname.

    A token is stored once Cloudflare lists its zones. A zone and a
    subdomain that name another hostname than the one set up, or one not
    set up yet, create the tunnel, its ingress and the hostname's record;
    then cloudflared starts again and every peer is given the new ``urls``.

    Args:
        request: The token, empty to keep the stored one; the zone and the
            subdomain, both empty to keep the hostname.
        runtime: The shared runtime.

    Returns:
        The view afterwards.

    Raises:
        HTTPException: 409 ``cloudflare_no_token`` with no token given or
            stored; 400 ``cloudflare_token_refused {detail}``,
            ``cloudflare_zone_unknown {zone}`` or
            ``cloudflare_subdomain_invalid {subdomain}``; 409
            ``cloudflare_hostname_taken {hostname, detail}``; 502
            ``cloudflare_api_failed {detail}`` or ``cloudflare_unreachable
            {detail}``, or ``overlay_switch_failed {detail}`` when the
            converge step fails.
    """
    token = request.token.strip()
    zone = request.zone.strip().lower()
    config = read_cloudflare()
    if not token and not config.has_token:
        raise _refusal(CloudflareApiError(CLOUDFLARE_CODE_NO_TOKEN))
    subdomain = ""
    if zone or request.subdomain.strip():
        try:
            subdomain = checked_subdomain(request.subdomain)
        except CloudflareApiError as error:
            raise _refusal(error) from error
        if not zone:
            raise _refusal(CloudflareApiError(CLOUDFLARE_CODE_ZONE_UNKNOWN, zone=zone))
    api = CloudflareApi(token or config.token())
    try:
        zones = await asyncio.to_thread(api.zones)
    except CloudflareApiError as error:
        if not token:
            _note(runtime, error)
        raise _refusal(error) from error
    if token:
        config.set_token(token)
        write_cloudflare(config)
    runtime.cloudflare_zones = zones
    runtime.cloudflare_status.note_refusal("", "")
    hostname = f"{subdomain}.{zone}" if subdomain else ""
    if hostname and not (hostname == config.hostname and config.is_configured):
        try:
            await asyncio.to_thread(
                set_up,
                api,
                config,
                zones=zones,
                zone=zone,
                subdomain=subdomain,
                hub_name=_hub_name(),
                store=write_cloudflare,
            )
        except CloudflareApiError as error:
            _note(runtime, error)
            raise _refusal(error) from error
    await _apply(runtime, is_restarted=True)
    return await asyncio.to_thread(cloudflare_view, runtime)


@router.post("/cloudflare/token/set", response_model=CloudflareView)
async def set_token(
    request: CloudflareTokenSetRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> CloudflareView:
    """Keep a new token, or forget the stored one with the tunnel and its
    record.

    Forgetting stops cloudflared, deletes the hostname's record and the
    tunnel at Cloudflare, clears every setting but the switch, and gives
    every peer the ``urls`` without the tunnel's address. A token Cloudflare
    refuses deletes nothing there and is forgotten all the same.

    Args:
        request: The token; empty forgets.
        runtime: The shared runtime.

    Returns:
        The view afterwards.

    Raises:
        HTTPException: As :func:`set_tunnel` for a token given; 502
            ``cloudflare_api_failed {detail}`` or ``cloudflare_unreachable
            {detail}`` when the record or the tunnel could not be deleted,
            which keeps every setting.
    """
    if request.token.strip():
        config = read_cloudflare()
        return await set_tunnel(
            CloudflareSetRequest(
                token=request.token, zone=config.zone, subdomain=config.subdomain
            ),
            runtime,
        )
    config = read_cloudflare()
    if config.has_token:
        stopped = CloudflareConfig(is_enabled=False)
        await asyncio.to_thread(runtime.apply_cloudflare, config=stopped)
        try:
            await asyncio.to_thread(tear_down, CloudflareApi(config.token()), config)
        except CloudflareApiError as error:
            if error.code != CLOUDFLARE_CODE_TOKEN_REFUSED:
                await _apply(runtime)
                raise _refusal(error) from error
    config.forget()
    write_cloudflare(config)
    runtime.cloudflare_zones = None
    runtime.cloudflare_status.note_refusal("", "")
    await _apply(runtime)
    return await asyncio.to_thread(cloudflare_view, runtime)


def cloudflare_view(runtime: PanelRuntime) -> CloudflareView:
    """The view, from the file, cloudflared and the zones the token listed.

    The zones are listed from Cloudflare when a token is stored and none
    were listed since the hub started.

    Args:
        runtime: The shared runtime.

    Returns:
        The view.
    """
    config = read_cloudflare()
    if config.has_token and runtime.cloudflare_zones is None:
        runtime.cloudflare_zones = []
        try:
            runtime.cloudflare_zones = CloudflareApi(config.token()).zones()
        except CloudflareApiError as error:
            _note(runtime, error)
    seen = runtime.cloudflare_status.view(config)
    return CloudflareView(
        is_enabled=config.is_enabled,
        has_token=config.has_token,
        zones=(
            [zone.name for zone in runtime.cloudflare_zones or []]
            if config.has_token
            else []
        ),
        zone=config.zone,
        subdomain=config.subdomain,
        tunnel_name=config.tunnel_name,
        connections=seen["connections"],
        url=config.url,
        state=seen["state"],
        last_error=seen["last_error"],
    )


async def _apply(runtime: PanelRuntime, *, is_restarted: bool = False) -> None:
    """Run cloudflared as stored and the converge step, their failure as
    ``overlay_switch_failed``.

    Raises:
        HTTPException: 502 ``overlay_switch_failed {detail}``.
    """
    try:
        await asyncio.to_thread(runtime.apply_cloudflare, is_restarted=is_restarted)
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
                "code": "overlay_switch_failed",
                "params": {"detail": command_failure_text(error)},
            },
        ) from error


def _note(runtime: PanelRuntime, error: CloudflareApiError) -> None:
    """Keep the state a refusal of the stored token or of the hostname leaves."""
    state = {
        CLOUDFLARE_CODE_TOKEN_REFUSED: CLOUDFLARE_STATE_TOKEN_REFUSED,
        CLOUDFLARE_CODE_HOSTNAME_TAKEN: CLOUDFLARE_STATE_HOSTNAME_TAKEN,
    }.get(error.code)
    if state:
        runtime.cloudflare_status.note_refusal(state, error.params.get("detail", ""))


def _refusal(error: CloudflareApiError) -> HTTPException:
    """The HTTP refusal of a coded Cloudflare refusal."""
    return HTTPException(
        status_code=CLOUDFLARE_STATUS_OF.get(error.code, status.HTTP_400_BAD_REQUEST),
        detail={"code": error.code, "params": error.params},
    )


def _hub_name() -> str:
    """The hub's own name; empty when its identity does not read."""
    try:
        return hub_name()
    except (FileNotFoundError, ValueError):
        return ""
