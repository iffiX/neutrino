"""The way back from a version that failed, on the module's tab.

What these pin: a failed row and an ``install_failed`` row keep the version
block, whose dialog holds **Follow the tested version** and the other versions;
its presses stay dead while the row is in transit; a row that reports no
version shows no version line and a dead **Update**; on an obsolete module
**Install another version…** and **Automatic update** are dead, as the hub
refuses both; and the page's request type of the components mirrors the
hub's model by name.
"""

from pathlib import Path

from neutrino_hub.web import models

COMPONENTS_DIR = Path(__file__).resolve().parents[2] / "frontend/src/components"
API_TYPES = COMPONENTS_DIR.parent / "api_types.ts"


def source(name: str) -> str:
    return " ".join((COMPONENTS_DIR / name).read_text(encoding="utf-8").split())


def test_a_failed_row_keeps_the_version_block():
    page = source("machine_modules.tsx")

    assert 'import { FAILED_STATES } from "../use_settled_apply";' in page
    assert "const FAILED_STATES" not in page
    assert (
        "{(isPresent || FAILED_STATES.includes(activeRow.state)) && !isCarriedRow && "
        "(!isProgram || hasModuleCopy(activeRow)) && ( <ModuleVersionBlock"
    ) in page
    assert "canPress={isLive && !isInTransit && conflict === null}" in page


def test_a_row_with_no_version_reported_shows_no_line_and_a_dead_update():
    block = source("module_version_block.tsx")

    assert 'const isReported = view.installed !== "";' in block
    assert (
        'const isNewer = isReported && view.newest !== "" && '
        "view.newest !== view.installed;"
    ) in block
    assert "const canUpdate = canPress && isNewer && !view.is_locked;" in block
    assert '{isReported && ( <span className="module_version_line mono">' in block


def test_the_dialog_stays_open_to_a_press_on_a_failed_row():
    block = source("module_version_block.tsx")

    assert "const canPick = canPress && !isObsolete;" in block
    assert "onClick={() => void choose(FOLLOW_TESTED)}" in block


def test_an_obsolete_module_s_version_presses_are_dead():
    block = source("module_version_block.tsx")

    assert "const canPick = canPress && !isObsolete;" in block
    assert "disabled={!canPress || isTogglingAuto || isObsolete}" in block


def test_the_components_request_mirrors_the_hub_s_model():
    types = API_TYPES.read_text(encoding="utf-8")

    assert hasattr(models, "ModuleComponentsRequest")
    assert "export interface ModuleComponentsRequest {" in types
    assert "ModuleComponentsSetRequest" not in types
