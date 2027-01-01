"""The description table: one frozen row per module, read by name and by kind.

What these pin: the rows come in the order the machine page lists them,
every row's kind is one of the six and its kind chip the one
module_install.md names for the module; the account-layer rows are the
twenty-three the shared router, the accounts form and the state composition
are driven by, each with the fields it seals; the programs run as an
account are ten of them and the command line programs twelve, sealing
nothing; the modules with a launcher are the command line programs,
CodeBuddy Code and Kimi Code; a row's file and panel are named after the
module unless the table says otherwise; the modules that use the AI
gateway are the rows that say so; and a name the table does not hold is a
``KeyError``.
"""

import dataclasses

import pytest

from neutrino_hub.modules.devices import module_table
from neutrino_hub.modules.devices.constants import (
    DEVICE_KIND_ACCOUNT_SERVICE,
    DEVICE_KIND_PROGRAM,
    DEVICE_KIND_SYSTEM_SERVICE,
    DEVICE_MODULE_KIND_ACCOUNT_PROGRAM,
    DEVICE_MODULE_KIND_AGENT,
    DEVICE_MODULE_KIND_COMMAND_LINE_PROGRAM,
    DEVICE_MODULE_KIND_CONTAINER,
    DEVICE_MODULE_KIND_SERVICE_ACCOUNT,
    DEVICE_MODULE_KIND_SYSTEM_PACKAGE,
    DEVICE_MODULE_KINDS,
    DEVICE_MODULE_PANEL_INSTANCES,
)
from neutrino_hub.modules.devices.manifests import load_module_manifests
from neutrino_hub.modules.devices.module_table import (
    DEVICE_MODULE_ROWS,
    SEALED_KIND_SSH_KEY,
    SEALED_KIND_TOKEN,
    account_layer_names,
    account_layer_rows,
    account_program_names,
    account_program_rows,
    command_line_program_names,
    launcher_program_names,
    module_row,
    rows_of_kind,
)


def test_the_rows_come_in_the_order_every_list_of_modules_shows():
    assert [row.name for row in DEVICE_MODULE_ROWS] == [
        "terminal",
        "ssh_server",
        "remote_desktop",
        "samba",
        "gitea",
        "ollama",
        "comfyui",
        "vscode",
        "vs_codium",
        "code_server",
        "cloudcli",
        "codeg",
        "dsh",
        "codebuddy_code",
        "kimi_code",
        "claude_code",
        "codex",
        "opencode",
        "grok_build",
        "minimax_code",
        "qoder_cli",
        "copilot_cli",
        "gemini_cli",
        "pi",
        "agy",
        "grok_build_desktop",
        "zcode",
        "openidea",
        "siyuan",
        "podman",
        "hermes_webui",
        "ayakaleaf",
        "astrbot",
    ]


def test_every_shipped_manifest_has_a_row_and_every_row_a_manifest():
    assert {row.name for row in DEVICE_MODULE_ROWS} == set(load_module_manifests())


