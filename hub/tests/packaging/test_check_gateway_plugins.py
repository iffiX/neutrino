"""The names ``packaging/ci/check_gateway_plugins.py`` writes out, held against
the hub's own. The script runs inside a container with no hub on its path, so it
cannot take them from the hub.
"""

import ast
import importlib.util
import sys
from pathlib import Path

import pytest

from neutrino_hub.modules.cliproxyapi import constants
from neutrino_hub.modules.cliproxyapi.plugins import CLIPROXYAPI_INCREMENTAL

CHECK_PLUGINS = (
    Path(__file__).resolve().parents[3] / "packaging/ci/check_gateway_plugins.py"
)


@pytest.fixture(scope="module")
def check():
    spec = importlib.util.spec_from_file_location("ci_check_plugins", CHECK_PLUGINS)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_check_names_what_the_hub_names(check):
    assert check.INCREMENTAL == CLIPROXYAPI_INCREMENTAL.id
    assert check.PLUGINS_PATH == constants.CLIPROXYAPI_LOADED_PLUGINS_PATH
    assert check.CONTINUED_PATH == CLIPROXYAPI_INCREMENTAL.route(
        constants.CLIPROXYAPI_CONTINUED_REQUESTS_ROUTE
    )


def test_the_check_starts_with_the_standard_library_alone():
    tree = ast.parse(CHECK_PLUGINS.read_text(encoding="utf-8"))
    names = {
        (node.names[0].name if isinstance(node, ast.Import) else node.module)
        for node in tree.body
        if isinstance(node, (ast.Import, ast.ImportFrom))
    }

    assert {name.split(".")[0] for name in names} <= set(sys.stdlib_module_names)
