"""Every dialog of the panel in one idiom: the grey label of a section as its
title over the head's rule, and its frame lit once a dialog with Save
differs from what it opened on (ui_behavior.md, "Modals, and where a
record's detail lives").
"""

from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2] / "frontend/src"


def read(path: str) -> str:
    """One file of the panel's source, with its whitespace folded."""
    return " ".join((SOURCE / path).read_text(encoding="utf-8").split())


def rule(css: str, selector: str) -> str:
    """One rule's body, from its selector to its closing brace."""
    return css.split(selector + " {")[1].split("}")[0]


# The dialogs that draw their own frame on the layer: a shell, whose Escape
# belongs to it, and the AI page's sign-in.
OWN_FRAMES = {
    "components/ai_accounts_panel.tsx",
    "components/containers_panels.tsx",
}


def test_every_dialog_is_drawn_in_the_shared_frame():
    users = {
        path.relative_to(SOURCE).as_posix()
        for path in SOURCE.rglob("*.tsx")
        if "<DialogLayer" in path.read_text(encoding="utf-8")
    }
    assert "components/dialog_frame.tsx" in users
    assert users - {"components/dialog_frame.tsx"} <= OWN_FRAMES


def test_every_dialog_title_is_the_grey_label_of_a_section():
    title = rule(read("components/dialog_frame.css"), ".dialog_title h2")
    for declaration in (
        "color: var(--color-text-muted);",
        "font-size: 11px;",
        "font-weight: 600;",
        "letter-spacing: 0.09em;",
        "text-transform: uppercase;",
    ):
        assert declaration in title, declaration
    shell = read("components/containers_panels.tsx")
    assert (
        '<h2 className="section_label">{t("ui.module_title.terminal")}</h2> '
        '<span className="container_shell_target">{name}</span>'
    ) in shell


def test_a_dialog_with_save_lights_its_frame_once_it_differs():
    frame = read("components/dialog_frame.tsx")
    assert 'isDirty ? "dialog--dirty" : ""' in frame
    lit = rule(read("components/dialog_frame.css"), ".dialog--dirty")
    assert "border-color: var(--color-warn);" in lit
    assert "isDirty={isDirty}" in read("components/declare_service_modal.tsx")
    assert "isDirty={isChanged}" in read("components/ai_models_panel.tsx")
    default = read("components/default_permission_modal.tsx")
    assert "isDirty={isDirty}" in default
    assert "onDirtyChange={setIsDirty}" in default
    form = read("components/client_permission_form.tsx")
    assert "onDirtyChange?.(isDirty);" in form
