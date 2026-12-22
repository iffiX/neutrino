"""The own frp server section of the Access page.

The server, its ports and TLS are stored in ``config/overlay/frps.json`` with
the token sealed beside them; frpc's file is rendered from them and frpc
starts again on it. The view reads the file and the running frpc and calls
nobody.
"""

import asyncio
import subprocess

from fastapi import APIRouter, Depends, HTTPException, status

from neutrino_hub.modules.frp.config import read_frps, write_frps
from neutrino_hub.modules.frp.constants import (
    FRP_CODE_SERVER_HOST_INVALID,
    FRP_PORT_MAX,
    FRP_PORT_MIN,
    FRP_SERVER,
)
from neutrino_hub.modules.overlay.direct_config import is_public_host_refused
from neutrino_hub.utils.subprocess_run import command_failure_text
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web.models import FrpsSetRequest, FrpsTokenSetRequest, FrpsView
from neutrino_hub.web.panel_runtime import PanelRuntime
from neutrino_hub.web.routers.hub.overlay_sakurafrp import converge

router = APIRouter(
    prefix="/api/hub/overlay", tags=["overlay"], dependencies=[Depends(require_session)]
)


@router.get("/frps", response_model=FrpsView)
def read_state(runtime: PanelRuntime = Depends(get_runtime)) -> FrpsView:
    """Read the own frp server's settings and where it stands.

    Args:
        runtime: The shared runtime.

    Returns:
        The view.
    """
    return frps_view(runtime)


@router.post("/frps/set", response_model=FrpsView)
async def update_settings(
    request: FrpsSetRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> FrpsView:
    """Store the server, its ports, TLS and a new token, and connect again.

    Args:
        request: The settings; an empty host names no server, and an empty
            token keeps the stored one.
        runtime: The shared runtime.

    Returns:
        The view afterwards.

    Raises:
        HTTPException: 400 ``frps_host_invalid {host}`` for a host that is
            neither an address nor a host name, ``port_out_of_range
            {minimum, maximum, value}``; 409 ``vault_locked`` for a token
            while the vault is locked; 502 ``overlay_switch_failed {detail}``
            when frpc or the converge step fails.
    """
    host = request.host.strip()
    if is_public_host_refused(host):
        raise _bad_request(FRP_CODE_SERVER_HOST_INVALID, host=request.host)
    for port in (request.server_port, request.public_port):
        if not FRP_PORT_MIN <= port <= FRP_PORT_MAX:
            raise _bad_request(
                "port_out_of_range",
                minimum=FRP_PORT_MIN,
                maximum=FRP_PORT_MAX,
                value=port,
            )
    config = read_frps()
    config.host = host
    config.server_port = request.server_port
    config.public_port = request.public_port
    config.is_tls_enabled = request.is_tls_enabled
    token = request.token.strip()
    if token:
        config.set_token(token)
    write_frps(config)
    await _apply(runtime)
    return frps_view(runtime)


@router.post("/frps/token/set", response_model=FrpsView)
async def set_token(
    request: FrpsTokenSetRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> FrpsView:
    """Replace the server's token, or forget it so frpc logs in without one.

    Args:
        request: The token; empty forgets the stored one.
        runtime: The shared runtime.

    Returns:
        The view afterwards.

    Raises:
        HTTPException: 409 ``vault_locked`` for a token while the vault is
            locked; 502 ``overlay_switch_failed {detail}`` when frpc or the
            converge step fails.
    """
    config = read_frps()
    config.set_token(request.token.strip())
    write_frps(config)
    await _apply(runtime)
    return frps_view(runtime)


def frps_view(runtime: PanelRuntime) -> FrpsView:
    """The own frp server's view, from its file and its monitor.

    Args:
        runtime: The shared runtime.

    Returns:
        The view.
    """
    config = read_frps()
    seen = runtime.frp_monitors[FRP_SERVER].view()
    return FrpsView(
        is_enabled=config.is_enabled,
        host=config.host,
        server_port=config.server_port,
        has_token=config.has_token,
        public_port=config.public_port,
        is_tls_enabled=config.is_tls_enabled,
        url=config.url,
        state=seen["state"],
        last_error=seen["last_error"],
        checked_at=seen["checked_at"],
    )


async def _apply(runtime: PanelRuntime) -> None:
    """Start frpc again on the stored settings and run the converge step.

    Raises:
        HTTPException: 502 ``overlay_switch_failed {detail}``.
    """
    try:
        await asyncio.to_thread(runtime.apply_frp, FRP_SERVER, is_restarted=True)
    except (subprocess.SubprocessError, OSError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={
                "code": "overlay_switch_failed",
                "params": {"detail": command_failure_text(error)},
            },
        ) from error
    await converge(runtime)


def _bad_request(code: str, **params) -> HTTPException:
    """One 400 carrying the name of what was refused."""
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail={"code": code, "params": params},
    )
