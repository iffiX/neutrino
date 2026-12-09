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


def test_every_dialog_title_is_the_grey_label_of_a_section():
    for path, selector in (
        ("components/dialog_frame.css", ".dialog_title h2"),
        ("components/confirm_modal.css", ".confirm_head h2"),
        ("components/directory_picker_modal.css", ".directory_picker_head h2"),
    ):
        title = rule(read(path), selector)
        for declaration in (
            "color: var(--color-text-muted);",
            "font-size: 11px;",
            "letter-spacing: 0.09em;",
            "text-transform: uppercase;",
        ):
            assert declaration in title, (path, declaration)


def test_a_dialog_with_save_lights_its_frame_once_it_differs():
    frame = read("components/dialog_frame.tsx")
    assert 'isDirty ? "dialog--dirty" : ""' in frame
    lit = rule(read("components/dialog_frame.css"), ".dialog--dirty")
    assert "border-color: var(--color-warn);" in lit
    assert "isDirty={isDirty}" in read("components/declare_service_modal.tsx")
    assert "isDirty={isChanged}" in read("components/ai_models_panel.tsx")
    clients = read("pages/clients_page.tsx")
    assert "isDirty={isDefaultDirty}" in clients
    assert "onDirtyChange={setIsDefaultDirty}" in clients
    form = read("components/client_permission_form.tsx")
    assert "onDirtyChange?.(isDirty);" in form
