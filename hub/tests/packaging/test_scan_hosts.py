"""The outbound host scan: which hosts a file names, which it leaves out, and
that the tree passes against its list."""

import importlib.util
import json
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "packaging" / "ci" / "scan_hosts.py"


@pytest.fixture(scope="module")
def script():
    spec = importlib.util.spec_from_file_location("ci_scan_hosts", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_a_url_and_a_quoted_host_are_named(script):
    text = 'URL = "https://API.vendor.com/v1"\nHOST = "mirror.vendor.cn"\nws://relay.vendor.net:443'

    assert script.hosts_in(text) == {
        "api.vendor.com",
        "mirror.vendor.cn",
        "relay.vendor.net",
    }


@pytest.mark.parametrize(
    "text",
    [
        "http://127.0.0.1:8080",
        "http://192.168.1.10/",
        "http://10.0.0.5",
        "https://hub.example/x",
        "https://a.example.com",
        "http://localhost:3000",
        "https://share.invalid",
        "http://[::1]:80",
        "tcp://box:22",
        '"install.sh"',
    ],
)
def test_a_private_reserved_or_one_label_host_is_left_out(script, text):
    assert script.hosts_in(text) == set()


def test_privacy_md_names_its_links_and_code_spans(script):
    text = "Read [models.dev](https://models.dev) and `www.gstatic.com/generate_204`, `install.sh`."

    assert script.privacy_hosts(text) == {"models.dev", "www.gstatic.com"}


def test_every_listed_host_names_a_row(script):
    allowed = json.loads(script.HOSTS_ALLOWED_PATH.read_text(encoding="utf-8"))

    assert set(allowed.values()) <= set(script.HOSTS_ROWS)
