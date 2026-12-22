"""Cloudflare's API, as far as the hub calls it: for Cloudflare Tunnel, and
for DDNS's records at Cloudflare.

Every call carries the person's API token as a bearer token and names the
hub in its ``User-Agent``. The client takes its transport, so the tests
answer from recorded responses and never reach Cloudflare. Nothing here
prints a token.
"""

import json
import urllib.parse
from dataclasses import dataclass
from typing import Callable

from neutrino_hub.exceptions import CloudflareApiError
from neutrino_hub.modules.cloudflare.constants import (
    CLOUDFLARE_API,
    CLOUDFLARE_CODE_API_FAILED,
    CLOUDFLARE_CODE_TOKEN_REFUSED,
    CLOUDFLARE_CODE_UNREACHABLE,
    CLOUDFLARE_HTTP_REFUSED,
    CLOUDFLARE_REFUSED_CODES,
    CLOUDFLARE_INGRESS_FALLBACK,
    CLOUDFLARE_LOOPBACK_HOST,
    CLOUDFLARE_RECORD_COMMENT,
    CLOUDFLARE_RECORDS_PER_PAGE,
    CLOUDFLARE_TUNNEL_TARGET,
    CLOUDFLARE_USER_AGENT,
    CLOUDFLARE_ZONE_PAGES_MAX,
    CLOUDFLARE_ZONES_PER_PAGE,
)
from neutrino_hub.modules.frp.vendor_api import http_call

# The HTTP status of a thing that is not there.
CLOUDFLARE_HTTP_NOT_FOUND = 404


@dataclass(frozen=True)
class CloudflareZone:
    """One zone the token can read.

    Attributes:
        zone_id: Cloudflare's id of the zone.
        name: The domain.
        account_id: The account it belongs to.
    """

    zone_id: str
    name: str
    account_id: str


@dataclass(frozen=True)
class CloudflareRecord:
    """One DNS record.

    Attributes:
        record_id: Cloudflare's id of the record.
        name: The full name, as Cloudflare writes it.
        record_type: ``A``, ``CNAME`` and the like.
        content: What it points at.
        ttl: Its time to live in seconds; 1 is Cloudflare's automatic.
        is_proxied: Whether Cloudflare serves the name through its proxy.
    """

    record_id: str
    name: str
    record_type: str
    content: str
    ttl: int
    is_proxied: bool


