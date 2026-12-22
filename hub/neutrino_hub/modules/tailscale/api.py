"""Tailscale's API, as far as the hub calls it: one OAuth token, one auth key.

The OAuth client's ID and secret buy an access token at
``/api/v2/oauth/token``; the token makes one auth key at
``/api/v2/tailnet/-/keys``: used once, approved in advance, carrying the
stored tag. The hub joins with such a key, and every client link and every
press of **Use** on a client gets a new one.

The client takes its transport, so the tests answer from recorded
responses and never reach Tailscale.
"""

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Callable

from neutrino_hub.exceptions import TailscaleApiError
from neutrino_hub.modules.tailscale.constants import (
    TAILSCALE_ANSWER_LIMIT_BYTES,
    TAILSCALE_API,
    TAILSCALE_CODE_OAUTH_REFUSED,
    TAILSCALE_CODE_TAG_REFUSED,
    TAILSCALE_CODE_UNREACHABLE,
    TAILSCALE_HTTP_TIMEOUT_S,
    TAILSCALE_KEY_DESCRIPTION,
    TAILSCALE_KEY_DESCRIPTION_MAX,
    TAILSCALE_KEY_EXPIRY_S,
    TAILSCALE_KEYS_PATH,
    TAILSCALE_TAG_REFUSAL_MARKS,
    TAILSCALE_TOKEN_PATH,
    TAILSCALE_USER_AGENT,
)
from neutrino_hub.utils.tls_trust import public_ssl_context

TAILSCALE_HTTP_OK = 200
TAILSCALE_HTTP_REFUSED = (400, 401, 403)
TAILSCALE_DETAIL_MAX = 300
# What a key's description may hold.
TAILSCALE_DESCRIPTION_DROPPED = re.compile(r"[^A-Za-z0-9-]+")


@dataclass(frozen=True)
class TailscaleHttpAnswer:
    """One answer of Tailscale's API.

    Attributes:
        status: The HTTP status.
        body: The body.
    """

    status: int
    body: bytes


@dataclass(frozen=True)
class TailscaleAuthKey:
    """One auth key Tailscale made.

    Attributes:
        key_id: Tailscale's id of the key.
        key: The key itself, ``tskey-auth-...``.
        expires: When it stops working, as Tailscale writes it.
    """

    key_id: str
    key: str
    expires: str


def http_call(
    method: str, url: str, *, headers: dict, body: "bytes | None"
) -> TailscaleHttpAnswer:
    """Make one HTTPS request to Tailscale.

    Args:
        method: ``GET`` or ``POST``.
        url: The address.
        headers: The request's headers.
        body: The request's body; None for none.

    Returns:
        The answer, whatever its status.

    Raises:
        ConnectionError: If Tailscale could not be reached.
    """
    request = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(
            request, timeout=TAILSCALE_HTTP_TIMEOUT_S, context=public_ssl_context()
        ) as response:
            return TailscaleHttpAnswer(
                status=response.status,
                body=response.read(TAILSCALE_ANSWER_LIMIT_BYTES),
            )
    except urllib.error.HTTPError as error:
        return TailscaleHttpAnswer(
            status=error.code, body=error.read(TAILSCALE_ANSWER_LIMIT_BYTES)
        )
    except (urllib.error.URLError, OSError, ValueError) as error:
        reason = getattr(error, "reason", error)
        raise ConnectionError(str(reason)) from error


def key_description(name: str) -> str:
    """A key's description in the characters Tailscale takes.

    Args:
        name: Whose key it is: ``hub``, or a client's name.

    Returns:
        ``neutrino-<name>``, letters, digits and dashes only, cut to fit.
    """
    text = TAILSCALE_KEY_DESCRIPTION.format(name=name)
    text = TAILSCALE_DESCRIPTION_DROPPED.sub("-", text).strip("-")
    return text[:TAILSCALE_KEY_DESCRIPTION_MAX].rstrip("-") or "neutrino"


