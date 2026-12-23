"""DDNS on the hub: the public addresses, and the updater that writes them to
the one name.

The public IPv4 address is read from a lookup service past the proxy; the
public IPv6 address is the first global, stable one an enabled interface
holds. One thread compares them with the records at the provider every
``DDNS_UPDATE_INTERVAL_S``, at once when the settings move or the IPv6
address changes, and writes a record only when it holds another address.
Hurricane Electric's records cannot be read: the hub sends an address only
when it differs from the one last answered for the same settings, a refusal
again an hour later, and nothing for an hour after an ``abuse``.
"""

import datetime
import hashlib
import ipaddress
import json
import logging
import re
import threading
import time
import urllib.error
import urllib.request
from typing import Callable

from neutrino_hub.edition import EDITION, EDITION_CN
from neutrino_hub.exceptions import DdnsProviderError, VaultLockedError
from neutrino_hub.modules.ddns.config import DdnsConfig, read_ddns
from neutrino_hub.modules.ddns.constants import (
    DDNS_CODE_CREDENTIAL_REFUSED,
    DDNS_CODE_PROVIDER_UNREACHABLE,
    DDNS_CODE_RECORD_REFUSED,
    DDNS_CODE_UPDATE_THROTTLED,
    DDNS_CONFLICTING_TYPES,
    DDNS_ERROR_ANSWER,
    DDNS_ERROR_CONFLICT,
    DDNS_ERROR_NO_IPV4,
    DDNS_ERROR_NO_IPV6,
    DDNS_ERROR_SEVERAL,
    DDNS_ERROR_VAULT_LOCKED,
    DDNS_ERROR_ZONE_GONE,
    DDNS_HE_QUIET_S,
    DDNS_HOSTNAME_PROVIDERS,
    DDNS_HTTP_TIMEOUT_S,
    DDNS_IPV4_LOOKUP_CN,
    DDNS_IPV4_LOOKUP_INTL,
    DDNS_LOOKUP_LIMIT_BYTES,
    DDNS_RECORD_A,
    DDNS_RECORD_AAAA,
    DDNS_STATE_DISABLED,
    DDNS_STATE_NOT_CONFIGURED,
    DDNS_STATE_UPDATE_FAILED,
    DDNS_STATE_UPDATED,
    DDNS_STATE_UPDATING,
    DDNS_STATE_VAULT_LOCKED,
    DDNS_SUBDOMAIN_APEX,
    DDNS_TICK_S,
    DDNS_TRACE_ADDRESS_PREFIX,
    DDNS_UPDATE_INTERVAL_S,
    DDNS_USER_AGENT,
)
from neutrino_hub.modules.ddns.provider_api import DdnsZone, provider_api
from neutrino_hub.modules.router.link_status import device_ipv6_addresses
from neutrino_hub.utils.monotonic_wait import MonotonicEvent
from neutrino_hub.utils.tls_trust import public_ssl_context

LOGGER = logging.getLogger(__name__)

# A dotted IPv4 address anywhere in a lookup service's answer.
DDNS_IPV4_PATTERN = re.compile(r"(?<![\d.])(\d{1,3}(?:\.\d{1,3}){3})(?![\d.])")


def ipv4_lookup_urls(edition: str = EDITION) -> tuple:
    """The lookup services, the edition's own set first.

    Args:
        edition: ``intl`` or ``cn``.

    Returns:
        Every service's URL, in the order they are tried.
    """
    if edition == EDITION_CN:
        return DDNS_IPV4_LOOKUP_CN + DDNS_IPV4_LOOKUP_INTL
    return DDNS_IPV4_LOOKUP_INTL + DDNS_IPV4_LOOKUP_CN


def address_in_answer(text: str) -> str:
    """The public IPv4 address a lookup service's answer names.

    Args:
        text: The answer's body: Cloudflare's trace, with the caller on its
            ``ip=`` line, or any text holding the address.

    Returns:
        The address; empty when the answer names no global IPv4 address.
    """
    for line in text.splitlines():
        if line.startswith(DDNS_TRACE_ADDRESS_PREFIX):
            text = line[len(DDNS_TRACE_ADDRESS_PREFIX) :]
            break
    for found in DDNS_IPV4_PATTERN.findall(text):
        try:
            address = ipaddress.IPv4Address(found)
        except ValueError:
            continue
        if address.is_global:
            return str(address)
    return ""


