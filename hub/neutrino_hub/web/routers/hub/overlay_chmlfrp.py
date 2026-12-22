"""The ChmlFrp section of the Access page.

The account's token is checked with ChmlFrp and stored sealed in
``config/overlay/chmlfrp.json``; the tunnel list and the pick call the
vendor, as SakuraFrp's do; the view reads the file and the running frpc and
calls nobody.
"""

import asyncio

from fastapi import APIRouter, Depends

from neutrino_hub.exceptions import FrpVendorError
from neutrino_hub.modules.frp.config import read_frp, write_frp
from neutrino_hub.modules.frp.constants import FRP_CHMLFRP
from neutrino_hub.modules.frp.vendor_api import ChmlFrpApi
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web.models import (
    FrpAccessKeySetRequest,
    FrpTunnelListView,
    FrpTunnelSetRequest,
    FrpView,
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


@router.get("/chmlfrp", response_model=FrpView)
def read_state(runtime: PanelRuntime = Depends(get_runtime)) -> FrpView:
    """Read ChmlFrp's settings and where it stands, calling nobody.

    Args:
        runtime: The shared runtime.

    Returns:
        The view.
    """
    return FrpView(**frp_view_fields(runtime, FRP_CHMLFRP))


@router.post("/chmlfrp/access_key/set", response_model=FrpView)
async def set_token(
    request: FrpAccessKeySetRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> FrpView:
    """Check a token with ChmlFrp and store it, or forget the stored one.

    Args:
        request: The token; empty forgets the stored one and the picked
            tunnel.
        runtime: The shared runtime.

    Returns:
        The view afterwards.

    Raises:
        HTTPException: 400 ``frp_credential_refused {title}`` for a token
            ChmlFrp refuses; 502 ``frp_vendor_unreachable {title, detail}``.
    """
    token = request.access_key.strip()
    config = read_frp(FRP_CHMLFRP)
    if not token:
        config.forget()
    else:
        try:
            await asyncio.to_thread(ChmlFrpApi(token).user_info)
        except FrpVendorError as error:
            raise frp_refusal(error) from error
        config.set_credential(token)
    write_frp(config)
    await converge(runtime)
    return FrpView(**frp_view_fields(runtime, FRP_CHMLFRP))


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
        HTTPException: 409 ``frp_not_signed_in {title}``; 400
            ``frp_credential_refused {title}``; 502 ``frp_vendor_unreachable
            {title, detail}``.
    """
    return await tunnel_list(runtime, FRP_CHMLFRP)


@router.post("/chmlfrp/tunnel/set", response_model=FrpView)
async def set_tunnel(
    request: FrpTunnelSetRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> FrpView:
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
    return FrpView(**frp_view_fields(runtime, FRP_CHMLFRP))