def test_every_row_is_one_of_the_six_kinds():
    kinds = {row.name: row.kind for row in DEVICE_MODULE_ROWS}

    assert set(kinds.values()) <= set(DEVICE_MODULE_KINDS)
    assert kinds == {
        "samba": DEVICE_MODULE_KIND_SYSTEM_PACKAGE,
        "terminal": DEVICE_MODULE_KIND_AGENT,
        "ssh_server": DEVICE_MODULE_KIND_AGENT,
        "remote_desktop": DEVICE_MODULE_KIND_AGENT,
        "gitea": DEVICE_MODULE_KIND_SERVICE_ACCOUNT,
        "ollama": DEVICE_MODULE_KIND_SERVICE_ACCOUNT,
        "comfyui": DEVICE_MODULE_KIND_SERVICE_ACCOUNT,
        "vscode": DEVICE_MODULE_KIND_ACCOUNT_PROGRAM,
        "vs_codium": DEVICE_MODULE_KIND_ACCOUNT_PROGRAM,
        "code_server": DEVICE_MODULE_KIND_ACCOUNT_PROGRAM,
        "cloudcli": DEVICE_MODULE_KIND_ACCOUNT_PROGRAM,
        "codeg": DEVICE_MODULE_KIND_ACCOUNT_PROGRAM,
        "dsh": DEVICE_MODULE_KIND_ACCOUNT_PROGRAM,
        "codebuddy_code": DEVICE_MODULE_KIND_ACCOUNT_PROGRAM,
        "kimi_code": DEVICE_MODULE_KIND_ACCOUNT_PROGRAM,
        "claude_code": DEVICE_MODULE_KIND_COMMAND_LINE_PROGRAM,
        "codex": DEVICE_MODULE_KIND_COMMAND_LINE_PROGRAM,
        "opencode": DEVICE_MODULE_KIND_COMMAND_LINE_PROGRAM,
        "grok_build": DEVICE_MODULE_KIND_COMMAND_LINE_PROGRAM,
        "minimax_code": DEVICE_MODULE_KIND_COMMAND_LINE_PROGRAM,
        "qoder_cli": DEVICE_MODULE_KIND_COMMAND_LINE_PROGRAM,
        "copilot_cli": DEVICE_MODULE_KIND_COMMAND_LINE_PROGRAM,
        "gemini_cli": DEVICE_MODULE_KIND_COMMAND_LINE_PROGRAM,
        "pi": DEVICE_MODULE_KIND_COMMAND_LINE_PROGRAM,
        "agy": DEVICE_MODULE_KIND_COMMAND_LINE_PROGRAM,
        "grok_build_desktop": DEVICE_MODULE_KIND_COMMAND_LINE_PROGRAM,
        "zcode": DEVICE_MODULE_KIND_COMMAND_LINE_PROGRAM,
        "openidea": DEVICE_MODULE_KIND_ACCOUNT_PROGRAM,
        "siyuan": DEVICE_MODULE_KIND_ACCOUNT_PROGRAM,
        "podman": DEVICE_MODULE_KIND_SYSTEM_PACKAGE,
        "hermes_webui": DEVICE_MODULE_KIND_CONTAINER,
        "ayakaleaf": DEVICE_MODULE_KIND_CONTAINER,
        "astrbot": DEVICE_MODULE_KIND_CONTAINER,
    }


def test_every_row_names_the_kind_chip_of_its_module():
    assert {row.name: row.kind_chip for row in DEVICE_MODULE_ROWS} == {
        "terminal": DEVICE_KIND_ACCOUNT_SERVICE,
        "ssh_server": DEVICE_KIND_ACCOUNT_SERVICE,
        "remote_desktop": DEVICE_KIND_SYSTEM_SERVICE,
        "samba": DEVICE_KIND_SYSTEM_SERVICE,
        "gitea": DEVICE_KIND_SYSTEM_SERVICE,
        "ollama": DEVICE_KIND_SYSTEM_SERVICE,
        "comfyui": DEVICE_KIND_SYSTEM_SERVICE,
        "vscode": DEVICE_KIND_ACCOUNT_SERVICE,
        "vs_codium": DEVICE_KIND_ACCOUNT_SERVICE,
        "code_server": DEVICE_KIND_ACCOUNT_SERVICE,
        "cloudcli": DEVICE_KIND_ACCOUNT_SERVICE,
        "codeg": DEVICE_KIND_ACCOUNT_SERVICE,
        "dsh": DEVICE_KIND_ACCOUNT_SERVICE,
        "codebuddy_code": DEVICE_KIND_ACCOUNT_SERVICE,
        "kimi_code": DEVICE_KIND_ACCOUNT_SERVICE,
        "claude_code": DEVICE_KIND_PROGRAM,
        "codex": DEVICE_KIND_PROGRAM,
        "opencode": DEVICE_KIND_PROGRAM,
        "grok_build": DEVICE_KIND_PROGRAM,
        "minimax_code": DEVICE_KIND_PROGRAM,
        "qoder_cli": DEVICE_KIND_PROGRAM,
        "copilot_cli": DEVICE_KIND_PROGRAM,
        "gemini_cli": DEVICE_KIND_PROGRAM,
        "pi": DEVICE_KIND_PROGRAM,
        "agy": DEVICE_KIND_PROGRAM,
        "grok_build_desktop": DEVICE_KIND_PROGRAM,
        "zcode": DEVICE_KIND_PROGRAM,
        "openidea": DEVICE_KIND_ACCOUNT_SERVICE,
        "siyuan": DEVICE_KIND_ACCOUNT_SERVICE,
        "podman": DEVICE_KIND_SYSTEM_SERVICE,
        "hermes_webui": DEVICE_KIND_SYSTEM_SERVICE,
        "ayakaleaf": DEVICE_KIND_SYSTEM_SERVICE,
        "astrbot": DEVICE_KIND_SYSTEM_SERVICE,
    }


