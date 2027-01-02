# UI behavior

What each kind of thing in the panel does: how a page is composed, what a panel
is allowed to do, when an edit takes effect, and which idiom a new screen
reuses. Colours, button tiers and the meaning of the glow are
[visual.md](visual.md); the strings themselves are [ui_text.md](ui_text.md).

Each entry is the panel as it already behaves. An interaction none of them
covers is the last section.

## The page

The page is the largest unit and the only thing with an `<h1>`. It is composed
of panels, and it holds no state of its own beyond which panel is selected.

A page reads top-down in one order:

| Position | What goes there |
| --- | --- |
| First | What is happening now — mode, status, the diagram, live activity |
| Middle | What a person changes |
| Last | Rarely-touched plumbing — which interfaces answer, which port the panel is on |

`network_page.tsx` is the reference: the mode panel, then the topology diagram,
then the per-interface form, then routing behavior, then exposure, then the
panel's own ports and the agent port. Before an agent port change is
saved, the panel's apply bar warns with `ui.network.agent_port_offline_warning
{clients, agents}`, the counts `SettingsView` holds: those peers lose the
hub and join again with a new link ([protocol.md](../protocol.md), "Three
ports, two audiences"). While Direct is on, the bar adds
`ui.network.agent_port_direct_warning`: the router's port forward and
Direct's public port change with the agent port. While SakuraFrp or OpenFrp
has a tunnel picked, its `tunnel_id` not empty, the bar adds
`ui.network.agent_port_frp_warning {vendor}` once for each.

**A page carries no controls that belong to a panel** — no apply, no reset, no
save. Its header may carry an action that belongs to no single panel and starts
something the whole page is about: `Add over SSH`, `Declare app`, `New
App share link`. Those sit in `page_actions`, and a page with none is the
normal case.

A header action that adds a record (**Add by link**, **Add over SSH**, **New
client link**, **New App share link**, **Declare app**) opens a dialog in the style of the install
dialog (`install_agent_modal.tsx`). The dialog holds the form, the link or the
QR it produces, and the output of the task it starts; the page itself never
shows an add form or a produced link inline. A header add wears
`button--primary`, and `page_actions` gives it the glow ([visual.md](visual.md),
"Buttons come in three tiers"). The other shape, the add of one
entry inside a panel, is the inline form below, and which of the two an add
takes is decided by where its button sits.

## The panel

A panel is the container of one concern, framed as a `card` or a
`settings_group`. It does one of two things, never both:

- **Visualizing** — read-only, refreshes itself, carries no apply. The topology
  diagram, the usage tables, `device_monitor`.
- **Configurable** — stages edits in a draft and carries **its own** apply bar
  and reset.

Two concerns are two panels. What is framed together is applied together, so a
panel that grew a second apply bar was two panels all along, and a change that
must not take another one down gets a frame of its own — a mistake in the Wi-Fi
settings cannot be allowed to drop the wired LAN somebody is connected over.

## The apply bar and the frame it closes

Every configurable panel ends in one `ApplyBar`. There is no auto-save anywhere
and no page-wide apply: applying restarts a daemon, reloads the firewall or
reconfigures an interface, and takes a deliberate press.

The frame lights whenever the bar does — `settings_group--dirty`, or
`card--dirty` on a `card` — and the two answer one question between them
([visual.md](visual.md), "Frames"). The bar's terms are fixed:

| Term | What it says |
| --- | --- |
| `label` | The scope, as a verb: `Apply to enp1s0`, `Apply routing behavior` |
| `hint` | What pressing it does, in one line. With nothing changed: `Nothing changed here.` |
| `warning` | Shown while dirty, before the fact, when applying is disruptive |
| `error` / `notice` | The last attempt's outcome, in place, never as a toast |

Reset returns the draft to what the gateway holds and clears the outcome. Both
buttons are dead while nothing has changed and while an apply is in flight.
A refresh never replaces a dirty draft; the apply bar is what ends a draft.

## Where buttons live

Panels and rows carry buttons; a page carries at most a page-scope action. Which
tier each one takes is [visual.md](visual.md).

A row of records puts its repeated actions on the row itself as ghost buttons —
per-row Remove, Test, Edit — and a panel-scope action (`Add node`, `Test all`)
in the panel's header. Inside a panel one button is `button--primary`: the one
at its foot that commits, the apply bar's button or the save of its inline
form. Every other action of a panel, its header's add included (`Add
provider`, `Sign in`, `Add key`), is the bordered `button`: a page holds many
panels, and an accent on each of their adds leaves the apply nowhere to be
found.

## Status dots and badges

`StatusDot` has four tones. An `ok` dot pulses so a screen left open still reads
as live; every other tone is static.

| Tone | Means |
| --- | --- |
| `ok` | Running, healthy, answering |
| `warn` | Degraded, a step in flight, or a machine whose setup is incomplete |
| `error` | Failed, stopped, unreachable |
| `idle` | Not started, nothing to report |

A dot is a tone, not a word. It carries a `label` where nothing beside it says
what it means, and goes bare where the row's own text already does. Either way
the words for one concern are a fixed set, written once at the top of the file:
`reachable` / `unreachable` for a declared service, `answering` /
`not answering` for the AI gateway, `reporting` / `seen` / `offline` / `incomplete` for a
device. Never a machine word — a socket's `open` is `live` to a reader.

Badges say one word and report state; they are never pressed.

An interface the hub detects and the configuration does not name
carries `ui.network.unsaved_interface` as an accent badge on the
**Network** page, on its exposure chips and in its summary, the way a
VLAN the next apply creates carries `ui.network.vlan_new_on_apply`.
The page reads it from the interface's `is_unsaved` and works out
nothing itself ([hub_components/network.md](../hub_components/network.md), "An
interface the configuration does not name").

A Wi-Fi radio that publishes a network has a **Country code** field
(`ui.network.field_country_code`) beside **Band**: two letters, or empty.
The band picker offers 5 GHz only while the field holds a code, and with
it empty the access point runs on 2.4 GHz
([hub_components/network.md](../hub_components/network.md), "The access point's country").

In router mode, a chip turned on for a port whose role is `disabled` carries
the role choice in the same row: `ui.network.role_wan`, and
`ui.network.role_lan` for a wired port, as a two-button picker beside the
chip. **Apply exposure** stays disabled until every such chip has a role
chosen, and the request sends it in `interface_roles`
([hub_components/network.md](../hub_components/network.md), "An interface the configuration
does not name").

## Filters

A filter row is single-select chips over a list already in memory, `All` first
and every other chip carrying its count. Filtering never fetches. Where the
chips are derived from the data rather than from a fixed set of states, a chip
with nothing behind it is not rendered.

A search input sits in the same row and narrows the same list. A list narrowed
to nothing says so differently from a list that is empty: `No matches` with
`Try a different filter or clear the search.`, against the list's own empty
state ("Empty states and loading").

## Tables

A table shows activity, or rows the panel does not own — usage per key,
processes on a device. Records somebody manages are rows in a configurable
panel instead, with their own apply.

A table sorts itself on the column that matters, descending. **Column headers
are never buttons**: where the sort is worth choosing it is a `Sort` select in a
control row above the table. A table that can grow gets the rest of that row —
filter chips, a page `Size`, and `Previous` / `Next` reading `n/m`; changing a
filter or the size returns to the first page. A table with a bounded number of
rows carries no controls and shows all of them (`ai_usage_keys.tsx`).

The page never scrolls sideways. A table of activity wider than its box
scrolls inside its own box: the usage tables on the AI page
(`usage_table_scroll`), the usage grid, a machine's process table and an
overlay's peer table. Numeric columns are right-aligned (`.num`).

The Agents and Clients tables have no scrolling box. Each lays itself out by
the width of its own box, and a column header shows whole in either layout:

| Box | Layout |
| --- | --- |
| As wide as every column with each row's actions on one line | A table. Each column is at least as wide as its header's words in either language, and the actions cell takes the room the other columns leave, its buttons on one line. With the panel's fonts the Agents table needs about 1033 px in Chinese and 1152 px in English, the Clients table about 980 px and 1074 px, so a 1280 px window shows both as cards. |
| Narrower | Each row is a card over two or more lines: the name line; the other fields as label and value pairs on one grid every card shares, each label its column's header, whole in either language, each track holding its field's longest value and stretching to the card's, except in a box under 408 px, where a long value such as a MAC may wrap; then the row's actions on a line of their own, at the card's right edge. A rename, a press's outcome line and a client's permission form keep their places in the row. |

An Agents card puts its fields in five tracks, in three under 734 px, and
under 510 px gives the rings a track of their own, five rings wide, with the
version and the last seen side by side in two equal tracks to their right.
Under 408 px, where those two labels no longer fit there in either language,
the rings take a line and the version and the last seen the next. A Clients
card puts its fields in five tracks, three under 624 px and two under 380 px.

| Rule | Reason |
| --- | --- |
| A row too wide for its box wraps into a card and never scrolls. | A row read by scrolling sideways shows half of itself at a time, and its actions only at the far end. |
| A table's actions never wrap: a box too narrow for them on one line lays every row out as a card. | Buttons over two lines make a row twice as tall as its fields, and half the width holds no table worth reading. |
| The width of the table's own box picks the layout. | The rail, the page's margins and each frame's padding stand between the window's width and the box's, and they differ between the two pages. |
| The page measures the width the fixed columns and the widest row's actions need (`use_table_cards.ts`), and container queries lay out the cards' grids. | The actions' width depends on the language and on the buttons a row has, which a container query cannot know. |
| Every card shares one grid, so a field starts at the same place in every card. | An offline machine's short status moved the fields after it left of the cards above. |

The **Sources** panel of the AI page lays its rows out the same way, by
its own box and with the same measure (`use_table_cards.ts`): a table of one
line per source while the box holds every column and each line's buttons
on one line, and a card per source in a narrower box ("The Sources panel
of the AI page"). Its table has no header row: each cell carries its own
words.

A destructive action repeated on every row arms instead of opening a dialog —
`device_monitor`'s kill button turns red on the first click and acts on the
second — because one modal per process is a dialog nobody reads by the third
time.

An action a row shows only on hover sits behind a `⋯` button as well, which is
always there on a touch screen or in a narrow window (`row_menu.tsx`, used by
`device_monitor`). The menu lists the row's actions, and an item that arms
keeps the menu open, so the second press acts.

## Inline forms

A record of a panel is added where its list is. The panel's own add (`Add
node`, `Add key`, `Add login`) opens a form in place, as the Proxy page's node
form does: the entry being added or edited is an `inline_form`, the accent
frame in cyan, and every other entry keeps its plain frame. The amber frame,
`settings_group--dirty` or `card--dirty`, is the whole panel's outer frame
alone, lit with its apply bar while the panel holds something unapplied, and
is never on an entry. A Cancel sits beside its save; nothing navigates away
to add one thing, and the same form edits an existing record where the record
is editable at all; a credential is not (see Secrets). An add from the page
header is not this form but a dialog (The page, above).

Where a list is a configurable panel, the add is part of the draft: the row
lights the frame and Apply is what makes it real, and a record born that way is
born inert — a new VLAN interface is created `disabled`, so adding it changes
nothing until somebody gives it a role. Where the list is not a draft — a
credential, an exit node, a generated key — the add writes at once, and so does the
remove.

Which of the two a list is, is the panel's answer, not the form's: a list inside
a frame stages, a list without one writes. `node_card.tsx` says it for the case
where both meet — the node's fields stage, and removing the node takes effect at
once.

## Confirmation

`useConfirm` is the only way the panel asks. Never `window.confirm`.

The dialog has three parts: a title naming what is about to happen
(`Delete the container web`), a body of one or two sentences saying what it costs
with the mechanism first, and the action's own verb on the button. Escape and
the backdrop cancel.

**The body states the concrete consequence, cascades included.** A delete that
clears references says how many and whose: `2 devices lose this key and will
need a new one`. A token's delete names each exit node it keys:
`Node exit166 loses this token and is disabled.` `credentials_page.tsx`
composes these from the reference counts and the node names the API returns.

The confirming button is `button--primary` and wears the action's verb; the red
is spent on the button that opened the dialog, not on the one that closes it.
Three acts that delete data are the exceptions, and their confirming button is
`button--danger` ("The machine page"): a module's **Uninstall**, the
**Cancel** of a first install whose data goes with it, with its line in red,
and **Remove** on an Ollama model.

Settings are not confirmed here. A group of them ends in an apply bar, and the
bar's `warning` is where its cost is stated. Deleting data that cannot be
re-derived asks for more than a press: the name typed back, in a red-bordered
box inside the card rather than in this dialog ([visual.md](visual.md)). A
module's uninstall asks in a dialog of its own, the same for every module,
which lists the module's data with a checkbox each ("The machine page").

## Modals, and where a record's detail lives

The panel has no drawer: nothing pins to the right edge over a list, and a
list page has no second level. A record with sections of its own is a page:
a managed machine's monitor, its modules and its agent are `/agents/<id>`,
one entry per machine in the sidebar's agent group ("The machine page"). A
record edited in one or two fields is edited in its row: a device's name and
icon on the Agents page,
a client's name and permission on the Clients page, the row lit as the inline
form is while the edit is open. A setting that belongs to a whole panel, the
clients' default permission, is a dialog from the panel's header.

Actions that are not part of a record, reboot, wake, install, act at once from
their own row, and the output of a task they start streams into the dialog
that started it or into the row's own log line.

A **modal** is for one interaction that must finish before anything else: a
confirmation, a terminal session, a file transfer, an install consent, an add
from a page header. A QR code in a dialog is an image, an
`<img>` from a PNG data URL, so a long press on a phone and a right click on
a desktop save it; it is drawn at four pixels per module at least and never
under 240 px, so the whole enrolment link scans from a screen, and in a
portrait layout it sits at the bottom of the dialog,
centred, on the desktop and on the phone alike. Every modal closes on Escape, closing only
itself — the layer underneath stays — and one that tells the reader so must
mean it. The exception is a modal that captures the keyboard: a terminal's
Escape belongs to the shell, the way every established terminal works, and
**Close** in its foot closes it.

**Every dialog is the top layer, with no exception**, because a dialog
interrupts the person until they choose.

| Rule | Reason |
| --- | --- |
| Every dialog is drawn through `components/dialog_layer.tsx`, a child of the body at the one z-index `--layer-top`, covering the whole window. | A dialog inside the page body sits under the sidebar and the top bar, and a press on them navigates away. |
| The sidebar, the top bar, the page and every dialog under the top one are blurred and `inert`. | A blurred thing that takes a press or the keyboard does not interrupt anybody. |
| A dialog opened from a dialog lies above its parent, and Escape and the backdrop act on the top dialog alone. | The parent is still waiting on the person. |
| Every dialog, a confirmation included, is drawn in `components/dialog_frame.tsx`: a head, a body that scrolls and a foot, and the head and the foot stay in view. | One dialog idiom in the panel, and buttons below the fold are not found. |
| The head holds an icon of 15 px and the title, and no button: 42 px high with a title of one line, its padding 12 px and 16 px, on `--color-elevated`, over a rule. A catalog's search box sits at its right, within that height. | Every dialog opens with the same line, whatever it holds. |
| The title is the grey label of a section: `.section_label`'s size, weight, spacing and capitals, in the muted colour. A card's title keeps the card-title style. | The clients' dialogs have the same title ([client.md](../client.md), "The layout"), and a title that reads as a label leaves the eye on the form. |
| A name inside a title, a machine, an account, a model, a file or a version, is in mono and keeps its case, in the same grey, at its place in the sentence. The caller words the title with `titleText` (`i18n.ts`), which marks each value. | `my-server` in capitals is another name, and each language puts the name at another place of the sentence. |
| The way out is the first button of the foot, at the bottom right, with the action after it: **Cancel** while the dialog has something to submit, and **Close** where it has nothing to submit or its work is done. It is the bordered `button`. | One place to leave every dialog, and **Cancel** on finished work reads as undoing it. |
| The action glows (`button--commit`) in a dialog that is a form. In a confirmation, the update's and the restore's included, and in the path window it does not. | The glow marks the end of filling in ([visual.md](visual.md), "The glow is for the committing action"). |
| A dialog is 460 px wide for a confirmation, the update and the restore, 560 px for **Uninstall**, 640 px for a form, a link, a list of versions or a model's details, 720 px for the path window, 980 px for a container's terminal and 1100 px for a catalog, and narrower in a narrower window. | A new dialog takes the width of its kind. |
| An opened dialog takes the focus: its first field, else its way out, and the dialog itself where it has neither. Tab stays inside it. Once it closes, the focus returns to the control that opened it. A terminal keeps its own Tab. | The keyboard follows the eye, and Enter on a dialog just opened never deletes. |
| A dialog with **Save** lights its frame amber (`dialog--dirty`, the frame a settings group wears while unapplied) once anything in it differs from what it opened on, and goes dark again when it no longer does. | The clients' dialogs do the same, and a lit frame tells the person that **Cancel** would drop something. |
| A picker's list, a row menu and the device icon grid are dropdowns and no dialog. Each shares `--layer-top`, and the later child of the body lies above. | A dropdown opened from a dialog stays above that dialog, and one left open under a new dialog stays under it. |

The desktop client's window lays its dialogs over the page the same way
([client.md](../client.md), "The layout").

A field that takes a directory on a machine has **Browse…** beside it, which
opens the file browser in a modal at the field's path, files greyed, and
writes back the directory chosen (`directory_picker_modal.tsx`).

## Secrets

A secret the hub is **given** is write-only: typed once, listed back as metadata
— name, fingerprint, reference count, when it was last used — and never shown
again. The field for one stands empty behind `privateKeyPlaceholder()`, which is
deliberately a template so nothing reads as stored key material.

A secret the hub **generates** is shown to its owner: masked by default, with
`Reveal` / `Hide` and a copy button beside it. Each **Reveal** and each copy
is a request the hub writes to its journal, naming the secret and the panel
session's address ("The Credentials page").

**A credential is never edited** — not its value, not its name. It is added,
referenced, and deleted, the way a token works on GitHub: replacing one is
adding a new credential, pointing its consumers at it, and deleting the old
one, whose dialog words the cascade
([architecture.md](../general/architecture.md), "The credential vault"). A stored value
is never read back into a field for any purpose.

A key or token of another service that a section of the panel keeps for
itself, outside the vault, is one row, `KeptSecretRow`: its label, then
`已保存` / `Saved` with **替换** / **Replace** and **忘掉** / **Forget**
while one is kept, and the empty field alone while none is. **Replace**
opens the field; **Forget** asks through `useConfirm` and acts at once. An
account the hub signs in to on the service's own login page has **退出登录** /
**Log out** in their place, as OpenFrp has.

| Rule | Reason |
| --- | --- |
| Every kept key and token is shown alike, whichever page or service holds it. | One shape is learned once, and a field standing empty beside a separate forget button in the panel's header read as nothing saved. |

A copy button goes through `copyText`, which falls back to a selection when
the panel is served over plain HTTP, where the clipboard API is absent. It
confirms in place, swapping to a check and `Copied` for a moment, because a copy
that looks like nothing happened gets pressed again.

## Journals and streamed output

Output a person reads goes into the page — a journal panel, or the log at the
bottom of the dialog that started the task. Nothing in this panel is announced
in a toast and dismissed; an install is a thing you read.

A journal is a fixed tail of the last 200 lines, fetched only while it is open —
a modules page with eight units pulls no journals until somebody asks for one —
and while open it polls itself and scrolls to the newest line, like every other
live panel. `ai_journal_panel.tsx` is the reference.

A task that is running streams into the same place through `useTaskStream`,
which caps at 2000 lines, replays from line one when the socket comes back, and
gives up after one reconnect. Anything a shell wrote goes through `stripAnsi`
before it is rendered, and so does every journal and every module log box: no
control code reaches the page. A module's log box belongs to the tab that
shows it: switching the tab fetches that module's journal at once and shows
the loading state until it arrives, and the box never holds another module's
text. The box shows the module's own journal in every state, the lines its
program writes once it runs, and reads empty for a program that has not
written yet. It never shows the lines of the module's task: the
`step <i>/<n>` lines, the failure's code and the install commands' output
stay in the hub's task record and the agent's own log. A module that failed
shows the agent's code as its error line under its state, and an apply that
ended in a failure shows no success notice.

### The update dialog's download

While an update of the hub is staged, its dialog shows the download above the
task's lines. The numbers come from `download` of `GET
/api/hub/setting/release`, read once a second, and never from a line's text.

| Part | Content |
| --- | --- |
| The bar | a `meter` in the accent tone, as wide as the dialog |
| The first line | `ui.settings.update_download_progress {percent, done, total}` at the left, and `ui.settings.update_download_speed {speed, left}` at the right. Once no byte came for 5 seconds the right side is `0 B/s`. |
| The second line, faint | `ui.settings.update_download_site {site}`, or `ui.settings.update_download_site_connections {site, count}` over more than one connection |
| The task's lines | a box eight lines high, whatever it holds, which scrolls. It has one row per step: the numbers of a running download are in the bar alone. |
| The foot | the spinner at the left with `ui.settings.update_preparing`, then `ui.settings.update_installing`, then `ui.settings.update_restarting`; **Cancel** at the right until the install starts |

A download ends whole or cancelled. **Cancel** is there while the update is
staged, the checks and the rollback's download included. It sends `POST
/api/hub/setting/release/staging/stop` and closes the dialog, and the Update
card is as it was before **Install**. Once the install starts it is gone.

## Empty states and loading

While a page's first load is in flight it shows a `skeleton` roughly the height
of what will land. A `Spinner` is for work somebody started and is waiting on —
inside the button that started it, or beside the row it is working on. A page
never loads behind a spinner.

An empty list is a `placeholder` with two lines: what is missing, then how to
fill it, and the button that fills it where one exists. `No nodes configured` /
`Add one with a share link from your provider.` A list that fills by itself
has one line, in the `No … yet` family, and no second line
([ui_text.md](ui_text.md), "Other controls").

A panel that shares a row with a taller one keeps the row's height whether
it is full or empty, and an empty one lets its `placeholder` grow to fill
it; the dashboard's active exits beside the two traffic charts are the
reference. A panel that shrinks to its empty state leaves a hole where the
page's shape was.

The dashboard's side column, which holds the active exits and the DNS log,
is drawn only when one of them is, and the two traffic charts then take the
full width.

## Notices and errors

A failure renders in place. An inline `notice--error` where an action failed, an
`ErrorPanel` with a Retry where a load failed — never a blank page, because the
panel is most needed exactly when the box is unwell. A failed poll keeps the
last good value on screen and the next tick retries. A load whose request
got no answer at all (the `fetch` itself rejected: the browser cut the
connection when a network interface came or went) is sent once more after
two seconds before the `ErrorPanel` shows; a response with a status is
shown at once.

The backend returns `{code, params}` and the frontend words it, from a map
beside the component that shows it: `devices_page.tsx` (`ACTION_ERROR_KEYS`)
and `services_page.tsx` (`DECLARED_INVALID_KEYS`) are the shape. An unworded
code drops an optional detail, but never a consequence somebody is being asked
to accept: that one still shows, with the code spelled out, because an unworded
consequence beats a hidden one.

Not every endpoint has a code yet, and `describeError` falls through to the
backend's own sentence where none came. Adding a code is what moves a message
off that path ([ui_text.md](ui_text.md), "Localization"), and what the sentence
says once it is there is the same page.

## Nothing asks for a refresh

No screen in this panel may require a manual page reload, and no panel carries a
refresh button. A panel showing live state polls itself — and does not announce
it: self-refresh is the whole panel's default, and a `live` dot or badge every
panel would wear marks nothing, so none wears one. A pulsing dot belongs only
to a state word that is really being reported (`running`, `answering`, the
strip's own `live` / `connecting` / `offline`). When the process behind the
panel changes, the page reloads itself
([architecture.md](../general/architecture.md), "The panel heals itself").

A Retry on a failed load is not a refresh: it is the way out of an error state,
and it exists only while the error is on screen.

A cadence is a named constant at the top of the file, never a literal at the
call site, and it slows to nothing while the tab is hidden — `document.hidden`
gates the tick, because a background tab polling the gateway every second buys
nobody anything. A tick of `usePolledResource` starts no request while its
first load or its last tick is still out: a module's log on Windows took
4 s to 2 minutes to answer, and four open tabs stacked a new request on it
every 15 s.

| Interval | For |
| --- | --- |
| 15 s (`DEFAULT_POLL_INTERVAL_MS`) | Anything with no reason to be faster |
| 5–10 s | A list or a badge that changes on its own — services, devices |
| 1–3 s | Something a person is watching change right now |
| 500–700 ms | A step in flight with an end: a port move, the setup wizard |
| socket | Where the reading is the point: stats, DNS log, a terminal |

The panel identity probe polls nothing: it reads once each time the event
socket opens, when the tab comes back to the front, when the login page loads
and after a login (`panel_identity.ts`).

## When an effect happens

| Kind | When it acts |
| --- | --- |
| Visualizing panel | On its own, every tick, with no action from anybody |
| Configurable panel | On its apply, never on a keystroke |
| A revocation — deleting a key, a token, a credential, a device | At once; the confirm dialog is the whole of the delay |
| Expensive or rude work — a Wi-Fi scan | Only on an explicit press |

A revocation never waits behind an apply bar. What else waits is what a frame
stages, and nothing else does.

## The words live at the top of the file

Every string a person reads is a `const` above the component that shows it —
one `WORDING` table, or named constants where a section owns a family of them
(`ai_page.tsx`, `services_page.tsx`). Nothing user-visible is written inline in
JSX. Several older pages still hold their strings in the markup; moving a
file's copy to the top is part of touching that file, not a separate errand.

Counts and names go in through placeholders — `{healthy} of {total} reachable` —
rather than concatenation, because a sentence assembled from fragments has an
English word order baked into it ([ui_text.md](ui_text.md), "Localization").

## Lists of short values

A list of short values a person types is a `StringListEditor`
(`components/string_list_editor.tsx`): the values as removable chips, then an
input with an **Add** button that appends the typed value as the last row. The
container panel's ports, volumes and environment are the reference, and the
same component is every such list; none gets a table or a second idiom.

| Rule | Reason |
| --- | --- |
| The list is part of its panel's draft: an added or removed row lights the frame, and the apply bar writes the whole list. | A list inside a frame stages, as "Inline forms" states. |
| Editors side by side share their rows, the label and hint, the list, and the add, in one grid (`.string_list_row`). | A longer hint or a taller list on one side moves nothing out of line on the other. |
| A list's chips keep their own height and sit at the top of their box when the row makes the box taller. | A container's **Ports** chip grew to the height of the **Volumes** list beside it. |
| A row keeps the order it was added in, and that order is the order the backend uses. Reordering is removing a row and adding it again. | The chips have no drag handle, and the order is rarely changed. |
| A blank row or a duplicate is dropped at the add; what the value means is checked by the backend, and its refusal shows on the apply bar. | The editor keeps the list tidy and the backend owns the rules. |
| Text typed into the input and not added is a change: it lights the frame and its apply bar, and the bar's **Apply** first adds it to its list as **Add** does, a blank or a duplicate dropped, then applies while the frame still holds a change. **Reset** empties the input. Each frame that holds an editor gives its editors and its bar one record of the typed rows (`use_unadded_rows.ts`). | In the lab a port typed into a container's **Ports** without **Add** was dropped while the apply said `Applied.` |
| An editor can have **Browse…** after its **Add**: it opens the path window (`directory_picker_modal.tsx`) on the device, at the folder the input names or at the machine's root, and writes the folder chosen into the input with `:` after it, for the person to finish the row and add it. | A volume is `<folder>:<path in the container>`, and only the first half is a folder of the machine. |
| An editor narrower than 440 px puts its buttons under the input, with **Browse…** or without; wider, the input and the buttons share one line. 440 px holds a 16rem input, **Add** and **Browse…** in either language. | A folder path does not fit in the room two buttons leave in one column of the container editor, and editors side by side are equally wide, so their buttons move under together and stay in line. |
| The add row is the container of that query, not the editor. | An editor is a subgrid of the row it shares, and a container's layout containment cuts it off from those rows. |

The container editor's **Volumes** has **Browse…** on every system, and its
placeholder is a volume in the machine's own form,
`ui.containers.volume_placeholder_linux`, `_windows` or `_darwin`
([ui_text.md](ui_text.md), "The Containers tab's words").

Three lists of resolvers use it, each row one address or `<address>:<port>`,
an IPv6 address in brackets when it has a port; the page sends each row as
`{address, port}` with `port` 53 when the row names none:

| List | Where | While empty |
| --- | --- | --- |
| `remote_dns` | the Proxy page, beside the direct list | refused at apply, `resolver_required {field}` |
| `direct_dns` | the Proxy page | `Follows the network's resolvers` / 「跟随网络层的解析器」 |
| `wan.dns` | a static uplink's form on the Network page, under its address, prefix and gateway | `Built-in resolvers: 223.5.5.5, 119.29.29.29` / 「使用内置解析器 223.5.5.5、119.29.29.29」 | <!-- scan: allow -->

