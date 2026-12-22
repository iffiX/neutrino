"""A Cloudflare account in memory, answering the calls the hub makes.

It keeps zones, DNS records and tunnels, refuses any token but its own, and
records every call with its body, so a test reads what the hub asked.
"""

import json
import urllib.parse

from neutrino_hub.modules.cloudflare.constants import CLOUDFLARE_API
from neutrino_hub.modules.frp.vendor_api import FrpHttpAnswer

CLOUDFLARE_TOKEN = "cf-token-for-tests"
CLOUDFLARE_ACCOUNT = "acc1"


def _ok(result, **extra) -> FrpHttpAnswer:
    body = {"success": True, "errors": [], "result": result, **extra}
    return FrpHttpAnswer(status=200, headers={}, body=json.dumps(body).encode())


def _error(status: int, code: int, message: str) -> FrpHttpAnswer:
    body = {"success": False, "errors": [{"code": code, "message": message}]}
    return FrpHttpAnswer(status=status, headers={}, body=json.dumps(body).encode())


class FakeCloudflare:
    """The account: zones ``example.com`` and ``example.net``."""

    def __init__(self):
        self.zones = {"z1": "example.com", "z2": "example.net"}
        self.records: dict = {}
        self.tunnels: dict = {}
        self.calls: list = []
        self.is_reachable = True
        self.fail_on: "tuple | None" = None
        self._next = 0

    def __call__(self, method, url, *, headers, body):
        if not self.is_reachable:
            raise ConnectionError("network unreachable")
        parts = urllib.parse.urlsplit(url)
        path = parts.path.removeprefix(urllib.parse.urlsplit(CLOUDFLARE_API).path)
        query = dict(urllib.parse.parse_qsl(parts.query))
        payload = json.loads(body) if body else None
        self.calls.append((method, path, payload, headers))
        if headers.get("Authorization") != f"Bearer {CLOUDFLARE_TOKEN}":
            return _error(401, 1000, "Invalid API Token")
        if self.fail_on == (method, path.split("/")[-1]):
            return _error(400, 9999, "refused for the test")
        segments = path.strip("/").split("/")
        if segments == ["zones"]:
            rows = [
                {"id": zone_id, "name": name, "account": {"id": CLOUDFLARE_ACCOUNT}}
                for zone_id, name in self.zones.items()
            ]
            return _ok(rows, result_info={"total_pages": 1})
        if segments[0] == "zones" and segments[2] == "dns_records":
            return self._records(method, segments, query, payload)
        if segments[0] == "accounts" and segments[2] == "cfd_tunnel":
            return self._tunnels(method, segments, payload)
        return _error(404, 7003, "No route")

    def add_record(self, name: str, record_type="A", content="192.0.2.1") -> str:
        """A record the person made."""
        record_id = self._id("r")
        self.records[record_id] = {
            "id": record_id,
            "name": name,
            "type": record_type,
            "content": content,
        }
        return record_id

    def _records(self, method, segments, query, payload):
        if method == "GET":
            rows = [
                row for row in self.records.values() if row["name"] == query["name"]
            ]
            return _ok(rows)
        if method == "POST":
            if any(row["name"] == payload["name"] for row in self.records.values()):
                return _error(400, 81053, "A record with that host already exists.")
            record_id = self.add_record(
                payload["name"], payload["type"], payload["content"]
            )
            self.records[record_id]["proxied"] = payload["proxied"]
            return _ok({"id": record_id})
        if method == "DELETE":
            if self.records.pop(segments[3], None) is None:
                return _error(404, 81044, "Record does not exist.")
            return _ok({"id": segments[3]})
        return _error(405, 0, "method")

    def _tunnels(self, method, segments, payload):
        if len(segments) == 3 and method == "POST":
            tunnel_id = self._id("t")
            self.tunnels[tunnel_id] = {"name": payload["name"], "config": None}
            return _ok({"id": tunnel_id, "name": payload["name"]})
        tunnel = self.tunnels.get(segments[3])
        if tunnel is None:
            return _error(404, 1003, "Tunnel not found")
        tail = segments[4] if len(segments) > 4 else ""
        if tail == "token":
            return _ok(f"tunnel-token-{segments[3]}")
        if tail == "configurations" and method == "PUT":
            tunnel["config"] = payload["config"]
            return _ok({})
        if tail == "connections" and method == "DELETE":
            return _ok({})
        if tail == "" and method == "DELETE":
            del self.tunnels[segments[3]]
            return _ok({})
        return _error(405, 0, "method")

    def _id(self, prefix: str) -> str:
        self._next += 1
        return f"{prefix}{self._next}"