def test_the_account_layer_is_its_rows_in_table_order():
    assert account_layer_names() == (
        "terminal",
        "ssh_server",
        "samba",
        "vscode",
        "vs_codium",
        "code_server",
        "cloudcli",
        "codeg",
        "dsh",
        "codebuddy_code",
        "kimi_code",
        "claude_code",
        "codex",
        "opencode",
        "grok_build",
        "minimax_code",
        "qoder_cli",
        "copilot_cli",
        "gemini_cli",
        "pi",
        "agy",
        "openidea",
        "siyuan",
    )
    assert command_line_program_names() == (
        "claude_code",
        "codex",
        "opencode",
        "grok_build",
        "minimax_code",
        "qoder_cli",
        "copilot_cli",
        "gemini_cli",
        "pi",
        "agy",
        "grok_build_desktop",
        "zcode",
    )
    assert launcher_program_names() == (
        "codebuddy_code",
        "kimi_code",
        *command_line_program_names()[:-2],
    )
    assert [row.name for row in account_layer_rows()] == list(account_layer_names())
    assert account_program_names() == (
        "vscode",
        "vs_codium",
        "code_server",
        "cloudcli",
        "codeg",
        "dsh",
        "codebuddy_code",
        "kimi_code",
        "openidea",
        "siyuan",
    )
    assert [row.name for row in account_program_rows()] == list(account_program_names())
    assert rows_of_kind(DEVICE_MODULE_KIND_AGENT) == (
        module_row("terminal"),
        module_row("ssh_server"),
        module_row("remote_desktop"),
    )


