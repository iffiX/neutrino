"""Every dialog of the panel in one idiom: one shared frame, whose head holds
an icon and the grey label of a section over its rule and no way out, whose
foot holds the way out and then the action, and which is lit once a dialog
with Save differs from what it opened on (ui_behavior.md, "Modals, and where
a record's detail lives").
"""

import re
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2] / "frontend/src"


def read(path: str) -> str:
    """One file of the panel's source, with its whitespace folded."""
    return " ".join((SOURCE / path).read_text(encoding="utf-8").split())


def rule(css: str, selector: str) -> str:
    """One rule's body, from its selector to its closing brace."""
    return css.split(selector + " {")[1].split("}")[0]


# The one dialog that draws its own frame on the layer: the AI page's sign-in.
OWN_FRAMES = {"components/ai_accounts_panel.tsx"}

CLOSE_KEYS = (
    "ui.dialog.close",
    "ui.module_catalog.close",
    "ui.containers.shell_close",
    "ui.settings.close",
    "ui.confirm.cancel",
)


def framed_dialogs() -> dict[str, list[str]]:
    """Each file's opening tags of the shared frame, by its path."""
    tags: dict[str, list[str]] = {}
    for path in SOURCE.rglob("*.tsx"):
        source = path.read_text(encoding="utf-8")
        # Prettier closes a tag over several lines at the tag's own indent.
        found = re.findall(r"^( *)<DialogFrame\n(.*?)^\1>$", source, re.M | re.S)
        if found:
            name = path.relative_to(SOURCE).as_posix()
            tags[name] = [props for _, props in found]
            assert len(found) == source.count("<DialogFrame"), name
    return tags


def test_every_dialog_is_drawn_in_the_shared_frame():
    users = {
        path.relative_to(SOURCE).as_posix()
        for path in SOURCE.rglob("*.tsx")
        if "<DialogLayer" in path.read_text(encoding="utf-8")
    }
    assert "components/dialog_frame.tsx" in users
    assert users - {"components/dialog_frame.tsx"} <= OWN_FRAMES


def test_no_head_holds_a_way_out():
    frame = read("components/dialog_frame.tsx")
    head = frame.split('<div className="dialog_head">')[1]
    head = head.split('<div className="dialog_body">')[0]
    assert "button" not in head
    assert "onClose" not in head
    assert "close" not in head
    for name, dialogs in framed_dialogs().items():
        for props in dialogs:
            action = props.partition("headAction={")[2].partition("foot={")[0]
            assert "<button" not in action, name
            assert not any(key in action for key in CLOSE_KEYS), name


def test_every_dialog_has_an_icon_and_a_foot():
    frame = read("components/dialog_frame.tsx")
    assert "icon: IconName;" in frame
    assert "foot: ReactNode;" in frame
    dialogs = framed_dialogs()
    assert len(dialogs) >= 15
    for name, tags in dialogs.items():
        for props in tags:
            assert "icon=" in props, name
            assert "foot={" in props, name


def test_a_way_out_in_a_foot_has_a_border():
    for name in framed_dialogs():
        source = read(name)
        for key in CLOSE_KEYS:
            for button in re.findall(r"<button(?:(?!<button).)*?</button>", source):
                if f't("{key}")' in button:
                    assert 'className="button"' in button, (name, key)


def test_every_dialog_title_is_the_grey_label_of_a_section():
    css = read("components/dialog_frame.css")
    title = rule(css, ".dialog_title h2")
    for declaration in (
        "color: var(--color-text-muted);",
        "font-size: 11px;",
        "font-weight: 600;",
        "letter-spacing: 0.09em;",
        "text-transform: uppercase;",
    ):
        assert declaration in title, declaration


def test_a_name_in_a_title_is_mono_and_keeps_its_case():
    css = read("components/dialog_frame.css")
    name = rule(css, ".dialog_title_name")
    assert "font-family: var(--font-mono);" in name
    assert "text-transform: none;" in name
    for path in ("components", "pages"):
        for file in (SOURCE / path).glob("*.tsx"):
            source = " ".join(file.read_text(encoding="utf-8").split())
            plain = re.findall(
                r'ask\(\{ title: t\( ?"([^"]+)", \{|<DialogFrame title=\{t\("([^"]+)", \{',
                source,
            )
            # The AI page's sources, and two titles whose value holds words.
            assert {key for pair in plain for key in pair if key} <= {
                "ui.ai.account_delete_title",
                "ui.ai.provider_delete_title",
                "ui.credentials.rotate_title",
                "ui.overlay.ddns_secret_forget_title",
            }, file.name


def test_the_focus_goes_in_stays_in_and_returns():
    layer = read("components/dialog_layer.tsx")
    assert "const [openers] = useState(focusedOpeners);" in layer
    assert "focusInside(layer.element);" in layer
    assert 'document.addEventListener("keydown", keepTab);' in layer
    assert ".find((opener) => opener.isConnected) ?.focus(" in layer
    assert (
        "element.querySelector<HTMLElement>(FIELDS) ?? "
        "element.querySelector<HTMLElement>(WAY_OUT) ?? element;"
    ) in layer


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
