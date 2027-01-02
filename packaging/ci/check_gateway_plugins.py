"""Load the AI gateway's plugins into the released gateway and check them.

    python3 packaging/ci/check_gateway_plugins.py installed --program <cli-proxy-api> \
        --plugin-dir <folder> --version <version> --id neutrino-incremental
    python3 packaging/ci/check_gateway_plugins.py together --plugin-dir <folder>

``installed`` starts the gateway a package carries with every plugin of the
package on, and reads from its plugin list that each runs at the package's
version. It needs the standard library alone, so a package's own interpreter
runs it in a container.

``together`` starts the pinned gateway with two plugins of this tree, the
incremental one and the JSON schema guard, both built before by
``build_gateway_plugin.py``, against a stand-in for the vendor. Both work
together in either order of priority, one switched off leaves the other
working, a switch needs no restart, and a broken library leaves the gateway and
the other plugin working with the reason in the gateway's log. Every connection
the gateway opens ends at the stand-in. Linux, with ``openssl``.

Not pure: runs the gateway, and ``together`` downloads it.
"""

import argparse
import http.client
import http.server
import json
import os
import re
import shutil
import socket
import socketserver
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

LOOPBACK = "127.0.0.1"
MANAGEMENT_KEY = "check-management-key"
CLIENT_KEY = "check-client-key"
PLUGINS_PATH = "/v8/management/plugins"
# An arm64 package is checked under emulation, where the gateway starts slowly.
START_WAIT_S = 180
SWITCH_WAIT_S = 15
POLL_S = 0.1

INCREMENTAL = "neutrino-incremental"
GUARD = "neutrino-schema-guard"
CONTINUED_PATH = f"/v0/management/plugins/{INCREMENTAL}/continued-requests"
VENDOR_HOST = "api.anthropic.com"
MODEL = "claude-opus-5-6"
GUARD_RULES = {"rules": [{"models": [MODEL], "pattern_depth_max": 2}]}
DEEP_PATTERN = "(((a)))"
TOOL_HEADERS = {
    "Content-Type": "application/json",
    "Anthropic-Version": "2023-06-01",
    "Anthropic-Beta": "claude-code-20250219",
    "User-Agent": "claude-cli/2.1.358 (external, cli)",
    "X-Claude-Code-Session-Id": "00000000-0000-4000-8000-000000000001",
}