def test_each_account_layer_row_seals_its_own_fields():
    """The file share its password, VS Code its token, code-server its
    secret, CloudCLI its password and its secret, Codeg, DeepSeek Harness,
    CodeBuddy Code and Kimi Code their secret, SiYuan its secret and its access code, the SSH server the
    account's private key; the terminal seals nothing."""
    sealed = {
        row.name: [(field.key, field.opened_key) for field in row.sealed_fields]
        for row in account_layer_rows()
    }

    assert sealed == {
        "samba": [("password_sealed", "password")],
        "terminal": [],
        "ssh_server": [("private_key_sealed", "authorized_key")],
        "vscode": [("token_sealed", "token")],
        "vs_codium": [("secret_sealed", "secret")],
        "code_server": [("secret_sealed", "secret")],
        "cloudcli": [
            ("web_password_sealed", "web_password"),
            ("token_secret_sealed", "token_secret"),
        ],
        "codeg": [("secret_sealed", "secret")],
        "dsh": [("secret_sealed", "secret")],
        "codebuddy_code": [("secret_sealed", "secret")],
        "kimi_code": [("secret_sealed", "secret")],
        "claude_code": [],
        "codex": [],
        "opencode": [],
        "grok_build": [],
        "minimax_code": [],
        "qoder_cli": [],
        "copilot_cli": [],
        "gemini_cli": [],
        "pi": [],
        "agy": [],
        "openidea": [("secret_sealed", "secret")],
        "siyuan": [
            ("secret_sealed", "secret"),
            ("access_code_sealed", "access_code"),
        ],
    }
    assert module_row("siyuan").sealed_field("access_code_sealed").aad == (
        b"device_siyuan:access_code"
    )
    assert module_row("ssh_server").sealed_fields[0].kind == SEALED_KIND_SSH_KEY
    assert module_row("samba").sealed_fields[0].kind == SEALED_KIND_TOKEN
    assert module_row("samba").sealed_fields[0].secret_bytes == 24
    assert module_row("vscode").sealed_field("token_sealed").aad == (
        b"device_vscode:token"
    )
    assert module_row("cloudcli").sealed_field("token_secret_sealed").secret_bytes == 32
    assert module_row("dsh").sealed_field("secret_sealed").aad == b"device_dsh:secret"
    assert module_row("dsh").sealed_field("secret_sealed").secret_bytes == 32
    assert module_row("codebuddy_code").sealed_field("secret_sealed").aad == (
        b"device_codebuddy_code:secret"
    )
    assert module_row("kimi_code").sealed_field("secret_sealed").aad == (
        b"device_kimi_code:secret"
    )
    assert module_row("kimi_code").sealed_field("secret_sealed").secret_bytes == 32
    assert all(
        not row.sealed_fields
        for row in DEVICE_MODULE_ROWS
        if row.kind != DEVICE_MODULE_KIND_CONTAINER
        and not row.is_account_layer
        and row.name != "comfyui"
        and not row.is_engine
    )


def test_hermes_webui_seals_its_secret_and_its_password_and_mints_its_token():
    row = module_row("hermes_webui")

    assert [(field.key, field.opened_key) for field in row.sealed_fields] == [
        ("secret_sealed", "secret"),
        ("password_sealed", "password"),
    ]
    assert row.sealed_field("secret_sealed").aad == b"device_hermes_webui:secret"
    assert (row.token_field, row.is_token_minted) == ("secret_sealed", True)
    assert row.is_gateway_used is True
    assert row.has_forwarder is True
    assert module_table.gateway_module_names() == (
        "dsh",
        "siyuan",
        "hermes_webui",
        "ayakaleaf",
        "astrbot",
    )
    assert module_table.gateway_container_names() == (
        "hermes_webui",
        "ayakaleaf",
        "astrbot",
    )
    assert module_table.gateway_instance_names() == ("dsh", "siyuan")


def test_ayakaleaf_seals_four_secrets_and_mints_its_token():
    row = module_row("ayakaleaf")

    assert [(field.key, field.opened_key) for field in row.sealed_fields] == [
        ("secret_sealed", "secret"),
        ("password_sealed", "password"),
        ("session_secret_sealed", "session_secret"),
        ("invite_secret_sealed", "invite_secret"),
    ]
    assert row.sealed_field("invite_secret_sealed").aad == (
        b"device_ayakaleaf:invite_secret"
    )
    assert all(field.secret_bytes == 32 for field in row.sealed_fields)
    assert (row.token_field, row.is_token_minted) == ("secret_sealed", True)
    assert (row.is_gateway_used, row.has_forwarder) == (True, True)


def test_astrbot_seals_its_secret_and_its_password_and_mints_its_token():
    row = module_row("astrbot")

    assert [(field.key, field.opened_key) for field in row.sealed_fields] == [
        ("secret_sealed", "secret"),
        ("password_sealed", "password"),
    ]
    assert row.sealed_field("password_sealed").aad == b"device_astrbot:password"
    assert all(field.secret_bytes == 32 for field in row.sealed_fields)
    assert (row.token_field, row.is_token_minted) == ("secret_sealed", True)
    assert (row.is_gateway_used, row.has_forwarder) == (True, True)


