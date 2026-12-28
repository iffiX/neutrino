"""The transport's directories as its applier makes them.

What this pins: the key directory is the transport's own, mode 0700, and
the configuration root above it lets the account pass, mode 0711, since the
account reaches its key through it.
"""

import json
import stat

from neutrino_hub.modules.transport import ops


def test_the_key_directory_is_private_under_a_root_the_account_passes(
    tmp_path, monkeypatch
):
    root = tmp_path / "hub"
    root.mkdir(mode=0o700)
    monkeypatch.setattr(ops, "TRANSPORT_KEY_DIR", root / "transport")
    monkeypatch.setattr(ops, "is_linux", lambda: True)
    monkeypatch.setattr(ops, "has_account", lambda: False)

    assert ops.ensure_key_dir() is True
    assert ops.ensure_key_dir() is False

    assert stat.S_IMODE((root / "transport").stat().st_mode) == 0o700
    assert stat.S_IMODE(root.stat().st_mode) == 0o711


def _key_dir(tmp_path, monkeypatch):
    root = tmp_path / "hub"
    root.mkdir(mode=0o700)
    monkeypatch.setattr(ops, "TRANSPORT_KEY_DIR", root / "transport")
    monkeypatch.setattr(ops, "is_linux", lambda: True)
    monkeypatch.setattr(ops, "has_account", lambda: False)
    monkeypatch.setattr(ops, "unseal_bytes", lambda sealed, aad: b"restored key")
    ops.ensure_key_dir()
    return root / "transport"


def _outside_file(tmp_path):
    outside = tmp_path / "outside"
    outside.write_bytes(b"not the key")
    outside.chmod(0o640)
    return outside


def test_restoring_the_static_key_replaces_a_link_and_leaves_its_target(
    tmp_path, monkeypatch
):
    key_dir = _key_dir(tmp_path, monkeypatch)
    outside = _outside_file(tmp_path)
    (key_dir / "static_key").symlink_to(outside)

    ops.restore_private_key(json.dumps({"sealed": "record"}).encode("utf-8"))

    key = key_dir / "static_key"
    assert not key.is_symlink()
    assert key.read_bytes() == b"restored key"
    assert stat.S_IMODE(key.stat().st_mode) == 0o600
    assert outside.read_bytes() == b"not the key"
    assert stat.S_IMODE(outside.stat().st_mode) == 0o640


def test_restoring_the_dtls_key_hands_over_no_linked_certificate(tmp_path, monkeypatch):
    key_dir = _key_dir(tmp_path, monkeypatch)
    outside = _outside_file(tmp_path)
    (key_dir / "dtls_key.pem").symlink_to(outside)
    (key_dir / "dtls_certificate.pem").symlink_to(outside)
    (key_dir / "dtls_fingerprint").write_text("AB")

    ops.restore_dtls_key(json.dumps({"sealed": "record"}).encode("utf-8"))

    assert (key_dir / "dtls_key.pem").read_bytes() == b"restored key"
    assert (key_dir / "dtls_certificate.pem").is_symlink()
    assert outside.read_bytes() == b"not the key"
    assert stat.S_IMODE(outside.stat().st_mode) == 0o640
    assert stat.S_IMODE((key_dir / "dtls_fingerprint").stat().st_mode) == 0o644