A DHCP uplink's form shows no list; in its place a hint line names the
resolvers its lease gives, from `link.lease_dns`.

## Terms before a module opens

A module whose publisher asks for acceptance of its terms opens on a machine
only after the person accepts them for that machine. VS Code is the one such
module, and its tab on the machine page is the reference:

| Step | What the tab shows |
| --- | --- |
| Not accepted on this machine | One notice, `ui.vscode.terms_notice`, and one `button--primary`, **Open and accept the terms**. Nothing else of the tab is drawn: no state line, no install, no instances. |
| The press | Opens `terms_url` in a new tab (`target="_blank"`, `rel="noreferrer"`) and, in the same press, sends `POST /api/agent/module/vscode/terms/set {device_id, is_accepted: true}`. The press is the acceptance; no dialog follows. |
| Accepted | The notice stays at the top with its button disabled and reading **Terms accepted**, and the tab opens below it as before. |

The record is per machine, `terms_accepted_at` in that machine's
`config/devices/<id>/vscode.json` ([protocol.md](../protocol.md),
`/api/agent/module`), so each machine's tab asks once. A failed write
shows in place under the button, which stays live. VSCodium, CloudCLI,
Codeg, Gitea and code-server tabs carry no notice ([ui_text.md](ui_text.md), "Software the
owner installs").

## The dashboard

The **Dashboard** (总览), at `/`, opens with its stat tiles, then the two
traffic charts beside the active exits and the DNS log, then the AI usage.

| Rule | Reason |
| --- | --- |
| A stat tile's value and its detail each stay on one line inside the tile's padding. Each shrinks with the tile's width, the value until a rate of 9 characters such as `1023 KB/s` fits and the detail until an address of 18 such as `255.255.255.255/32` fits. | At 1440 px eight tiles share a row: a rate wrapped after its number, and the uptime tile's address ran to the tile's edge. |
| An active exit reads its node's name, which each node's probe in the stats frame carries as `name`. An exit no node names reads its tag. | A tag such as `node_68b6b740` names nothing a person made. |
| An activity grid of the day range labels every sixth hour, and each label spans its six cells. The AI page's grids are the same component. | A label one cell wide cut `19:00` to `19:0` at every desktop width. |

## The Agents page

The **Agents** page (被控端), at `/agents`, is one table of the managed
machines, one row each, every row the same height while the table holds
every column, and a card each in a narrower box ("Tables"). Every machine on
it was added as an agent, so the page and its sidebar entry in the hub group
take the agent's name. The sidebar's machine group below the hub group is
headed with the same word and lists each machine on its own, a link to its
machine page; the hub group's entry opens this table of all of them. The
machine list scrolls in its own space under its heading, and the hub group
and **Sign out** stay in place: with 9 machines at 1280 px the whole rail
scrolled, and the last machine took the hub group out of sight. A panel
address `/devices` from 0.5 answers with the panel's redirect to `/agents`.

A row holds the icon, a button that opens a small picker of the device icons
under it and writes the pick at once; the status dot; the name, a link to
`/agents/<id>`; the address; the MAC; the status cell; the agent's version;
when the agent was last seen; and the row's actions as ghost buttons:
**Manage**, **Rename**, **Wake**, **Reboot**, **Shut down**, and **Forget**
last in the danger tier. **Rename** turns the name into an input and the
actions cell into **Save** and **Cancel** alone. The actions are
right-aligned in their cell, as the Clients page's are.

The status cell of a reporting machine is five ring gauges, 30 px each, the
integer inside and a label under: CPU, memory, disk, GPU and temperature, in
the tones `device_gauge` uses, the temperature ring warning at 70 and failing
at 85. The GPU ring shows the busiest card and wears a `×N` badge at its
corner when the machine has more than one; a machine with none has no GPU
ring. An offline machine's cell reads `Offline · <ago>`. A machine whose
row holds a token and no static key joined under 0.5, and it stays offline
until its agent is reinstalled and joins again; the panel joins the hub's own
machine again by itself. Its cell reads the words of
`code.hub_key_missing` in place of `Offline · <ago>`
([transport.md](../transport.md), "A peer of 0.5"). The rings move on the
`metrics` event and ask for nothing.

A machine online with no default account is incomplete, its row's
`default_account` empty
([agent/accounts.md](../agent/accounts.md), "A machine with no default"): its
row's status dot is `warn` with no word, the cell of when the agent was last
seen reads `state.incomplete` in place of `state.online`, and its status cell
keeps its rings. The sidebar's machine group shows the same `warn` dot and
`state.incomplete` at the right of the machine's row, where an offline
machine shows `state.offline`. Offline wins, in the sidebar and in the table
alike: an offline machine's row keeps its grey dot and its offline time.

| Rule | Reason |
| --- | --- |
| The table's word goes in the last seen cell, and the dot beside the name stays bare. | The name column is 148 px wide, and a word beside the dot left no room for the name. |
| The last seen column is 104 px wide. | It holds `incomplete` and an offline time such as `7h 00m ago` whole; at 88 px both were cut. |

The page has no filter chips, no legend, no search box, no scan and no drawer.
Its title carries `<n> agents, <m> online`, and its header holds two primary
buttons, both dialogs: **Add by link** (用链接添加), for a machine that joins
on its own, which asks **Name**, the machine's host name when it is left
empty, and whose **Generate link** shows the enrolment link and its QR in
the same dialog, as **New client link** does on the Clients page with no
permission, since an agent's binding has none; and **Add over SSH** (用
SSH 添加), the install dialog with **Host**, **Port**, **User name**,
**Credential**, **SSH key** and **Sudo password**. That dialog's button creates
the machine's row, named by its host until it reports, and starts the install
([protocol.md](../protocol.md), `POST /api/hub/device/add`). An install that
ends without the machine joining takes that row away again, and after a
failed install the dialog's button adds the machine again. Wake-on-LAN stays
on this page: it is a packet on the network and needs no agent
([protocol.md](../protocol.md), `POST /api/hub/device/wake`). The words are
[ui_text.md](ui_text.md), "The Agents page's words".

