"""The three DNS hosts' APIs, as far as DDNS calls them.

Cloudflare's API v4 takes an API token as a bearer token. Aliyun's Alidns
takes RPC-style queries signed with HMAC-SHA1 under the AccessKey. DNSPod
takes Tencent Cloud API 3.0 requests signed with TC3-HMAC-SHA256. Each
client lists the account's domains, reads the records at one name, and
creates or updates one record; every request names the hub in its
``User-Agent``.

Each client takes its transport, so the tests answer from recorded
responses and never reach a provider.
"""

import base64
import datetime
import hashlib
import hmac
import json
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass
from typing import Callable

from neutrino_hub.exceptions import DdnsProviderError
from neutrino_hub.modules.ddns.constants import (
    DDNS_ALIYUN,
    DDNS_ALIYUN_ENDPOINT,
    DDNS_ALIYUN_LINE,
    DDNS_ALIYUN_PAGE,
    DDNS_ALIYUN_REFUSED_PREFIXES,
    DDNS_ALIYUN_TTL,
    DDNS_ALIYUN_VERSION,
    DDNS_ANSWER_LIMIT_BYTES,
    DDNS_CLOUDFLARE,
    DDNS_CLOUDFLARE_API,
    DDNS_CLOUDFLARE_RECORD_PAGE,
    DDNS_CLOUDFLARE_REFUSED_CODES,
    DDNS_CLOUDFLARE_TTL,
    DDNS_CLOUDFLARE_ZONE_PAGE,
    DDNS_CODE_CREDENTIAL_REFUSED,
    DDNS_CODE_PROVIDER_UNREACHABLE,
    DDNS_DNSPOD,
    DDNS_DNSPOD_EMPTY_CODES,
    DDNS_DNSPOD_HOST,
    DDNS_DNSPOD_LINE,
    DDNS_DNSPOD_PAGE,
    DDNS_DNSPOD_REFUSED_PREFIXES,
    DDNS_DNSPOD_SERVICE,
    DDNS_DNSPOD_TTL,
    DDNS_DNSPOD_VERSION,
    DDNS_HTTP_TIMEOUT_S,
    DDNS_PROVIDER_TITLES,
    DDNS_SUBDOMAIN_APEX,
    DDNS_USER_AGENT,
)
from neutrino_hub.utils.tls_trust import public_ssl_context

DDNS_HTTP_OK = 200
DDNS_HTTP_REFUSED = (401, 403)
# The most pages of a list the hub reads.
DDNS_PAGE_LIMIT = 50
DDNS_JSON_CONTENT_TYPE = "application/json; charset=utf-8"
DDNS_TC3_ALGORITHM = "TC3-HMAC-SHA256"
DDNS_TC3_SIGNED_HEADERS = "content-type;host"


@dataclass(frozen=True)
class DdnsHttpAnswer:
    """One provider answer.

    Attributes:
        status: The HTTP status.
        body: The body.
    """

    status: int
    body: bytes


@dataclass(frozen=True)
class DdnsZone:
    """One domain the account holds.

    Attributes:
        name: The domain, such as ``example.com``.
        zone_id: The provider's id of it; Aliyun and DNSPod name a domain by
            its name, Cloudflare by this id.
    """

    name: str
    zone_id: str


@dataclass(frozen=True)
class DdnsRecord:
    """One record at the name.

    Attributes:
        record_id: The provider's id of the record.
        record_type: ``A``, ``AAAA``, ``CNAME`` and so on.
        value: The address or the target the record holds.
        ttl: Its time to live in seconds.
        is_proxied: Whether Cloudflare serves the name through its proxy.
    """

    record_id: str
    record_type: str
    value: str
    ttl: int
    is_proxied: bool = False


