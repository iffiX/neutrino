"""The chat models the report carries, read from a stand-in of Ollama's API.

What these pin: each model with its Modelfile's ``num_ctx``, else the
module's setting, and its trained length; an embedding model left out and a
model naming no capabilities kept; ``/api/show`` asked once per digest; the
list asked again only once a manifest changed, the last read failed or the
list is old; the last list while a read fails; None before the first; and a
report that waits for a slow read no longer than it is told to. Both reads of
the module go straight to loopback whatever proxy the system names, and a
refusal or an answer that is no HTTP is an ``OSError``.
"""

import http.server
import socket
import threading
import time
import urllib.request

import pytest

from neutrino_agent.modules.ollama.model_list import (
    OllamaModelList,
    api_answer,
    shown_model,
)
from neutrino_agent.modules.ollama.runner import server_version

SHOWN = {
    "qwen2.5:7b": {
        "capabilities": ["completion", "tools"],
        "parameters": 'stop "<|im_end|>"\nnum_ctx                        8192',
        "model_info": {
            "general.architecture": "qwen2",
            "qwen2.context_length": 32768,
        },
    },
    "smollm2:135m": {
        "capabilities": ["completion"],
        "model_info": {"general.architecture": "llama", "llama.context_length": 8192},
    },
    "all-minilm:latest": {"capabilities": ["embedding"], "model_info": {}},
    "old:1b": {"model_info": None},
}


class FakeOllama:
    """Ollama's two routes, every ask recorded."""

    def __init__(self, models):
        self.models = dict(models)
        self.asks: list = []
        self.failure = None

    def __call__(self, port, path, body=None):
        self.asks.append((port, path, (body or {}).get("model", "")))
        if self.failure is not None:
            raise self.failure
        if path == "/api/tags":
            return {
                "models": [
                    {"name": name, "digest": digest}
                    for name, digest in self.models.items()
                ]
            }
        return SHOWN[body["model"]]

    def asked(self, path):
        return [model for _, asked, model in self.asks if asked == path]


def _list(tmp_path, server, clock=None, **overrides):
    return OllamaModelList(
        manifests_dir=str(tmp_path / "manifests"),
        log=lambda line: None,
        call=server,
        clock=clock if clock is not None else lambda: 0.0,
        **{"wait_s": 5.0, **overrides},
    )


def _pull(tmp_path, name, text="1"):
    path = tmp_path / "manifests" / "library" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def test_the_chat_models_are_listed_with_their_two_lengths(tmp_path):
    server = FakeOllama({name: f"sha-{name}" for name in SHOWN})

    assert _list(tmp_path, server).models(11436, 65536) == [
        {
            "name": "old:1b",
            "setting_context_length": 65536,
            "trained_context_length": 0,
        },
        {
            "name": "qwen2.5:7b",
            "setting_context_length": 8192,
            "trained_context_length": 32768,
        },
        {
            "name": "smollm2:135m",
            "setting_context_length": 65536,
            "trained_context_length": 8192,
        },
    ]
    assert {port for port, _, _ in server.asks} == {11436}


def test_the_list_is_read_again_only_once_a_manifest_changed_or_it_is_old(tmp_path):
    now = {"at": 0.0}
    server = FakeOllama({"smollm2:135m": "a"})
    models = _list(tmp_path, server, clock=lambda: now["at"])

    for _ in range(3):
        models.models(11434, 65536)
    assert len(server.asked("/api/tags")) == 1
    # Another setting changes the answer with no read.
    assert models.models(11434, 4096)[0]["setting_context_length"] == 4096

    server.models["qwen2.5:7b"] = "b"
    _pull(tmp_path, "qwen2.5")
    found = models.models(11434, 65536)
    assert [model["name"] for model in found] == ["qwen2.5:7b", "smollm2:135m"]
    assert server.asked("/api/show") == ["smollm2:135m", "qwen2.5:7b"]

    now["at"] = 601.0
    models.models(11434, 65536)
    assert len(server.asked("/api/tags")) == 3
    assert len(server.asked("/api/show")) == 2