The dot over the install output shows `exit N` when the output ends with the
line `[exit N]` and the task ended with N, `ok` for 0 and `error` for any other
N. An output that ends with no such line shows `idle` with
`ui.task.stream_closed`.

## The Exposure section on the Network page

The **Exposure** section (开放范围) draws one chip per segment
([hub_components/network.md](../hub_components/network.md), "What answers, and
where"), each a switch, in the design it has for an interface. Each
interface the page lists gives two chips, its IPv4 segment and its IPv6
segment, and each names the segment's network and the interface it is on.
Each overlay engine gives one chip. A chip's tag is its interface's role,
`lan` or `wan`; in server mode an interface has no role and its chips carry
no tag. The section has no **+** and takes no network typed by hand. The
hint under it is `ui.network.exposure_hint` ([ui_text.md](ui_text.md), "The
Network page's words"), and the apply bar is **Apply exposure**. Opening the
agent port to every sender is Direct's switch on the **Access** page, below.

## The cards on the Access page

The **Access** page's header is shaped like the Clients page's: the title,
beside it the badge `ui.overlay.badge`, **{working} of {total} working** /
**{total} 个中有 {working} 个正常**, and at the right the primary button
**+ Add access** / **+ 添加外部访问**. `total` counts the ways in the person
added and `working` the ones among them on as applied and active, the card's
`is_enabled` and `is_active`. The badge is absent while the list is empty,
and the page then holds `ui.overlay.empty` and `ui.overlay.empty_hint` with
the same button under them.

The engine panel draws one card per way in the person added, in the order
added ([hub_components/network.md](../hub_components/network.md), "The list of
the ways in"), with no heading and no group: three to a row in both
editions, one to a row below 720 px. A page with no card switched on says
nothing about it. Every card is shaped alike: its switch stages into
the engine panel's draft and that panel's apply bar turns it on or off, and
pressing the card shows its section under the panel while the card is on as
applied. A card that is off, or switched on and not yet applied, draws
nothing under the panel, the same for every way in; once the relay is applied on,
its section appears with the state it has then, `not_configured` until it is
set up. The engine panel's bar reads **Apply access**
(`ui.overlay.apply_engine`).

**+ Add access** opens the catalog of the ways in, in the module catalog's
frame ("The machine page"): the title with a search box at its right, a row
of filters by technology, **All** first and every other carrying its count,
and a grid of cards, one per row of the view's `kinds`, each the way in's
icon, its name, one line on it, its technology and a check at its top right.
The filters are **Virtual network** / **虚拟网** (NetBird, EasyTier,
Tailscale), **FRP** (SakuraFrp, OpenFrp, ChmlFrp, own frp server), **SSH**
(SSH relay), **Direct** / **直连** (Direct, DDNS) and **Cloudflare**
(Cloudflare Tunnel), in that order; a filter shows while `kinds` holds a way
in under it, so the catalog lists only what this hub runs. Checking a card
writes `POST /api/hub/overlay/kind/add` at once, which puts the way in at
the end of the list switched off, and unchecking writes `kind/remove`. A way
in on as applied is checked and locked, with the badge
`ui.overlay.catalog_enabled`; it is turned off on the page first. The
dialog's foot holds **Close** alone.

| Rule | Reason |
| --- | --- |
| The page lists the ways in the person added, not every way the hub offers. | With eleven ways in, a page of every card is a catalog, not the person's setup. |
| A card in the catalog acts at once, outside the engine panel's draft. | Adding a way in changes nothing on the machine; it is the module catalog's tab, which acts at once the same way. |

An engine section's peer table shows each peer's latency in the same
column whether the path to it is direct or relayed, with the word
`state.relayed` beside the number of a relayed peer. Where the engine gives
no latency for a relayed peer, as NetBird does not, the number is the round
trip the hub measured to the peer's overlay address, one ICMP echo per
peer at the address sampler's interval, `WEB_ADDRESS_SAMPLE_INTERVAL_S`. The
cell is empty while that echo had no answer ([protocol.md](../protocol.md),
`GET /api/hub/overlay/netbird`).

EasyTier's apply bar is disabled while **Manual bootstrap peers** is chosen
and no peer is filled in, with no sentence beside it; the hub refuses that
configuration with `easytier_invalid {field: peers}`. The network secret and
the console address are each a `KeptSecretRow` ("Secrets"): a value typed
there travels with the form's apply, and an empty field keeps the kept one.
**Forget** asks, then writes `POST /api/hub/overlay/easytier/secret/set` or
`config_server/set` with an empty value at once; forgetting the one the
running mode needs stops EasyTier.

Direct's section is one configurable panel, a `settings_group` with its own
apply bar ([ui_text.md](ui_text.md), "Direct's words"): the switch's
description `ui.overlay.direct_switch_hint`, which says that the switch
opens the hub's connection port to every host that can reach the enabled
interfaces; **External address** and **External port**, each with its hint
under it; and **Addresses for
clients**, the `urls` of `GET /api/hub/overlay/direct` in mono, and under
them the sentence its `interface_state` names: none for `added`,
`ui.overlay.direct_addresses_exposed` for `exposed`, and
`ui.overlay.direct_addresses_empty` for `none`. The page words the state
and does not work it out. The bar's label is
**Apply Direct** and its hint `ui.overlay.direct_apply_hint`. The section
shows whether the switch is on or off, so the person states the address
first.

The relay's words are in [ui_text.md](ui_text.md), "The relay's words".

The relay's section holds two panels:

| Panel | Kind | Holds |
| --- | --- | --- |
| Status | visualizing, read from `GET /api/hub/overlay/relay` on the page's 10 s cadence | the state as a `StatusDot` with its word; **Address for clients**, the `url` in mono; **Host key**, the `host_key_fingerprint` in mono with **Forget host key** beside it while one is recorded; `last_error` in mono under the state while it is not empty. No link: the guide page stays in the guide |
| Settings | configurable, a `settings_group` with its own apply bar | **Server**, **SSH port**, **Account**, **Credential** and **Public port**, then the vault picker of the credential chosen. **Credential** is the **Add over SSH** dialog's picker, with its words and the hint `ui.overlay.relay_credential_hint`: **SSH key** shows the picker of the vault's SSH keys, **Password** the picker of its logins, and the request names the one picked as `key_id` or `login_id`, as the install's does. No link to the Credentials page. The bar's label is **Apply SSH relay**, its hint `ui.overlay.relay_apply_hint`, and its warning `ui.overlay.relay_apply_warning` while the relay is `connected` |

The state's tone follows "Status dots and badges": `connected` is `ok`,
`connecting` is `warn`, `disabled` and `not_configured` are `idle`, and every
other state is `error`.

**Forget host key** asks through `useConfirm`: the title `Forget the host
key` / 「忘记主机密钥」, the body `The next connection records the key the
server presents.` / 「下次连接时记录服务器出示的密钥。」, and the button
**Forget** / **忘记**. It acts at once, outside the settings draft, the
way a revocation does ("When an effect happens").

SakuraFrp's, OpenFrp's and ChmlFrp's sections are shaped alike, from the
words in [ui_text.md](ui_text.md), "The frp cards' words"; ChmlFrp's
account panel is OpenFrp's without OpenFrp's two notices. Once the card is applied
on, its section appears with the state it has then, `not_signed_in` until
the person signs in. Each holds three panels, top to bottom:

| Panel | Kind | Holds |
| --- | --- | --- |
| Status | visualizing, read from `GET /api/hub/overlay/<vendor>` on the page's 10 s cadence | the state as a `StatusDot` with its word; **Node**, `node_name`; **Address for clients**, the `url` in mono; `last_error` in mono under the state while it is not empty; `ui.overlay.frp_port_mismatch` while `local_port` is not the connection port |
| Account | SakuraFrp: configurable, a `settings_group` with its own apply bar; OpenFrp and ChmlFrp: buttons that act at once | SakuraFrp: **Access key**, a `KeptSecretRow` ("Secrets") with the hint `ui.overlay.frp_access_key_hint` and the bar **Save access key**; its **Forget** asks, then writes `access_key/set` with an empty key at once. OpenFrp and ChmlFrp, one panel: **Log in** while signed out or expired, which opens `login.authorization_url` in a new tab; while `login.state` is `waiting`, `ui.overlay.frp_login_waiting` with **Open the login page again**, and the page reads the view every 5 s until the state changes; `timed_out` and `failed` worded under the button; **Log out** while signed in; `ui.overlay.frp_login_expired` while `is_login_expired`. Under OpenFrp's panel, always shown, `ui.overlay.openfrp_openapi` and `ui.overlay.openfrp_notice` in the panel's small text; under ChmlFrp's, `ui.overlay.chmlfrp_api` |
| Tunnels | configurable, its own apply bar, shown while signed in | one row per tunnel of `GET /api/hub/overlay/<vendor>/tunnel`, read when the section opens and on **Refresh** in the panel's header: a radio mark, the tunnel's name, the node's name, the region's word and the latency in mono at the right edge, the picked tunnel's row marked; an empty list is `ui.overlay.frp_empty` (`ui.overlay.openfrp_empty` for OpenFrp) with **Open the {vendor} console**, a link to `console_url` in a new tab. The bar's label is **Apply tunnel**, its hint `ui.overlay.frp_apply_hint`, and its warning `ui.overlay.frp_apply_warning` while the state is `connected` |

The state's tone follows "Status dots and badges": `connected` is `ok`,
`connecting` is `warn`, `disabled`, `not_signed_in` and `no_tunnel` are
`idle`, and every other state is `error`. **Log out** asks through
`useConfirm`, with the apply warning's sentence as the body while the state
is `connected`; the access key's **Forget** asks with
`ui.overlay.frp_key_forget_body`.

The own frp server's section holds two panels: Status, as a vendor's with
**Address for clients** and no node, and Settings, a `settings_group` with
its own apply bar holding **Server address**, **Server port**, **Public
port**, **Token** as a `KeptSecretRow` and the **TLS** switch. The bar's
label is **Apply own frp server**, its warning `ui.overlay.frps_apply_warning`
while the state is `connected`. The token's **Forget** asks with
`ui.overlay.frps_token_forget_title` and `ui.overlay.frps_token_forget_body`
and writes `frps/token/set` with an empty token at once. `not_configured` is
`idle`.

## The Services page

An app's row shows its machine's name beside its title, or its first
entry's host when no machine the hub knows is there. Each entry shows its
kind and the local address a client's Apps page shows for it
([client.md](../client.md), "The Apps page"): `<scheme>://<local
name>:<local port><path>` for a `web` entry, and `127.0.0.1:<local port>`
for a `port` entry, with `/udp` after a UDP one. A declared app's `file`
entry, which has no local port, shows its share as `//<host>/<share>`. The
page leaves out a `web` or `port` entry's payload address, since a program
such as VS Code listens on its machine's loopback alone. It shows no `ssh`
entry and no row for a machine's SSH server, which is no app
([protocol.md](../protocol.md), "Apps").

An app's row with a `web` entry carries **Share** (分享), a ghost button
that opens the Clients page's App share dialog with that entry chosen ("The
Clients page"). An app with no `web` entry has no **Share**.

An app's row with a `web` entry carries **Open** (打开), a ghost button at
the row's right before **Share**, with the row's other actions and its
source chip, the one button the page gives an app's page. It opens the
app's first `web` entry in the order the hub lists them, as a client's
**Open** does ([client.md](../client.md), "The Apps page"). A press opens a new
tab at once, asks `POST /api/hub/service/entry/open`, which starts the
hub's app forward for the entry when it has none, and sends the tab to
`<scheme>://<the panel's host>:<port><path>`, with `?tkn=<token>` when the
answer holds a token ([protocol.md](../protocol.md), "The app forwards"). The
button shows a spinner while the request is out. A refusal closes the tab
and writes the code's words on the row's error line. The hub ends an idle
forward by itself, and the page has no **Use** and no **Stop**. A `port`
entry carries no **Open** and shows its address as before, and nothing else
on the row changes.

| Rule | Reason |
| --- | --- |
| **Open** shows while the session's `is_opened_by_client` is false and the page's own address is no client's loopback forward, a loopback host on a port other than the panel's (`isThroughClient` in `origins.ts`), and is disabled while its entry reads unhealthy. | A panel a client opened is reached at the client's loopback forward, a password session there included, and the hub's app forwards are not; the client's Apps page opens the app there. An unhealthy entry has no app to open, as a client's button rule says ([client.md](../client.md), "The button rule"). |
| **Open** is enabled only in a browser on the hub itself, a page whose host is a loopback host on one of the panel's own ports (`isOnHub` in `origins.ts`). On any other page it is disabled, its title `ui.services.open_on_client`. | The app forwards listen on the hub's loopback alone ([protocol.md](../protocol.md), "The app forwards"). An app such as VSCodium opened from another computer through a forward that writes `Host` as `127.0.0.1` sent its WebSocket to the browser's own computer. The client opens the app there. |
| The tab opens before the request and with no `opener`, and goes to the app once the answer comes. | A browser blocks a tab a page opens after it waited for an answer, and the app's page gets no hold on the panel's. |
| **Open** sits at the row's right with **Share**, **Test**, **Delete** and the source chip, and wraps with them; it never sits beside an entry's address. | A row keeps its actions in one place ("Where buttons live"), and one **Open** per app is what a client's Apps page gives. |
| The chip keeps the address a client's Apps page shows. | The forward's port is the tab's alone; a program on another computer keeps the client's address. |

An address of any length stays inside its row at a phone's width, 360 px and
up, in either language, and so does every chip and button of the row. An
entry's chip is one line: its address shows at most 56 characters, fewer
where the row is narrower, and ends in an ellipsis past that, between the
entry's kind and a declared entry's state word, which stay whole. A host
shown beside the title is cut the same way. The chip's and the host's title
hold them whole. **Open**, **Share**, **Test**, **Delete** and the source
badge wrap onto a second line when the title's line is too short for them.

| Rule | Reason |
| --- | --- |
| A long address is cut with an ellipsis after 56 characters, or at the row's edge. | An app's own address fits in 56 characters, and what follows is a path that only makes the row long. |
| The cut is drawn, not written: the text is the whole address. | A copy of the address is the address, and the title shows it on hover. |
| An app's row is one flex line, so each of its parts is as wide as the row. | A row that wraps sizes each part by its widest content, and a chip then grew past the row. |

Below **Files**, the **Terminals** panel (终端) lists the terminal sessions
of every online machine, `terminals` of `GET /api/hub/service`
([protocol.md](../protocol.md), "The sections"), oldest first, one row each:
the session's title; `ui.services.terminal_where {account, machine}`;
`ui.services.terminal_opened {owner, time}`, the owner's name and the
start in the panel's language; `ui.services.terminal_attached {count}`;
and the badges `ui.services.terminal_kept` on a persistent session and
`ui.services.terminal_shared` on a shared one. The row's dot is `ok` while
a window is attached and `idle` while none is. With no session the panel
shows `ui.services.terminals_empty`.

| Rule | Reason |
| --- | --- |
| The panel is visualizing and has no button. | The standard gives the panel no verb on a session: a person ends a client's kept session from a client ([protocol.md](../protocol.md), "`/api/agent/module`"). |
| It lists every session, a client's unshared one among them, and none of a machine that is offline. | The panel is the hub's own viewer, and an offline machine's report is no longer live. |
| The page reads its list again at each `device_report` and `devices` event. | The hub publishes `device_report` when a report's sessions change and `devices` when a machine's channel opens or ends, so the panel moves by itself. |

## The Clients page

The **Clients** page, at `/clients`, is who reaches the hub's machines from
outside the panel, in two panels, **Clients** (客户端), one row per enrolled
device with what each is allowed, and **App shares** (应用分享), one row per
share. The page's header holds two primary buttons, both dialogs, **New
client link** and **New App share link**. **Default permissions**, a
bordered button in the Clients panel's header, opens the default's dialog.

**New client link** (新建客户端链接), in the page's header, opens a dialog in
the install dialog's style that adds one device. It asks **Name** and the
permission, the permission form below with **Follow the default** on, and
its foot holds **Cancel** and **Generate link** (生成链接), the latter disabled
while the name is empty.
The press creates the client's row and its link ([protocol.md](../protocol.md),
`/api/hub/client`), and the same dialog then shows the link in mono with a
copy button, its QR under it, and `ui.clients.enrollment_hint`, which says
the link works for 30 minutes; the form goes, and the foot holds **Close**
alone.

A row whose device has not joined waits: its name carries
`ui.clients.waiting {minutes}` as a badge, the minutes `link_expires_in_s`
leaves, counted down between the page's reads of the list, and its host
name, system and version read `—`. A client's badges, waiting, disabled and
its own permission, stay together on one line after its name, or under it
as one group. Its actions are **Permissions** and **Delete**, whose dialog says
that the link stops working. The hub removes the row when the link expires
unused, and the page's next read drops it; a join makes it an ordinary row
with the permission it waited with.

**New App share link** (新建应用分享链接) opens a dialog in the same style
that makes one share ([protocol.md](../protocol.md), "App shares"). The Services
page's **Share** on an app's row opens the same dialog with the app's `web`
entry chosen ("The Services page").

| Field | Idiom |
| --- | --- |
| **Name** | a text field, required |
| **App** | the panel's picker over `web_share_entries`, each the app's title and its machine's name; a share offers nothing else |
| **Expires** | **1 day**, **7 days**, **30 days** or **Until revoked**, one choice of four, **7 days** chosen at the start |
| **Site** | the picker over `web_share_sites`, the first chosen at the start, and **Another site**, which shows a field for an `https://` address |

While the chosen app's `guest_login` is `run_account`, the dialog shows
`ui.web_shares.run_account_warning {account}` under **App** in the warn tone
([visual.md](visual.md), "Colour carries one meaning each"), `{account}`
being the entry's `visitor_account` ([protocol.md](../protocol.md), "Web
shares"); no other app shows a line there.

| Rule | Reason |
| --- | --- |
| The warning stays under **App** while that app is chosen, and **Generate link** stays live. | A visitor of such an app is signed in as the account the app runs as, and the owner reads that before the link exists; the choice is the owner's. |

Its foot holds **Cancel** and **Generate link**, the latter disabled while the
name or the app is empty.
The press makes the share, and the same dialog then shows the link in mono
with a copy button, its QR under it, and `ui.web_shares.link_once`; for an
app whose `guest_login` is `guest_account`, the guest account's e-mail in
mono with a copy button and `ui.web_shares.guest_hint`. The form goes, and
the foot holds **Close** alone.

The App shares panel lists the shares, newest first, one row each: the
name; the app's title and its machine; when it expires,
`ui.web_shares.expires_in {days}` or `ui.web_shares.until_revoked`; its
state as a dot and its word; `ui.web_shares.online {count}`; for a guest
account, its e-mail in mono with a copy button; and **Revoke** last, in the
danger tier. **Revoke** asks through `useConfirm`, the title
`ui.web_shares.revoke_title {name}`, the body `ui.web_shares.revoke_body`
and, for a guest account, `ui.web_shares.revoke_guest {email}` after it,
and the button **Revoke**; it acts at once, as a revocation does ("When an
effect happens"). A share that ends, at its expiry or by **Revoke**, leaves
the list at the page's next read, and the hub keeps nothing of it
([protocol.md](../protocol.md), "App shares").
With no share the panel shows `ui.web_shares.empty` and its hint.

| Rule | Reason |
| --- | --- |
| The state's tone follows "Status dots and badges": `active` is `ok`, `preparing` is `warn`, `unavailable` is `idle` and `failed` is `error`, with the code's words under the row. | A share's word is read at a glance beside its count. |
| The panel reads `GET /api/hub/client` on the list cadence, so the count and the state move by themselves. | A share's visitors come and go while the page is open. |
| A visitor has no row anywhere in the panel. | The share is what the owner manages: one press ends every visitor's access. |

**The permission form.** One form, `client_permission_form.tsx`, edits
every permission ([protocol.md](../protocol.md), `/api/hub/client`): the
default's dialog, a client's row, and the client link dialog. It reads
`permission_kinds` and `permission_rows` from `GET /api/hub/client` and
works out no row itself.

| Part | What it holds |
| --- | --- |
| **Follow the default** | in a client's row and in the link dialog: a switch that, while on, shows the default's values and sends none of its own |
| a kind | one line per kind in `permission_kinds` order: its switch, and for every kind but **Virtual network** and the panel the chip **All agents**, which opens the machine checklist under the line |
| **Choose per app** | a switch at the form's foot, the fine mode of [protocol.md](../protocol.md), `/api/hub/client`; off, the form is the coarse mode. While it is on, each kind with rows lists them under its line, one line per row: the row's title, its machine's name and a switch |
| a row's switch | shows what the judging function gives the row now. A press stores the row with the value it then shows, and a stored row has **Follow the kind**, a ghost button that takes it out again |

| Rule | Reason |
| --- | --- |
| Every kind has the same two positions, and a row has the same two. | On is the hub handing the credential and signing the client in; nothing in between asks for a password. |
| The form opens with **Choose per app** on when the permission's `entries` holds a row, and off otherwise. | The coarse mode is what most permissions need, and a permission with exceptions shows them at once. |
| Turning **Choose per app** off takes every stored row out at the apply, and the apply bar's warning says so while it is off with rows stored. | A row the mode hides still decides its app. |
| A kind lists every app of its kind on every machine, whatever its chip names. | A row is how one app on a machine the kind leaves out is given. |
| An app with entries of two kinds is a row under both, and a press on either switches both. | The two lines are one id ([protocol.md](../protocol.md), `/api/hub/client`). |
| A kind with no rows yet shows `ui.clients.rows_empty` under its line while **Choose per app** is on. | A kind with nothing published reads as empty, and its line keeps its place. |

## The Credentials page

The **Credentials** page, at `/credentials`, holds four sections: **SSH
keys**, **Logins** and **Tokens**, the secrets the hub is given, and
**Generated by the hub** (中枢生成的), the ones it made for the machines
([protocol.md](../protocol.md), `/api/hub/credential`).

**Generated by the hub** lists one block per machine, under the machine's
name, and in it one row per secret:

| Row | Its value | Its buttons |
| --- | --- | --- |
| `ui.credentials.smb_password {account}`, one per account the machine's file share enables | masked, the password in mono after **Reveal** | **Reveal** / **Hide**, **Copy**, **Rotate** |
| `ui.credentials.seat_password`, while the machine's Remote desktop module has one | the same | the same |
| `ui.credentials.ssh_key {account}`, one per account the machine's SSH server enables | its fingerprint, `SHA256:<base64>`, in mono and in the clear | **Copy**, which copies the fingerprint, and **Rotate** |

| Rule | Reason |
| --- | --- |
| **Reveal** and **Copy** of a password each send `generated/reveal`, which the hub logs; **Hide**, and leaving the page, drop the value. | A person types a password by hand now and then, on a machine with no client or in a plain RustDesk viewer, and a log shows when one was read. |
| An SSH key shows its fingerprint and never its private half. | The fingerprint is what a person checks a key against, and the private half belongs to the clients the hub hands it to. |
| **Rotate** asks through `useConfirm`, the title `ui.credentials.rotate_title {name}` and the body for its kind, `ui.credentials.rotate_smb_body`, `ui.credentials.rotate_seat_body` or `ui.credentials.rotate_ssh_body`, and acts at once on **Rotate**, as a revocation does ("When an effect happens"). | A secret that leaked, or that a removed client copied, ends with one press, and the dialog says what stops working. |
| The section shows `ui.credentials.generated_empty` while no machine has a generated secret. | The list fills by itself as modules are enabled. |

## The machine page

The machine page, `/agents/<id>`, is one managed machine: what it does now,
what it hosts, and its agent. Its header holds the machine's name, its
online dot, `warn` and labelled `state.incomplete` on an incomplete machine
("The Agents page"), the chip `ui.machine.agent_version` with the agent's version,
the system and the architecture, the host name and the address, and at the
right one bordered `button`, **Agents** (`ui.nav.devices`), back to the
table. Three sections follow, top to bottom; what each reads is
[protocol.md](../protocol.md), "The agent group":

| Section | Holds |
| --- | --- |
| **Monitor** (`ui.machine.monitor`) | four number tiles, uptime, load over 1, 5 and 15 minutes, disk and temperature, the last two toned by their thresholds; then the CPU and memory charts, one chart per GPU, and the process table; an offline machine shows `ui.device_monitor.waiting` alone, and a machine that joined under 0.5 the words of `code.hub_key_missing` in its place |
| **Modules** (`ui.machine.modules`) | **Available accounts**, then **Module configuration** |
| **The agent** (`ui.machine.agent`) | four rows, the version, the platform, the host name and the last report; and two bordered buttons, **Update agent** and **Reinstall**, the latter opening the **Add over SSH** dialog for this machine. Forgetting a machine is on the Agents page alone |

A machine that has not reported yet shows its name and `ui.device_monitor.waiting`
in each section, and an id the hub holds no row for shows
`ui.machine.not_found` with the **Agents** button alone.

**Available accounts** (`ui.accounts.title`) is the machine's accounts the
person added ([agent/accounts.md](../agent/accounts.md), "Available accounts"). A
new machine shows none, with `ui.accounts.empty` and its hint; **Add**, a
bordered `button` at the panel's top right, opens the inline form under the
list, the panel add of "Inline forms", lit with the accent frame:

| Field | Idiom |
| --- | --- |
| **System account** | the panel's own picker over the accounts the machine reports that are not yet available, `system_accounts` |
| **Password** | on a Windows machine alone, a password field kept in the vault as the account's login; left empty on an edit, the login stays |
| **Share path** | a text field showing the account's home as its placeholder, with **Browse…** opening the path window in its folder mode; left empty, it sends empty and the default holds |
| **Shell** | a text field showing the account's login shell as its placeholder, PowerShell on Windows, with **Browse…** opening the path window in its file mode; left empty, it sends empty |
| **AI tools use the hub's gateway** (`ui.accounts.ai_tools`) | the AI tools block below |

The AI tools block holds one row per tool or app of the account's
`tool_configs` ([agent/accounts.md](../agent/accounts.md), "The AI tools and
what follows them"), under two tabs:

| Part | Holds |
| --- | --- |
| The tabs | **Coding agent** (`ui.ai_tools.coding_agent`), every tool of [agent/ai_tools.md](../agent/ai_tools.md), "The tools", in that order; and **Other apps** (`ui.ai_tools.other_apps`), the apps that account has: SiYuan, and on the default account Hermes WebUI, Ayakaleaf and AstrBot. Each tab's label carries a count chip, the rows on and the rows in the tab, `on/total`; a tab with no row is not drawn, and with one tab left the bar shows no tab |
| The bar | **All on** and **All off** (`ui.ai_tools.all_on`, `ui.ai_tools.all_off`), ghost buttons at the bar's right, turning every row of the open tab on or off |
| A row | a `ToggleSwitch`, the tool's icon (`images/icons/modules/<module>.svg`, the generic glyph for a tool with none) and its name; while it is on, its pickers in two aligned columns of a fixed width: Claude Code's four slots over two lines and under them its `ToggleSwitch` `ui.ai_tools.cache_time`, on unless the row holds `is_cache_time_automatic` false ([hub_components/ai.md](../hub_components/ai.md), "Claude Code's cache time"), Codex's model and effort, every other tool's model and Ayakaleaf's; DeepSeek Harness, SiYuan, Hermes WebUI and AstrBot have none. Each picker's first choice is `ui.ai_tools.gateway_default` |
| The list | the rows in a frame of their own, eight rows high, the rest scrolled inside it |

While the gateway serves no model, a row that is off cannot be turned on,
and `code.gateway_not_serving`'s words stand under the block.

**Cancel** and **Save** sit at the form's bottom right. **Cancel** drops
the edits and closes the form; **Save** writes the account and closes it.
**Save** of a new account, or of a new Windows password, has the agent test
the account first, and a refused test keeps the form open with the words of
its code under it.
A row shows the account's name, and while one of its tools' rows is on the result as a
`StatusDot` with a word, with **Edit** and **Remove** at its right, its
content centred; **Edit** opens the same form in the row's place. **Remove**
asks through `useConfirm`, the body naming the modules that lose the
account (`ui.accounts.remove_body`, or `ui.accounts.remove_body_none` when
none enables it).

The default account's row ([agent/accounts.md](../agent/accounts.md), "The
default account") carries `ui.accounts.default`, a plain `badge` after the
name, and **Edit** alone. The **Save** of the first account added to a
machine with no default asks through `useConfirm` first: the title
`ui.accounts.default_title {account}`, the body
`ui.accounts.default_body {account}`, and the confirming button
`ui.accounts.make_default`; **Cancel**, Escape and the backdrop write
nothing.

| Rule | Reason |
| --- | --- |
| The default's row has no **Remove** at all, as a hub container's row of **Running now** has none of the buttons that do not apply to it. | A button the hub always rejects is no control, and the chip says which row it is. |

**Module configuration** (`ui.modules.tabs_title`) is a left and right
split: on the left a vertical, scrollable list of the machine's modules, the
rows `GET /api/agent/module` marks `is_shown`, the first one picked when the
page opens and the picked one kept in the address as `?module=`, each
row the module's icon (`images/icons/modules/<module>.svg`, the generic glyph
for a module without one), its title and its state dot, with a circle
holding an exclamation mark in the warn tone left of the dot on a row that
reads `is_obsolete`, labelled `ui.modules.obsolete` (the tab's Obsolete chip
carries the same circle), and a warning triangle in the error tone left of
the dot on a row whose `conflict` is not null, labelled
`ui.modules.conflict_mark`, and under it **+ Add module**, a
bordered button as wide as the list; on the right the picked module's tab.
A tab reads, top to bottom: its state line, which holds the module's title,
its chips and its state; `ui.modules.log_title` and the
log box; `ui.modules.config_title` and the module's panel, which **Configure**
opens and **Hide configuration** closes; and the buttons **Install**,
**Start**, **Stop**, **Uninstall** and **Configure** at the bottom, aligned
to the right edge. Once a module is installed it is a service: **Start** starts
it and **Stop** stops it, whatever instances it has. **Configure** opens the
panel and writes no `want`, after the first import of Gitea or Containers, and
the module stays as it is until its **Start** ([protocol.md](../protocol.md), "The
modules section, one entry per module").

While the machine has no default account, every
tab's buttons, every apply bar and **+ Add module** are disabled, as while
the agent is offline, and each apply bar shows `ui.modules.default_needed`
in place of its hint. Each tab keeps its state, its steps and its log, and
**Available accounts** stays live ([agent/accounts.md](../agent/accounts.md), "A
machine with no default").

An address with `?module=<name>&configure=1` opens the page on that tab with
its panel open, as **Configure** opens it; picking another tab takes
`configure` out of the address. The engine rows of the AI page link there
("The Sources panel of the AI page").

The chips are `badge`s between the title and the state, in the table's
order, each plain but the obsolete chip, which wears the warn tone
([visual.md](visual.md), "Colour carries one meaning each"); what each means
and which install method reads as which source is
[agent/module_install.md](../agent/module_install.md), "The source chip and the
kind chip", and their words [ui_text.md](ui_text.md), "The machine page's
words":

| Chip | What it reads |
| --- | --- |
| source | the row's `source`, the word the hub derives from the install method of the module's entry for the machine's platform; a word outside the four shows no chip |
| kind | the row's `kind`, the word the hub's description table names for the module: System service, Account service or Program; a word outside the three shows no chip |
| capability | the row's `capabilities` in one chip, each word in the hub's order joined by ` · `, Command line · Network app · Desktop ([agent/module_template.md](../agent/module_template.md), "Capabilities"); a word outside the three is left out, and an empty list shows no chip |
| upgrade only | `ui.modules.forward_only` on a row whose `is_data_forward_only` is true, after the capability chip; none on any other row |
| no digest | `ui.modules.no_digest` on a row whose `is_digest_checked` is false, after the upgrade only chip; none on any other row |
| obsolete | `ui.modules.obsolete` in the warn tone on a row whose `is_obsolete` is true, last, left of the state ([agent/module_install.md](../agent/module_install.md), "A module no longer supported"); none on any other row |

A tab whose row reads `is_obsolete` has **Install** disabled, with
`code.module_obsolete`'s words as its reason, and **Start** disabled while
the machine does not report the module `installed`, `stopped` or `running`.
**Stop** and **Uninstall** follow its state as on any tab, and its version
reads locked, with no **Automatic update** and **Install another version…**
disabled; the hub refuses `version/set` and `auto_update/set` on it.

In a window 880 px wide or narrower, or one no wider than it is tall, the
split is one column. The module list is then one row above the picked
module, and that row scrolls sideways.

**+ Add module** opens the module catalog, a dialog in the install dialog's
frame, wider: the title with a search box at its right, a row of activity
filters (`ui.module_catalog.category_<id>`, **All** first), and a grid of
cards, one per module `GET /api/agent/module/catalog` lists, every module
the hub has a manifest of but one no longer supported on a machine without
it ([agent/module_install.md](../agent/module_install.md), "A module no
longer supported"), each the module's icon,
its name, one line on it, a check at its top right, and at its foot its
activity and its capability chip, as on the machine page's tab. A card
whose entry reads `is_obsolete` adds `ui.modules.obsolete` in the warn tone
at its top right, left of its activity, and its check is disabled while the card is unchecked.
A card of a module that requires another
([agent/module_install.md](../agent/module_install.md), "Dependencies") shows
`ui.module_catalog.requires` under its line with the required modules'
titles, whether they are installed or not. Checking a card adds its tab, and unchecking takes
it away; Terminal, Remote desktop and the SSH server are checked and locked,
since the agent carries them, a module installed on the machine stays
checked, and a module the machine cannot run is greyed out. The dialog's
foot holds **Close** alone.

The filters are the docs site's twelve categories, in its order, and the
cards of each follow the README's order:

| Filter | Modules |
| --- | --- |
| `ai_agent` | Claude Code, Codex, OpenCode, DeepSeek Harness |
| `ai_harness` | CloudCLI, Codeg |
| `ai_assistant` | Hermes WebUI |
| `ai_chatbot` | AstrBot |
| `ai_local_model` | Ollama |
| `ai_image_video` | ComfyUI |
| `ai_editor` | VS Code, VSCodium, code-server |
| `ai_paper` | Ayakaleaf |
| `ai_notes` | SiYuan |
| `code_hosting` | Gitea |
| `system_access` | Remote desktop, File share, Terminal, the SSH server |
| `containers` | Containers |

A tab of the account layer, File share, Terminal, the SSH server, VS Code,
VSCodium, code-server, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, SiYuan and the ten command line programs, holds **Enabled accounts**
(`ui.modules.enabled_accounts`) in its panel: one check row per available
account, Terminal's showing each account's shell and the file share's each
account's share path. The default account's row comes first, checked and
disabled, with `ui.accounts.default` after its name
([agent/accounts.md](../agent/accounts.md), "The default account"). The panel is configurable, with its apply
bar; an account checked goes to the end of the order, and each row shows the
module's own field, its running dot and its code's words. Terminal's row shows
`state.ready` in place of its running dot while the module reads `running`,
since a terminal runs no program until a person opens one, and its apply waits
for the module's state alone. The bar's hint is
`ui.modules.stopped_hint` while the module's `want` is not `running`, and the
module's own hint otherwise, on every tab but Terminal's, the SSH
server's and the command line programs', which have no **Start**. An apply starts nothing on a module not
running and writes no `want` there, and its bar waits for the `want` the
module has. A
running module of this layer with no enabled account reads
`state.running_no_accounts` on its tab's state line. The tabs of the
machine layer,
Remote desktop, Gitea, Ollama, ComfyUI, Containers and the container modules, hold no
accounts. No module asks for a port: the agent takes them.

The tab of a command line program, Codex, Claude Code, OpenCode, Grok Build,
MiniMax Code, Qoder CLI, Copilot CLI, Gemini CLI, pi or Antigravity CLI
([agent/modules/codex.md](../agent/modules/codex.md),
[agent/modules/claude_code.md](../agent/modules/claude_code.md),
[agent/modules/opencode.md](../agent/modules/opencode.md),
[agent/modules/grok_build.md](../agent/modules/grok_build.md),
[agent/modules/minimax_code.md](../agent/modules/minimax_code.md),
[agent/modules/qoder_cli.md](../agent/modules/qoder_cli.md),
[agent/modules/copilot_cli.md](../agent/modules/copilot_cli.md),
[agent/modules/gemini_cli.md](../agent/modules/gemini_cli.md),
[agent/modules/pi.md](../agent/modules/pi.md),
[agent/modules/agy.md](../agent/modules/agy.md)), draws
**Install**, **Uninstall** and **Configure** alone at the bottom, since it
has no **Start** or **Stop** ([agent.md](../agent.md), "The
kinds of module"). Its state line reads `state.ready` in place of
`running`, as Terminal's rows do, with or without an enabled account, since
a program runs only when a person runs it. A program the machine reports
`installed` while the hub holds no `want` has **Install** live, which writes
`running`, and so does a program that reads `failed` while its `want` is
`running`.

| Part of the panel | Idiom |
| --- | --- |
| **Enabled accounts** | one check row per available account, configurable, with its apply bar, `ui.codex.apply`, `ui.claude_code.apply`, `ui.opencode.apply`, `ui.grok_build.apply`, `ui.minimax_code.apply`, `ui.qoder_cli.apply`, `ui.copilot_cli.apply`, `ui.gemini_cli.apply`, `ui.pi.apply` or `ui.agy.apply` its button and `ui.program.apply_hint` its hint; the apply waits for the module's state alone, since no account runs an instance |
| An enabled account's row | as last reported: the module copy's version; the account's AI tools state in the words of its row under **Available accounts**, shown and never set here |
| The AI tools state | `state.ai_tools_switched` or `state.ai_tools_switched_back`, and `state.ai_tools_switched_back` for an account the machine has not reported, whose tools keep their own settings; a failure in its code's words, read with the module's own tool row of the account, `is_ai_tools_enabled` on the module's row, so a failed switch back reads `ui.ai_tools.switch_back_failed` |
| The version line | shown while the module's own copy is on the machine; **Install another version…** picks the version of that copy |

| Rule | Reason |
| --- | --- |
| The panel shows each account's AI tools state and holds no switch for it. The account's form under **Available accounts** is the one place it is set. | Installing a program changes no switch, and one form per account holds the account's settings ([agent/accounts.md](../agent/accounts.md), "Available accounts"). |
| **Install** and checking an account put the module's copy first on the account's `PATH`, with no read of another copy and no dialog. | The machine is taken as a clean one ([agent.md](../agent.md), "Parallel, never take over"). |

The File share tab's panel holds two panels, one under the other, one for
each kind of share ([agent/modules/file_share.md](../agent/modules/file_share.md)):

| Panel | Idiom |
| --- | --- |
| **Home shares** (`ui.samba.home_shares`) | the tab's **Enabled accounts** under this title, with `ui.samba.home_shares_hint` under it: one check row per available account showing its share path, one Home share per checked account; configurable, with its apply bar |
| **Folder shares** (`ui.samba.folder_shares`) | one row per folder share, with `ui.samba.folder_shares_hint` under the title, and `ui.modules.stopped_hint` under it while the module's `want` is not `running`, and **Add** (`ui.samba.folder_add`), a bordered `button` at the panel's top right that opens the inline form under the list, the panel add of "Inline forms", lit with the accent frame |

| Field of the folder share form | Idiom |
| --- | --- |
| **Name** (`ui.samba.folder_name`) | a text field; an edit shows the name and does not change it |
| **Folder** (`ui.samba.folder_path`) | a text field with **Browse…** beside it, opening the path window in its folder mode |
| **Accounts** (`ui.samba.folder_accounts`) | one checkbox per account **Home shares** enables, in its order |

**Cancel** and **Save** sit at the form's bottom right, and **Save** is
disabled while the name or the folder is empty or no account is checked.
**Save** writes at once, `folder_share/add` or `folder_share/set`
([protocol.md](../protocol.md), "`/api/agent/module`"), as the form of
**Available accounts** does. A refused **Save** keeps the form open with
what was typed and shows the refusal's words under it, a folder the
machine reads as no real folder, `share_path_missing` or `share_path_link`,
among them ([agent/modules/file_share.md](../agent/modules/file_share.md), "A
share's folder"); the account form shows the same two for its share path,
and **Home shares** under its apply bar for an account it checks. A row shows the share's name, its folder in
mono and its accounts, with **Edit** (`ui.samba.folder_edit`) and **Remove**
(`ui.samba.folder_remove`) at its right; **Edit** opens the same form in the
row's place. **Remove** asks through `useConfirm`, the title
`ui.samba.folder_remove_title {name}` and the body
`ui.samba.folder_remove_body {path}`, and acts at once. With no folder share
the panel shows `ui.samba.folder_empty`. While **Home shares** has no
account applied, **Add** is disabled with `ui.samba.folder_no_accounts` as
its reason. A share whose folder went away keeps its row, and a Home
share's account stays checked; the module row reads `share_path_missing`
for it until the folder is back, when the share is served with no press,
or until the person removes the share or unchecks the account.

| Rule | Reason |
| --- | --- |
| **Folder shares** writes each add, edit and remove at once and has no apply bar, while **Home shares** stages. | A folder share is a record the person adds, as an available account is; the Home shares are the module's one setting. |
| The checkboxes list the accounts **Home shares** enables as applied, not the draft. | A folder share's account logs in with the SMB user that enabling the account makes. |
| A folder share's name does not change after **Save**. | A permission's row and a client's mount name the share by it ([protocol.md](../protocol.md), `/api/hub/client`). |

A module the machine reports `installed`, `stopped` or `running` while
the hub holds no `want` for it, as after a reset or a new join on a machine
that kept its modules, has **Start** live, whatever its state; the press
gives it the `want` `running`, and an apply of its configuration writes no
`want`, except `running` on a module that reads `running`, whose panel's hint
and bar then read `running` too ([protocol.md](../protocol.md), "Taking over a
machine").

A module the machine reports `queued` is in transit, as `installing` and
`uninstalling` are: every button of its tab is disabled until the machine
reports another state, and the tab names what it waits for by the row's
code ([agent.md](../agent.md), "Step locks"). Every button of a module's tab is
also disabled while its row's `task` runs, a configure task's among them.
The **Cancel** of a first install, below, is the one exception to both.
After a press, the tab's optimistic step holds until the machine reports the
module in a state other than the one it showed at the press, at most two
minutes. The step reads the press's own word: `state.installing` after
**Install**, `state.uninstalling` after **Uninstall**, `state.starting`
after **Start** and `state.stopping` after **Stop**. A tab reading
`state.starting` or `state.stopping` is in transit, as one reading
`queued` is.

A module's tab shows its task's steps under the state line, one line each
in the plan's order: done, running, waiting with the words of what it waits
for, such as "waiting for the package manager, held by File share", and not
yet run. A failed step reads in the error tone with its code's words under
it. A wait's words and a failure's words show under their step, and no
notice of the tab repeats them. The notice at the top of the tab words a
row's code where the step list does not. Such a row has no task, as an
`absent` row with a code or a failed row after the agent restarted
([agent.md](../agent.md), "A failure outlives a restart"), or is a failed row
whose next task runs. A `stopped` row whose `want` is not `stopped` words its
code in the notice too. So does a `running` row, in the warn tone, whether a
task runs or not. Its code names what the module leaves out while it runs, as
a share the file share leaves off the server
([agent/modules/file_share.md](../agent/modules/file_share.md), "A share's
folder"). A failed row's notice opens with the step its `step`
names, `ui.modules.failed_step` with that step's words, and the code's words
under it keep their line breaks, as they do under a step. A `reboot_required`
row words its code in the notice
alone, beside **Restart now**, and its `restart` step reads waiting with no
words under it. A step's words are
`ui.modules.step.<name>` with its params, or an artifact's or an image's
own words ([ui_text.md](ui_text.md), "A module task's words"), a lock's
`ui.modules.lock.<lock>`, and a wait's the code catalog's. A finished
task's steps stay until the next task starts. The module list shows `<i>/<n>`,
the running step's index and the plan's length, beside the spinner of a row
whose task runs ([agent.md](../agent.md), "The steps").

A module reported `install_failed` has an `error` dot in the module list.
Its tab reads `state.install_failed` beside the same dot, and shows the
code's words as a `failed` module does. **Install** and **Uninstall** are
live, and **Start**, **Stop** and **Configure** are not:
**Install** runs the install again, and **Uninstall** removes what the
install left ([agent.md](../agent.md), "An install that fails ends
install_failed"). That install has ended, so the row has no **Cancel**.

While a module's first install runs, **Install** reads **Cancel**
(`ui.modules.cancel`) in the same place, in `button--danger`, the tier of a
button that removes something ([visual.md](visual.md), "Colour carries one
meaning each"). A first install is a row reading `installing` or `queued`
whose `task` runs and whose plan holds a `verify` step, and not both `pull`
and `start`. The row names no kind of plan, and only an install plan holds
`verify` ([agent.md](../agent.md), "The steps"). A first start with a long step
counts as a first install: a row whose `task` runs and whose plan holds no
`switch`, and that either reads `running`, `installed`, `installing` or
`queued` with `npm {account}` in its plan and no instance in
`details.instances` reading `is_running`, or reads `installed`, `installing`
or `queued` with both `replica_set` and `tex` in its plan; Hermes WebUI's
and AstrBot's `first_start` hold neither and have no **Cancel**.
Every module has this one behaviour:

| Rule | Reason |
| --- | --- |
| **Cancel** shows while the task waits for a step lock or a required module, and on a `reboot_required` row beside **Restart now**. A Cancel restarts nothing, and the Windows features stay on, as an uninstall leaves them. | An install that waits is one a person can leave. |
| **Cancel** shows through every step of a first start with a long step, in the words and the dialog of a first install. `npm {account}` runs 2 to 3.5 minutes on Linux, 14 minutes in the Windows lab and at most four hours there, and `tex` 4 to 5 minutes. | A person who pressed **Start** on a module the machine never ran can leave it as they can leave its install, and every button would otherwise stay off for that long. |
| A version switch shows no **Cancel**, and its buttons stay disabled: a plan holding `switch`, and a container module's plan holding both `pull` and `start`. So does any other task on a module already running. So does a plan holding `npm {account}` while another account's instance runs, since **Cancel** uninstalls the whole module. | The machine holds the module's data then. |
| **Cancel** asks through `useConfirm`: the title `ui.modules.cancel_title`, the body `ui.modules.cancel_body`, under it the row's `uninstall_data` line, and the buttons `ui.modules.cancel_confirm` and `ui.modules.cancel_keep`. The line's tone and the confirming button follow `is_deleted`, as in the **Uninstall** table below. Escape and the backdrop keep installing. | Two buttons that both read as cancelling leave the person guessing, and outside a dialog means cancel the dialog. |
| The confirming button sends `POST /api/agent/module/uninstall`, the route and the `want` of **Uninstall**. The running step ends as it would, no further step runs, and the new plan removes what the install left ([agent.md](../agent.md), "A newer entry while a task runs"). | **Cancel** waits for the running step, since a step cut in the middle leaves its work half done. |
| A row whose `want` is `absent` while its first install still runs reads `ui.modules.cancelling` on the same button, disabled. The page reads this from the row, and a reload shows it. | A press's memory ends with the page. |
| The step list follows the report until the row reads `absent`. The new plan's one `uninstall` step reads as any uninstall on the row, so a page that showed `ui.modules.cancelling` keeps it until the uninstall ends, and a page opened during that step shows any uninstall's buttons. | The row names no first install once the plan is the uninstall. |
| **Uninstall** is disabled while a first install runs. | Before the install ends, **Cancel** is what removes it. |
| A **Cancel** of a module leaves the modules it requires as they are. A **Cancel** of a module that another module whose `want` is not `absent` requires is refused `module_in_use {modules}`, as an **Uninstall** of it is. The words show as a notice under the buttons, and **Cancel** stays live. | The other module's task waits for it, and a Containers started for a container module may serve others. |

A module reported `installing` with a code shows the code's words under its
waiting step, `reboot_required` excepted, and its buttons stay disabled as
for any module in transit, the **Cancel** of a first install excepted. A
module reported `absent` with a code shows the code's words as a notice at
the top of its tab, and its buttons are those of any `absent` module. A
`reboot_required` row shows the same notice with **Restart now**
(`ui.modules.restart_now`), which asks through `useConfirm`
(`ui.modules.restart_title`, `ui.modules.restart_body`) and sends `POST
/api/hub/device/reboot`. The agent never restarts the machine itself, and
the install goes on after the restart with no press ([agent.md](../agent.md),
"Status is typed"). A row in transit that requires a module reading
`reboot_required` shows that module's notice with the same **Restart now**,
since its own step only waits.

**Install** on a module that requires a module the machine reports
`absent` asks through `useConfirm` first: the title
`ui.modules.install_title`, the body `ui.modules.install_requires_body`, the
required modules that are absent listed one to a line, the question
`ui.modules.install_requires_question`, and the buttons `ui.confirm.yes` and
`ui.confirm.no`. **Install** on any other module acts at once, with no
dialog, except for the numbers below.

**Install** on Containers or on a module that requires it, on a Windows or
macOS machine whose Run settings the hub does not hold yet, asks for the
numbers of the default account's Podman machine before anything installs
(`components/containers_account_modal.tsx`). The **Yes** of the dialog above
opens it; Containers itself opens it alone. Run settings already held ask
nothing, and Linux never asks.

| Part | Idiom |
| --- | --- |
| Title | `ui.containers.run_title` |
| **CPUs**, **Memory (GiB)**, **Disk limit (GiB)** | one row, the Run settings' three fields with their least values, words and refusals (`components/containers_machine_fields.tsx`), each filled with the number `podman/new_machine` reads: half the CPUs, the default memory, and the disk the default account's machine has with `ui.containers.run_disk_hint` under it, or else 100 GiB |
| The memory hint | `ui.containers.run_memory_need {need}` under **Memory (GiB)** while `need_gib`, which counts the module being installed, passes the field, or the default memory while the field is 0 |
| Buttons | `ui.confirm.cancel` and `ui.modules.install` |

The dialog holds none of the Run settings' words about 0 or about what a change
costs: `ui.containers.run_default_hint`, `ui.containers.run_restart_warning` and
`ui.containers.run_wsl_warning`.

**Cancel**, Escape and the backdrop write nothing and install nothing, and
the first dialog's **Yes** counts for nothing. **Install** sends `machine/set`
with the numbers shown, then the press itself, and a refusal shows in the
dialog and installs nothing. A `podman/new_machine` read that fails shows
`ErrorPanel` with its retry in place of the fields, and **Install** stays
disabled ([agent/modules/containers.md](../agent/modules/containers.md), "The
account and its machine").

**Stop** on the File share asks through `useConfirm` first, with the title
`ui.samba.stop_title`, the body `ui.samba.stop_body`, and the buttons
`ui.confirm.cancel` and `ui.modules.stop`, and **Stop** on any other module acts
at once.

**Uninstall** opens one dialog for every module
(`components/module_uninstall_modal.tsx`), with the module's data paths in it,
the row's `data_paths`
([protocol.md](../protocol.md), "`/api/agent/module`"):

| Part | Idiom |
| --- | --- |
| Title | `ui.modules.uninstall_title {module, device}` |
| The first line | `ui.modules.uninstall_always`: the module's programs and services always go, and the boxes choose the data |
| The paths | three groups in this order, each under its `.section_label` and only when it holds a path: `ui.modules.uninstall_group_data`, the module's own data, each path in mono with its size at the right when the row gives `size_bytes`, and a directory listed beside parts of its own with `ui.modules.uninstall_rest` before its size, since it stands for the rest of it ([protocol.md](../protocol.md), "`/api/agent/module`"); `ui.modules.uninstall_group_account_data`, each account's folder with the account's name at the right; `ui.modules.uninstall_group_service_account`, each account the module made, its name in mono with its home at the right. Each path has a checkbox, and every box is checked when the dialog opens |
| No data | a row with no `data_paths` shows `ui.modules.uninstall_no_data` in place of the groups |
| Buttons | `ui.confirm.cancel`, and the confirming `button--danger` whose label follows the boxes: `ui.modules.uninstall_delete {count}` while two or more are checked, `ui.modules.uninstall_delete_one` for one, `ui.modules.uninstall_keep` for none, and `ui.modules.uninstall` on a module with no data |
| The press | `POST /api/agent/module/uninstall` with `delete`, the `id` of each checked path; an unchecked path stays on the machine |

The manifest's `uninstall_data` line stays the **Cancel** dialog's line of a
first install. A module the agent carries has no **Uninstall**.

**A person's conflicting copy.** A module row whose `conflict` is not null
reports a copy of the module's software the person installed that the module
cannot run beside: Ollama's, the remote desktop's RustDesk, and on Windows
VSCodium's, OpenIDEA's or Grok Build Desktop's ([agent.md](../agent.md), "A
conflicting copy"). Its tab:

| Part | Idiom |
| --- | --- |
| The line | under the tab's title and chips, before the steps and the version line: the warning triangle and `ui.modules.conflict_found {name, version, source}` in the error tone, `source` worded `ui.modules.conflict_source_package`, `ui.modules.conflict_source_script` or `ui.modules.conflict_source_app` |
| **Remove the conflicting install** (`ui.modules.conflict_remove`) | a bordered `button--danger`, the one button of the tab's action row, at the right edge where the module's buttons stand; a tab of a module the agent carries shows the button in a row of its own. The first press arms it: its label turns to `ui.modules.conflict_remove_armed`, and it is filled in the error colour with its text in the background colour, as the clients' armed button is ([../client.md](../client.md), "The button rule"). The second press within 5 seconds sends `POST /api/agent/module/conflict/remove` ([protocol.md](../protocol.md), "`/api/agent/module`"). After 5 seconds, or on another tab, the button is unarmed again. It is disabled while the agent is offline, the machine has no default account, a press is on its way, or the module is in transit |
| The module's buttons | not shown: **Install**, **Start**, **Stop**, **Uninstall** and **Configure**, and the version block's **Update**, **Install another version…**, **Automatic update** and its components; the version line stays |
| The module's panel | disabled, its apply bars reading `ui.modules.conflict_first` as their reason, the remote desktop's switch among them; the RustDesk card's **Reset seat password** disabled with the same reason on hover, and the AnyDesk and TeamViewer cards as they are |
| After the removal | the row's `conflict` reads null: the line, the list's mark and the red button go, and the module's buttons come back as the row's state says |

Gitea, Containers and the file share take a person's copy over and never
show a conflict.

A module whose last report is `failed` keeps the button of what it was
asked for live: **Install** while its `want` is `installed`, **Start** while
it is `running`, **Stop** while it is `stopped`, and **Uninstall** always.
A `failed` row whose code is `module_needed` keeps **Start** live whatever its
`want`.
That press tries the same step again ([agent.md](../agent.md), "A retry is the
same press again"); there is no other retry button. A `failed` Containers
keeps **Stop** live whatever its `want`, on every system: it ends the retries
of Containers' keeper ([agent/modules/containers.md](../agent/modules/containers.md),
"The keeper") and keeps the module. A module panel's apply on a refused
configuration tries again the same way, and **Configure** only opens the
panel. A
press, or a module panel's apply, on a module whose state is not its `want`
after the press asks the machine to apply it again, as **Start** on a module
that reads `installed` while its `want` is `running` does. A press on a
module that reads its `want` asks for nothing new.

A module's tab shows a version line under its state line once the module is
installed, from `GET /api/agent/module/version`
([agent/module_install.md](../agent/module_install.md), "Module versions"); a
module that is not installed shows its state, its log box and its buttons
alone, and its **Install** installs the version the machine chose, the
tested one when it chose none. A `failed` or `install_failed` row shows the
version block too, with no line and **Update** disabled while it reports no
version. Terminal, Remote desktop and the SSH server show no version line: they are the agent's, whose version **The agent**
shows:

| Part | Idiom |
| --- | --- |
| The version line | `ui.modules.version_installed` with the version the machine reports, then `ui.modules.version_newest` with the newest listed version when the two differ; while a version switch runs, a spinner and `ui.modules.version_updating` with the version the state names, the chosen one or the tested one while the machine chose none, in place of the newest |
| **Update** (`ui.modules.update`) | a bordered `button` beside the line, live while the newest version differs from the one installed and the module is installed and not in transit; it sends `POST /api/agent/module/version/set` with the newest version |
| **Install another version…** (`ui.modules.install_version`) | a bordered `button` beside it, live under the same conditions; it opens a dialog listing the versions newest first, the tested one marked `ui.modules.version_tested` and each newer one `ui.modules.version_untested`, with **Follow the tested version** (`ui.modules.version_follow_tested`) at the top; a press on a row sends `version/set` with that version, or empty for the top row, and closes the dialog; its foot holds **Close** alone |
| **Automatic update** (`ui.modules.auto_update`) | a bordered `button` after **Install another version…** and live while it is, holding a small check box: filled with the accent and holding a tick while the module's automatic update is on, empty while it is off; a press sends `POST /api/agent/module/version/auto_update/set` with the other value ([agent/module_install.md](../agent/module_install.md), "Module versions") |
| A component | on a row with two or more `components`, one button of **Automatic update**'s shape per component after it, in the row's order: the component's `title` in the panel's language, else in English, its box ticked while `is_chosen`; a press sends `POST /api/agent/module/component/set` with the ids ticked after it, and the steps of the task show under the state line ([agent/module_install.md](../agent/module_install.md), "Components"). A component not `is_supported`, the one ticked box left, and every box of an obsolete module are disabled. A row of one component shows none. While no ticked component gives `network_app`, the tab's **Enabled accounts** rows are greyed and their checkboxes disabled |
| A version older than the newest run | on a module whose manifest says `is_data_forward_only`, each row the view marks `is_older_than_run` is shown greyed out, in the faint text colour, and cannot be pressed, and so is **Follow the tested version** while the tested row is marked; a press on any other row asks nothing ([agent/module_install.md](../agent/module_install.md), "Module versions") |
| A locked version | a module of the `builtin` or `system` method, a `container` module whose manifest names no `releases`, a `hub` module whose entry names a `uv_lock` or no `releases`, ComfyUI among them, and Containers on a person's Podman, whose one version is the one Podman prints ([agent/modules/containers.md](../agent/modules/containers.md), "A person's Podman and the module's"), shows the same line and buttons, with no **Automatic update**: **Update** disabled, and **Install another version…** opening the dialog with its one version as a row that cannot be pressed and no **Follow the tested version** row |

A version switch the automatic update starts shows as one **Update** starts:
its steps under the state line, the buttons disabled, and
`ui.modules.version_updating` on the line. A version switch runs while the
module's plan holds `switch`, or a container module's plan holds both `pull`
and `start`. A `version_switch_failed`
shows under its step, as any `failed` module's code does, with the old
version on the version line.

The rows of the module list, each a tab, come in one order, the modules
every system runs first: Terminal, the SSH server, Remote desktop, File
share, Gitea, Ollama, ComfyUI, VS Code, VSCodium, code-server, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, Claude Code, Codex, OpenCode, Grok Build, MiniMax Code, Qoder CLI, Copilot CLI, Gemini CLI, pi, Antigravity CLI, Grok Build Desktop, ZCode, OpenIDEA, SiYuan,
Containers, Hermes WebUI, Ayakaleaf, AstrBot. The order is the row order of the hub's description table
([agent/module_template.md](../agent/module_template.md), "The hub side"), in
which `GET /api/agent/module` sends the rows, and the page keeps it. The
twenty-three modules of the account layer are drawn by one `instances_panel.tsx`
from the hub's description table. Its apply bar and frame
are lit while the module reads `failed` or `install_failed`, and its apply with
nothing changed sends `POST /api/agent/module/<name>/apply`. A module the machine cannot
run is left out, as before ([agent.md](../agent.md), "Which modules each system
runs").

Terminal, Remote desktop and the SSH server are a tab on every managed
machine, checked and locked in the catalog. Their tab draws the module's
state line and its panel, and none of **Install**, **Start**, **Stop**,
**Uninstall**, **Configure** or the output box, since the agent's package
carries them:

| Tab | Its panel | Idiom |
| --- | --- | --- |
| Terminal | **Enabled accounts**, each check row showing the account's shell | one configurable `settings_group` with its own apply bar, `ui.terminal_module.apply` |
| SSH server | **Enabled accounts**, each enabled account's row ending with its instance's host key fingerprint in mono, `ui.ssh_server.host_key`, which wraps anywhere inside the row on a narrow screen | one configurable `settings_group` with its own apply bar, `ui.ssh_server.apply` |
| Remote desktop | one switch, `ui.remote_desktop_module.switch`, with its description | one configurable `settings_group` with its own apply bar, `ui.remote_desktop_module.apply`; a failed step shows its code's words under it, and the apply bar's Apply tries again |

The Hermes WebUI tab draws its state, its log and its buttons, and the
version line shows the version the machine reports; it has no panel, since
the agent takes its port.

The tab holds no link to the page: a client opens it from its **Apps** page
with the token the hub hands ([agent/modules/hermes_webui.md](../agent/modules/hermes_webui.md),
"The page").

The Ayakaleaf tab draws its state, its log and its buttons, and holds no
link to its page and no panel. Its model and its use of the gateway are its
row on the default account's **Other apps** tab
([agent/modules/ayakaleaf.md](../agent/modules/ayakaleaf.md), "The model").

The AstrBot tab draws its state, its log and its buttons, and the version
line shows the version the machine reports, as the Hermes WebUI tab does. It
has no panel, since the agent takes its port, and holds no link to its
page ([agent/modules/astrbot.md](../agent/modules/astrbot.md), "The page").

The path window is the one the account form's **Browse…** opens
(`directory_picker_modal.tsx`); its file mode opens at the field's path, or
at the machine's root, lists files beside folders, and a press on a file
hands its path back. The Agents page holds no desktop section: the Remote
desktop tab is the one place the share is set, and it shows beside the
switch the RustDesk state with **Reset seat password**, and the AnyDesk and
TeamViewer detection with their unattended passwords.

On Windows and macOS the tab of a container module whose `want` is not
`absent` shows `ui.modules.memory_need {memory, need}` as a warn notice
under its state line while the module list's `memory_need` is set
([agent/modules/containers.md](../agent/modules/containers.md), "Memory for the
container modules"). It is a hint: every button stays as its state makes it.

A tab whose module the machine reports `unsupported`, an agent older than the
module, keeps its state word `unsupported` and draws its panel with every
field, the switch and the apply bar disabled, and no sentence added.

The Ollama tab ([agent/modules/ollama.md](../agent/modules/ollama.md)) draws
its state, its log and its buttons. **Configure** opens two panels,
**Settings** and under it **Models**.

**Settings** (`ui.ollama.settings_title`) is one `settings_group` with its
own apply bar, as the Containers tab's **Run settings**:

| Control | Idiom |
| --- | --- |
| **Idle unload time** (`ui.ollama.keep_alive`) | the panel's picker over `ui.ollama.keep_alive_5m`, `_30m`, `_1h`, `_4h` and `_never`, the view's `keep_alive` chosen |
| **Context length (tokens)** (`ui.ollama.context_length`) | a number field of whole tokens from 4096 to 262144 holding the view's `context_length`, with no hint. While it holds a number outside them or none, the field shows `code.ollama_context_length_invalid {min, max}` under it and the apply bar is disabled, as the Containers tab's **Disk limit (GiB)** does |
| **Answers at once** (`ui.ollama.answers`) | the panel's picker over 1, 2 and 4, the view's `answers` chosen, with no hint |
| **GPUs** (`ui.ollama.gpus`) | one checkbox per GPU of the view's `resources.gpus`, in its order, with the GPU's name, or `ui.ollama.gpu_number {number}` for one the report names none; ticked while the view's `gpus` is null, else by the stored card at its place of the same vendor, a card it does not name unticked. No checkbox is required. The row is not drawn on macOS or while the report names no GPU |

The bar's label is `ui.ollama.settings_apply` and its hint
`ui.ollama.settings_apply_hint`, or `ui.modules.stopped_hint` while the
module's `want` is not `running`. While the bar is dirty and the module runs,
its warning is `ui.ollama.settings_restart_warning`. A press writes
`POST /api/agent/module/ollama/set`, `gpus` null when every card is ticked,
and the bar stays busy until the machine reports the module where its `want`
asks, at most two minutes, as the Containers tab's bars do.

**Models** (`ui.ollama.models_title`) is one `settings_group` with no apply
bar, each press acting at once, as the Containers tab's rows do:

| Part | Idiom |
| --- | --- |
| The head | `ui.ollama.models_summary {count, size}` at the right of the title |
| The machine's resources | first, one line per GPU of the view's `resources.gpus`: its name, a `meter` of its memory used over its total in the accent tone, and `ui.ollama.memory_used {used, total}`; then `ui.ollama.system_memory` with the same reading of the machine's memory in the secondary tone, the two tones of the **Memory** bar. The names, the bars and the numbers keep one column each; under 480 px a name stands above its bar. A line whose numbers the report lacks shows its name alone |
| The pull form | a text field with `qwen3.8:27b` as its placeholder and no hint, and **Pull** (`ui.ollama.pull`), a bordered `button` beside it, disabled while the field is empty; a refused name shows the code's words under the field |
| The list | one grid whose head row and every row share its columns as subgrids: **Name**, **Parameters**, **Quantization**, **Size**, **Modified** and **Memory** (`ui.ollama.col_name` to `col_memory`), then the buttons. **Name** takes the width the others leave, and every other column has a set width (4, 4.75, 3.5, 5, 7.5 and 10.5 rem), so no column's width depends on what the rows hold or how many there are |
| A pull row | first in the list, one per pull in the queue's order: the name, then across the middle columns a `meter` of the bytes done over the total and `ui.ollama.pull_progress {done, total, speed}`, `ui.ollama.pull_preparing` before Ollama names a total, or `state.queued` for a pull that waits; and **Cancel** (`ui.ollama.cancel`) in the buttons' column. A failed pull reads its code's words in the error tone, and its **Cancel** takes it off the list |
| A model row | the models in memory first, then the others, each by name. The name, from `/api/tags`, in two lines when it has a source in front: the source up to its last `/` small and muted (`modelscope.cn/unsloth/`), the model's own name under it, broken only where a `-` or a space allows; then the parameter size, the quantization, the size on disk and the last change |
| **Memory** | for a model in memory, from `/api/ps`, a bar of two parts, the part on a GPU (`size_vram`) in the accent tone and the rest in the secondary tone, over its total in memory (`size`) and its share as `ollama ps` words it: `ui.ollama.memory_gpu {percent}`, `ui.ollama.memory_cpu {percent}`, or `ui.ollama.memory_split {cpu, gpu}` for a model split between the two; under them `ui.ollama.memory_context {tokens}`, the model's `context_length`, as `ollama ps` shows it, while the view names one; `ui.ollama.loading` while the view marks it `is_loading`; empty for a model not in memory. The column keeps its width, and a card shows the same lines |
| **Load** and **Unload** | **Load** (`ui.ollama.load`) on a model not in memory, disabled while it loads, and **Unload** (`ui.ollama.unload`) on one in memory, a ghost `button--small` of one width in either language |
| **Remove** | a ghost `button--danger` at the right of every model row; it asks through `useConfirm`: the title `ui.ollama.remove_title {name}`, the body `ui.ollama.remove_body {size}`, and the confirming `button--danger` `ui.ollama.remove` |
| A narrow list | under 780 px of the list's width each row is a card: the name, a line of its facts, its memory, and its buttons; the head row is not drawn. A source in front of a name breaks after a `/` where its column is narrow |
| No model | the head row, and `ui.ollama.models_empty` under it across the columns |
| Not running | while the row's `details.is_running` is false or the machine is offline, the panel draws the tab's state word alone, `state.stopped` or the word of a machine that has not reported, with no resources, no list and no action |
| A failed read | the view's `ollama_unreachable` in its code's words, in `ErrorPanel` with its retry |

| Rule | Reason |
| --- | --- |
| The tab reads `GET /api/agent/module/ollama` every 2 seconds while a pull runs or waits or a model loads, every 5 seconds otherwise, and again at each press; both panels draw that one view. | A person watches a pull, a load and the memory move ("Nothing asks for a refresh"), and the agent reports its readings every 5 seconds. |
| A pull is the hub's task: leaving the page leaves it running, and the page draws the queue the view carries when it comes back. A further **Pull** waits behind the running one. | A model is gigabytes, and a page is closed long before. |
| Nothing for models is on a client. | The panel is where a machine's software is managed. |

The tab holds no link to Ollama: its models reach a person through the AI
gateway.

The ComfyUI tab ([agent/modules/comfyui.md](../agent/modules/comfyui.md))
draws its state, its log and its buttons, and the version line shows the
version the machine reports with **Update** disabled, its one version
being locked. It holds no link to the page: a client opens it from its
**Apps** page with the token the hub hands
([agent/modules/comfyui.md](../agent/modules/comfyui.md), "The page").
**Configure** opens **Settings** (`ui.comfyui.settings_title`), one
`settings_group` with its own apply bar, as the Ollama tab's **Settings**:

| Control | Idiom |
| --- | --- |
| **Runs on** (`ui.comfyui.torch_build`) | the panel's picker over the view's `torch_builds`, in their order, each worded `ui.comfyui.torch_build_<build>`, the view's `torch_build` chosen. The row is not drawn on macOS |
| **Idle unload time** (`ui.comfyui.idle_unload`) | the panel's picker over `ui.comfyui.idle_unload_5m`, `_30m`, `_1h`, `_4h` and `_never`, the view's `idle_unload` chosen |
| **Models folder** (`ui.comfyui.models_dir`) | the view's `models_dir` as read-only text, which the apply bar does not count |

The bar's label is `ui.comfyui.settings_apply` and its hint
`ui.comfyui.settings_apply_hint`, or `ui.modules.stopped_hint` while the
module's `want` is not `running`. While the bar is dirty with another
**Runs on** and the module runs, its warning is
`ui.comfyui.torch_build_warning`. A press writes
`POST /api/agent/module/comfyui/set`, and the bar stays busy until the
machine reports the module where its `want` asks, at most two minutes, as
the Ollama tab's bar does; the install of a new build then shows in the
tab's steps.

| Rule | Reason |
| --- | --- |
| **Runs on** offers only the builds the machine's entry has a lock of. | No lock serves AMD on Windows or Intel on Linux arm64, and a build with no lock installs nothing ([agent/modules/comfyui.md](../agent/modules/comfyui.md), "The PyTorch build"). |
| The tab draws no account. | ComfyUI serves the machine's default account alone, which every machine with any has ([agent/accounts.md](../agent/accounts.md), "Which modules serve which accounts"). |

The Containers tab on Windows and macOS opens with **Run settings**
(`components/containers_run_settings.tsx`), above **Running now**,
**Registry mirrors** and **Declared containers**, as the mode panel opens
the Network page: nothing under it works before the Podman machine runs.
On Linux the tab has no Run settings, since root runs Podman there
([agent/modules/containers.md](../agent/modules/containers.md)).

| Control | Idiom |
| --- | --- |
| **CPUs**, **Memory (GiB)** | number fields, 0 for the default, `ui.containers.run_default_hint` under them on macOS and `ui.containers.run_default_hint_windows` on Windows; under **Memory (GiB)** `ui.containers.run_memory_need {need}` while the view's `memory_need` is set and the field holds less than its `need_gib` |
| **Disk limit (GiB)** | a number field whose least value is the disk's size now, as the machine reported it, and on Windows at least 1, with `ui.containers.run_disk_hint` under it; it follows Podman Desktop's **Edit** form for a machine, where the disk size only grows. On Windows the field starts at 100 while the hub holds no Run settings. The apply bar is disabled, and the field shows the code's words in place of the hint, while the value is below 1 on Windows, `code.machine_disk_invalid`, or above 0 and below the disk's size now, `code.machine_disk_shrink` |

The group is one `settings_group` with its own apply bar,
`ui.containers.run_apply`. The bar's hint is `ui.containers.run_apply_hint`,
and `ui.modules.stopped_hint` while the module's `want` is not `running`.
Such an apply keeps the settings for the next **Start**
([agent/modules/containers.md](../agent/modules/containers.md)). While it is dirty, the bar's warning is
`ui.containers.run_restart_warning` when the CPUs, the memory or the disk
changed on a machine that exists, one the report names for the default
account (`machine_state.account`), followed on Windows by
`ui.containers.run_wsl_warning`. The Podman machine is the default
account's, and no control names another
([agent/accounts.md](../agent/accounts.md), "The default account").

Each apply bar of the tab, Run settings, mirrors and containers, stays busy
after its press until the machine reports the module where its `want` asks,
at most two minutes, as `instances_panel.tsx` waits. Under `running` that is
`running` or `stopped` on Linux, and on Windows and macOS `running` with the
default account's machine running; under `stopped` it is `stopped`; under any
other `want` the bar waits for no state.
`ui.api.applied` shows only then, and a failure shows under its step. A failure
reported at the press belongs to the run before it, and ends the wait only when
the machine reports nothing else within 5 s.

On every system the tab has **Hub containers** (`ui.containers.hub_title`)
between **Running now** and **Registry mirrors**: one read-only row per hub
container, with its module's title, its image, its ports and its volumes,
`ui.containers.hub_hint` under the title, and no editor or apply bar. While
no module runs a hub container the panel shows `ui.containers.hub_empty`.
A hub container's row of **Running now** shows its module's title in the
middle, and has **Journal** alone, with no **Shell**, **Restart**, **Stop**
or **Start** ([agent/modules/containers.md](../agent/modules/containers.md),
"Hub containers"). Every row ends at its right edge with one small chip of
where the container comes from, the view's `source`, as the Services page
ends a row with its source: `ui.containers.source_hub` in the accent tone for
a hub container, and `ui.containers.source_declared` or
`ui.containers.source_manual` in the secondary tone for a declared one or one
a person started by hand. No other badge names the owner, and wherever a
container a person started by hand is named to a person, it reads manual.
A row whose container the view gives a `code`, one whose start systemd
refused, has its dot in the `error` tone and the code's words under it in
the error tone, `code.image_pull_failed` or `code.container_start_failed`;
the module's state, its other rows and the apply bar stay as the report
makes them ([agent/modules/containers.md](../agent/modules/containers.md), "A
container that does not start").

The container editor has a **Services** row under its three lists,
**Ports**, **Volumes** and **Environment**, on every system: one line per
host port the draft's **Ports** publishes, in that list's order. A line
holds the port, a picker of **Auto**, **Web** and **Port**, and with **Web**
a choice of **http** or **https**, with **Port** two checkboxes, **TCP** and
**UDP**, at least one checked. **Auto** shows what the machine detected,
`ui.containers.service_detected` with the scheme or `tcp`, or
`ui.containers.service_pending` before the container runs. A line appears
with a port added to **Ports** and goes with a port removed; the row is part
of the editor's draft, and the apply bar writes it with the container
([protocol.md](../protocol.md), "The modules section, one entry per module").

The AI tools of each account are its rows in its form
(**Available accounts** above), and the account's row shows its last result
as a `StatusDot` with a word: `switched` `ok`, `switched_back` `idle`, and
`failed` `error` with the code's words.

## The Activity panel of the AI page

The **Activity** panel of the AI page shows the gateway's two dots, the
served names, today's line, the journal, and the usage tables over a range
([hub_components/ai.md](../hub_components/ai.md), "Metering" and "Cost"). It
reads `GET /api/hub/ai/gateway` and
`GET /api/hub/ai/gateway/usage?range=<range>`, and reads both again at each
`ai_usage` event.

| Part | Idiom |
| --- | --- |
| Today's line | `requests_today` with `ui.ai.requests_today`, `tokens_today` with `ui.ai.tokens_today`, the actual cost, `cost_today`, with `ui.ai.cost_today`, and the equivalent cost, `cost_today` plus `api_value_today`, with `ui.ai.equivalent_cost_today` |
| The range | the dashboard's `RangeSwitch` of `ui.usage.range_day`, `ui.usage.range_week`, `ui.usage.range_month` and `ui.usage.range_year`, at the place of the tables' head, starting at `ui.usage.range_month` |
| The views | `ui.ai.view_providers`, `ui.ai.view_keys` and `ui.ai.view_models`, the chips that switch the table under them |
| **Actual cost**, **Equivalent cost** | `ui.usage.header_cost` and `ui.usage.header_equivalent_cost`, the last two columns of each of the three tables: the row's actual cost and its equivalent cost ([hub_components/ai.md](../hub_components/ai.md), "Cost") |
| The Models table | one row per served name of the range: **Model** (`ui.usage.header_model`), the name, mono, or `ui.usage.model_unknown` faint for the days stored before the model field; then the Keys table's **Requests**, **Success**, **Tokens** and **Cache**, **Actual cost** and **Equivalent cost**; its empty state `ui.usage.models_empty`; the sort of the other two tables |

An amount reads as follows, in today's line, in every **Actual cost** and **Equivalent cost** cell, and on the **Models** panel:

| Rule | Reason |
| --- | --- |
| An amount is its currency's sign and two decimals, `$3.10` or `¥12.40`; an amount above 0 and under 0.01 reads `<$0.01` or `<¥0.01`, and 0 reads `$0` or `¥0`. | A cent is the least a bill names, and a sum of small requests read as `$0.00` looks free. |
| Two currencies are two amounts joined by ` + `, USD first: `$3.10 + ¥12.40`. They are never added. A list sorted by cost compares them at the exchange rate the usage answer carries. | A sum at a day's rate is no amount anybody paid ([hub_components/ai.md](../hub_components/ai.md), "Cost"). |
| An equivalent cost cell holds the row's `cost` plus its `api_value`, per currency. An actual cost cell holds its `cost`, and `$0` or `¥0` for each currency the equivalent cost holds and the cost does not. While the row has neither amount, both cells hold `ui.usage.no_price`, faint, if its `unpriced_requests` is above 0, else nothing; today's line reads `—` in their place. A cell with an amount and `unpriced_requests` above 0 carries `ui.usage.unpriced_requests {count}` as its title. | A missing price is never a 0, while a request an account served spent no money, so its actual cost is a 0 in the currency of its price. A row of a machine's Ollama alone has nothing to price. |
| A model-unknown row's two cost cells are empty. | Those days carry no model and no cost. |
| The range is one for the panel: the three tables and the **Models** panel read the same range, and the Upstream table's health strip keeps its last 5 hours. | A cost column beside a token column of another range compares nothing. |

## The provider form of the AI page

The **Sources** panel's **Add provider** and a provider row's **Edit** open the
provider form in a dialog. Its fields, in order:

| Field | Idiom |
| --- | --- |
| **Vendor** | `ui.ai.field_vendor`, a `Picker` of the vendors of `GET /api/hub/ai`'s `vendors` in the table's order, each by `ui.ai.vendor_<id>`, then `ui.ai.vendor_custom` ([hub_components/ai.md](../hub_components/ai.md), "Vendor presets") |
| **Plan and region** | `ui.ai.field_endpoint`, a `Picker` of the vendor's endpoints by `ui.ai.endpoint_<id>`, shown while the vendor has more than one |
| **Name** | `ui.ai.field_name`, a text field |
| **Kind** | `ui.ai.field_kind`, a `Picker` of the seven kinds, shown while the vendor is **Custom** alone; a preset has its kind from the table |
| **Base URL**, **Model aliases**, **API token** | `ui.ai.field_base_url`, `ui.ai.field_models` and `ui.ai.field_token`, each with its hint |

| Rule | Reason |
| --- | --- |
| A new form starts on **Custom**, with every field empty and the kind `anthropic`. | A person who has a vendor in mind picks it, and one who has a relay or one of the kinds' own endpoints fills the fields. |
| A vendor or an endpoint picked fills the kind, **Base URL** and **Model aliases** with the endpoint's, and **Name** with `ui.ai.vendor_<id>` while the name is empty or still the previous vendor's name. | The preset is what the person would type, and a name the person typed is theirs. |
| The **Vendor** and **Plan and region** pickers show the endpoint whose base URL equals the field's, and **Custom** while none does: a base URL edited to another address turns the picker to **Custom**. | The record stores no vendor, and the price lookup reads the vendor from the base URL the same way, so what the form shows is what the prices follow. |
| An **Edit** opens on the vendor and endpoint its base URL names. | The same rule as above, on the stored record. |

## The Sources panel of the AI page

The **Sources** panel (`ui.ai.sources_title`) lists what the gateway serves
from, in the levels it serves in
([hub_components/ai.md](../hub_components/ai.md), "How a request routes"): the
signed-in accounts, then the stored providers with one row for each provider
the hub generates from a machine's engine
([hub_components/ai.md](../hub_components/ai.md), "Every machine's engines").
It reads `GET /api/hub/ai/gateway/account` every 15 seconds while the page is
open, `GET /api/hub/ai` and `GET /api/hub/ai/engine` at each `ai_usage`
event, and `GET /api/hub/ai` also at each write of `config/ai/providers.json`.

A level is one frame with a grip, its number from 1 on, and its rows. A level
of several rows has a bracket down their left side.

| Part | Idiom |
| --- | --- |
| The head's buttons | **Merge levels** `ui.ai.merge_levels`, **Add account** `ui.ai.add_account`, which opens the sign-in dialog, and **Add provider** `ui.ai.add_provider`, which opens the provider form |
| While a merge is picked | each row's checkbox in the grip's place, and **Cancel merge** `ui.ai.merge_cancel` and **Finish merge** `ui.ai.merge_done` in the place of **Merge levels** |
| A row, whatever its kind | the service, the kind or the engine as a tag, the name with a second line under it, the kind's own part, the status lines, and ghost `button--small`s at the right end |
| The bracket's button | `ui.ai.level_split` as its title; it takes the level apart, each row a level of its own in the same place |
| The apply bar | `ui.ai.sources_apply`, with `ui.ai.sources_apply_warning` while a provider's level or switch changed, and `ui.ai.sources_apply_stale_hint` while the gateway serves an older file and no draft stands |

| Rule | Reason |
| --- | --- |
| A pointer drags a level by its grip, over the levels of its own kind alone: the accounts, or the providers with the engines. The dragged level follows the pointer, and each one it passes moves one step the other way. The grip is disabled while its kind has one level, and while a merge is picked. | Every account serves before every provider, so no level crosses over. |
| A tick of one kind disables the other kind's checkboxes, and **Finish merge** needs two ticks. The merged level stands at the place of its topmost row, and the rest of a level a row left stays together. | A level holds one kind. |
| The rows of a level have no order and no grip of their own. | The gateway takes turns among them. |
| The levels and the providers' switches are one draft. **Apply** writes the accounts' levels, then the providers' levels, then each switch that moved, and then applies the gateway, each only where something changed. The gateway restarts for a provider's change alone. | The accounts' levels are in their token files, which the gateway reads at once. |
| A refused write shows the code's words in the apply bar, keeps the draft and reads both lists again. A source that appeared or went since is placed in the draft as the hub places it: an engine first, anything else last. | The refusal says that the list changed elsewhere, and the person's levels hold for the rest. |
| A sign-in, a provider's **Save**, **Refresh**, **Pause**, **Resume** and **Delete** write at once. A refusal shows the code's words under the row, and the button stays live. | Signing in is never staged ([architecture.md](../general/architecture.md)), and a pause is undone by **Resume**. |
| An engine's row goes when its machine goes offline, its engine stops or holds no model, and comes back with them, at the event the change publishes. Its place in the levels stays meanwhile. | The page draws the gateway as it serves now ("Nothing asks for a refresh"). |
| In a box that holds every column the sources are a table: the grip (32 px), the number (26 px), the tag and the name (at least 250 px, and the room the other columns leave), the kind's part (328 px), the status lines, and the buttons. In a narrower box each level is a card on one grid every card shares: the kind's part under the name, and the buttons under the status. In a box under 640 px each of them has a line of its own. | The same width never shows a button over two lines or a name cut to nothing. |
| The panel's empty state shows while it has no row. | A generated row is a source too. |

A stored provider's row:

| Part | Idiom |
| --- | --- |
| The second line | the endpoint's name of a preset |
| The middle | the base URL, and the names it serves, mono and cut with an ellipsis, each with the whole text as its title |
| The status | `ok` `state.serving`, `idle` `ui.ai.not_serving_label` while it is turned off, or `warn` `state.no_key` while it names no token |
| The buttons | the switch, dead while it names no token, then **Edit** and **Delete** |

An engine's row:

| Part | Idiom |
| --- | --- |
| The name | `ui.ai.engine_provider {machine, engine}`, `engine` the module's title |
| The middle | the names the engine serves, joined by commas, with the whole list as its title |
| **Manage** | `ui.ai.engine_models`, a link to `/agents/<device id>?module=<module>&configure=1`, the machine page on the engine's tab with its panel open ("The machine page") |

It has no switch, no **Edit** and no **Delete**: the hub generates it, and its
models change on the engine's tab.

An account's row:

| Part | Idiom |
| --- | --- |
| The plan | on a Codex row, `ui.ai.plan {plan}` and `ui.ai.plan_until {date}` as the second line, each while the view names it |
| The status lines | a `StatusDot` with its word: `ok` `state.serving`; `warn` `ui.ai.limited_until {time}` while the view's `is_unavailable` is true and its `next_retry_after` is set; `error` `state.unavailable` while it is unavailable with no time; `idle` `state.paused` while `is_disabled` is true, the gateway's `status_message` as its title. Then the ok and failed counts in tabular figures, and `ui.ai.quota_updated {ago}` faint with the time the newest window was seen |
| The windows | one cell of one width per window, four across: a ring gauge, the used percent inside and under it the window's word, `ui.ai.quota_5h`, `ui.ai.quota_1d`, `ui.ai.quota_7d`, `ui.ai.quota_month`, `ui.ai.quota_7d_model {model}` for a `7d_` window with its family's first letter in capitals, or an Antigravity model's name, then `ui.ai.quota_resets {time}` faint, or `ui.ai.quota_not_started` faint for a window not started, the time the clock time today and else the date alone, with the whole time as the cell's title; the ring `ok` under 80 percent, `warn` from 80 and `error` at 100, as the Agents page's rings take tones |
| The turns | after the windows, on a Claude row whose `thread_turns` is not null: one more cell with the same ring, the percent `continued` is of `total` inside and `ui.ai.thread_turns` under it, then `ui.ai.thread_turns_count {continued, total}` faint, with `ui.ai.thread_turns_title {continued, total}` as the cell's title; the ring `ok` at every percent |
| **Refresh** | `ui.ai.refresh`, on a Claude, Codex, Kimi.com, Antigravity or Devin row; busy while its read runs, then the row redrawn from the route's answer |
| **Pause**, **Resume** | `ui.ai.pause` while the account serves and `ui.ai.resume` while it is paused, the button as wide as the wider of the two words |
| **Delete** | at the line's end or the card's foot |

| Rule | Reason |
| --- | --- |
| The 15-second read sends no request to a vendor. Only **Refresh** does. | The windows of a Claude or Codex row follow the account's own requests through the gateway's signals, and the vendors' endpoints are read at a press alone ([hub_components/ai.md](../hub_components/ai.md), "Quota on an account row"). |
| A row with no window draws no rings and no updated line. | A Kimi.com or Antigravity row has windows only after its first **Refresh**, and an xAI, Kimi.ai, Meta or Copilot row has none. |
| A row draws every window its view holds, in the view's order, and a window not started as a ring at 0 percent. A window whose reset time has passed is drawn the same, at 0 percent and not started. | A window the vendor names is a limit the account has, used or not ([hub_components/ai.md](../hub_components/ai.md), "Quota on an account row"). Past its reset the vendor has started the window again, and the share seen before it is no longer used. |

## Account sign-in on the AI page

An account sign-in runs in a dialog of the **AI** page's **Sources**
panel ([hub_components/ai.md](../hub_components/ai.md), "What each panel surface owns"),
which the page polls with `GET /api/hub/ai/gateway/account_login` until the
gateway reports the flow `complete` or `failed`.

| Rule | Reason |
| --- | --- |
| When the hub's session for the flow ends before the gateway reports either, the route returns `login_expired`, and the dialog stays open on the screen it was showing, with the code's words under it. It never resets to its first screen. | A person who sees the first screen again cannot tell a timeout from a click that did nothing. |
| A flow that ends `failed` shows the gateway's own reason, the view's `message`, under the code's words when the gateway sent one. | The gateway's reason names the provider's refusal, which the code alone cannot. |

## The Models panel of the AI page

The **Models** panel (`ui.ai.models_title`) of the AI page stands between
**Activity** and **Sources**. It has one row for each name the gateway
serves, the cloud names by name and then the Ollama names by name, each with
the length the AI tools are given for it
([hub_components/ai.md](../hub_components/ai.md), "Each model's context
length") and, for a cloud name, its input and output price per million
tokens ([hub_components/ai.md](../hub_components/ai.md), "A price a person
sets"), and its use over the **Activity** panel's range. It reads
`GET /api/hub/ai/model`, and reads it again at each `ai_usage` and each
`config` event; its use is the `models` of the page's read of
`GET /api/hub/ai/gateway/usage?range=<range>`, the one the Activity panel's
tables draw.

| Part | Idiom |
| --- | --- |
| The head row | `ui.ai.context_col_model`, `ui.ai.context_col_source`, `ui.ai.context_col_tokens`, `ui.usage.header_requests`, `ui.usage.header_tokens`, `ui.usage.header_cost` and `ui.usage.header_equivalent_cost`, faint, over the one grid every row shares, as the Agents table's columns are: the name as wide as the longest, from 12 to 36 characters, the sources at their own width, the length and the four use columns sharing the room the row has evenly, each at least 96 px, with 24 px between columns, each head right-aligned over its numbers, and the buttons at the right end; the chips wrap before the name gets narrower than 12 characters |
| **Model** | the served name, mono, cut with an ellipsis, with the whole name as its title |
| **From** of a cloud name | one chip per source, its accounts and then its providers: an account's chip is the service name the **Sources** panel shows for its login kind, a provider's its name |
| **From** of an engine name | one chip per engine that serves it, `ui.module_title.<module>`, then one chip per account or stored provider that also serves the name, as a cloud name's |
| **Context** | the name's length, mono, right-aligned in tabular figures and read-only: a cloud name's set length or else its default, an engine name's computed length |
| **Requests**, **Tokens** | the name's requests and its input plus output tokens over the range, mono and right-aligned in tabular figures, 0 while the range has no row for it |
| **Actual cost**, **Equivalent cost** | the name's two amounts over the range, mono and right-aligned in tabular figures, as the **Activity** tables' cells write them, and `—` faint while the range has no row for it |
| **Configure** | `ui.ai.model_configure`, a ghost `button--small` on a cloud row that opens the name's dialog; an engine's row leaves its place empty |
| **Details** | `ui.ai.model_details`, a ghost `button--small` after **Configure** on every row, in one column, that opens the name's **Details** dialog |
| The empty state | `ui.ai.context_empty`, one line, while the gateway serves no name |

The **Details** dialog shows the name's use over the **Activity** panel's
range and the price each source charges for it. It takes the name's row of
`models` and its `upstreams` from the page's read of
`GET /api/hub/ai/gateway/usage?range=<range>`, the one the panel's rows
draw.

| Part | Idiom |
| --- | --- |
| The title | `ui.ai.model_details_title {model}` |
| The range | `ui.ai.details_range_day`, `ui.ai.details_range_week`, `ui.ai.details_range_month` or `ui.ai.details_range_year`, faint, under the head |
| The figures | in large type, the name's `ui.usage.header_requests`, `ui.usage.header_tokens`, `ui.usage.header_cost` and `ui.usage.header_equivalent_cost`, and on a cloud name `ui.ai.details_price` with the price in force, its input and output joined by ` / `, and `ui.ai.price_unit`; each amount as the **Activity** tables' cells write one, `—` for none |
| A source's box | one box per source, the accounts, then the stored providers, then each machine of an engine name's pool by its name: the source's name, an account's `account_label` faint under its service, and its kind as a chip, `ui.ai.source_account`, `ui.ai.source_provider` or `ui.module_title.<module>`; then its requests, its tokens, its actual cost and its equivalent cost from its row of `upstreams`, 0 and `—` without one |
| A cloud source's prices | `ui.ai.price_input` and `ui.ai.price_output` with the source's `price` from `GET /api/hub/ai/model`, each with its currency's sign, and `ui.ai.no_price` while the source has none |
| A machine's lengths | in place of the prices: the machine's name as a link to `/agents/<device id>?module=<module>&configure=1`, the machine page on the engine's tab with its panels open, `ui.ai.context_setting {length}` with the length the engine loads the model at, and `ui.ai.context_trained {length}`, each bright while it equals the name's length and faint otherwise; `ui.ai.context_trained` is left out while the view's `trained_context_length` is 0 |
| The foot | **Close** alone |

The dialog a cloud row's **Configure** opens:

| Part | Idiom |
| --- | --- |
| The title | `ui.ai.model_configure_title {model}` |
| **Context length (tokens)** | `ui.ai.model_context_length`, a number field of whole tokens holding the length in force; while it holds another number than the default, `ui.ai.context_reset {length}` with the default, a ghost `button--small` after it that puts the default in the field |
| **Input price**, **Output price**, **Currency** | `ui.ai.price_input` and `ui.ai.price_output`, two number fields holding the price in force, the set one or the default, both empty with `ui.ai.no_price` as their placeholder while the name has neither; `ui.ai.price_currency`, a `Picker` of `ui.ai.currency_usd` and `ui.ai.currency_cny`, on `ui.ai.currency_usd` while the name has no set price; `ui.ai.price_unit` as their hint; while the three differ from the default, `ui.ai.price_reset {price}` with the default's two prices, a ghost `button--small` after them that puts the default back, and none while the name has no default |
| The foot | `ui.ai.cancel`, then `ui.ai.model_save`, primary, reading `ui.ai.saving` while its write runs |

| Rule | Reason |
| --- | --- |
| **Save** writes `POST /api/hub/ai/model/set` for the dialog's one name at once: its length while the field holds another length than the one in force, a length equal to the default as null, and its price while a price field or the currency differs from the price in force, a price equal to the default, in its currency, as null. The dialog closes on the answer, and the panel draws the answer. | A name set back to its default follows the table, the catalog and models.dev again when a hub release, the gateway or models.dev changes them. A name's length and price are one decision, written when the person saves it. |
| The panel has no draft and no apply bar. | Each name is written by its own dialog's **Save**. |
| **Save** is disabled while every field holds the value in force and the picker its currency, and while a field shows a refusal. | Typing the saved value back changes nothing the hub sends or counts. |
| **Cancel**, Escape and the backdrop close the dialog and write nothing. A refusal of the write keeps the dialog open with the code's words above its foot. | The typed values stay for a second try. |
| A length field that holds no whole number from 4096 to 10000000 shows `code.context_length_invalid {min, max}` under it, as the Ollama tab's **Context length (tokens)** does. | One kind of field has one idiom and one sentence on every page ("An interaction this document does not cover"). |
| A price field that holds no number from 0 to 10000 with at most 6 decimals, or is empty while the other holds a number, shows `code.price_invalid {min, max}` under the two. Both emptied on a name with no default take its set price away. | A price is the pair of numbers. A name no source prices has nothing to go back to but no price. |
| A price picked in CNY over the default's numbers is a set price. | The default is USD, and the same numbers in CNY are another price. |
| An Ollama row has no **Configure**, a name a cloud source also serves among them. Its setting changes on the machine's Ollama tab, which the machine's name in **Details** links to. | The length is computed from each machine's setting and the model, and a new setting restarts that machine's Ollama ([agent/modules/ollama.md](../agent/modules/ollama.md), "The settings are the hub's"). A machine's Ollama costs nothing per token. |
| **Details** edits nothing. Close, Escape and the backdrop close it. | Its figures are the gateway's records and the prices in force; each is changed where it is set. |
| In a panel under 1024 px wide each row is a card, as a Clients or Agents card is ("Tables"): the name alone on the first line; then **From**, **Context**, **Requests**, **Tokens**, **Actual cost** and **Equivalent cost** as label and value pairs, each label its column's head, faint, over its value, on one grid every card shares, so the fields line up from card to card, the numbers right-aligned in tabular figures; then **Configure** and **Details** at the card's bottom right. Under 640 px the six fields take two lines of three columns, still on the shared grid, and the **Details** boxes stack one per line. | Five number columns of 96 px with 24 px between them, 12 characters of the name, the widest source chip and the buttons need about 1000 px; in less, one card idiom across the panel keeps each value under its own label. |

## The Access panel of the AI page

The **Access** panel of the AI page holds the endpoint line, then the
**Default model** picker (`ui.ai.default_model`), then the keys, and ends in
its apply bar, **Apply access settings** (`ui.ai.access_apply`), which has
no hint: with nothing changed it says `ui.apply_bar.clean`, and while the
pick is unapplied it says nothing but its warning, where it has one. The picker
is a `Picker` of the names the gateway serves, by name, and it is the
panel's draft: a pick lights the frame and the bar, and the bar writes it
with `POST /api/hub/ai/gateway/set {default_model}`
([hub_components/ai.md](../hub_components/ai.md), "The default model").
Generating and revoking a key write where they are pressed and light
nothing, as `node_card.tsx` does where a draft and a list that writes meet
("Inline forms").

| Rule | Reason |
| --- | --- |
| The picker shows the saved pick, and the first name served while none is saved. | The first name is the default model while none is saved. |
| A saved pick the gateway no longer serves stays shown, as the picker's first row with `ui.ai.default_model_not_served` drawn faint at its right, until a person picks another. | The hub keeps the pick, and it is in force again when its name comes back; the row says it is not in force now. |
| The bar lights while the picked row differs from the row the saved pick shows, and goes dark when the person picks that row again. | A pick of the row already shown changes nothing the hub sends. |
| While the gateway serves no name, the picker is disabled, with no line under it. | A pick needs a name the gateway serves, and the probe line of Activity, above it on the page, already says why there is none. |
| The bar's warning, `ui.ai.access_apply_warning`, shows while the pick is unapplied and the gateway view's `has_ayakaleaf_on_default` is true, and the bar has no warning otherwise. | A new default model restarts an Ayakaleaf app whose tab names no model of its own, and no other reader of the default model restarts. |

## The Test panel of the AI page

The **Test** panel (`ui.ai_test.title`) of the AI page comes after **Access** and
before **Gateway settings**. It starts a test of one served model on one source
([hub_components/ai.md](../hub_components/ai.md), "Testing a source"), and lists
the stored results. It reads `GET /api/hub/ai/test` every second while a test
runs and every 5 seconds otherwise, and takes the models and their sources from
`GET /api/hub/ai/model`.

| Part | Idiom |
| --- | --- |
| **Model**, **Source** | two `Picker`s: every served name but those whose sources all have `is_media_model`, and the accounts, the providers and the machines' engines that serve the picked one, each with its service, its name or its engine and, in the second line, the account's `account_label` or the machine. A name with one source has it picked. |
| **Tests** | one check box per kind, each ticked at first; **Parallel** is left out for an account and a provider |
| The foot | a line of words over a meter, and the button at its right. Before a start: `ui.ai_test.tokens` with the estimate of the ticked kinds, an empty meter and **Start**. During a test: the step with its parts, `ui.ai_test.tokens_used`, the meter at the view's `share` and **Cancel**. |
| A failure | a red notice over the foot with the model, the source and the reason, until the next start |
| The results | a table in pages of 10, 25 or 50 under a rule, newest first: the time, the model, the source, each number in a column of its own, and **Delete**, which asks for a second press; **Delete all** opens a confirmation. Each column has a set width, and the model and the source share the rest; a long name is cut with an ellipsis and its title has the whole. A panel too narrow for the columns scrolls the table sideways. |
| The parallel number | the largest round's, with its number of requests under it; the cell's title lists every round |
| An engine's row | opens to the settings the engine had, each with its start parameter in parentheses where it is one |

| Rule | Reason |
| --- | --- |
| The pickers and the boxes are disabled while a test runs, and show what it runs on. | One test runs at a time. |
| A setting that differs from the earlier result of the same model and source has the earlier value in front, with an arrow between. | The person compares two settings by two results. |
| A number a test did not take is `—` faint. | A 0 reads as measured. |
| No column moves with what its cells hold. | The times grow while the page is open. |
| A running test, a failure and a result hold the `account_label` of the start of the test. | A result names its account after the account is removed. |
| The panel says nothing of other requests that ran during a test. | How a test is run is the person's choice. |

## The setup page

The web setup page asks the questions of `nhub setup` and then lists its
steps as they run. Every word on it is a catalog word in the language its
first screen set ([ui_text.md](ui_text.md), "Localization").

| Rule | Reason |
| --- | --- |
| The welcome screen's title is `ui.brand.hub`, 微子·中枢 in Chinese. | The product's name has its own word in each language ([ui_text.md](ui_text.md), "Names that are fixed"). |
| The review names the mode by `ui.setup.mode_<mode>`, the word its mode screen showed. | The mode's key, such as `server`, is the configuration's word. |
| A step's row holds its name, `ui.setup.step_<id>`, and its dot. The note a step reports stays in the terminal and in the setup log. | A note is the terminal's English or a program's own output, such as xray's version line, and the dot already shows how the step ended. |
| Under 480 px the review's names take their own width, and the values the rest. | A name column of 190 px left the values a few characters at 360 px. |
| The account screen, `ui.setup.screen_account`, comes after the proxy screen and before **Ready**, with `ui.setup.account_lead` under its title: **Account** (`ui.setup.account`), the panel's picker over the context's `accounts`, starting at its `default_account`, and on Windows **Password** (`ui.setup.account_password`), a password field. **Next** is disabled while the Windows password is empty, and tests the account through `POST /api/hub/setup/account/test` before the next screen; a refusal keeps the screen with its code's words under the fields. A context with no account leaves the screen out. | The default account is asked once, at the setup that makes the machine a hub, and cannot be changed later, as the vault passphrase cannot ([agent/accounts.md](../agent/accounts.md), "The default account"). |
| The review names the account under `ui.setup.review_account`, and `—` with no account. | The review shows every answer the steps write. |

## The hub's faces

The panel draws the hub's wolf from `images/icons/neutrino_hub/`, as an SVG in
the page and as PNG files in the favicon. A face is drawn where a screen names
it, and no other screen gets one.

| Where | Face |
| --- | --- |
| The sidebar's brand box, the login page's brand box, the favicon | `open`; the favicon at 16 px is the hand-drawn `wolf_open_16.png` and at 32 px is scaled from the large file |
| The login page's brand box during a lockdown, with the `lock` beside the clock kept | `angry` |
| The session check | `waiting`, breathing with `splash_breathe` |
| The not-found page, above its title | `sad` |
| The setup's finished page, above its title, with `setup_wolf.webp` kept on the right | `happy` |

## An interaction this document does not cover

Before designing one, establish that it is not generic. **Where an established
website or app already has this feature, follow its logic** rather than
inventing another, and name the app you followed in the summary of the change.
Most interactions somebody reaches for here — a filter row, an inline add, a
masked secret, a confirm-before-delete — already exist above, and a third idiom
for a thing that has one is worse than a plain copy of it.

Only a genuinely novel interaction is a decision, and it is the user's: ask
before building it, not after.