def http_call(
    method: str, url: str, *, headers: dict, body: "bytes | None"
) -> DdnsHttpAnswer:
    """Make one HTTPS request to a provider.

    Args:
        method: ``GET``, ``POST`` or ``PATCH``.
        url: The address.
        headers: The request's headers.
        body: The request's body; None for none.

    Returns:
        The answer, whatever its status.

    Raises:
        ConnectionError: If the provider could not be reached.
    """
    request = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(
            request, timeout=DDNS_HTTP_TIMEOUT_S, context=public_ssl_context()
        ) as response:
            return DdnsHttpAnswer(
                status=response.status, body=response.read(DDNS_ANSWER_LIMIT_BYTES)
            )
    except urllib.error.HTTPError as error:
        return DdnsHttpAnswer(
            status=error.code, body=error.read(DDNS_ANSWER_LIMIT_BYTES)
        )
    except (urllib.error.URLError, OSError, ValueError) as error:
        reason = getattr(error, "reason", error)
        raise ConnectionError(str(reason)) from error


def provider_api(
    provider: str,
    *,
    key_id: str,
    secret: str,
    transport: "Callable | None" = None,
) -> "DdnsProviderApi":
    """The client of one provider under one credential.

    Args:
        provider: ``cloudflare``, ``aliyun`` or ``dnspod``.
        key_id: Aliyun's AccessKey ID or DNSPod's SecretId; unused for
            Cloudflare.
        secret: Cloudflare's API token, Aliyun's AccessKey Secret or
            DNSPod's SecretKey.
        transport: As :class:`DdnsProviderApi` takes it.

    Returns:
        The client.

    Raises:
        KeyError: If ``provider`` is none of the three.
    """
    if provider == DDNS_CLOUDFLARE:
        return DdnsCloudflareApi(secret, transport=transport)
    if provider == DDNS_ALIYUN:
        return DdnsAliyunApi(key_id, secret, transport=transport)
    if provider == DDNS_DNSPOD:
        return DdnsDnspodApi(key_id, secret, transport=transport)
    raise KeyError(provider)


def aliyun_percent(text: str) -> str:
    """Percent-encode one value the way Aliyun's RPC signature asks.

    Args:
        text: The value.

    Returns:
        UTF-8 percent-encoded, every character but letters, digits, ``-``,
        ``_``, ``.`` and ``~`` encoded, a space as ``%20``.
    """
    return urllib.parse.quote(text, safe="~")


def aliyun_signature(params: dict, secret: str, *, method: str = "GET") -> str:
    """Sign an Alidns query: HMAC-SHA1 over the method and the sorted query.

    Args:
        params: Every query parameter but ``Signature``.
        secret: The AccessKey Secret.
        method: The HTTP method.

    Returns:
        The signature in base64.
    """
    canonical = "&".join(
        f"{aliyun_percent(key)}={aliyun_percent(str(params[key]))}"
        for key in sorted(params)
    )
    text = f"{method}&{aliyun_percent('/')}&{aliyun_percent(canonical)}"
    digest = hmac.new(f"{secret}&".encode(), text.encode(), hashlib.sha1).digest()
    return base64.b64encode(digest).decode()


def tc3_authorization(
    *,
    secret_id: str,
    secret_key: str,
    host: str,
    service: str,
    payload: bytes,
    timestamp: int,
) -> str:
    """Sign a Tencent Cloud API 3.0 POST with TC3-HMAC-SHA256.

    Args:
        secret_id: The SecretId.
        secret_key: The SecretKey.
        host: The API's host, signed with the content type.
        service: The product, ``dnspod``.
        payload: The JSON body as sent.
        timestamp: The request's time in seconds since the epoch.

    Returns:
        The ``Authorization`` header's value.
    """
    canonical = "\n".join(
        (
            "POST",
            "/",
            "",
            f"content-type:{DDNS_JSON_CONTENT_TYPE}\nhost:{host}\n",
            DDNS_TC3_SIGNED_HEADERS,
            hashlib.sha256(payload).hexdigest(),
        )
    )
    date = datetime.datetime.fromtimestamp(timestamp, datetime.timezone.utc).strftime(
        "%Y-%m-%d"
    )
    scope = f"{date}/{service}/tc3_request"
    text = "\n".join(
        (
            DDNS_TC3_ALGORITHM,
            str(timestamp),
            scope,
            hashlib.sha256(canonical.encode()).hexdigest(),
        )
    )
    key = _hmac_sha256(f"TC3{secret_key}".encode(), date)
    key = _hmac_sha256(key, service)
    key = _hmac_sha256(key, "tc3_request")
    signature = hmac.new(key, text.encode(), hashlib.sha256).hexdigest()
    return (
        f"{DDNS_TC3_ALGORITHM} Credential={secret_id}/{scope}, "
        f"SignedHeaders={DDNS_TC3_SIGNED_HEADERS}, Signature={signature}"
    )


