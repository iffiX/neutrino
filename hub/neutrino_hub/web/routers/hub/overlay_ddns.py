"""The DDNS section of the Access page.

DDNS keeps one name's A and AAAA records at the person's DNS host on the
hub's public addresses, and adds ``tcp://<name>:<public-port>`` to ``urls``.
Its settings are stored in ``config/overlay/ddns.json``, the secret sealed;
its switch is on ``POST /api/hub/overlay/set``. The view reads the file and
the updater and calls nobody.
"""

import asyncio
import subprocess

from fastapi import APIRouter, Depends, HTTPException, status

from neutrino_hub.exceptions import DdnsProviderError
from neutrino_hub.modules.ddns.config import (
    DdnsConfig,
    is_hostname_refused,
    is_subdomain_refused,
    read_ddns,
    write_ddns,
)
from neutrino_hub.modules.ddns.constants import (
    DDNS_HOSTNAME_PROVIDERS,
    DDNS_KEY_ID_PROVIDERS,
    DDNS_PORT_MAX,
    DDNS_PORT_MIN,
    DDNS_PROVIDER_TITLES,
)
from neutrino_hub.utils.subprocess_run import command_failure_text
from neutrino_hub.web.dependencies import get_runtime, require_session
from neutrino_hub.web.models import DdnsSecretSetRequest, DdnsSetRequest, DdnsView
from neutrino_hub.web.panel_runtime import PanelRuntime

router = APIRouter(
    prefix="/api/hub/overlay", tags=["overlay"], dependencies=[Depends(require_session)]
)


@router.get("/ddns", response_model=DdnsView)
def read_state(runtime: PanelRuntime = Depends(get_runtime)) -> DdnsView:
    """Read DDNS's settings and where the records stand, calling nobody.

    Args:
        runtime: The shared runtime.

    Returns:
        The view.
    """
    return ddns_view(runtime)