def public_ipv4(fetch_text: Callable, urls: tuple) -> str:
    """The hub's public IPv4 address, from the first service that names one.

    Args:
        fetch_text: ``fetch_text(url, limit_bytes=)`` returns a body fetched
            past the proxy, or raises ``ConnectionError``.
        urls: The services, in order.

    Returns:
        The address; empty when no service named one.
    """
    for url in urls:
        try:
            address = address_in_answer(
                fetch_text(url, limit_bytes=DDNS_LOOKUP_LIMIT_BYTES)
            )
        except (ConnectionError, OSError, ValueError) as error:
            LOGGER.info("ddns: %s did not answer: %s", url, error)
            continue
        if address:
            return address
    return ""


def public_ipv6(network) -> str:
    """The first global, stable IPv6 address an enabled interface holds.

    Args:
        network: The router configuration, for the enabled interfaces.

    Returns:
        The address; empty when none holds one. A unique local address is
        not global and is never the answer.
    """
    held = device_ipv6_addresses()
    for name in network.enabled_device_names:
        for held_address in held.get(name, []):
            try:
                address = ipaddress.IPv6Address(held_address.split("/")[0])
            except ValueError:
                continue
            if address.is_global:
                return str(address)
    return ""


def plain_fetch_text(url: str, *, limit_bytes: int) -> str:
    """Fetch one URL's body on a hub without the proxy.

    Args:
        url: The URL.
        limit_bytes: The most of the answer read.

    Returns:
        The body, decoded as UTF-8 with undecodable bytes replaced.

    Raises:
        ConnectionError: If nothing answers or the answer is an HTTP error.
    """
    request = urllib.request.Request(url, headers={"User-Agent": DDNS_USER_AGENT})
    try:
        with urllib.request.urlopen(
            request, timeout=DDNS_HTTP_TIMEOUT_S, context=public_ssl_context()
        ) as response:
            return response.read(limit_bytes).decode("utf-8", errors="replace")
    except (urllib.error.URLError, OSError, ValueError) as error:
        raise ConnectionError(str(getattr(error, "reason", error))) from error


def write_record(api, zone: DdnsZone, subdomain: str, record_type: str, value: str):
    """Make the one record of a type at the name hold an address.

    Args:
        api: The provider's client.
        zone: The domain.
        subdomain: The name under it.
        record_type: ``A`` or ``AAAA``.
        value: The address.

    Returns:
        True when a record was created or updated; False when it already
        held the address.

    Raises:
        DdnsProviderError: ``ddns_record_refused`` when the name holds a
            record that stands in the way, or more than one of the type;
            the provider's own refusals as the client raises them.
    """
    name = zone.name if subdomain == DDNS_SUBDOMAIN_APEX else f"{subdomain}.{zone.name}"
    records = api.records(zone, subdomain)
    for record in records:
        if record.record_type.upper() in DDNS_CONFLICTING_TYPES:
            raise DdnsProviderError(
                DDNS_CODE_RECORD_REFUSED,
                DDNS_ERROR_CONFLICT.format(name=name, type=record.record_type),
            )
    same = [record for record in records if record.record_type.upper() == record_type]
    if len(same) > 1:
        raise DdnsProviderError(
            DDNS_CODE_RECORD_REFUSED,
            DDNS_ERROR_SEVERAL.format(name=name, count=len(same), type=record_type),
        )
    if not same:
        api.create(zone, subdomain, record_type, value)
        return True
    record = same[0]
    if _is_same_address(record.value, value) and not record.is_proxied:
        return False
    api.update(zone, subdomain, record, value)
    return True


def _is_same_address(held: str, wanted: str) -> bool:
    """Whether two spellings name one address."""
    try:
        return ipaddress.ip_address(held) == ipaddress.ip_address(wanted)
    except ValueError:
        return held == wanted


def _credential_key(config: DdnsConfig) -> str:
    """What names one credential: the provider, the key ID and the sealed secret."""
    sealed = json.dumps(config.secret_sealed, sort_keys=True)
    text = f"{config.provider}\n{config.key_id}\n{sealed}"
    return hashlib.sha256(text.encode()).hexdigest()


