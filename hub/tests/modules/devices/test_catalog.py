"""What the catalog reads of each module: the capability chip's words.

A module of one component is a command line where a launcher puts its
command on ``PATH``, and a network app where it publishes a ``web`` or a
``port`` entry; a module of several components gives what its components
name.
"""

import pytest

from neutrino_hub.modules.devices.catalog import module_capabilities
from neutrino_hub.modules.devices.manifests import load_module_manifests

# Every shipped module of one component and the capabilities the hub reads
# of it, in the chip's order.
SHIPPED_CAPABILITIES = {
    "terminal": [],
    "ssh_server": [],
    "remote_desktop": [],
    "samba": [],
    "podman": [],
    "gitea": ["network_app"],
    "ollama": ["network_app"],
    "comfyui": ["network_app"],
    "code_server": ["network_app"],
    "cloudcli": ["network_app"],
    "codeg": ["network_app"],
    "dsh": ["network_app"],
    "siyuan": ["network_app"],
    "hermes_webui": ["network_app"],
    "ayakaleaf": ["network_app"],
    "astrbot": ["network_app"],
    "codebuddy_code": ["cli", "network_app"],
    "kimi_code": ["cli", "network_app"],
    "claude_code": ["cli"],
    "codex": ["cli"],
    "opencode": ["cli"],
    "grok_build": ["cli"],
    "minimax_code": ["cli"],
    "qoder_cli": ["cli"],
    "copilot_cli": ["cli"],
    "gemini_cli": ["cli"],
    "pi": ["cli"],
    "agy": ["cli"],
}


@pytest.mark.parametrize("module, capabilities", sorted(SHIPPED_CAPABILITIES.items()))
def test_each_shipped_module_reads_its_capabilities(module, capabilities):
    manifest = load_module_manifests()[module]

    assert module_capabilities(module, manifest, None) == capabilities


@pytest.mark.parametrize("module", ["vscode", "vs_codium"])
def test_vs_code_and_vscodium_read_a_page_and_a_desktop(module):
    manifest = load_module_manifests()[module]

    assert module_capabilities(module, manifest, None) == ["network_app", "desktop"]


def test_a_module_the_table_does_not_hold_reads_none():
    assert module_capabilities("unknown", {}, None) == []


def test_a_module_of_several_components_reads_its_components():
    manifest = {
        "components": {
            "desktop": {"title": {}, "capabilities": ["desktop"]},
            "web": {"title": {}, "capabilities": ["network_app", "cli"]},
        }
    }

    assert module_capabilities("codex", manifest, None) == [
        "cli",
        "network_app",
        "desktop",
    ]
