"""The four DNS hosts, answering from their documented shapes.

Each fake holds one account's domains and records and answers the calls the
hub's clients make, in the body each provider documents:

- Cloudflare API v4: List Zones, List DNS Records, Create DNS Record, Edit
  DNS Record (developers.cloudflare.com/api/resources/zones and
  .../dns/subresources/records), ``{success, errors, result, result_info}``.
- Aliyun Alidns 2015-01-09: DescribeDomains, DescribeSubDomainRecords,
  AddDomainRecord, UpdateDomainRecord (help.aliyun.com/zh/dns, the API
  reference), an error as ``{RequestId, HostId, Code, Message}``.
- DNSPod, Tencent Cloud API 3.0, 2021-03-23: DescribeDomainList,
  DescribeRecordList, CreateRecord, ModifyRecord
  (cloud.tencent.com/document/api/1427), every answer under ``Response``,
  an error as ``Response.Error {Code, Message}``.
- Hurricane Electric's dynamic DNS (dns.he.net/docs.html): a form post of
  ``hostname``, ``password`` and ``myip`` to ``/nic/update``, answered with
  one word of the dyndns2 set, ``good <ip>`` or ``nochg <ip>`` when it took
  the address; a wrong key or a name with no dynamic record answers
  ``badauth``, as dyn.dns.he.net answered on 2026-12-22.
"""

import json
import urllib.parse

from neutrino_hub.modules.ddns.provider_api import DdnsHttpAnswer

CLOUDFLARE_TOKEN = "cf-token-for-tests"  # scan: allow
ALIYUN_KEY_ID = "LTAI-tests"
ALIYUN_SECRET = "aliyun-secret-for-tests"  # scan: allow
DNSPOD_SECRET_ID = "AKID-tests"
DNSPOD_SECRET_KEY = "dnspod-key-for-tests"  # scan: allow
HE_KEY = "he-key-for-tests"  # scan: allow


def json_answer(status: int, data: dict) -> DdnsHttpAnswer:
    return DdnsHttpAnswer(status=status, body=json.dumps(data).encode())


class FakeRecords:
    """One account's records: ``[{id, name, type, value, ttl, line, proxied}]``."""

    def __init__(self, zones: list):
        self.zones = zones
        self.records: list = []
        self.requests: list = []
        self.writes: list = []
        self.refusal: "DdnsHttpAnswer | None" = None
        self.list_refusal: "DdnsHttpAnswer | None" = None
        self._next_id = 100

    def add(self, name: str, record_type: str, value: str, **extra) -> dict:
        self._next_id += 1
        record = {
            "id": str(self._next_id),
            "name": name,
            "type": record_type,
            "value": value,
            "ttl": extra.get("ttl", 600),
            "line": extra.get("line", ""),
            "proxied": extra.get("proxied", False),
        }
        self.records.append(record)
        return record

    def at(self, name: str) -> list:
        return [record for record in self.records if record["name"] == name]


class FakeCloudflare(FakeRecords):
    """Cloudflare's API v4; a zone's id is ``zone-<name>``."""

    def __call__(self, method, url, *, headers, body):
        self.requests.append((method, url, headers, body))
        parsed = urllib.parse.urlsplit(url)
        query = dict(urllib.parse.parse_qsl(parsed.query))
        path = parsed.path.removeprefix("/client/v4")
        if path == "/zones":
            if self.list_refusal is not None:
                return self.list_refusal
            page = int(query.get("page", "1"))
            rows = [{"id": f"zone-{name}", "name": name} for name in self.zones]
            return json_answer(
                200,
                {
                    "success": True,
                    "errors": [],
                    "result": rows if page == 1 else [],
                    "result_info": {"page": page, "total_pages": 1},
                },
            )
        if self.refusal is not None and method != "GET":
            return self.refusal
        zone = path.split("/")[2].removeprefix("zone-")
        if method == "GET":
            rows = [
                {
                    "id": record["id"],
                    "name": record["name"],
                    "type": record["type"],
                    "content": record["value"],
                    "ttl": record["ttl"],
                    "proxied": record["proxied"],
                }
                for record in self.at(query["name"])
            ]
            return json_answer(200, {"success": True, "errors": [], "result": rows})
        payload = json.loads(body)
        self.writes.append((method, payload))
        if method == "POST":
            record = self.add(
                payload["name"], payload["type"], payload["content"], ttl=payload["ttl"]
            )
        else:
            record_id = path.rsplit("/", 1)[1]
            record = next(row for row in self.records if row["id"] == record_id)
            record["value"] = payload["content"]
            record["proxied"] = payload["proxied"]
        assert zone in self.zones
        return json_answer(200, {"success": True, "errors": [], "result": record})