def _settings_key(config: DdnsConfig) -> str:
    """What names the settings an update follows."""
    return "\n".join(
        (
            _credential_key(config),
            str(config.is_enabled),
            config.full_name,
            str(config.is_ipv4_enabled),
            str(config.is_ipv6_enabled),
        )
    )


def _now_text() -> str:
    """The wall clock's time in ISO 8601, to the second."""
    return (
        datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    )


class DdnsUpdater:
    """Keeps the one name's A and AAAA records on the hub's public addresses.

    One thread ticks every ``DDNS_TICK_S``. A tick runs an update when the
    settings moved, the IPv6 address changed, :meth:`wake` was called, or
    ``DDNS_UPDATE_INTERVAL_S`` passed since the last one. It also keeps the
    domains the stored credential lists.
    """

    def __init__(
        self,
        *,
        fetch_text: Callable,
        network_of: Callable,
        api_of: Callable = provider_api,
        lookup_urls: tuple = (),
        clock: Callable[[], float] = time.monotonic,
        interval_s: float = DDNS_UPDATE_INTERVAL_S,
        tick_s: float = DDNS_TICK_S,
    ):
        """
        Args:
            fetch_text: ``fetch_text(url, limit_bytes=)`` returns a body
                fetched past the proxy, or raises ``ConnectionError``.
            network_of: Returns the router configuration, for the enabled
                interfaces.
            api_of: ``api_of(provider, key_id=, secret=)`` returns the
                provider's client.
            lookup_urls: The IPv4 lookup services; empty takes
                :func:`ipv4_lookup_urls`.
            clock: The monotonic clock.
            interval_s: Seconds between two updates.
            tick_s: Seconds between two ticks.
        """
        self._fetch_text = fetch_text
        self._network_of = network_of
        self._api_of = api_of
        self._lookup_urls = lookup_urls or ipv4_lookup_urls()
        self._clock = clock
        self._interval_s = interval_s
        self._tick_s = tick_s
        self._lock = threading.Lock()
        self._run_lock = threading.Lock()
        self._stopping = MonotonicEvent()
        self._woken = MonotonicEvent()
        self._thread: "threading.Thread | None" = None
        self._is_wake_asked = False
        # The settings the last finished update ran on; empty before one.
        self._ran_settings = ""
        self._ran_at: "float | None" = None
        self._ipv4 = ""
        self._ipv6 = ""
        self._updated_at = ""
        self._last_error = ""
        # The domains of one credential, by its key.
        self._zones_credential = ""
        self._zones: list = []
        self._is_zone_list_refused = False
        self._zone_refusal = ""
        # Hurricane Electric's last final answer per record type:
        # ``(settings key, address, error, clock time)``, the error empty for
        # a good one.
        self._answers: dict = {}
        # The clock's time before which Hurricane Electric is sent nothing,
        # after an ``abuse``, and that answer's error.
        self._quiet_until: "float | None" = None
        self._quiet_error = ""

    def start(self) -> None:
        """Tick on a thread of its own until :meth:`stop`; a second start does nothing."""
        with self._lock:
            if self._thread is not None:
                return
            self._thread = threading.Thread(
                target=self._run, name="ddns_updater", daemon=True
            )
        self._thread.start()

    def stop(self) -> None:
        """End the thread."""
        self._stopping.set()
        self._woken.set()

    def wake(self) -> None:
        """Run an update on the next tick, which comes at once."""
        with self._lock:
            self._is_wake_asked = True
        self._woken.set()

    def zones(self, config: DdnsConfig) -> tuple:
        """The domains the stored credential lists, as last read.

        Args:
            config: The stored settings.

        Returns:
            ``(names, is_refused)``: the domains, and whether the provider
            refused the credential the list; both empty for a credential
            whose list was not read.
        """
        with self._lock:
            if self._zones_credential != _credential_key(config):
                return [], False
            return [zone.name for zone in self._zones], self._is_zone_list_refused

    def has_zones(self, config: DdnsConfig) -> bool:
        """Whether the list of this credential was read.

        Args:
            config: The stored settings.

        Returns:
            True when :meth:`zones` holds this credential's answer.
        """
        with self._lock:
            return self._zones_credential == _credential_key(config)

    def read_zones(self, config: DdnsConfig) -> list:
        """Read the domains the credential lists from the provider, and keep them.

        Args:
            config: The settings, with the credential.

        Returns:
            The :class:`DdnsZone` rows; empty when the provider refused the
            credential the list, which :meth:`zones` then says.

        Raises:
            DdnsProviderError: ``ddns_provider_unreachable`` when the
                provider could not be reached or answered with another
                failure.
            VaultLockedError: If the vault is locked.
            ValueError: If the sealed secret does not open.
        """
        api = self._api_of(
            config.provider, key_id=config.key_id, secret=config.secret()
        )
        key = _credential_key(config)
        try:
            zones = api.zones()
        except DdnsProviderError as error:
            if error.code != DDNS_CODE_CREDENTIAL_REFUSED:
                raise
            with self._lock:
                self._zones_credential = key
                self._zones = []
                self._is_zone_list_refused = True
                self._zone_refusal = error.detail
            return []
        with self._lock:
            self._zones_credential = key
            self._zones = list(zones)
            self._is_zone_list_refused = False
            self._zone_refusal = ""
        return zones

    def view(self) -> dict:
        """Where DDNS stands now.

        Returns:
            ``{state, ipv4, ipv6, updated_at, last_error}``.
        """
        config = read_ddns()
        state, last_error = self._state(config)
        with self._lock:
            return {
                "state": state,
                "ipv4": self._ipv4 if config.is_ipv4_enabled else "",
                "ipv6": self._ipv6 if config.is_ipv6_enabled else "",
                "updated_at": self._updated_at,
                "last_error": last_error,
            }

    def tick(self) -> None:
        """Run an update when one is due; a DDNS that is off or not
        configured reads nothing. While it is on, a stored credential whose
        domains were not read since the hub started has them read."""
        config = read_ddns()
        if (
            config.is_enabled
            and config.has_credential
            and config.provider not in DDNS_HOSTNAME_PROVIDERS
            and not self.has_zones(config)
        ):
            try:
                self.read_zones(config)
            except (DdnsProviderError, VaultLockedError, ValueError) as error:
                LOGGER.info("ddns: the domain list was not read: %s", error)
        if not (config.is_enabled and config.is_configured):
            return
        ipv6 = public_ipv6(self._network_of()) if config.is_ipv6_enabled else ""
        now = self._clock()
        with self._lock:
            is_due = (
                self._is_wake_asked
                or self._ran_settings != _settings_key(config)
                or self._ran_at is None
                or now - self._ran_at >= self._interval_s
                or (bool(ipv6) and ipv6 != self._ipv6)
            )
            self._is_wake_asked = False
        if is_due:
            self.update(config)

    def update(self, config: DdnsConfig) -> None:
        """Compare the records with the public addresses and write those that differ.

        Args:
            config: The stored settings, on and configured.
        """
        with self._run_lock:
            errors, held = self._update(config)
            with self._lock:
                self._ran_settings = _settings_key(config)
                self._ran_at = self._clock()
                self._ipv4 = held.get(DDNS_RECORD_A, self._ipv4)
                self._ipv6 = held.get(DDNS_RECORD_AAAA, self._ipv6)
                self._last_error = errors[0] if errors else ""
                if not errors:
                    self._updated_at = _now_text()

    def _update(self, config: DdnsConfig) -> tuple:
        """One update's errors and the addresses the records hold after it."""
        errors: list = []
        held: dict = {}
        try:
            secret = config.secret()
        except (VaultLockedError, ValueError):
            return [DDNS_ERROR_VAULT_LOCKED], held
        if config.provider in DDNS_HOSTNAME_PROVIDERS:
            api = self._api_of(config.provider, key_id=config.key_id, secret=secret)
            self._send_addresses(config, api, errors, held)
            return errors, held
        try:
            zone = self._zone(config)
            api = self._api_of(config.provider, key_id=config.key_id, secret=secret)
            for record_type, address in self._addresses(config, errors):
                is_written = write_record(
                    api, zone, config.subdomain, record_type, address
                )
                held[record_type] = address
                if is_written:
                    LOGGER.info(
                        "ddns: %s %s set to %s", config.full_name, record_type, address
                    )
        except DdnsProviderError as error:
            errors.insert(0, error.detail)
        except (KeyError, TypeError, ValueError) as error:
            errors.insert(0, DDNS_ERROR_ANSWER.format(detail=error))
        return errors, held

    def _send_addresses(
        self, config: DdnsConfig, api, errors: list, held: dict
    ) -> None:
        """Send Hurricane Electric each address that differs from the one last
        answered for these settings; a refusal of the same address is sent
        again after ``DDNS_HE_QUIET_S``, and an ``abuse`` stops every send for
        as long.
        """
        settings = _settings_key(config)
        for record_type, address in self._addresses(config, errors):
            last = self._answers.get(record_type)
            if (
                last is not None
                and last[:2] == (settings, address)
                and (not last[2] or self._clock() - last[3] < DDNS_HE_QUIET_S)
            ):
                if last[2]:
                    errors.insert(0, last[2])
                else:
                    held[record_type] = address
                continue
            if self._quiet_until is not None and self._clock() < self._quiet_until:
                errors.insert(0, self._quiet_error)
                continue
            try:
                api.set_address(config.full_name, record_type, address)
            except DdnsProviderError as error:
                errors.insert(0, error.detail)
                if error.code == DDNS_CODE_UPDATE_THROTTLED:
                    self._quiet_until = self._clock() + DDNS_HE_QUIET_S
                    self._quiet_error = error.detail
                elif error.code != DDNS_CODE_PROVIDER_UNREACHABLE:
                    self._answers[record_type] = (
                        settings,
                        address,
                        error.detail,
                        self._clock(),
                    )
                continue
            self._answers[record_type] = (settings, address, "", self._clock())
            held[record_type] = address
            LOGGER.info("ddns: %s %s set to %s", config.full_name, record_type, address)

    def _addresses(self, config: DdnsConfig, errors: list) -> list:
        """The ``(record type, address)`` pairs to write; a missing address
        adds its reason to ``errors``."""
        pairs = []
        if config.is_ipv4_enabled:
            ipv4 = public_ipv4(self._fetch_text, self._lookup_urls)
            if ipv4:
                pairs.append((DDNS_RECORD_A, ipv4))
            else:
                errors.append(DDNS_ERROR_NO_IPV4)
        if config.is_ipv6_enabled:
            ipv6 = public_ipv6(self._network_of())
            if ipv6:
                pairs.append((DDNS_RECORD_AAAA, ipv6))
            else:
                errors.append(DDNS_ERROR_NO_IPV6)
        return pairs

    def _zone(self, config: DdnsConfig) -> DdnsZone:
        """The stored domain among the credential's, read once per credential."""
        with self._lock:
            is_read = self._zones_credential == _credential_key(config)
            zones = list(self._zones)
        if not is_read:
            zones = self.read_zones(config)
        with self._lock:
            if self._is_zone_list_refused:
                raise DdnsProviderError(
                    DDNS_CODE_CREDENTIAL_REFUSED, self._zone_refusal
                )
        for zone in zones:
            if zone.name.lower() == config.zone.lower():
                return zone
        raise DdnsProviderError(
            DDNS_CODE_RECORD_REFUSED, DDNS_ERROR_ZONE_GONE.format(zone=config.zone)
        )

    def _state(self, config: DdnsConfig) -> tuple:
        """The state code and its last error, in network.md's order."""
        if not config.is_enabled:
            return DDNS_STATE_DISABLED, ""
        if not config.is_configured:
            return DDNS_STATE_NOT_CONFIGURED, ""
        try:
            config.secret()
        except (VaultLockedError, ValueError):
            return DDNS_STATE_VAULT_LOCKED, ""
        with self._lock:
            if self._ran_settings != _settings_key(config) or self._ran_at is None:
                return DDNS_STATE_UPDATING, ""
            if self._last_error:
                return DDNS_STATE_UPDATE_FAILED, self._last_error
        return DDNS_STATE_UPDATED, ""

    def _run(self) -> None:
        """Tick until stopped; a tick that fails waits for the next."""
        while not self._stopping.is_set():
            try:
                self.tick()
            except (OSError, ValueError, RuntimeError, KeyError) as error:
                LOGGER.warning("ddns: update failed: %s", error)
            self._woken.wait(self._tick_s)
            self._woken.clear()