class CheckedGateway:
    """One run of the gateway on a configuration of its own."""

    def __init__(self, *, program: Path, folder: Path, plugin_dir: Path):
        """
        Args:
            program: The gateway.
            folder: Where its configuration, its log and its temporary files go.
            plugin_dir: The folder of the plugins' libraries.
        """
        self._program = program
        self._plugin_dir = plugin_dir
        self._port = free_port()
        self._config_path = folder / "gateway.yaml"
        self._log_path = folder / "gateway.log"
        self._temporary = folder / "tmp"
        self._process: "subprocess.Popen | None" = None
        self._document = {
            "host": LOOPBACK,
            "port": self._port,
            "auth-dir": str(folder / "auth"),
            "api-keys": [CLIENT_KEY],
            "logging-to-file": False,
            "usage-statistics-enabled": True,
            "remote-management": {
                "allow-remote": False,
                "disable-control-panel": True,
                "secret-key": MANAGEMENT_KEY,
            },
        }

    def start(self, plugins: dict, *, environment: "dict | None" = None, **settings):
        """Start the gateway and wait until it lists its plugins.

        Args:
            plugins: Plugin id to its entry in the configuration.
            environment: Variables added to this process's.
            **settings: Further parts of the configuration.

        Raises:
            SystemExit: When it ends or does not answer in time.
        """
        self._document.update(settings)
        self._write(plugins)
        self._temporary.mkdir(exist_ok=True)
        temporary = {name: str(self._temporary) for name in ("TMPDIR", "TMP", "TEMP")}
        with self._log_path.open("wb") as log:
            self._process = subprocess.Popen(
                [str(self._program), "--config", str(self._config_path)],
                env={**os.environ, **temporary, **(environment or {})},
                cwd=self._config_path.parent,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
        deadline = time.monotonic() + START_WAIT_S
        while self._process.poll() is None and time.monotonic() < deadline:
            if self.ask(PLUGINS_PATH)[0] == 200:
                return
            time.sleep(POLL_S)
        raise SystemExit(f"the gateway did not start:\n{self.log()[-3000:]}")

    def wait_for_model(self) -> None:
        """Wait until the gateway serves the account's model.

        Raises:
            SystemExit: When it does not in time.
        """
        headers = {"Authorization": f"Bearer {CLIENT_KEY}"}
        deadline = time.monotonic() + START_WAIT_S
        while time.monotonic() < deadline:
            _status, body = self._request("GET", "/v1/models", headers=headers)
            if MODEL.encode() in body:
                return
            time.sleep(POLL_S)
        raise SystemExit(f"the gateway does not serve {MODEL}")

    def stop(self) -> None:
        """Stop the gateway."""
        if self._process is not None:
            self._process.terminate()
            self._process.wait(timeout=START_WAIT_S)
            self._process = None

    def switch(self, plugins: dict) -> None:
        """Write other plugins into the file the running gateway watches, and
        wait until it runs those alone.

        Args:
            plugins: Plugin id to its entry in the configuration.

        Raises:
            SystemExit: When it does not in time.
        """
        self._write(plugins)
        deadline = time.monotonic() + SWITCH_WAIT_S
        while set(self.running()) != set(plugins):
            if time.monotonic() > deadline:
                raise SystemExit(f"the gateway runs {self.running()} after a switch")
            time.sleep(POLL_S)

    def running(self) -> dict:
        """The plugins that run, each with its version."""
        _status, listed = self.ask(PLUGINS_PATH)
        return {
            entry["id"]: (entry.get("metadata") or {}).get("version", "")
            for entry in listed.get("plugins", [])
            if entry.get("effective_enabled") and not entry.get("fused")
        }

    def ask(self, path: str) -> tuple:
        """One read of the management API.

        Args:
            path: The address.

        Returns:
            The status, 0 when nothing answers, and the decoded body.
        """
        headers = {"Authorization": f"Bearer {MANAGEMENT_KEY}"}
        try:
            status, body = self._request("GET", path, headers=headers)
            return status, json.loads(body)
        except OSError:
            return 0, {}
        except ValueError:
            return status, {}

    def turn(self, messages: list, *, pattern: str = "a") -> tuple:
        """Send one turn as Claude Code does.

        Args:
            messages: The conversation.
            pattern: The pattern in the JSON schema of the one tool.

        Returns:
            The status and the answer's bytes.
        """
        schema = {"type": "object", "properties": {"a": {"pattern": pattern}}}
        body = {
            "model": MODEL,
            "max_tokens": 1000,
            "messages": messages,
            "system": [{"type": "text", "text": "A check."}],
            "tools": [{"name": "Bash", "description": "b", "input_schema": schema}],
            "stream": True,
        }
        headers = {"Authorization": f"Bearer {CLIENT_KEY}", **TOOL_HEADERS}
        return self._request("POST", "/v1/messages", json.dumps(body), headers)

    def log(self) -> str:
        """What the gateway printed."""
        return self._log_path.read_text(encoding="utf-8", errors="replace")

    def _request(self, method: str, path: str, body=None, headers=None) -> tuple:
        connection = http.client.HTTPConnection(LOOPBACK, self._port, timeout=60)
        try:
            connection.request(method, path, body, headers or {})
            response = connection.getresponse()
            return response.status, response.read()
        finally:
            connection.close()

    def _write(self, plugins: dict) -> None:
        """Write the configuration in place. JSON is YAML too."""
        document = dict(self._document)
        if plugins:
            document["plugins"] = {
                "enabled": True,
                "dir": str(self._plugin_dir),
                "configs": plugins,
            }
        with self._config_path.open("w", encoding="utf-8") as stream:
            json.dump(document, stream)


class StandInVendor(socketserver.ThreadingMixIn, http.server.HTTPServer):
    """A proxy that answers as the vendor and passes nothing on."""

    daemon_threads = True

    def __init__(self, certificate: Path):
        """
        Args:
            certificate: The certificate and the key of the vendor's host.
        """
        super().__init__((LOOPBACK, 0), StandInVendorHandler)
        self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.context.load_cert_chain(certificate)
        # Every request for an answer, in the order it came.
        self.requests: list = []
        threading.Thread(target=self.serve_forever, daemon=True).start()

    def threads(self) -> list:
        """The thread of each request since the last call, ``plain`` for none."""
        taken, self.requests = self.requests, []
        return [(body.get("thread") or {}).get("type", "plain") for body in taken]

    def handle_error(self, request, client_address) -> None:
        """A connection that ends in the middle is nothing to report."""


class StandInVendorHandler(http.server.BaseHTTPRequestHandler):
    """One connection of the gateway to the stand-in."""

    protocol_version = "HTTP/1.1"

    def log_message(self, *arguments) -> None:
        """Nothing is logged."""

    def do_CONNECT(self) -> None:
        """Take the place of the host asked for."""
        self.send_response(200)
        self.end_headers()
        self.connection = self.server.context.wrap_socket(
            self.connection, server_side=True
        )
        self.rfile = self.connection.makefile("rb")
        self.wfile = self.connection.makefile("wb", 0)
        self.close_connection = False

    def do_GET(self) -> None:
        """Answer every read with an empty object."""
        self._reply("application/json", b"{}")

    def do_POST(self) -> None:
        """Answer a turn with one short text."""
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if not self.path.split("?")[0].endswith("/v1/messages"):
            self._reply("application/json", b"{}")
            return
        self.server.requests.append(json.loads(raw))
        number = len(self.server.requests)
        message = {"id": f"msg_{time.monotonic_ns()}", "content": [], "model": MODEL}
        message.update({"type": "message", "role": "assistant", "usage": {}})
        text = {"type": "text_delta", "text": f"answer {number}"}
        events = (
            {"type": "message_start", "message": message},
            {
                "type": "content_block_start",
                "index": 0,
                "content_block": {"type": "text", "text": ""},
            },
            {"type": "content_block_delta", "index": 0, "delta": text},
            {"type": "content_block_stop", "index": 0},
            {
                "type": "message_delta",
                "delta": {"stop_reason": "end_turn"},
                "usage": {"input_tokens": 1, "output_tokens": 1},
            },
            {"type": "message_stop"},
        )
        answer = "".join(
            f"event: {event['type']}\ndata: {json.dumps(event)}\n\n" for event in events
        )
        self._reply("text/event-stream", answer.encode())

    def _reply(self, kind: str, body: bytes) -> None:
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> int:
    """Run one of the two checks.

    Returns:
        The process exit status.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("check", choices=("installed", "together"))
    parser.add_argument("--plugin-dir", type=Path, required=True)
    parser.add_argument(
        "--program",
        type=Path,
        help="the gateway to run; the pinned one without it for together",
    )
    parser.add_argument("--version", default="", help="the package's version")
    parser.add_argument("--id", action="append", default=[], help="a plugin's id")
    arguments = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        if arguments.check == "installed":
            check_installed(
                arguments.program,
                arguments.plugin_dir,
                arguments.id,
                arguments.version,
                Path(folder),
            )
        else:
            check_together(
                arguments.plugin_dir.resolve(), Path(folder), arguments.program
            )
    return 0


def free_port() -> int:
    """A port of the loopback nothing listens on now.

    Returns:
        The port.
    """
    with socket.socket() as held:
        held.bind((LOOPBACK, 0))
        return held.getsockname()[1]


def check_installed(
    program: Path, plugin_dir: Path, ids: list, version: str, folder: Path
) -> None:
    """The gateway of a package runs every plugin of the package.

    Args:
        program: The gateway.
        plugin_dir: The package's folder of plugins.
        ids: Every plugin's id.
        version: The package's version.
        folder: A folder for the run.

    Raises:
        SystemExit: When a plugin does not run, runs at another version, or
            the gateway wrote into the package's folder.
    """
    before = sorted(path.name for path in plugin_dir.iterdir())
    gateway = CheckedGateway(program=program, folder=folder, plugin_dir=plugin_dir)
    gateway.start(
        {id_: {"enabled": True, "priority": n} for n, id_ in enumerate(ids, 1)}
    )
    try:
        running = gateway.running()
    finally:
        gateway.stop()
    if running != dict.fromkeys(ids, version):
        raise SystemExit(
            f"the gateway runs {running or 'no plugin'}, not {ids} at {version}:\n"
            + "\n".join(plugin_lines(gateway.log()))
        )
    after = sorted(path.name for path in plugin_dir.iterdir())
    if after != before:
        raise SystemExit(f"the gateway changed {plugin_dir}: {before} to {after}")
    print(f"the gateway runs {', '.join(ids)} {version}")


def plugin_lines(log: str) -> list:
    """The lines of a gateway's log that are about its plugins' libraries.

    Args:
        log: The log.

    Returns:
        The lines.
    """
    return [line for line in log.splitlines() if "pluginhost:" in line]


def check_together(
    plugin_dir: Path, folder: Path, program: "Path | None" = None
) -> None:
    """Two plugins work in one gateway, and each without the other.

    Args:
        plugin_dir: The folder both libraries were built into.
        folder: A folder for the runs.
        program: The gateway; the pinned release, downloaded, without one.

    Raises:
        SystemExit: When one of them does not work as it should.
    """
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from shared import hub_assets

    if program is None:
        (program,) = hub_assets.stage_program(
            folder / "gateway", "cliproxyapi", "linux", go_machine()
        )
    authority, certificate = make_certificates(folder)
    vendor = StandInVendor(certificate)
    account = {
        "type": "claude",
        "email": "check@example.com",
        "access_token": "check-access-token",
        "refresh_token": "check-refresh-token",
        "expired": "2099-01-01T00:00:00Z",
        "last_refresh": "2026-01-01T00:00:00Z",
    }
    (folder / "auth").mkdir()
    (folder / "auth" / "claude-check.json").write_text(json.dumps(account))
    libraries = folder / "plugins"
    shutil.copytree(plugin_dir, libraries)
    gateway = CheckedGateway(program=program, folder=folder, plugin_dir=libraries)
    incremental = {INCREMENTAL: {"enabled": True, "priority": 100}}
    guard = {GUARD: {"enabled": True, "priority": 200, **GUARD_RULES}}
    after = {GUARD: {**guard[GUARD], "priority": 50}}
    run = {
        "environment": {"SSL_CERT_FILE": str(authority)},
        "proxy-url": f"http://{LOOPBACK}:{vendor.server_address[1]}",
    }

    gateway.start({**incremental, **guard}, **run)
    try:
        gateway.wait_for_model()
        both = (True, True)
        expect(gateway, vendor, "both, the guard first", *both)
        gateway.switch({**incremental, **after})
        expect(gateway, vendor, "both, the guard last", *both)
        gateway.switch(guard)
        expect(gateway, vendor, "the guard alone", False, True)
        gateway.switch(incremental)
        expect(gateway, vendor, "the incremental plugin alone", True, False)
        gateway.switch({})
        expect(gateway, vendor, "no plugin", False, False)
        print(f"memory of the gateway after the switches: {memory_mb(gateway)} MB")
    finally:
        gateway.stop()

    for plugins in ({}, incremental, {**incremental, **guard}):
        gateway.start(plugins, **run)
        gateway.wait_for_model()
        print(f"{len(plugins)} plugins: {memory_mb(gateway)} MB")
        gateway.stop()

    for broken, is_continued, is_refused in (
        (INCREMENTAL, False, True),
        (GUARD, True, False),
    ):
        library = libraries / f"{broken}.so"
        kept = library.read_bytes()
        for damage, held in (("cut off", kept[: len(kept) // 2]), ("no library", b"x")):
            library.write_bytes(held)
            gateway.start({**incremental, **guard}, **run)
            try:
                gateway.wait_for_model()
                expect(
                    gateway,
                    vendor,
                    f"{broken} broken, {damage}",
                    is_continued,
                    is_refused,
                )
                reasons = [
                    line
                    for line in plugin_lines(gateway.log())
                    if f"failed to load plugin {broken}" in line
                ]
                if not reasons:
                    raise SystemExit(f"the log has no reason for {broken}")
                print("  " + reasons[0][reasons[0].index("pluginhost:") :][:200])
            finally:
                gateway.stop()
        library.write_bytes(kept)


def expect(
    gateway: CheckedGateway,
    vendor: StandInVendor,
    name: str,
    is_continued: bool,
    is_refused: bool,
) -> None:
    """Two turns of one conversation and one turn with a schema the guard refuses.

    Args:
        gateway: The running gateway.
        vendor: The stand-in it reaches.
        name: The case, for the messages.
        is_continued: Whether the incremental plugin runs.
        is_refused: Whether the guard runs.

    Raises:
        SystemExit: When a turn went another way.
    """
    wanted = {INCREMENTAL: is_continued, GUARD: is_refused}
    running = gateway.running()
    if set(running) != {id_ for id_, is_on in wanted.items() if is_on}:
        raise SystemExit(f"{name}: the gateway runs {running}")
    question = {"role": "user", "content": [{"type": "text", "text": f"{name}?"}]}
    status, answer = gateway.turn([question])
    text = re.search(rb'"text": ?"(answer \d+)"', answer)
    if status != 200 or text is None:
        raise SystemExit(f"{name}: the first turn got {status} {answer[:300]}")
    said = {"type": "text", "text": text.group(1).decode()}
    status, answer = gateway.turn(
        [question, {"role": "assistant", "content": [said]}, question]
    )
    went = vendor.threads()
    if status != 200 or went != (
        ["create", "continue"] if is_continued else ["plain", "plain"]
    ):
        raise SystemExit(f"{name}: the turns went as {went}, {status} {answer[:300]}")
    status, listed = gateway.ask(CONTINUED_PATH)
    if status != (200 if is_continued else 404):
        raise SystemExit(f"{name}: {CONTINUED_PATH} answers {status} {listed}")
    status, answer = gateway.turn([question], pattern=DEEP_PATTERN)
    went = vendor.threads()
    if is_refused != (status == 400 and b"3 deep" in answer and not went):
        raise SystemExit(f"{name}: the deep pattern got {status}, sent {went}")
    print(f"{name}: as it should")


def memory_mb(gateway: CheckedGateway) -> int:
    """The memory the gateway holds now.

    Args:
        gateway: The running gateway.

    Returns:
        Its resident set in MB.
    """
    status = Path(f"/proc/{gateway._process.pid}/status").read_text()
    return int(re.search(r"VmRSS:\s+(\d+)", status).group(1)) // 1024


def go_machine() -> str:
    """This machine's name in the release's assets.

    Returns:
        ``amd64`` or ``arm64``.
    """
    return "arm64" if os.uname().machine == "aarch64" else "amd64"


def make_certificates(folder: Path) -> tuple:
    """A certificate authority of the check's own, and the vendor's host under it.

    Args:
        folder: Where the files go.

    Returns:
        The authority's certificate, and the file with the host's certificate
        and key.
    """
    key_type = ("-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes")
    names = {name: folder / name for name in ("ca.pem", "ca.key", "host.pem", "k", "c")}
    extension = folder / "names"
    extension.write_text(f"subjectAltName=DNS:{VENDOR_HOST}")
    for command in (
        ("req", "-x509", *key_type, "-subj", "/CN=check", "-days", "2")
        + ("-keyout", names["ca.key"], "-out", names["ca.pem"]),
        ("req", *key_type, "-subj", f"/CN={VENDOR_HOST}")
        + ("-keyout", names["k"], "-out", names["c"]),
        ("x509", "-req", "-in", names["c"], "-CA", names["ca.pem"], "-days", "2")
        + ("-CAkey", names["ca.key"], "-CAcreateserial", "-extfile", extension)
        + ("-out", names["host.pem"]),
    ):
        subprocess.run(["openssl", *map(str, command)], check=True, capture_output=True)
    with names["host.pem"].open("a") as held:
        held.write(names["k"].read_text())
    return names["ca.pem"], names["host.pem"]


if __name__ == "__main__":
    sys.exit(main())
