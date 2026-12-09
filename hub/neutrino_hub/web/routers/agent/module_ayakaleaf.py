"""The Ayakaleaf block: where the module stands and the port it reports.

The module's file is ``config/devices/<id>/ayakaleaf.json``, written by the
module's install with its four secrets. Its model and its use of the
gateway are its row on the default account's Other apps tab
(agent/modules/ayakaleaf.md, "The model"), so the tab has no panel. The
forwarder's port is the agent's to take, and the page itself is opened from
a client with a token, so the block holds no link to it.
"""

from fastapi import APIRouter

from neutrino_hub.modules.devices.constants import DEVICE_AYAKALEAF_MODULE
from neutrino_hub.web.models import AyakaleafDeviceView
from neutrino_hub.web.panel_runtime import PanelRuntime
from neutrino_hub.web.routers.agent.module import (
    DeviceModuleContext,
    module_router,
    panel_details,
)

MODULE = DEVICE_AYAKALEAF_MODULE


def device_view(
    runtime: PanelRuntime, context: DeviceModuleContext
) -> AyakaleafDeviceView:
    """One device's Ayakaleaf as last reported.

    Args:
        runtime: The shared runtime.
        context: The device.

    Returns:
        The view, its port the forwarder's as the machine reports it.
    """
    port = context.details.get("port")
    return AyakaleafDeviceView(
        **context.fields(),
        port=int(port) if isinstance(port, int) and not isinstance(port, bool) else 0,
        version=str(context.details.get("version", "") or ""),
        details=panel_details(context.details),
    )


router: APIRouter = module_router(
    MODULE, view_model=AyakaleafDeviceView, build_view=device_view
)
