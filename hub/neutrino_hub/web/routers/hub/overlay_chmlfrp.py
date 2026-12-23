"""The ChmlFrp section of the Access page.

The account is signed in through QZhua Account's device login, whose
refresh token is stored sealed in ``config/overlay/chmlfrp.json``; the
tunnel list and the pick are SakuraFrp's, against ChmlFrp under the access
token the sign-in keeps.
"""

import asyncio

from fastapi import APIRouter, Depends

from neutrino_hub.exceptions import FrpVendorError
from neutrino_hub.modules.frp.config import read_frp, write_frp
from neutrino_hub.modules.frp.constants import FRP_CHMLFRP
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web.models import (
    FrpLoginVendorView,
    FrpLoginView,
    FrpTunnelListView,
    FrpTunnelSetRequest,
)
from neutrino_hub.web.panel_runtime import PanelRuntime
from neutrino_hub.web.routers.hub.overlay_sakurafrp import (
    converge,
    frp_refusal,
    frp_view_fields,
    tunnel_list,
    tunnel_set,
)

router = APIRouter(
    prefix="/api/hub/overlay", tags=["overlay"], dependencies=[Depends(require_session)]
)


@router.get("/chmlfrp", response_model=FrpLoginVendorView)
def read_state(runtime: PanelRuntime = Depends(get_runtime)) -> FrpLoginVendorView:
    """Read ChmlFrp's settings, its login and where it stands, calling nobody.

    Args:
        runtime: The shared runtime.

    Returns:
        The view.
    """
    return chmlfrp_view(runtime)


@router.post("/chmlfrp/login/start", response_model=FrpLoginVendorView)
async def start_login(
    runtime: PanelRuntime = Depends(get_runtime),
) -> FrpLoginVendorView:
    """Ask QZhua Account for a device code and wait for the person in the
    background, replacing any login in progress.

    Args:
        runtime: The shared runtime.

    Returns:
        The view, its login ``waiting`` with the URL to open.

    Raises:
        HTTPException: 502 ``frp_vendor_unreachable {title, detail}``.
    """
    try:
        await asyncio.to_thread(runtime.chmlfrp_login.start)
    except FrpVendorError as error:
        raise frp_refusal(error) from error
    return chmlfrp_view(runtime)


@router.post("/chmlfrp/logout", response_model=FrpLoginVendorView)
async def log_out(runtime: PanelRuntime = Depends(get_runtime)) -> FrpLoginVendorView:
    """Revoke the refresh token at QZhua Account, then forget the sign-in and
    the picked tunnel.

    Args:
        runtime: The shared runtime.

    Returns:
        The view afterwards.

    Raises:
        HTTPException: 502 ``overlay_switch_failed {detail}`` when the
            converge step fails.
    """
    await asyncio.to_thread(runtime.chmlfrp_login.log_out)
    config = read_frp(FRP_CHMLFRP)
    config.forget()
    write_frp(config)
    await converge(runtime)
    return chmlfrp_view(runtime)


@router.get("/chmlfrp/tunnel", response_model=FrpTunnelListView)
async def list_tunnels(
    runtime: PanelRuntime = Depends(get_runtime),
) -> FrpTunnelListView:
    """List the account's tunnels the hub can run, with each node's latency.

    Args:
        runtime: The shared runtime.

    Returns:
        The list.

    Raises:
        HTTPException: 409 ``frp_not_signed_in {title}``, also once QZhua
            Account or ChmlFrp refused the sign-in; 400
            ``frp_credential_refused {title}``; 502 ``frp_vendor_unreachable
            {title, detail}``.
    """
    return await tunnel_list(runtime, FRP_CHMLFRP)


@router.post("/chmlfrp/tunnel/set", response_model=FrpLoginVendorView)
async def set_tunnel(
    request: FrpTunnelSetRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> FrpLoginVendorView:
    """Pick a tunnel: fetch its config, write frpc's file, store it, converge.

    Args:
        request: The tunnel's id.
        runtime: The shared runtime.

    Returns:
        The view afterwards.

    Raises:
        HTTPException: 400 ``frp_tunnel_unknown {title, tunnel_id}``; 409
            ``frp_not_signed_in {title}``; 502 ``frp_vendor_unreachable
            {title, detail}`` or ``frp_config_unusable {title}``.
    """
    await tunnel_set(runtime, FRP_CHMLFRP, request.tunnel_id)
    return chmlfrp_view(runtime)


def chmlfrp_view(runtime: PanelRuntime) -> FrpLoginVendorView:
    """ChmlFrp's view: the frp fields, whether its sign-in expired, and the login.

    Args:
        runtime: The shared runtime.

    Returns:
        The view.
    """
    return FrpLoginVendorView(
        **frp_view_fields(runtime, FRP_CHMLFRP),
        is_login_expired=runtime.chmlfrp_login.is_login_expired(),
        login=FrpLoginView(**runtime.chmlfrp_login.view()),
    )