@router.post("/ddns/set", response_model=DdnsView)
async def update_settings(
    request: DdnsSetRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> DdnsView:
    """Store DDNS's settings, read the credential's domains, converge and update.

    Args:
        request: The settings; an empty secret keeps the stored one of the
            same provider.
        runtime: The shared runtime.

    Returns:
        The view afterwards.

    Raises:
        HTTPException: 400 ``ddns_subdomain_invalid {subdomain}``,
            ``ddns_hostname_invalid {hostname}``,
            ``port_out_of_range {minimum, maximum, value}``,
            ``ddns_zone_unknown {zone}`` for a domain the credential does not
            list; 502 ``ddns_provider_unreachable {title, detail}`` when the
            domain list could not be read, ``ddns_apply_failed {detail}``
            when the converge step fails.
    """
    is_hostname_given = request.provider in DDNS_HOSTNAME_PROVIDERS
    subdomain = "" if is_hostname_given else request.subdomain.strip()
    hostname = request.hostname.strip() if is_hostname_given else ""
    if is_subdomain_refused(subdomain):
        raise _refusal(
            status.HTTP_400_BAD_REQUEST, "ddns_subdomain_invalid", subdomain=subdomain
        )
    if is_hostname_refused(hostname):
        raise _refusal(
            status.HTTP_400_BAD_REQUEST, "ddns_hostname_invalid", hostname=hostname
        )
    if not DDNS_PORT_MIN <= request.public_port <= DDNS_PORT_MAX:
        raise _refusal(
            status.HTTP_400_BAD_REQUEST,
            "port_out_of_range",
            minimum=DDNS_PORT_MIN,
            maximum=DDNS_PORT_MAX,
            value=request.public_port,
        )
    stored = read_ddns()
    config = DdnsConfig(
        is_enabled=stored.is_enabled,
        provider=request.provider,
        zone="" if is_hostname_given else request.zone.strip().lower(),
        subdomain=subdomain.lower(),
        hostname=hostname.lower(),
        public_port=request.public_port,
        is_ipv4_enabled=request.is_ipv4_enabled,
        is_ipv6_enabled=request.is_ipv6_enabled,
    )
    if request.provider == stored.provider:
        config.key_id = stored.key_id
        config.secret_sealed = stored.secret_sealed
    if request.provider in DDNS_KEY_ID_PROVIDERS and request.key_id.strip():
        config.key_id = request.key_id.strip()
    if request.secret.strip():
        config.set_secret(request.secret.strip())
    await _read_zones(runtime, config)
    zones, is_refused = runtime.ddns_updater.zones(config)
    if config.zone and not is_refused and config.zone not in zones:
        raise _refusal(
            status.HTTP_400_BAD_REQUEST, "ddns_zone_unknown", zone=config.zone
        )
    write_ddns(config)
    await _converge(runtime)
    return ddns_view(runtime)


@router.post("/ddns/secret/set", response_model=DdnsView)
async def set_secret(
    request: DdnsSecretSetRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> DdnsView:
    """Replace the provider's secret, or forget the whole credential.

    Args:
        request: The secret; empty forgets the secret and the key ID.
        runtime: The shared runtime.

    Returns:
        The view afterwards.

    Raises:
        HTTPException: 502 ``ddns_provider_unreachable {title, detail}`` when
            the new secret's domain list could not be read,
            ``ddns_apply_failed {detail}`` when the converge step fails.
    """
    config = read_ddns()
    secret = request.secret.strip()
    if secret:
        config.set_secret(secret)
        await _read_zones(runtime, config)
    else:
        config.forget_credential()
    write_ddns(config)
    await _converge(runtime)
    return ddns_view(runtime)


def ddns_view(runtime: PanelRuntime) -> DdnsView:
    """DDNS's view, from its file and its updater.

    Args:
        runtime: The shared runtime.

    Returns:
        The view.
    """
    config = read_ddns()
    zones, is_refused = runtime.ddns_updater.zones(config)
    return DdnsView(
        is_enabled=config.is_enabled,
        provider=config.provider,
        zones=zones,
        is_zone_list_refused=is_refused,
        zone=config.zone,
        subdomain=config.subdomain,
        hostname=config.hostname,
        public_port=config.public_port,
        is_ipv4_enabled=config.is_ipv4_enabled,
        is_ipv6_enabled=config.is_ipv6_enabled,
        key_id=config.key_id,
        has_secret=config.has_secret,
        url=config.url,
        **runtime.ddns_updater.view(),
    )


async def _read_zones(runtime: PanelRuntime, config: DdnsConfig) -> None:
    """Read the credential's domains when they were not read yet, for a
    provider that lists them.

    Raises:
        HTTPException: 502 ``ddns_provider_unreachable {title, detail}``.
    """
    if (
        not config.has_credential
        or config.provider in DDNS_HOSTNAME_PROVIDERS
        or runtime.ddns_updater.has_zones(config)
    ):
        return
    try:
        await asyncio.to_thread(runtime.ddns_updater.read_zones, config)
    except DdnsProviderError as error:
        raise _refusal(
            status.HTTP_502_BAD_GATEWAY,
            error.code,
            title=DDNS_PROVIDER_TITLES[config.provider],
            detail=error.detail,
        ) from error


async def _converge(runtime: PanelRuntime) -> None:
    """Run the converge step, then an update at once.

    Raises:
        HTTPException: 502 ``ddns_apply_failed {detail}``.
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
        raise _refusal(
            status.HTTP_502_BAD_GATEWAY,
            "ddns_apply_failed",
            detail=command_failure_text(error),
        ) from error
    finally:
        runtime.ddns_updater.wake()


def _refusal(code_status: int, code: str, **params) -> HTTPException:
    """One refusal carrying the name of what happened."""
    return HTTPException(
        status_code=code_status, detail={"code": code, "params": params}
    )