def test_comfyui_seals_its_secret_and_mints_its_token_with_no_gateway():
    row = module_row("comfyui")

    assert [(field.key, field.opened_key) for field in row.sealed_fields] == [
        ("secret_sealed", "secret"),
    ]
    assert row.sealed_field("secret_sealed").aad == b"device_comfyui:secret"
    assert row.sealed_field("secret_sealed").secret_bytes == 32
    assert (row.token_field, row.is_token_minted) == ("secret_sealed", True)
    assert (row.is_gateway_used, row.has_forwarder) == (False, True)
    assert "comfyui" not in module_table.gateway_module_names()


def test_each_program_run_as_an_account_names_its_token_its_login_and_its_forwarder():
    rows = {row.name: row for row in account_program_rows()}

    assert {
        name: (row.token_field, row.is_token_minted) for name, row in rows.items()
    } == {
        "vscode": ("token_sealed", False),
        "vs_codium": ("secret_sealed", True),
        "code_server": ("secret_sealed", True),
        "cloudcli": ("token_secret_sealed", True),
        "codeg": ("secret_sealed", True),
        "dsh": ("secret_sealed", True),
        "codebuddy_code": ("secret_sealed", True),
        "kimi_code": ("secret_sealed", True),
        "openidea": ("secret_sealed", True),
        "siyuan": ("secret_sealed", True),
    }
    assert {name: row.is_login_named for name, row in rows.items()} == {
        "vscode": True,
        "vs_codium": True,
        "code_server": False,
        "cloudcli": True,
        "codeg": True,
        "dsh": True,
        "codebuddy_code": True,
        "kimi_code": True,
        "openidea": True,
        "siyuan": True,
    }
    assert {name: row.has_forwarder for name, row in rows.items()} == {
        "vscode": False,
        "vs_codium": True,
        "code_server": True,
        "cloudcli": True,
        "codeg": True,
        "dsh": True,
        "codebuddy_code": True,
        "kimi_code": True,
        "openidea": True,
        "siyuan": True,
    }
    assert rows["vscode"].config_head == (("address", ""),)
    assert rows["codeg"].config_head == ()
    assert rows["dsh"].config_head == ()
    assert rows["dsh"].is_gateway_used is True
    assert rows["codebuddy_code"].is_gateway_used is False
    assert rows["kimi_code"].is_gateway_used is False
    assert {name for name, row in rows.items() if row.has_launcher} == {
        "codebuddy_code",
        "kimi_code",
    }


def test_each_row_names_its_published_entry():
    published = {
        row.name: (row.description_code, row.entry_title) for row in DEVICE_MODULE_ROWS
    }

    assert published == {
        "samba": ("samba_module", ""),
        "terminal": ("", ""),
        "ssh_server": ("ssh_server_module", "SSH"),
        "remote_desktop": ("", ""),
        "gitea": ("gitea_module", "Gitea"),
        "ollama": ("", ""),
        "comfyui": ("comfyui_module", "ComfyUI"),
        "vscode": ("vscode_module", "VS Code ({account})"),
        "vs_codium": ("vs_codium_module", "VSCodium ({account})"),
        "code_server": ("code_server_module", "code-server ({account})"),
        "cloudcli": ("cloudcli_module", "CloudCLI ({account})"),
        "codeg": ("codeg_module", "Codeg ({account})"),
        "dsh": ("dsh_module", "DeepSeek Harness ({account})"),
        "codebuddy_code": ("codebuddy_code_module", "CodeBuddy Code ({account})"),
        "kimi_code": ("kimi_code_module", "Kimi Code ({account})"),
        "claude_code": ("", ""),
        "codex": ("", ""),
        "opencode": ("", ""),
        "grok_build": ("", ""),
        "minimax_code": ("", ""),
        "qoder_cli": ("", ""),
        "copilot_cli": ("", ""),
        "gemini_cli": ("", ""),
        "pi": ("", ""),
        "agy": ("", ""),
        "grok_build_desktop": ("", ""),
        "zcode": ("", ""),
        "openidea": ("openidea_module", "OpenIDEA ({account})"),
        "siyuan": ("siyuan_module", "SiYuan ({account})"),
        "podman": ("container", ""),
        "hermes_webui": ("hermes_webui_module", "Hermes WebUI"),
        "ayakaleaf": ("ayakaleaf_module", "Ayakaleaf"),
        "astrbot": ("astrbot_module", "AstrBot"),
    }