def test_a_failed_read_repeats_the_last_list_and_is_tried_at_the_next_report(tmp_path):
    server = FakeOllama({"smollm2:135m": "a"})
    models = _list(tmp_path, server)
    server.failure = OSError("no answer")
    assert models.models(11434, 65536) is None

    server.failure = None
    held = models.models(11434, 65536)
    assert [model["name"] for model in held] == ["smollm2:135m"]

    server.failure = ValueError("no object")
    _pull(tmp_path, "qwen2.5")
    assert models.models(11434, 65536) == held
    server.failure = None
    server.models = {}
    assert models.models(11434, 65536) == []


def test_a_slow_read_does_not_hold_up_the_report(tmp_path):
    gate = threading.Event()
    server = FakeOllama({"smollm2:135m": "a"})

    def slow(port, path, body=None):
        gate.wait(10)
        return server(port, path, body)

    models = _list(tmp_path, slow, wait_s=0.01)
    started = time.monotonic()
    assert models.models(11434, 65536) is None
    assert models.models(11434, 65536) is None
    assert time.monotonic() - started < 5
    gate.set()
    deadline = time.monotonic() + 5
    while models.models(11434, 65536) is None and time.monotonic() < deadline:
        time.sleep(0.01)
    assert len(models.models(11434, 65536)) == 1
    assert len(server.asked("/api/tags")) == 1


def test_a_length_that_is_no_number_counts_as_none():
    shown = shown_model({"parameters": "num_ctx many", "model_info": {"x": 1}})
    assert shown == {
        "is_chat": True,
        "modelfile_context_length": 0,
        "trained_context_length": 0,
    }


# --- the reads on loopback ---


@pytest.fixture
def serve():
    """Starts a server on loopback that answers every request the same; gives its port and the paths asked."""
    servers = []

    def start(status: int, body: bytes):
        asked = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                asked.append(self.path)
                self.send_response(status)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *arguments):
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        servers.append(server)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        return server.server_address[1], asked

    yield start
    for server in servers:
        server.shutdown()
        server.server_close()


@pytest.mark.parametrize("source", ["environment", "system"])
def test_no_read_goes_to_a_proxy(serve, monkeypatch, source):
    ollama, asked = serve(200, b'{"models": [], "version": "0.40.21"}')
    proxy, proxied = serve(503, b"")
    address = f"http://127.0.0.1:{proxy}"
    for name in ("http_proxy", "no_proxy", "NO_PROXY"):
        monkeypatch.delenv(name, raising=False)
    # A default opener made by another test keeps the proxies it saw.
    monkeypatch.setattr(urllib.request, "_opener", None)
    if source == "environment":
        monkeypatch.setenv("http_proxy", address)
    else:
        monkeypatch.setattr(urllib.request, "getproxies", lambda: {"http": address})
        monkeypatch.setattr(urllib.request, "proxy_bypass", lambda *given: False)

    assert api_answer(ollama, "/api/tags")["models"] == []
    assert server_version(ollama) == "0.40.21"

    assert (asked, proxied) == (["/api/tags", "/api/version"], [])


def test_a_refusal_is_an_error_and_names_no_version(serve):
    port, _asked = serve(404, b"{}")

    with pytest.raises(OSError):
        api_answer(port, "/api/tags")
    assert server_version(port) is None


def test_a_program_that_speaks_no_http_is_an_error_and_names_no_version():
    with socket.create_server(("127.0.0.1", 0)) as listener:

        def answer():
            for _ in range(2):
                connection, _address = listener.accept()
                with connection:
                    connection.recv(4096)
                    connection.sendall(b"SSH-2.0-other\r\n")

        threading.Thread(target=answer, daemon=True).start()
        port = listener.getsockname()[1]

        with pytest.raises(OSError):
            api_answer(port, "/api/tags")
        assert server_version(port) is None