class FakeAliyun(FakeRecords):
    """Alidns; a record's name is its full name, its RR beside it."""

    def __call__(self, method, url, *, headers, body):
        self.requests.append((method, url, headers, body))
        query = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
        action = query["Action"]
        if action == "DescribeDomains":
            if self.list_refusal is not None:
                return self.list_refusal
            return json_answer(
                200,
                {
                    "RequestId": "r",
                    "TotalCount": len(self.zones),
                    "PageNumber": 1,
                    "PageSize": 100,
                    "Domains": {
                        "Domain": [
                            {"DomainName": name, "DomainId": f"id-{name}"}
                            for name in self.zones
                        ]
                    },
                },
            )
        if action == "DescribeSubDomainRecords":
            name = query["SubDomain"].removeprefix("@.")
            rows = [
                {
                    "RecordId": record["id"],
                    "RR": (
                        record["name"].removesuffix("." + query["DomainName"])
                        if record["name"] != query["DomainName"]
                        else "@"
                    ),
                    "Type": record["type"],
                    "Value": record["value"],
                    "TTL": record["ttl"],
                    "Line": record["line"] or "default",
                    "DomainName": query["DomainName"],
                }
                for record in self.at(name)
            ]
            return json_answer(
                200,
                {
                    "RequestId": "r",
                    "TotalCount": len(rows),
                    "DomainRecords": {"Record": rows},
                },
            )
        if self.refusal is not None:
            return self.refusal
        self.writes.append((action, query))
        if action == "AddDomainRecord":
            name = (
                query["DomainName"]
                if query["RR"] == "@"
                else f"{query['RR']}.{query['DomainName']}"
            )
            record = self.add(name, query["Type"], query["Value"])
        else:
            record = next(row for row in self.records if row["id"] == query["RecordId"])
            record["value"] = query["Value"]
        return json_answer(200, {"RequestId": "r", "RecordId": record["id"]})


class FakeDnspod(FakeRecords):
    """DNSPod; a record's ``name`` is the subdomain under the one domain."""

    def __call__(self, method, url, *, headers, body):
        self.requests.append((method, url, headers, body))
        action = headers["X-TC-Action"]
        payload = json.loads(body)
        if action == "DescribeDomainList":
            if self.list_refusal is not None:
                return self.list_refusal
            return json_answer(
                200,
                {
                    "Response": {
                        "DomainCountInfo": {"AllTotal": len(self.zones)},
                        "DomainList": [
                            {"DomainId": index, "Name": name, "Status": "ENABLE"}
                            for index, name in enumerate(self.zones)
                        ],
                        "RequestId": "r",
                    }
                },
            )
        if action == "DescribeRecordList":
            rows = [
                {
                    "RecordId": int(record["id"]),
                    "Name": record["name"],
                    "Type": record["type"],
                    "Value": record["value"],
                    "TTL": record["ttl"],
                    "Line": record["line"] or "默认",
                    "LineId": "0",
                }
                for record in self.at(payload["Subdomain"])
            ]
            if not rows:
                return json_answer(
                    200,
                    {
                        "Response": {
                            "Error": {
                                "Code": "ResourceNotFound.NoDataOfRecord",
                                "Message": "记录列表为空。",
                            },
                            "RequestId": "r",
                        }
                    },
                )
            return json_answer(
                200, {"Response": {"RecordList": rows, "RequestId": "r"}}
            )
        if self.refusal is not None:
            return self.refusal
        self.writes.append((action, payload))
        if action == "CreateRecord":
            record = self.add(
                payload["SubDomain"], payload["RecordType"], payload["Value"]
            )
        else:
            record = next(
                row for row in self.records if row["id"] == str(payload["RecordId"])
            )
            record["value"] = payload["Value"]
        return json_answer(
            200, {"Response": {"RecordId": int(record["id"]), "RequestId": "r"}}
        )


class FakeHe:
    """Hurricane Electric's ``/nic/update``: the names with dynamic DNS on,
    each with its key, and the address each record holds."""

    def __init__(self, records: dict):
        # ``{(name, type): address}`` of the records with dynamic DNS on.
        self.records = records
        self.keys: dict = {name: HE_KEY for name, _ in records}
        self.requests: list = []
        self.answer: "DdnsHttpAnswer | None" = None

    def __call__(self, method, url, *, headers, body):
        self.requests.append((method, url, headers, body))
        if self.answer is not None:
            return self.answer
        form = dict(urllib.parse.parse_qsl(body.decode()))
        name, address = form["hostname"], form["myip"]
        record_type = "AAAA" if ":" in address else "A"
        if self.keys.get(name) != form["password"]:
            return text_answer("badauth")
        if (name, record_type) not in self.records:
            return text_answer("nohost")
        if self.records[(name, record_type)] == address:
            return text_answer(f"nochg {address}")
        self.records[(name, record_type)] = address
        return text_answer(f"good {address}")

    def sent(self) -> list:
        """The ``(hostname, myip)`` of every request."""
        return [
            (form["hostname"], form["myip"])
            for form in (
                dict(urllib.parse.parse_qsl(body.decode()))
                for _, _, _, body in self.requests
            )
        ]


def text_answer(text: str, status: int = 200) -> DdnsHttpAnswer:
    return DdnsHttpAnswer(status=status, body=text.encode())
