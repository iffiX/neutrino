"""The account rows of a module tab at a phone's width: every part stays inside its row.

What these pin: the SSH server's host key fingerprint, one word of mono
text, wraps anywhere inside the row and shrinks with it.
"""

from pathlib import Path

FRONTEND_SRC_DIR = Path(__file__).resolve().parents[2] / "frontend/src"


def rule(selector: str) -> str:
    """The body of one rule of the instances panel's stylesheet."""
    path = FRONTEND_SRC_DIR / "components/instances_panel.css"
    style = " ".join(path.read_text(encoding="utf-8").split())
    return style.split(f"{selector} {{", 1)[1].split("}", 1)[0]


def panel_source() -> str:
    path = FRONTEND_SRC_DIR / "components/instances_panel.tsx"
    return " ".join(path.read_text(encoding="utf-8").split())


def test_the_host_key_wraps_inside_its_row():
    """A 50-character fingerprint ran past the row's frame on a phone."""
    host_key = rule(".instances_row_host_key")

    assert "overflow-wrap: anywhere;" in host_key
    assert "min-width: 0;" in host_key
    assert "max-width: 100%;" in host_key
    assert (
        '<span className="field_hint mono instances_row_host_key"> '
        '{t("ui.ssh_server.host_key", {'
    ) in panel_source()