def _hmac_sha256(key: bytes, text: str) -> bytes:
    """One HMAC-SHA256 step of the TC3 key derivation."""
    return hmac.new(key, text.encode(), hashlib.sha256).digest()


def _json_of(answer: DdnsHttpAnswer):
    """An answer's body as JSON; one that is not is the provider unreachable."""
    try:
        return json.loads(answer.body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as error:
        raise DdnsProviderError(
            DDNS_CODE_PROVIDER_UNREACHABLE,
            f"HTTP {answer.status}: the answer is not JSON",
        ) from error


def _zone_name(zone: DdnsZone) -> str:
    """A zone's sort key."""
    return zone.name


def _full_name(zone: DdnsZone, subdomain: str) -> str:
    """The full name of a subdomain, lower case; ``@`` is the domain itself."""
    if subdomain == DDNS_SUBDOMAIN_APEX:
        return zone.name.lower()
    return f"{subdomain}.{zone.name}".lower()


def _new_nonce() -> str:
    """A random ``SignatureNonce``."""
    return uuid.uuid4().hex


class DdnsProviderApi:
    """What the three clients share: the transport and the record names."""

    def __init__(self, *, provider: str, transport: "Callable | None" = None):
        """
        Args:
            provider: ``cloudflare``, ``aliyun`` or ``dnspod``.
            transport: ``transport(method, url, headers=, body=)`` returns a
                :class:`DdnsHttpAnswer` or raises ``ConnectionError``; None
                makes real requests.
        """
        self.title = DDNS_PROVIDER_TITLES[provider]
        self._transport = transport or http_call

    def zones(self) -> list:
        """The domains the account holds.

        Returns:
            The :class:`DdnsZone` rows, by name.

        Raises:
            DdnsProviderError: ``ddns_credential_refused`` when the provider
                refuses the credential or its permission;
                ``ddns_provider_unreachable`` otherwise.
        """
        raise NotImplementedError

    def records(self, zone: DdnsZone, subdomain: str) -> list:
        """The records at one name, of every type, on the default line.

        Args:
            zone: The domain.
            subdomain: The name under it; ``@`` names the domain itself.

        Returns:
            The :class:`DdnsRecord` rows.

        Raises:
            DdnsProviderError: As :meth:`zones`.
        """
        raise NotImplementedError

    def create(
        self, zone: DdnsZone, subdomain: str, record_type: str, value: str
    ) -> None:
        """Create one record at the name.

        Args:
            zone: The domain.
            subdomain: The name under it.
            record_type: ``A`` or ``AAAA``.
            value: The address.

        Raises:
            DdnsProviderError: As :meth:`zones`.
        """
        raise NotImplementedError

    def update(
        self, zone: DdnsZone, subdomain: str, record: DdnsRecord, value: str
    ) -> None:
        """Point one record at a new address.

        Args:
            zone: The domain.
            subdomain: The name under it.
            record: The record as read.
            value: The address.

        Raises:
            DdnsProviderError: As :meth:`zones`.
        """
        raise NotImplementedError

    def _call(
        self, method: str, url: str, *, headers: dict, body: "bytes | None" = None
    ) -> DdnsHttpAnswer:
        """Make a request with the hub's ``User-Agent``.

        Raises:
            DdnsProviderError: ``ddns_provider_unreachable`` when the
                provider could not be reached.
        """
        try:
            return self._transport(
                method,
                url,
                headers={"User-Agent": DDNS_USER_AGENT, **headers},
                body=body,
            )
        except ConnectionError as error:
            raise DdnsProviderError(
                DDNS_CODE_PROVIDER_UNREACHABLE, str(error)
            ) from error


class DdnsCloudflareApi(DdnsProviderApi):
    """Cloudflare's API v4 under one API token."""

    def __init__(self, token: str, *, transport: "Callable | None" = None):
        """
        Args:
            token: The API token.
            transport: As :class:`DdnsProviderApi` takes it.
        """
        super().__init__(provider=DDNS_CLOUDFLARE, transport=transport)
        self._token = token

    def zones(self) -> list:
        """The zones the token reads, every page of ``GET /zones``.

        Returns:
            The :class:`DdnsZone` rows.

        Raises:
            DdnsProviderError: As :meth:`DdnsProviderApi.zones`.
        """
        zones = []
        for page in range(1, DDNS_PAGE_LIMIT + 1):
            query = urllib.parse.urlencode(
                {"per_page": DDNS_CLOUDFLARE_ZONE_PAGE, "page": page}
            )
            answer = self._json("GET", f"/zones?{query}")
            for row in answer.get("result") or []:
                zones.append(DdnsZone(name=str(row["name"]), zone_id=str(row["id"])))
            info = answer.get("result_info") or {}
            if page >= int(info.get("total_pages", 1) or 1):
                break
        return sorted(zones, key=_zone_name)

    def records(self, zone: DdnsZone, subdomain: str) -> list:
        """The records at the name, from ``GET /zones/{id}/dns_records``.

        Raises:
            DdnsProviderError: As :meth:`DdnsProviderApi.zones`.
        """
        name = _full_name(zone, subdomain)
        query = urllib.parse.urlencode(
            {"name": name, "per_page": DDNS_CLOUDFLARE_RECORD_PAGE}
        )
        answer = self._json("GET", f"/zones/{zone.zone_id}/dns_records?{query}")
        return [
            DdnsRecord(
                record_id=str(row["id"]),
                record_type=str(row["type"]),
                value=str(row.get("content", "")),
                ttl=int(row.get("ttl", DDNS_CLOUDFLARE_TTL) or DDNS_CLOUDFLARE_TTL),
                is_proxied=bool(row.get("proxied", False)),
            )
            for row in answer.get("result") or []
            if str(row.get("name", "")).lower() == name
        ]

    def create(
        self, zone: DdnsZone, subdomain: str, record_type: str, value: str
    ) -> None:
        """``POST /zones/{id}/dns_records``, unproxied.

        Raises:
            DdnsProviderError: As :meth:`DdnsProviderApi.zones`.
        """
        self._json(
            "POST",
            f"/zones/{zone.zone_id}/dns_records",
            {
                "type": record_type,
                "name": _full_name(zone, subdomain),
                "content": value,
                "ttl": DDNS_CLOUDFLARE_TTL,
                "proxied": False,
            },
        )

    def update(
        self, zone: DdnsZone, subdomain: str, record: DdnsRecord, value: str
    ) -> None:
        """``PATCH /zones/{id}/dns_records/{record}``, unproxied.

        Raises:
            DdnsProviderError: As :meth:`DdnsProviderApi.zones`.
        """
        self._json(
            "PATCH",
            f"/zones/{zone.zone_id}/dns_records/{record.record_id}",
            {"content": value, "proxied": False},
        )

    def _json(self, method: str, path: str, payload: "dict | None" = None) -> dict:
        """One call whose answer is ``success: true``.

        Raises:
            DdnsProviderError: ``ddns_credential_refused`` for 401, 403 or a
                refused token's code; ``ddns_provider_unreachable`` for any
                other failure.
        """
        headers = {"Authorization": f"Bearer {self._token}"}
        body = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(payload).encode()
        answer = self._call(
            method, DDNS_CLOUDFLARE_API + path, headers=headers, body=body
        )
        data = _json_of(answer)
        if answer.status == DDNS_HTTP_OK and data.get("success"):
            return data
        errors = [
            error for error in data.get("errors") or [] if isinstance(error, dict)
        ]
        codes = {int(error.get("code", 0) or 0) for error in errors}
        words = "; ".join(
            f"{error.get('message', '')} ({error.get('code', '')})" for error in errors
        )
        detail = f"{self.title} API {answer.status}: {words or 'no error given'}"
        if answer.status in DDNS_HTTP_REFUSED or codes & set(
            DDNS_CLOUDFLARE_REFUSED_CODES
        ):
            raise DdnsProviderError(DDNS_CODE_CREDENTIAL_REFUSED, detail)
        raise DdnsProviderError(DDNS_CODE_PROVIDER_UNREACHABLE, detail)


class DdnsAliyunApi(DdnsProviderApi):
    """Aliyun's Alidns under one AccessKey."""

    def __init__(
        self,
        key_id: str,
        secret: str,
        *,
        transport: "Callable | None" = None,
        clock: Callable[[], float] = time.time,
        nonce: Callable[[], str] = _new_nonce,
    ):
        """
        Args:
            key_id: The AccessKey ID.
            secret: The AccessKey Secret.
            transport: As :class:`DdnsProviderApi` takes it.
            clock: The wall clock, seconds since the epoch.
            nonce: A new ``SignatureNonce`` per call.
        """
        super().__init__(provider=DDNS_ALIYUN, transport=transport)
        self._key_id = key_id
        self._secret = secret
        self._clock = clock
        self._nonce = nonce

    def zones(self) -> list:
        """Every page of ``DescribeDomains``.

        Raises:
            DdnsProviderError: As :meth:`DdnsProviderApi.zones`.
        """
        zones = []
        for page in range(1, DDNS_PAGE_LIMIT + 1):
            answer = self._action(
                "DescribeDomains",
                {"PageNumber": page, "PageSize": DDNS_ALIYUN_PAGE},
            )
            rows = (answer.get("Domains") or {}).get("Domain") or []
            for row in rows:
                name = str(row["DomainName"])
                zones.append(DdnsZone(name=name, zone_id=name))
            if len(zones) >= int(answer.get("TotalCount", 0) or 0) or not rows:
                break
        return sorted(zones, key=_zone_name)

    def records(self, zone: DdnsZone, subdomain: str) -> list:
        """``DescribeSubDomainRecords`` of ``<RR>.<domain>``, line ``default``.

        Raises:
            DdnsProviderError: As :meth:`DdnsProviderApi.zones`.
        """
        answer = self._action(
            "DescribeSubDomainRecords",
            {
                "DomainName": zone.name,
                "SubDomain": f"{subdomain}.{zone.name}",
                "PageSize": DDNS_ALIYUN_PAGE,
            },
        )
        rows = (answer.get("DomainRecords") or {}).get("Record") or []
        return [
            DdnsRecord(
                record_id=str(row["RecordId"]),
                record_type=str(row["Type"]),
                value=str(row.get("Value", "")),
                ttl=int(row.get("TTL", DDNS_ALIYUN_TTL) or DDNS_ALIYUN_TTL),
            )
            for row in rows
            if str(row.get("RR", "")).lower() == subdomain.lower()
            and str(row.get("Line", DDNS_ALIYUN_LINE)) == DDNS_ALIYUN_LINE
        ]

    def create(
        self, zone: DdnsZone, subdomain: str, record_type: str, value: str
    ) -> None:
        """``AddDomainRecord``.

        Raises:
            DdnsProviderError: As :meth:`DdnsProviderApi.zones`.
        """
        self._action(
            "AddDomainRecord",
            {
                "DomainName": zone.name,
                "RR": subdomain,
                "Type": record_type,
                "Value": value,
                "TTL": DDNS_ALIYUN_TTL,
            },
        )

    def update(
        self, zone: DdnsZone, subdomain: str, record: DdnsRecord, value: str
    ) -> None:
        """``UpdateDomainRecord``, keeping the record's TTL.

        Raises:
            DdnsProviderError: As :meth:`DdnsProviderApi.zones`.
        """
        self._action(
            "UpdateDomainRecord",
            {
                "RecordId": record.record_id,
                "RR": subdomain,
                "Type": record.record_type,
                "Value": value,
                "TTL": record.ttl,
            },
        )

    def signed_query(self, action: str, params: dict) -> dict:
        """Every query parameter of one call, ``Signature`` among them.

        Args:
            action: The API's action, such as ``DescribeDomains``.
            params: The action's own parameters.

        Returns:
            The parameters by name.
        """
        query = {
            "Action": action,
            "Version": DDNS_ALIYUN_VERSION,
            "Format": "JSON",
            "AccessKeyId": self._key_id,
            "SignatureMethod": "HMAC-SHA1",
            "SignatureVersion": "1.0",
            "SignatureNonce": self._nonce(),
            "Timestamp": datetime.datetime.fromtimestamp(
                self._clock(), datetime.timezone.utc
            ).strftime("%Y-%m-%dT%H:%M:%SZ"),
            **{key: str(value) for key, value in params.items()},
        }
        query["Signature"] = aliyun_signature(query, self._secret)
        return query

    def _action(self, action: str, params: dict) -> dict:
        """One signed call; an answer with a ``Code`` is refused.

        Raises:
            DdnsProviderError: ``ddns_credential_refused`` for an AccessKey
                refused or a RAM user not allowed; ``ddns_provider_unreachable``
                for any other failure.
        """
        query = self.signed_query(action, params)
        url = (
            DDNS_ALIYUN_ENDPOINT
            + "?"
            + "&".join(
                f"{aliyun_percent(key)}={aliyun_percent(value)}"
                for key, value in query.items()
            )
        )
        answer = self._call("GET", url, headers={})
        data = _json_of(answer)
        code = str(data.get("Code", "") or "")
        if answer.status == DDNS_HTTP_OK and not code:
            return data
        detail = (
            f"{code or f'HTTP {answer.status}'}: {data.get('Message', '')} ({action})"
        )
        if code.startswith(DDNS_ALIYUN_REFUSED_PREFIXES):
            raise DdnsProviderError(DDNS_CODE_CREDENTIAL_REFUSED, detail)
        raise DdnsProviderError(DDNS_CODE_PROVIDER_UNREACHABLE, detail)


class DdnsDnspodApi(DdnsProviderApi):
    """DNSPod's Tencent Cloud API 3.0 under one SecretId and SecretKey."""

    def __init__(
        self,
        secret_id: str,
        secret_key: str,
        *,
        transport: "Callable | None" = None,
        clock: Callable[[], float] = time.time,
    ):
        """
        Args:
            secret_id: The SecretId.
            secret_key: The SecretKey.
            transport: As :class:`DdnsProviderApi` takes it.
            clock: The wall clock, seconds since the epoch.
        """
        super().__init__(provider=DDNS_DNSPOD, transport=transport)
        self._secret_id = secret_id
        self._secret_key = secret_key
        self._clock = clock

    def zones(self) -> list:
        """Every page of ``DescribeDomainList``.

        Raises:
            DdnsProviderError: As :meth:`DdnsProviderApi.zones`.
        """
        zones = []
        for page in range(DDNS_PAGE_LIMIT):
            answer = self._action(
                "DescribeDomainList",
                {"Offset": page * DDNS_DNSPOD_PAGE, "Limit": DDNS_DNSPOD_PAGE},
            )
            rows = answer.get("DomainList") or []
            for row in rows:
                zones.append(
                    DdnsZone(
                        name=str(row["Name"]), zone_id=str(row.get("DomainId", ""))
                    )
                )
            if len(rows) < DDNS_DNSPOD_PAGE:
                break
        return sorted(zones, key=_zone_name)

    def records(self, zone: DdnsZone, subdomain: str) -> list:
        """``DescribeRecordList`` of the subdomain, line 默认.

        Raises:
            DdnsProviderError: As :meth:`DdnsProviderApi.zones`.
        """
        answer = self._action(
            "DescribeRecordList",
            {"Domain": zone.name, "Subdomain": subdomain, "Limit": DDNS_DNSPOD_PAGE},
        )
        return [
            DdnsRecord(
                record_id=str(row["RecordId"]),
                record_type=str(row["Type"]),
                value=str(row.get("Value", "")),
                ttl=int(row.get("TTL", DDNS_DNSPOD_TTL) or DDNS_DNSPOD_TTL),
            )
            for row in answer.get("RecordList") or []
            if str(row.get("Name", "")).lower() == subdomain.lower()
            and str(row.get("Line", DDNS_DNSPOD_LINE)) == DDNS_DNSPOD_LINE
        ]

    def create(
        self, zone: DdnsZone, subdomain: str, record_type: str, value: str
    ) -> None:
        """``CreateRecord`` on line 默认.

        Raises:
            DdnsProviderError: As :meth:`DdnsProviderApi.zones`.
        """
        self._action(
            "CreateRecord",
            {
                "Domain": zone.name,
                "SubDomain": subdomain,
                "RecordType": record_type,
                "RecordLine": DDNS_DNSPOD_LINE,
                "Value": value,
                "TTL": DDNS_DNSPOD_TTL,
            },
        )

    def update(
        self, zone: DdnsZone, subdomain: str, record: DdnsRecord, value: str
    ) -> None:
        """``ModifyRecord`` on line 默认, keeping the record's TTL.

        Raises:
            DdnsProviderError: As :meth:`DdnsProviderApi.zones`.
        """
        self._action(
            "ModifyRecord",
            {
                "Domain": zone.name,
                "SubDomain": subdomain,
                "RecordType": record.record_type,
                "RecordLine": DDNS_DNSPOD_LINE,
                "Value": value,
                "RecordId": int(record.record_id),
                "TTL": record.ttl,
            },
        )

    def _action(self, action: str, payload: dict) -> dict:
        """One signed call; the answer's ``Response`` without an ``Error``.

        Raises:
            DdnsProviderError: ``ddns_credential_refused`` for a key refused
                or not allowed; ``ddns_provider_unreachable`` for any other
                failure. A list with nothing in it is an empty answer.
        """
        body = json.dumps(payload).encode()
        timestamp = int(self._clock())
        headers = {
            "Authorization": tc3_authorization(
                secret_id=self._secret_id,
                secret_key=self._secret_key,
                host=DDNS_DNSPOD_HOST,
                service=DDNS_DNSPOD_SERVICE,
                payload=body,
                timestamp=timestamp,
            ),
            "Content-Type": DDNS_JSON_CONTENT_TYPE,
            "Host": DDNS_DNSPOD_HOST,
            "X-TC-Action": action,
            "X-TC-Timestamp": str(timestamp),
            "X-TC-Version": DDNS_DNSPOD_VERSION,
        }
        answer = self._call(
            "POST", f"https://{DDNS_DNSPOD_HOST}/", headers=headers, body=body
        )
        response = _json_of(answer).get("Response") or {}
        error = response.get("Error")
        if not isinstance(error, dict) and answer.status == DDNS_HTTP_OK:
            return response
        error = error if isinstance(error, dict) else {}
        code = str(error.get("Code", "") or "")
        if code in DDNS_DNSPOD_EMPTY_CODES:
            return {}
        detail = (
            f"{code or f'HTTP {answer.status}'}: {error.get('Message', '')} ({action})"
        )
        if code.startswith(DDNS_DNSPOD_REFUSED_PREFIXES):
            raise DdnsProviderError(DDNS_CODE_CREDENTIAL_REFUSED, detail)
        raise DdnsProviderError(DDNS_CODE_PROVIDER_UNREACHABLE, detail)