class CloudflareApi:
    """The calls the hub makes with one API token."""

    def __init__(self, token: str, *, transport: "Callable | None" = None):
        """
        Args:
            token: The person's API token.
            transport: ``transport(method, url, headers=, body=)`` returns an
                answer with ``status`` and ``body`` or raises
                ``ConnectionError``; None makes real requests.
        """
        self._token = token
        self._transport = transport or http_call

    def zones(self) -> list:
        """Every zone the token can read, in Cloudflare's order.

        Returns:
            :class:`CloudflareZone` rows.

        Raises:
            CloudflareApiError: As :meth:`_call`.
        """
        zones = []
        for page in range(1, CLOUDFLARE_ZONE_PAGES_MAX + 1):
            query = urllib.parse.urlencode(
                {"page": page, "per_page": CLOUDFLARE_ZONES_PER_PAGE}
            )
            answer = self._call("GET", f"/zones?{query}")
            rows = answer.get("result") or []
            zones += [
                CloudflareZone(
                    zone_id=str(row.get("id", "")),
                    name=str(row.get("name", "")),
                    account_id=str((row.get("account") or {}).get("id", "")),
                )
                for row in rows
                if row.get("id") and row.get("name")
            ]
            info = answer.get("result_info") or {}
            if page >= int(info.get("total_pages") or 1):
                break
        return zones

    def records(self, zone_id: str, hostname: str) -> list:
        """The records of one name in a zone.

        Args:
            zone_id: The zone.
            hostname: The full name.

        Returns:
            :class:`CloudflareRecord` rows.

        Raises:
            CloudflareApiError: As :meth:`_call`.
        """
        query = urllib.parse.urlencode(
            {"name": hostname, "per_page": CLOUDFLARE_RECORDS_PER_PAGE}
        )
        answer = self._call("GET", f"/zones/{zone_id}/dns_records?{query}")
        return [
            CloudflareRecord(
                record_id=str(row.get("id", "")),
                name=str(row.get("name", "")),
                record_type=str(row.get("type", "")),
                content=str(row.get("content", "")),
                ttl=int(row.get("ttl", 1) or 1),
                is_proxied=bool(row.get("proxied", False)),
            )
            for row in answer.get("result") or []
        ]

    def create_tunnel(self, account_id: str, name: str) -> str:
        """Create a tunnel whose configuration Cloudflare keeps.

        Args:
            account_id: The account.
            name: The tunnel's name.

        Returns:
            The tunnel's id.

        Raises:
            CloudflareApiError: As :meth:`_call`, and ``cloudflare_api_failed``
                when the answer names no id.
        """
        answer = self._call(
            "POST",
            f"/accounts/{account_id}/cfd_tunnel",
            {"name": name, "config_src": "cloudflare"},
        )
        tunnel_id = str((answer.get("result") or {}).get("id", ""))
        if not tunnel_id:
            raise CloudflareApiError(
                CLOUDFLARE_CODE_API_FAILED, detail="the new tunnel has no id"
            )
        return tunnel_id

    def tunnel_token(self, account_id: str, tunnel_id: str) -> str:
        """The token cloudflared runs a tunnel with.

        Args:
            account_id: The account.
            tunnel_id: The tunnel.

        Returns:
            The token.

        Raises:
            CloudflareApiError: As :meth:`_call`, and ``cloudflare_api_failed``
                when the answer holds no token.
        """
        answer = self._call(
            "GET", f"/accounts/{account_id}/cfd_tunnel/{tunnel_id}/token"
        )
        token = answer.get("result")
        if not isinstance(token, str) or not token:
            raise CloudflareApiError(
                CLOUDFLARE_CODE_API_FAILED, detail="the tunnel's token is empty"
            )
        return token

    def put_ingress(
        self, account_id: str, tunnel_id: str, *, hostname: str, port: int
    ) -> None:
        """Send the tunnel's one hostname to the hub's loopback listener.

        Args:
            account_id: The account.
            tunnel_id: The tunnel.
            hostname: The hostname.
            port: The loopback listener's port.

        Raises:
            CloudflareApiError: As :meth:`_call`.
        """
        self._call(
            "PUT",
            f"/accounts/{account_id}/cfd_tunnel/{tunnel_id}/configurations",
            {
                "config": {
                    "ingress": [
                        {
                            "hostname": hostname,
                            "service": f"tcp://{CLOUDFLARE_LOOPBACK_HOST}:{port}",
                        },
                        {"service": CLOUDFLARE_INGRESS_FALLBACK},
                    ]
                }
            },
        )

    def create_record(
        self,
        zone_id: str,
        *,
        record_type: str,
        name: str,
        content: str,
        is_proxied: bool,
        ttl: "int | None" = None,
        comment: str = "",
    ) -> str:
        """Create one DNS record.

        Args:
            zone_id: The zone.
            record_type: ``A``, ``AAAA``, ``CNAME`` and the like.
            name: The full name.
            content: What it points at.
            is_proxied: Whether Cloudflare serves the name through its proxy.
            ttl: Its time to live in seconds; None leaves Cloudflare's
                automatic.
            comment: The record's comment; empty for none.

        Returns:
            The record's id; empty when the answer names none.

        Raises:
            CloudflareApiError: As :meth:`_call`.
        """
        body = {
            "type": record_type,
            "name": name,
            "content": content,
            "proxied": is_proxied,
        }
        if ttl is not None:
            body["ttl"] = ttl
        if comment:
            body["comment"] = comment
        answer = self._call("POST", f"/zones/{zone_id}/dns_records", body)
        return str((answer.get("result") or {}).get("id", ""))

    def update_record(
        self, zone_id: str, record_id: str, *, content: str, is_proxied: bool
    ) -> None:
        """Point one record at new content.

        Args:
            zone_id: The zone.
            record_id: The record.
            content: What it points at.
            is_proxied: Whether Cloudflare serves the name through its proxy.

        Raises:
            CloudflareApiError: As :meth:`_call`.
        """
        self._call(
            "PATCH",
            f"/zones/{zone_id}/dns_records/{record_id}",
            {"content": content, "proxied": is_proxied},
        )

    def create_tunnel_record(self, zone_id: str, hostname: str, tunnel_id: str) -> str:
        """Create the proxied CNAME of a hostname to a tunnel.

        Args:
            zone_id: The zone.
            hostname: The full name.
            tunnel_id: The tunnel.

        Returns:
            The record's id.

        Raises:
            CloudflareApiError: As :meth:`_call`, and ``cloudflare_api_failed``
                when the answer names no id.
        """
        record_id = self.create_record(
            zone_id,
            record_type="CNAME",
            name=hostname,
            content=CLOUDFLARE_TUNNEL_TARGET.format(tunnel_id=tunnel_id),
            is_proxied=True,
            comment=CLOUDFLARE_RECORD_COMMENT,
        )
        if not record_id:
            raise CloudflareApiError(
                CLOUDFLARE_CODE_API_FAILED, detail="the new record has no id"
            )
        return record_id

    def delete_record(self, zone_id: str, record_id: str) -> None:
        """Delete a record; one already gone is no failure.

        Raises:
            CloudflareApiError: As :meth:`_call`.
        """
        self._call(
            "DELETE", f"/zones/{zone_id}/dns_records/{record_id}", is_gone_ok=True
        )

    def delete_tunnel(self, account_id: str, tunnel_id: str) -> None:
        """Drop a tunnel's connections and delete it; one already gone is no
        failure.

        Raises:
            CloudflareApiError: As :meth:`_call`.
        """
        base = f"/accounts/{account_id}/cfd_tunnel/{tunnel_id}"
        self._call("DELETE", f"{base}/connections", is_gone_ok=True)
        self._call("DELETE", base, is_gone_ok=True)

    def _call(
        self, method: str, path: str, body: "dict | None" = None, *, is_gone_ok=False
    ) -> dict:
        """Make one call and read Cloudflare's envelope.

        Args:
            method: The HTTP method.
            path: The path under the API's base.
            body: The JSON body; None for none.
            is_gone_ok: Whether a 404 answers an empty envelope.

        Returns:
            The envelope.

        Raises:
            CloudflareApiError: ``cloudflare_unreachable {detail}`` when
                Cloudflare could not be reached; ``cloudflare_token_refused
                {detail}`` for a 401, a 403, or an error of
                ``CLOUDFLARE_REFUSED_CODES``; ``cloudflare_api_failed
                {detail}`` for any other answer that is not a success, the
                detail Cloudflare's own words.
        """
        headers = {
            "Authorization": f"Bearer {self._token}",
            "User-Agent": CLOUDFLARE_USER_AGENT,
            "Accept": "application/json",
        }
        payload = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            payload = json.dumps(body).encode()
        try:
            answer = self._transport(
                method, CLOUDFLARE_API + path, headers=headers, body=payload
            )
        except ConnectionError as error:
            raise CloudflareApiError(
                CLOUDFLARE_CODE_UNREACHABLE, detail=str(error)
            ) from error
        if answer.status == CLOUDFLARE_HTTP_NOT_FOUND and is_gone_ok:
            return {}
        envelope = _envelope(answer.body)
        if answer.status in CLOUDFLARE_HTTP_REFUSED or _is_token_refused(envelope):
            raise CloudflareApiError(
                CLOUDFLARE_CODE_TOKEN_REFUSED,
                detail=_answer_words(answer.status, envelope),
            )
        if answer.status >= 300 or not envelope.get("success", False):
            raise CloudflareApiError(
                CLOUDFLARE_CODE_API_FAILED,
                detail=_answer_words(answer.status, envelope),
            )
        return envelope


def _envelope(body: bytes) -> dict:
    """An answer's body as Cloudflare's JSON envelope; empty when it is not one."""
    try:
        parsed = json.loads(body or b"{}")
    except (ValueError, UnicodeDecodeError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _is_token_refused(envelope: dict) -> bool:
    """Whether an envelope names an error of a token Cloudflare cannot read."""
    return any(
        isinstance(error, dict) and error.get("code") in CLOUDFLARE_REFUSED_CODES
        for error in envelope.get("errors") or []
    )


def _answer_words(status: int, envelope: dict) -> str:
    """Cloudflare's own words for a failed call.

    Returns:
        ``Cloudflare API <status>: <message> (<code>)`` for each error the
        envelope names, joined; the status alone when it names none.
    """
    errors = [
        f"{error.get('message', '')} ({error.get('code', '')})"
        for error in envelope.get("errors") or []
        if isinstance(error, dict)
    ]
    return (
        f"Cloudflare API {status}: {'; '.join(errors)}"
        if errors
        else (f"Cloudflare API {status}")
    )
