"""DeepSeek Harness's configuration: its checks, the provider, the key's line.

What these pin: an instance needs a valid account named once and its
secret, and on Windows its password; the provider points at the gateway's
``/v1`` with the compatibility switches and one model per served name, each
with OpenCode's two numbers where it has a length; the digest changes with
what the files are to hold; ``.env`` gains, keeps or loses the one line
of the key with every other line as it was; and pnpm's launcher runs
``pnpm.mjs`` with the module's Node.js, a ``.cmd`` with CRLF on Windows.
"""

import pytest

from neutrino_agent.exceptions import ModuleApplyError
from neutrino_agent.modules.dsh.config import (
    DshConfig,
    gateway_digest,
    pnpm_launcher_text,
    provider,
    with_key_line,
)

SECRET = "instance-secret"  # scan: allow
KEY = "gateway-key-of-ann-0123456789abc"  # scan: allow


def test_an_instance_is_read_with_its_fields():
    parsed = DshConfig.from_dict(
        {
            "instances": [
                {
                    "account": "ann",
                    "secret": SECRET,
                    "gateway_key": KEY,
                    "local_name": "dsh-ann.m.localhost",
                    "cookie_name": "neutrino_0123456789ab",
                }
            ],
            "gateway_url": "http://127.0.0.1:8317",
            "models": ["deepseek-flash", "", 3],
            "context_lengths": {"deepseek-flash": {"context_length": 1000}, "x": 5},
        }
    )

    assert parsed.instances[0].gateway_key == KEY
    assert parsed.models == ["deepseek-flash"]
    assert parsed.context_lengths == {"deepseek-flash": {"context_length": 1000}}


@pytest.mark.parametrize(
    "instances,code",
    [
        ([{"account": "a b", "secret": SECRET}], "account_invalid"),
        (
            [
                {"account": "ann", "secret": SECRET},
                {"account": "Ann", "secret": SECRET},
            ],
            "account_duplicate",
        ),
        ([{"account": "ann"}], "secret_missing"),
    ],
)
def test_the_checks_refuse_each_problem(instances, code):
    with pytest.raises(ModuleApplyError) as raised:
        DshConfig.from_dict({"instances": instances}).validate()

    assert raised.value.code == code


def test_windows_needs_each_account_s_password():
    parsed = DshConfig.from_dict({"instances": [{"account": "ann", "secret": SECRET}]})

    with pytest.raises(ModuleApplyError) as raised:
        parsed.validate(os_name="windows")

    assert raised.value.code == "credential_missing"


def test_the_provider_points_at_the_gateway_with_opencode_s_numbers():
    built = provider(
        "http://127.0.0.1:8317/",
        ["deepseek-flash", "plain"],
        {"deepseek-flash": {"context_length": 1000000, "output_limit": 384000}},
    )

    assert built["baseURL"] == "http://127.0.0.1:8317/v1"
    assert built["api"] == "openai-completions"
    assert built["apiKeyEnv"] == "NEUTRINO_GATEWAY_KEY"
    assert built["compat"] == {
        "supportsDeveloperRole": False,
        "maxTokensField": "max_tokens",
    }
    assert built["models"] == [
        {"id": "deepseek-flash", "contextWindow": 1000000, "maxTokens": 384000},
        {"id": "plain"},
    ]


def test_the_digest_follows_what_the_files_hold():
    one = gateway_digest(KEY, "http://127.0.0.1:8317", ["a"], {})

    assert one == gateway_digest(KEY, "http://127.0.0.1:8317", ["a"], {})
    assert one != gateway_digest(KEY, "http://127.0.0.1:8317", ["a", "b"], {})
    assert one != gateway_digest("", "http://127.0.0.1:8317", ["a"], {})


def test_the_key_s_line_is_added_replaced_and_taken_out_alone():
    text = "DEEPSEEK_API_KEY=mine\nNEUTRINO_GATEWAY_KEY=old\n# note"

    assert with_key_line("", "NEUTRINO_GATEWAY_KEY", "k") == "NEUTRINO_GATEWAY_KEY=k\n"
    assert with_key_line(text, "NEUTRINO_GATEWAY_KEY", "k") == (
        "DEEPSEEK_API_KEY=mine\nNEUTRINO_GATEWAY_KEY=k\n# note"
    )
    assert with_key_line("A=1", "NEUTRINO_GATEWAY_KEY", "k") == (
        "A=1\nNEUTRINO_GATEWAY_KEY=k\n"
    )
    assert with_key_line(text, "NEUTRINO_GATEWAY_KEY", "") == (
        "DEEPSEEK_API_KEY=mine\n# note"
    )
    assert (
        with_key_line("export NEUTRINO_GATEWAY_KEY=x\n", "NEUTRINO_GATEWAY_KEY", "")
        == ""
    )


def test_pnpm_s_launcher_runs_pnpm_mjs_with_the_module_s_node():
    assert pnpm_launcher_text(
        "/s/dsh/node/bin/node", "/s/dsh/pnpm/bin/pnpm.mjs", "linux"
    ) == ('#!/bin/sh\nexec "/s/dsh/node/bin/node" "/s/dsh/pnpm/bin/pnpm.mjs" "$@"\n')
    assert pnpm_launcher_text(
        "C:\\P%D\\dsh\\node\\node.exe", "C:\\P%D\\dsh\\pnpm\\bin\\pnpm.mjs", "windows"
    ) == (
        "@echo off\r\n"
        '"C:\\P%%D\\dsh\\node\\node.exe" "C:\\P%%D\\dsh\\pnpm\\bin\\pnpm.mjs" %*\r\n'
        "exit /b %ERRORLEVEL%\r\n"
    )