class TailscaleApi:
    """One OAuth client's calls to Tailscale's API."""

    def __init__(
        self,
        *,
        client_id: str,
        client_secret: str,
        transport: "Callable | None" = None,
    ):
        """
        Args:
            client_id: The OAuth client's ID.
            client_secret: Its secret.
            transport: ``transport(method, url, headers=, body=)`` returns a
                :class:`TailscaleHttpAnswer`; None calls Tailscale.
        """
        self._client_id = client_id
        self._client_secret = client_secret
        self._transport = transport if transport is not None else http_call

    def mint_key(self, *, tag: str, name: str) -> TailscaleAuthKey:
        """Make one auth key: used once, approved in advance, tagged.

        Args:
            tag: The tag the device it admits carries, ``tag:<name>``.
            name: Whose key it is, for its description.

        Returns:
            The key.

        Raises:
            TailscaleApiError: ``tailscale_oauth_refused`` when the OAuth
                client is refused or may not make keys,
                ``tailscale_tag_refused`` when it may not give the tag,
                ``tailscale_unreachable`` when Tailscale does not answer or
                answers something else.
        """
        token = self._token()
        body = {
            "capabilities": {
                "devices": {
                    "create": {
                        "reusable": False,
                        "ephemeral": False,
                        "preauthorized": True,
                        "tags": [tag],
                    }
                }
            },
            "expirySeconds": TAILSCALE_KEY_EXPIRY_S,
            "description": key_description(name),
        }
        answer = self._call(
            "POST",
            TAILSCALE_KEYS_PATH,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
            body=json.dumps(body).encode(),
        )
        if answer.status != TAILSCALE_HTTP_OK:
            detail = _detail(answer)
            if answer.status in TAILSCALE_HTTP_REFUSED and _is_tag_refusal(detail):
                raise TailscaleApiError(TAILSCALE_CODE_TAG_REFUSED, detail)
            if answer.status in TAILSCALE_HTTP_REFUSED:
                raise TailscaleApiError(TAILSCALE_CODE_OAUTH_REFUSED, detail)
            raise TailscaleApiError(TAILSCALE_CODE_UNREACHABLE, detail)
        made = _json(answer)
        key = str(made.get("key", "") or "")
        if not key:
            raise TailscaleApiError(TAILSCALE_CODE_UNREACHABLE, "no key in the answer")
        return TailscaleAuthKey(
            key_id=str(made.get("id", "") or ""),
            key=key,
            expires=str(made.get("expires", "") or ""),
        )

    def _token(self) -> str:
        """An access token for the OAuth client.

        Raises:
            TailscaleApiError: ``tailscale_oauth_refused`` or
                ``tailscale_unreachable``.
        """
        answer = self._call(
            "POST",
            TAILSCALE_TOKEN_PATH,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            body=urllib.parse.urlencode(
                {
                    "client_id": self._client_id,
                    "client_secret": self._client_secret,
                    "grant_type": "client_credentials",
                }
            ).encode(),
        )
        if answer.status in TAILSCALE_HTTP_REFUSED:
            raise TailscaleApiError(TAILSCALE_CODE_OAUTH_REFUSED, _detail(answer))
        if answer.status != TAILSCALE_HTTP_OK:
            raise TailscaleApiError(TAILSCALE_CODE_UNREACHABLE, _detail(answer))
        token = str(_json(answer).get("access_token", "") or "")
        if not token:
            raise TailscaleApiError(
                TAILSCALE_CODE_UNREACHABLE, "no access token in the answer"
            )
        return token

    def _call(
        self, method: str, path: str, *, headers: dict, body: bytes
    ) -> TailscaleHttpAnswer:
        """One request, naming the hub.

        Raises:
            TailscaleApiError: ``tailscale_unreachable`` when Tailscale could
                not be reached.
        """
        try:
            return self._transport(
                method,
                TAILSCALE_API + path,
                headers={"User-Agent": TAILSCALE_USER_AGENT, **headers},
                body=body,
            )
        except ConnectionError as error:
            raise TailscaleApiError(TAILSCALE_CODE_UNREACHABLE, str(error)) from error


def _json(answer: TailscaleHttpAnswer) -> dict:
    """An answer's JSON object, empty when it holds none."""
    try:
        parsed = json.loads(answer.body or b"{}")
    except ValueError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _detail(answer: TailscaleHttpAnswer) -> str:
    """Tailscale's own words for a refusal, with the status."""
    parsed = _json(answer)
    words = (
        parsed.get("message")
        or parsed.get("error_description")
        or parsed.get("error")
        or answer.body.decode("utf-8", "replace").strip()
    )
    return f"{answer.status}: {str(words)[:TAILSCALE_DETAIL_MAX]}"


def _is_tag_refusal(detail: str) -> bool:
    """Whether a refusal names the tag."""
    words = set(re.findall(r"[a-z]+", detail.lower()))
    return any(mark in words for mark in TAILSCALE_TAG_REFUSAL_MARKS)