def test_each_row_names_its_file_its_panel_and_the_picker():
    for row in DEVICE_MODULE_ROWS:
        assert row.config_file == f"{row.name}.json", row.name
        if row.is_account_layer:
            assert row.panel == DEVICE_MODULE_PANEL_INSTANCES, row.name
        else:
            assert row.panel == row.name, row.name
        assert row.is_in_picker is (row.kind != DEVICE_MODULE_KIND_AGENT), row.name


def test_a_row_is_frozen_and_an_unknown_name_is_refused():
    with pytest.raises(dataclasses.FrozenInstanceError):
        module_row("samba").name = "other"
    with pytest.raises(KeyError):
        module_row("nothing")
    with pytest.raises(KeyError):
        module_row("terminal").sealed_field("token_sealed")


def test_each_command_line_program_runs_as_its_login_with_no_page_or_key():
    for name in command_line_program_names():
        row = module_row(name)
        if name in DESKTOP_PROGRAMS:
            continue

        assert row.kind == DEVICE_MODULE_KIND_COMMAND_LINE_PROGRAM
        assert (row.is_account_layer, row.is_login_named) == (True, True)
        assert (row.has_forwarder, row.token_field, row.is_gateway_used) == (
            False,
            "",
            False,
        )


# The programs with a window, which serve no account of their own: the
# engine makes one shortcut every account sees.
DESKTOP_PROGRAMS = ("grok_build_desktop", "zcode")


def test_a_desktop_program_serves_no_account_and_publishes_nothing():
    for name in DESKTOP_PROGRAMS:
        row = module_row(name)

        assert (row.kind, row.kind_chip, row.accounts) == (
            DEVICE_MODULE_KIND_COMMAND_LINE_PROGRAM,
            DEVICE_KIND_PROGRAM,
            "none",
        )
        assert (row.is_login_named, row.has_forwarder, row.is_gateway_used) == (
            False,
            False,
            False,
        )
        assert name not in launcher_program_names()


# The accounts page's one module table (agent/accounts.md, "Which modules
# serve which accounts"): each module and the accounts it serves.
SERVES = {
    "terminal": "several",
    "ssh_server": "several",
    "remote_desktop": "none",
    "samba": "several",
    "gitea": "none",
    "ollama": "none",
    "comfyui": "one",
    "vscode": "several",
    "vs_codium": "several",
    "code_server": "several",
    "cloudcli": "several",
    "codeg": "several",
    "dsh": "several",
    "codebuddy_code": "several",
    "kimi_code": "several",
    "claude_code": "several",
    "codex": "several",
    "opencode": "several",
    "grok_build": "several",
    "minimax_code": "several",
    "qoder_cli": "several",
    "copilot_cli": "several",
    "gemini_cli": "several",
    "pi": "several",
    "agy": "several",
    "grok_build_desktop": "none",
    "zcode": "none",
    "openidea": "several",
    "siyuan": "several",
    "podman": "one",
    "hermes_webui": "one",
    "ayakaleaf": "one",
    "astrbot": "one",
}


def test_every_row_names_the_accounts_its_module_serves_as_the_accounts_page_does():
    assert {row.name: row.accounts for row in DEVICE_MODULE_ROWS} == SERVES
    assert account_layer_names() == tuple(
        name for name, serves in SERVES.items() if serves == "several"
    )
