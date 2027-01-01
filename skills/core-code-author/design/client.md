# Client behaviour

The client is one person's window onto the hubs they joined: a tray and a
window on Linux, Windows and macOS (`client/desktop`), an app on Android
(`client/android`) and on iOS (`client/ios`, with the differences "The iOS
app" names). This page fixes the layout of every page and the behaviour of
every button as one design, and the three implementations follow it line by
line. A difference between two clients that this page does not name is a
defect in one of them.

Colours, button tiers and the glow are [visual.md](ui/visual.md); the panel
idioms the client shares with the hub's panel are
[ui_behavior.md](ui/ui_behavior.md); the frames the client exchanges with a hub
are [protocol.md](protocol.md). The strings are keys in each client's catalog,
and the keys named here are the same in all three catalogs.

## One state, pushed

| Rule | Reason |
| --- | --- |
| The resident on a desktop, and the app core on a phone, hold the one state document; the page draws from it and from nothing else. | Two sources of truth drift, and the page then shows a state the core is not in. |
| Every change to the document is pushed whole to the page; the page keeps no timers, no remembered presses and no guessed outcomes. | A guess on the page outlives the fact it was guessed from. |
| A route that starts a job writes the job into the document and pushes it before it returns. | The person sees the in-progress form in the same frame as their press, and there is no gap for a second press. |
| A field a platform cannot act on is still present in the document with the same name. | The three implementations read one shape; the page decides what to draw, the document does not. |
| A client judges no permission. The hub's state already holds only the entries, apps, machines and overlays the client's permission allows, and `is_panel_allowed`; a `permission_denied {kind}` on a stream or a `service` ask is the hub's answer at that moment ([protocol.md](protocol.md), `/api/hub/client`). | One function in the hub judges every use, so a permission changed on the Clients page reaches the client in its next state, the same on the three clients. |

The document has these parts:

| Part | Holds |
| --- | --- |
| `hubs[]` | `hub_id`, `hub_name`, `gateway_url`, `software`, `hub_os` (the hub's system, `linux`, `darwin` or `windows`, as its `welcome` names it; empty before the first `welcome`), `connection`, `reached_through` (the hub's word for the way the channel reached it: `lan`, `netbird`, `easytier`, `tailscale`, `ssh_relay`, `frps`, `direct`, `sakurafrp`, `openfrp`, `chmlfrp`, `cloudflare`; the last session's while the hub is not `connected`; empty before the first state), `rtt_ms` (the last round trip the client measured, from its own `ping` frame to the hub's `pong` with the same `nonce`, in milliseconds; null before the first pong and while the hub is not `connected`), `connected_at` (when the live session's `welcome` came, in seconds since the epoch; null while the hub is not `connected`), `last_connected_at` (when the last session ended; null while `connected` and before any session), `session_up_bytes` and `session_down_bytes` (what the live session carried each way, 0 while not `connected`), `is_panel_allowed` (the hub's state says whether this client's permission holds `panel`), `panel_forward` (empty, or the loopback port the panel's forward listens on), `last_error`, `is_exit`, `overlay`, `paths`, `last_round_at` (when the last round ended; null before the first), `rtt_history`, `usage_today`, `test`, `test_run`, `jobs` |
| `hubs[].overlay` | `network` (the chosen engine), `networks[]` (what the hub publishes, each `provider`, `network` and `is_running_here`, whether this computer is already on the hub's network through an engine the client did not start, on the desktop alone: "Another engine on this computer"), `state` (`off` or `on`), `stage` (empty, or `login` while a connect runs), `address`, `error`, `is_auto_connect` (**Use at start**, "Configure") |
| `hubs[].paths[]` | one per path the hub has, in the rank order of "A network change starts a round": `path` (the word `reached_through` uses), `address` (the first candidate address of that path, `host:port`), `node` (a SakuraFrp, OpenFrp or ChmlFrp node's name, empty for any other path), `link` (`p2p` or `relayed` for NetBird and EasyTier while the engine reports the hub's peer, empty otherwise), `ip_version` (4 or 6 for `lan` and `direct`, 0 otherwise), `is_enabled` (the path's switch in **Configure**), `result` (the path in the last round: `won`, `closed`, `no_answer`, `refused`, `switched_off`, empty before the first round) and `handshake_ms` (null unless the path's handshake completed in that round) |
| `hubs[].rtt_history[]` | the heartbeats of the last 10 minutes, oldest first: `at` (when the `ping` went) and `rtt_ms` (null for a `ping` whose `pong` did not come before the next `ping`) |
| `hubs[].usage_today` | the bytes carried through the hub since local midnight, both directions together: `features` (`apps`, `desktops`, `files`, `ai`, `terminals`, `panel`), `apps[]` (one per app opened through the hub today: `name`, the app's title, `machine`, its machine's name, and `bytes`) and `paths` (one count per path that carried any) |
| `hubs[].test` | the last finished performance test, null before the first: `traffic_mb`, `round_trip_timeout_ms` (`RoundTripTimeout`, 3000), `started_at`, `finished_at`, `is_reach_only`, and `paths[]`, one per path tested: `path`, `result` (`closed` for a path whose handshake completed, else a code of `paths[].result`), `handshake_ms`, `rtt_p50_ms`, `rtt_p95_ms`, `rtt_p99_ms`, `jitter_ms`, `timeout_pct`, `down_mbps`, `up_mbps`, `down_loss_pct`, `up_loss_pct`, `loaded_rtt_p95_ms` (`idle`, `download`, `upload`); a round-trip figure past the timeout is null ("The performance test"); a reach-only test, or a path whose handshake failed, holds `result` and `handshake_ms` alone ("The performance test") |
| `hubs[].test_run` | the test that runs, null when none: `traffic_mb`, `started_at`, `is_reach_only`, and `paths[]` with `path`, `stage` (`waiting`, `handshake`, `idle`, `download`, `upload`, `done`) and `progress` (0 to 1 through that path's steps) |
| `hubs[].jobs` | `is_refreshing`, `overlay_job` (empty, `connecting`, `disconnecting`), `is_leaving`, `is_opening_panel`, `is_testing` |
| `apps[]` | one per app the hub publishes to this client, with the hub's wire fields (`hub_id`, `id`, `title`, `source`, `device_id`, `device_name`, `local_name`), plus `job`, `last_error` and `is_in_use` (its forwards listen) |
| `services[]` | one per published service, with the hub's wire fields (`hub_id`, `id`, `type`, `title`, `app_id`, `name`, `device_id`, `device_name`, `payload`, `is_healthy`), plus `job`, `last_error` and, for every entry the client forwards ("The local port table"), `local_port` (the setting: the hub's number, a number of the person's, or `auto` for an entry of no app) and `forward` (empty, or the loopback port the forward listens on) |
| `mounts[]` | the desktop's mount records, one per share mounted or being mounted |
| `terminals` | `machines[]`, each with its enabled `accounts`, and `sessions[]`, as the hub sends them |
| `language`, `theme`, `terminal_font_size`, `is_overlay_routes_wanted`, `is_ssh_include_enabled` | the client's own settings, at the top level; `is_overlay_routes_wanted` (false until the person turns it on) on a desktop and on Android ("The subnet routes"), and `is_ssh_include_enabled` on a desktop alone ("SSH for other programs") |
| `overlay_routes` | on a desktop: null while the routes switch is off, no network is on, or its routes are not read; else `is_routes_accepted`, `state` (`accepted` or `held`), `accepted[]` and `overlaps[]`, each `{route, network, name}` ("The subnet routes") |
| `join_link_serial` | on a desktop alone: how many `neutrino://enroll/` links the system handed the client since its start ("The Hubs page"); never the link |
| `ssh_machines[]`, `ssh_jump_hosts[]`, `ssh_forwards[]` | on a desktop alone ("The SSH page"): one row per machine with an `ssh` entry, `hub_id`, `device_id`, `name`, `host` (without `.nt`), `is_healthy` (false while the hub reports an account's entry unhealthy) and `accounts[]` (`account`, `local_port`, `key_file` the full path of the account's key file, the default first); one row per jump host, `name`, `host`, `port`, `account`, `key_file`, `via_hub_id` and `via_device_id`, in the order they were added; and one row per port forward, its fields, `state`, `code` and `params`, in the order they were added |
| `client_update` | `version` (the newest client when it is newer than this one, else empty), `job` (empty, `checking` or `updating`), `checked_at` (when the last check ended; null before the first), `download` (`{site, received_bytes, total_bytes, speed_bytes}` from the press of **Update** until the installer has the package, else null) and `last_error`; on a desktop and on Android ("The Settings page") |

`apps[].job`, `services[].job`, `hubs[].jobs` and `client_update.job` are
the only places a running action is recorded. A button reads its own job from there and from nowhere else.

## One client per machine

A desktop runs one person's client at a time, as RustDesk does. The
client daemon, which every desktop install runs as root or SYSTEM and
which keeps the machine's one virtual network, keeps which client process
holds the machine; the files adapter on Windows follows the same hold
("The files adapter on Windows"). The rule and its mechanism are the same
on Linux, Windows and macOS, and the daemon's own authentication and
bounds are in [privilege.md](general/privilege.md), "The client daemon is the
client's one privileged part".

| Rule | Reason |
| --- | --- |
| The resident asks the daemon `hold` once its own control socket is bound, and again every 10 s. The daemon reads the account and the process from the kernel, never from the request. | A request names nothing the daemon trusts. Asking again keeps the hold after the daemon restarts. |
| `hold` is given only to a process whose own program file is the installed client; another program is refused `client_binary_invalid` and holds nothing. | The socket is open to every local account, so the one process the daemon acts for is the program the package installed, not a name a caller gives ([privilege.md](general/privilege.md)). |
| While a holder lives, a `hold` from any other process is refused `client_held` with the holder's account, a process of the same account among them; the holding process keeps the hold by asking again. | The virtual network, the files adapter and the loopback ports belong to the machine, and the one process that took it keeps it until it ends, so nothing takes them from a running client. |
| The daemon keeps a handle on the holding process and frees the machine once it has ended, by a quit, a crash or the end of its session. | A crashed resident never says it is done, and the handle keeps the process id from naming another process meanwhile. |
| Every daemon verb but `status`, `holder` and `hold` is answered to the holding process alone, and refused `client_not_holder` otherwise. | A request that changes the machine comes from the one client that holds it. |
| A resident refused `client_not_holder` asks `hold` once and sends the request once more; a second refusal is the answer. | A daemon that started again knows no holder until it is asked, and a network that is on would read `off` at the next look, a connect at start would fail, for a gap of up to 10 s. |
| `nclient gui` refused a hold exits with no window, no tray icon and no message. Every other `nclient` command of another account prints the one line `client_held`, naming the holder's account, and exits 1. | A second window that can do nothing is noise; a terminal is where a person asks why. |
| Where no daemon answers, as in a checkout, the resident starts and holds nothing; a client run from a checkout, its program not the installed one, is refused `client_binary_invalid` and holds nothing too. | A checkout runs no daemon, and a client that cannot start is worse than two. |
| An installer, which runs elevated as whichever administrator started it, asks the one running client to quit for an upgrade, whoever's account it belongs to; the client registers its return as its own account and comes back in its own session ("A client upgraded while it runs comes back"). | An upgrade replaces the files of the one client that runs, whoever installs it. |
| On Linux and macOS the owner of the control socket's path is the process that holds the lock file beside it, `client.lock`, opened following no link, mode 0600, under an exclusive `flock` taken before the bind and held for the process's whole life; nothing else decides the owner. The system lets the lock go when the process ends, a crash or a kill among them, and no program the client starts inherits its descriptor. A process that cannot take the lock binds nothing and removes nothing: it asks the resident to show its window, or hands it the link, and exits. The owner removes a socket file left at the path and binds. A process removes the path at its end, before it closes its socket, only while the path still names the socket file it bound. On Windows the pipe is made with `FILE_FLAG_FIRST_PIPE_INSTANCE`, so a second client cannot make it, and `nclient` opens it at identification level and sends a request only while its owner's SID is the SID of the account whose client it asks, its own or the holder's, SYSTEM's or the administrators'. | Any account can make the pipe of a person whose client is not running, and a request can carry a join link. A one-second probe decided the owner before: a second `nclient gui` read a busy resident, its queue full, as dead, took the path, went on, and removed the path when it quit; the resident ran on with no socket, and every `nclient` command read it as not running. A child that kept the lock would keep the next client from starting after the client died. While a socket is open its file's inode is held, so a file bound in its place has another. The lock file stays, since a removed lock file lets two processes lock two files. |
| The client's control socket or pipe admits its own account to every request, elevated or not. An elevated caller of another account, root on Linux and macOS, may only ask it to quit, and is refused `control_quit_only` for anything else; a caller of another account that is not elevated is refused `control_peer_refused`. | Elevation does not change the account: an administrator's SSH session on Windows runs elevated as that same person. The installer runs as whichever administrator started it. |

## A client upgraded while it runs comes back

An install over a running client closes it to replace its files, and the
client is running again when the install ends, in the same person's session,
as that person, never as SYSTEM or elevated, with no second prompt. An
install over no running client starts nothing.

On Windows the installer asks the one running client to quit for an
upgrade, whichever account it belongs to ("One client per machine"). It asks
the client daemon which client holds the machine and opens that account's
control pipe, which admits the administrators besides its own account. The
installer runs elevated, and the client takes from an elevated caller of
another account that one request and no other ("One client per machine").
The client registers, as its own account, the task
`NeutrinoClientRelaunch_<account>`: no trigger, the limited run level, run
only while the account is signed in, starting `nclientw.exe gui --hidden`.
The installer's last step, as SYSTEM, starts every such task, and the client
deletes its own task when it starts. An account that is not signed in, as
under an install from ssh or a management tool with nobody at the desktop,
does not run its task, and the install does not fail. An install that fails
puts the earlier client back with its services running and starts no task:
the person opens the client again ([files.md](general/files.md), "An installer on
Windows keeps only a folder of its own"). A removal deletes
every such task, and every firewall rule whose program is under the client's
install folder, whatever the rule's name: easytier-core makes an inbound and
an outbound rule for itself when it brings its device up.

On macOS the package's preinstall asks the client of the person at the
screen to quit, `nclient quit` run as that person, and remembers the person;
its postinstall opens the app again for that person when they are still at
the screen. An install with nobody at the screen opens nothing.

On Linux the package's scripts ask every resident on the machine to quit,
and end one that has not quit within 10 s. An **Update** pressed in the
client brings it back through its runner ("The Settings page"); an install
by hand starts nothing, and the person opens the client again.

## The layout

| Rule | Reason |
| --- | --- |
| The frame is a sidebar on the left when the window is wider than it is tall, or at least 720 dp wide, and a bottom bar otherwise. | A phone in portrait has no room for a sidebar; a tablet, a laptop and a phone in landscape do, whatever the phone's display size setting makes of its width. |
| The bar lists the pages in one order: **Hubs**, **Apps**, **AI**, **Files**, **Terminals**, **Remote desktops**, **SSH**, **Settings**. A phone has no **AI** page and no **SSH** page, and lists the others in the same order. | One order on every client is one order to learn, and an app looks the same on a phone as on a computer. |
| On a phone's bottom bar each page is its icon with its label under it, the open page's in the accent. The bar labels **Remote desktops** as **Desktops** (`ui.bar_desktops`), and the top bar shows the full title. | An icon alone has to be learnt, and six pages leave room for a short word under each. |
| With the keyboard shown, a phone's bottom bar stays under the keyboard, and the page ends at the keyboard's top. | A bar above the keyboard takes room from the page, and no page is switched while typing. |
| The desktop client's application icon, `.ico`, `.icns` and window are the `wink` of `images/icons/neutrino_client/`, and no page of any client draws a face. | The wink is the client's default, and a page with nothing to show has one sentence and no picture. |
| **Join** and a hub's **Details** open from the Hubs page and are the only pages reached from another page; each has a back arrow before its title and no bar entry, and the bar marks **Hubs** while either is open. | A page reached from several places is lost from each of them. |
| The top bar holds the page title at the left and the refresh button at the right, and nothing else but the back arrow of a page reached from another page. | The refresh button is the one control that acts on every page. |
| The sidebar layout has four parts: at the top left the client's name (`ui.window.title`: Neutrino Client, 微子·客户端) in a box as tall as the page header beside it, at the top right the page header with the title and the refresh button, at the bottom left the page list, each page by its full name and SSH and Settings apart under a rule, at the bottom right the page. The bottom bar carries only the pages. The machine's name, platform and version are on the Settings page's About card and nowhere else. | The name's box and the header share one top line, as the desktop window draws them; a foot that repeats on every page is noise, and About is where a person looks for a version. |
| In the sidebar layout a page's own action (**Scan** on Join, which asks for the camera or scans again after a refused code) sits at the right of the page header, in the header's own row, as the panel's `page_actions` does. In the bottom-bar layout it sits in the page: **Scan** in the camera's card. **New terminal** is an exception: on every client and in both layouts it sits in the machines card, after the machine chips. A floating button exists only in the bottom-bar layout, except the share page's **+**, which is there in both layouts. | A floating button beside a sidebar covers content and reads as a leftover, and over a terminal it covers the status line's switches; the share page keeps one form of its actions in every layout. New terminal opens on the chip picked beside it. |
| In the sidebar layout the page body starts to the right of the sidebar and never under it. | Content under the sidebar is unreadable and untouchable. |
| Every page body scrolls, Terminals included: on a phone the chips and the tab bar are always drawn in full, the terminal's box is as tall as the window under the top bar less the key row, so one screen holds the terminal and its keys and the chips scroll away above it; nothing collapses behind a tap, neither in landscape nor with the keyboard shown. On a desktop the terminal takes the height left under its chips and tabs. | A page squeezed to fit is a page that cannot be read; a line that must be tapped to see the page is a trap. |
| A page changes with no transition animation. | A fade adds time to every press and tells nothing. |
| The desktop window opens at 1080 by 640 pixels, cut to the screen's work area, and cannot be made smaller than 720 by 480. | At 720 the sidebar layout still holds a page beside the sidebar, and a window below it would cut the Details page's charts. |
| A hub's connection shows on the Hubs page and on the hub's Details alone. Every other page draws no row for a hub that is not connected, so `ui.state.connecting`, `ui.state.hub_silent` and the other state lines of the Hubs table are on no other page; a page left with no entry shows its `ui.empty_<page>` sentence. The entries a page does draw keep their own dots, words and disabled buttons. | The Hubs page is where a connection is read and acted on, and a row with no action repeating it on every page stands between the person and the entries. |
| In the desktop window a dialog covers the whole window above every other layer. The page under it is blurred and inert, a dialog opened from a dialog lies above its parent, and Escape closes an open list, else the top dialog. | A dialog interrupts the person until they choose, as in the panel ([ui_behavior.md](ui/ui_behavior.md), "Modals, and where a record's detail lives"). |
| Every dialog's title is the grey label of a panel (`panel_title`) over its rule, what the dialog acts on beside it in mono in the same grey; a card's title keeps the card-title style. A dialog with **Save** lights its frame amber once anything in it differs from what it opened on, and **Cancel** and **Save** sit at its bottom right, in that order. | One dialog idiom on every page, on the phone and in the panel, and a lit frame tells the person that **Cancel** would drop something. |
| A dialog never scrolls as a whole: its title and its buttons stay in view, and its one long part scrolls inside it, the AI tools list at most eight rows and fewer when the window is too short for eight. | Two scrollbars, one inside the other, hide the buttons under the fold. |
| A rotation or a window resize keeps every page's state and every running job; an attached terminal and an open viewer stay as they are. | The state is in the core, and a page is a view of it. |
| A page's content sits in cards with a 16 px gutter; a card is one concern, as in the panel. | The panel's reader is the client's reader. |
| In the desktop window every form field, a select or a text input, spans the full width of its row, and every form's button row (**Save** and **Cancel**, **Choose this folder**) sits at the bottom right of its panel or dialog, in one style on every page. | One form idiom is one thing to learn, and a field narrower than its row or a button row at the left reads as unfinished. |

A row is the unit every page is made of:

| Position | Holds |
| --- | --- |
| Left | the status dot, coloured by the row's state |
| Body, line 1 | the title: the hub's name, the share's name, the machine's name |
| Body, line 2 | the state line: the state word as the tables on this page give it, then ` · ` and the action when the state waits for one (a countdown, or a button's name) |
| Body, line 3 | the mono line: an address, a path, `by <hub>:<device>:<module>` |
| Body, line 4 | the error line, when the row's last action has a code, removed the moment a new action starts; the faint reason line, when a button is disabled. A hub row's connection never writes this line: its codes are state words on line 2 |
| Right | the row's actions, in one line, in the order of "The button rule"; a red-outlined action, when the row has one, is the rightmost |

On a phone the actions sit under the body on every row of every page,
right-aligned and in the same order, also where they would fit beside it,
and wrap to a second line where one line is too narrow.
A page with nothing to show has one row with one sentence
(`ui.no_hubs`, `ui.services_wait_join`, `ui.empty_<page>`) and no picture.

## The tray's face

The desktop client's tray shows the face of the worst connection among the
hubs joined, from `images/icons/neutrino_client/`. The worst row of this table
that any hub matches decides.

| A hub's connection ("The Hubs page") | Face |
| --- | --- |
| `waiting`, each of the states that wait for something | `error` |
| `connecting` | `waiting` |
| `connected` | `wink` |
| `replaced` or `disabled`, or no hub joined | `sleep` |

| Rule | Reason |
| --- | --- |
| The face follows the state document's `connection` and adds no state, no menu entry and no timer. A hub stays `waiting` through its next rounds, so its face stays `error` until it connects. A press on **Refresh** clears the wait, so its face is `waiting` for that round and `error` again if the round fails. | The tray says what the Hubs page says, and a face that changed with every round would change every few seconds. |
| On Linux a face is a name in the installed icon theme, `neutrino_client_<face>`, at 16, 22, 24, 32 and 48 px, and the desktop picks the size. On Windows it is a `.ico` loaded at the notification area's small icon size. On macOS it is a 64 px PNG drawn at the menu bar's 18 points. In a checkout it is the repository's large file. | Windows, and a Linux desktop with a 16 px panel, then show the hand-drawn 16 px file. A file path on Linux shows one size for every panel. |

## The button rule

| Rule | Reason |
| --- | --- |
| A button that starts a job is that job's indicator until the job ends: a spinner, the in-progress word as its label, and disabled. | The person sees what is happening where they pressed. |
| A duplicate request that reaches the core while the job runs is dropped and logged; it is never returned to the page as a code. The code `busy` does not reach any page. | The person is told nothing about a press the page did not let them make. |
| A button that cannot act in the current state is disabled, and the row's reason line says why in one sentence. | A grey button without a reason is a puzzle. |
| A button neither appears nor disappears with a transient state. The conditional controls are listed on this page by name, and there are no others. | A moving target cannot be pressed. |
| A destructive action arms on the first press (the label changes to `Press again to <verb>`, the fill turns red) and acts on the second press within 5 s; a press elsewhere disarms it. There is no confirmation dialog. | The arming idiom in ui_behavior.md, and a dialog on a phone covers the row it asks about. |
| Every button wears one of four looks, the same on every client. **Accent**, the accent's outline and text on its wash, for a verb that does something: **Use**, **Open**, **Panel**, **Mount**, **Connect**, **Reconnect**, **New terminal**, **Join**, **Allow the camera**, **Start test**, **Update to**, **Add**, **Save**. **Bordered**, the strong border and the text colour, as the panel's `button`, for what shows or sets something and for a standalone action: **Details**, **Configure**, **Edit**, **Export JSON**, **Export HTML**, **Check for updates**, **Browse…**, **New folder**, the refresh button. **Borderless**, the muted text colour, as the panel's `button--ghost`, for a minor action beside a main one: **Cancel**, **All on** and **All off** of the AI tools block, a terminal tab's ×. **Red**, the error colour's full outline and text, for what removes or ends: **Leave**, **Stop**, **Unmount**, **Forget password**, **Delete**. | One look means one thing on every page and every client. |
| A disabled button of any look is drawn at 40% opacity, and nothing else is drawn grey. An armed button, a terminal tab's × among them, is filled with the error colour, its text in the background colour. A **Save** that commits a dialog or a settings card carries the glow ([visual.md](ui/visual.md), "The glow is for the committing action"). | Grey is read as "cannot be pressed", so a grey button that presses is a puzzle. |
| A picked chip, such as a machine on the Terminals page, and a chip that is on, such as **AI tools use this gateway**, are drawn in the accent. Green is a dot's or a word's healthy or running state alone. | The accent is what is selected ([visual.md](ui/visual.md), "Colour carries one meaning each"). |
| A row's buttons go, left to right: **Details**, **Configure**, the verbs, the red action. **Use** and **Mount** are the last verbs of their rows, and **Stop** and **Unmount** take their place, so a red action is always the rightmost. | One order on every row and every client: what shows and sets sits apart from what acts, and the action that ends sits at the end. |
| A failed job writes its code's wording on the row's error line, and the line stays until the next press on that row or a refresh. | The person reads what failed where they pressed. |
| A running job survives a page switch; the page it belongs to shows it again when reopened. | The job runs in the core, and the page is a view of it. |
| The page draws nothing from a mouse down to its click. | A draw replaces the button under the pointer, and the click never fires. |
| An entry is unhealthy only when its `is_healthy` is `false`. An entry with empty health carries no health word and its actions stay enabled, on every page. | Empty health is a record no probe has reached, and a `generic_udp` record is never probed; read as unhealthy, its row could never be used. |

## Words and colours

The state words, by key. Each client's catalog has every key in each of the
eight languages of [ui_text.md](ui/ui_text.md), "Localization", and the English
column is the wording the English catalog holds.

| Key | English |
| --- | --- |
| `ui.state.connected` | Connected |
| `ui.state.connected_through` | Connected · `<way>` |
| `ui.through.lan` | LAN |
| `ui.through.netbird` | NetBird |
| `ui.through.easytier` | EasyTier |
| `ui.through.tailscale` | Tailscale |
| `ui.through.ssh_relay` | SSH relay |
| `ui.through.frps` | Own frp server |
| `ui.through.direct` | Direct |
| `ui.through.sakurafrp` | SakuraFrp |
| `ui.through.openfrp` | OpenFrp |
| `ui.through.chmlfrp` | ChmlFrp |
| `ui.through.cloudflare` | Cloudflare |
| `ui.state.rtt` | `<ms>` ms |
| `ui.state.connecting` | Connecting… |
| `ui.state.hub_silent` | The hub did not answer |
| `ui.state.hub_off_overlay` | The hub is not on the virtual network |
| `ui.state.no_network` | No network |
| `ui.state.untrusted` | Hub key mismatch |
| `ui.state.admission_paused` | The hub pauses new devices |
| `ui.state.unknown_device` | The hub does not know this device |
| `ui.state.too_old` | Version too old |
| `ui.action.update_client` | update the client |
| `ui.state.join_refused` | Join refused |
| `ui.action.retry_in` | retrying in `<s>` s |
| `ui.state.replaced` | Replaced by another client |
| `ui.state.disabled` | Disabled by the hub |
| `ui.overlay.off` | Not in use |
| `ui.overlay.connecting` | Connecting |
| `ui.overlay.on` | Connected · `<address>` |
| `ui.job.refreshing` | Refreshing… |
| `ui.job.connecting` | Connecting… |
| `ui.job.disconnecting` | Disconnecting… |
| `ui.job.leaving` | Leaving… |
| `ui.job.joining` | Joining… |
| `ui.job.mounting` | Mounting… |
| `ui.job.unmounting` | Unmounting… |
| `ui.job.forwarding` | Forwarding… |
| `ui.job.switching` | Switching tools… |
| `ui.job.opening` | Opening… |
| `ui.job.clearing` | Clearing… |
| `ui.job.testing` | Testing… |
| `ui.job.updating` | Updating… |

The Chinese catalog's words for the ways in are 局域网, NetBird, EasyTier,
Tailscale, SSH 中继, 自己的 frp, 直连, SakuraFrp, OpenFrp and ChmlFrp, the relay's word
being the one [ui_text.md](ui/ui_text.md) fixes. Each word is the title of an
**Access** card, 局域网 aside, so the row and the panel name a way in alike.

The dot follows [visual.md](ui/visual.md):

| Dot | Means |
| --- | --- |
| green | `connected`, or the overlay `on`, or an entry that is not unhealthy |
| amber, pulsing | `connecting`, or any job running on the row |
| amber, still | waiting on `hub_silent`, `hub_off_overlay`, `no_network` or `admission_paused`, `disabled`, or an unhealthy entry |
| red | waiting on `untrusted`, `unknown_device`, `too_old` or `join_refused` |
| grey | a hub never reached, or the overlay `off` |

## Refresh

The refresh button is one control on every client, and a press is sharp:
the old state goes at once, every place that can show work shows it, and the
new state replaces the work when it arrives. The state machine runs per hub:

| State | Event | Next | What the page shows |
| --- | --- | --- | --- |
| idle | press, for every hub in `connected`, `connecting` or waiting | refreshing | the hub's state line is `ui.job.refreshing` with a pulsing dot; every entry of that hub shows a pulsing dot and its action buttons are disabled; the overlay line's error is removed; the refresh button shows a spinner |
| refreshing | a state frame arrives from the hub | idle | the new frame, drawn whole |
| refreshing | the connection round ends in a code | idle | the waiting state line the Hubs table gives for that code, with its countdown |
| refreshing | 10 s pass | idle | whatever the document holds |
| refreshing | press | refreshing | nothing; the button is disabled while any hub refreshes |

What the core does on the press, before it pushes:

| Hub's connection | Action |
| --- | --- |
| `connected` | sends a report with `is_refresh: true`; the hub sends the whole state frame back whatever its hash; a report the session cannot take ends the session, and the hub goes to `connecting` as the Hubs table says |
| `connecting` or waiting | puts the backoff at its floor, ends the current wait and the round in flight, resolves the hub's addresses again and starts a round, which dials them all at once ("The Hubs page") |
| `replaced` or `disabled` | nothing, and the hub does not enter refreshing; those states change only by a press on **Reconnect** or by the hub |

The refresh and the automatic reconnection use the same loop. A refresh
starts no second loop; it moves the next round to now.

| Page | While a hub refreshes |
| --- | --- |
| Hubs | the row as the table gives it; the overlay line loses its error line and keeps its state word, since the engine decides the state |
| Apps, AI, Remote desktops | each app and entry of that hub shows a pulsing dot and disabled actions until the new frame |
| Files | the entries as the row above; the mount records do not change, since a mount is the desktop's own |
| Terminals | the tabs stay; the session list merges from the new frame as the Terminals section says |
| a hub's Details | the hub's state line as on the Hubs page; the rest stays until the new frame |
| Settings, Join | nothing |

## The Hubs page

The page is one card of hub rows and, under them, the join row. A hub row's
state is its connection, and its state line says it in one of three kinds:
the client is dialling, the client is connected, or the client stopped and
waits for something. A waiting state's word is its reason, and the action
after the ` · ` is what ends the wait:

| State line (English catalog) | Chinese | When | What ends it |
| --- | --- | --- | --- |
| `ui.state.connecting`, Connecting… | 连接中… | a round is dialling | the round ends |
| `ui.state.connected_through` · `ui.state.rtt`, Connected · LAN · 1 ms | 已连接 · 局域网 · 1 ms | the round won; the two tags follow each `ping` | the session ends: `connecting` at once, no wait |
| `ui.state.hub_silent` · `ui.action.retry_in`, The hub did not answer · retrying in 5 s | 中枢未响应 · 5 秒后重试 | every address of the round failed, and the hub's virtual network is off or the hub has none | the countdown reaches 0, or a network change, or a refresh |
| `ui.state.hub_off_overlay` · `ui.action.retry_in`, The hub is not on the virtual network · retrying in 5 s | 中枢未上虚拟网 · 5 秒后重试 | every address of the round failed while this client's virtual network of the hub's is `on` | the same |
| `ui.state.no_network`, No network | 无网络 | the device has no network at all | the device's connectivity changing |
| `ui.state.untrusted` · `ui.action.retry_in`, Hub key mismatch · retrying in 60 s | 中枢密钥不符 · 60 秒后重试 | `hub_untrusted` | the countdown, at `RedialBackoffMax` each time |
| `ui.state.admission_paused` · `ui.action.retry_in`, The hub pauses new devices · retrying in 60 s | 中枢暂停接纳 · 60 秒后重试 | `admission_paused {retry_after_s}` on the join | the countdown of `retry_after_s` |
| `ui.state.unknown_device`, The hub does not know this device | 中枢没有本机的记录 | `binding_unknown` | nothing; **Leave** is the row's only action |
| `ui.state.too_old` · `ui.action.update_client`, Version too old · update the client | 版本太旧 · 更新客户端 | `protocol_too_old` | nothing automatic: the person installs the new client, which keeps this state and its bindings, and the next round connects |
| `ui.state.too_old`, Version too old | 版本太旧 | `protocol_too_new` | nothing automatic; a refresh after an upgrade |
| `ui.state.join_refused` · `<the code's wording>`, Join refused · `<reason>` | 加入被拒 · 原因 | the hub refused the ticket (`ticket_spent`, any refusal of the join), or the binding is of the 0.5 shape, with no hub key (`hub_key_missing`), and the client dials nothing for it ([transport.md](transport.md), "A peer of 0.5") | nothing; **Leave** |
| `ui.state.replaced` · **Reconnect**, Replaced by another client · Reconnect | 已被替换 · 重新连接 | `replaced` | the press on **Reconnect** |
| `ui.state.disabled`, Disabled by the hub | 已停用 | the frame says the client is disabled, or the session ends `refused client_disabled`, or the hub's `refused client_disabled` frame arrives | the frame says enabled |

| Rule | Reason |
| --- | --- |
| A client that reads `disabled` from a `client_disabled` refusal empties the hash of the state it holds, so the hub sends its next session its state. | An Enable that reaches the hub before that session leaves the hashes equal. |

A countdown is live: the state carries the moment of the next round, and
the page redraws the seconds left once a second; at 0 the line reads
`ui.state.connecting`. The wait between rounds is the backoff,
`RedialBackoffMin` doubling to `RedialBackoffMax`, put back at the
floor by a round that wins and by every network change. A row just joined
runs its rounds like any other and reads the same lines; nothing says
"pending".

A connect round, a reconnect after the session ended as much as the
first, dials every candidate address of the hub at once: the hub's address
on each virtual network the hub publishes, whatever its line says, the hub's
name, and the binding's `urls`, less the paths switched off in **Configure**. The
binding's `urls` are `tcp://<host>:<port>` addresses and, last, the hub's
Cloudflare Tunnel hostname as `cf://<hostname>`, which the transport dials as
`wss://<hostname>`; an address of any other scheme is skipped. The hub's name
and its address on a virtual network take the port of the first `tcp://`
address, never a `cf://` one, and a `cf://` address that answered does not
replace the `tcp://` one the hub's row shows. A client that reaches the hub
only through Cloudflare Tunnel loses the `cf://` address when the way in is
turned off, and gets it back only through another way in, since the hub hands
it `urls`. The client's
transport runs the round, from the candidates the client gives it with
`dial` ([transport.md](transport.md), "The local channel"). Each address
keeps its own connect time, `DialTimeout`. The first connection whose
handshake completes under the binding's `hub_key` is the round's, and the
transport sends `hello` on it alone at once. Every other connection of the
round runs on until its handshake completes or its `DialTimeout` ends, and
the transport closes it then, before any `hello` on it. The round ends
`connected` when the `welcome` follows, and in a code otherwise
([transport.md](transport.md), "Where the port is reached").

Each round leaves one `result` per path in `paths[]`, the best of that
path's candidates in the order `won`, `closed`, `refused`, `no_answer`, and
`handshake_ms` for a path whose handshake completed; the transport's
`round_paths` names each candidate's ([transport.md](transport.md), "The
client's local channel").
The Details page shows them ("Details"):

| `result` | The path in the round | English | Chinese |
| --- | --- | --- | --- |
| `won` | its handshake completed first, and its connection carries the channel | Handshake completed · won | 握手完成 · 胜出 |
| `closed` | its handshake completed and the transport closed it before any `hello`: after the round's winner, or as a winner no better than the live channel | Handshake completed | 握手完成 |
| `no_answer` | no candidate of the path answered within `DialTimeout` | No answer in 10 s | 10 秒没有回应 |
| `refused` | every candidate of the path refused the connection until `DialTimeout` | Refused | 拒绝连接 |
| `switched_off` | the path is off in **Configure**, and was not dialled | Switched off in Configure | 已在配置里关闭 |

| Rule | Reason |
| --- | --- |
| No address is preferred for having worked last. A connected hub moves to another address only when a round a network change started wins on a better path ("A network change starts a round"). | The path that completes first is the fastest one at that moment, whatever it was at the last round. |
| No prober runs between rounds, no round runs on a timer, and the client keeps no list of reachable addresses. | Every round already tries every address; a second mechanism that guesses reachability goes stale between rounds. |
| One `hello` per round. | The hub keeps one admitted session per binding and ends the earlier of two with `refused {code: replaced}`, so a second `hello` in one round ends the round's own winner. |
| The handshakes after the winner's complete and are measured, and their connections close before any `hello`. | Each path's handshake time comes from the rounds the client runs anyway, and no packet is sent to measure it. |
| A path switched off in **Configure** is not dialled, and at least one path stays on. | The person rules out a path they know is slow or paid for; a hub with no path on could never be reached. |
| An address refused in a round, a host that is up with the port not open yet, or an address that takes the connection and closes it before any answer, as an SSH relay's server does while the hub behind it restarts, is dialled again every `RedialInterval`, 1 s, until `DialTimeout`, 10 s, has passed since the round started. An address that does not answer at all is not dialled again in that round. The desktop and the phone do the same. | A hub that restarts opens its port again within a second or two; without the redial the client waits out the round and the backoff before it dials again. |

### A network change starts a round

A network change starts one round at once for every hub whose row is not
`replaced` or `disabled`. Four events are network changes: a virtual network
of the hub's turning `on`, the device's own connectivity changing (an
interface coming up or going down, a phone moving from a mobile network to
Wi-Fi), a state frame whose `urls`, `ssh_relay_url`, `frps_url`,
`sakurafrp_url`, `openfrp_url` or `chmlfrp_url` differ from the binding's,
and the engine's peer list changing on a virtual network that is `on` (a
peer appearing or going).
For a hub that is not `connected`, the change ends the wait and the round
in flight, if any, and the new round starts at once: a dial still waiting
out its connect time is closed, not waited for. For a `connected` hub, the
round runs beside the live channel, and the round trip measure follows on
whichever session carries the channel afterwards.

The client knows each candidate's path before its `hello`: the hub's address
or its name on a virtual network (the `overlays` entry's `fqdn`) is that
engine's, any `cf://` address is `cloudflare`, the state's `ssh_relay_url`,
`frps_url`, `sakurafrp_url`, `openfrp_url` and `chmlfrp_url` are
`ssh_relay`, `frps`, `sakurafrp`, `openfrp` and `chmlfrp`, an address
inside a network the device holds an address in is `lan`, and any other
is `direct`. The paths rank in one order, best first:

| Rank | Path |
| --- | --- |
| 1 | `lan` |
| 2 | `direct` |
| 3 | `netbird`, `easytier`, `tailscale` |
| 4 | `frps`, `sakurafrp`, `openfrp`, `chmlfrp` |
| 5 | `cloudflare` |
| 6 | `ssh_relay` |

| Rule | Reason |
| --- | --- |
| The binding keeps the last state's `ssh_relay_url`, `frps_url`, `sakurafrp_url`, `openfrp_url` and `chmlfrp_url`, as it keeps `urls`, and every round ranks its candidates by the binding's. | The first round after a start dials the binding's `urls` before any state arrives. A server's address ranked `lan` or `direct` there wins over a better path, and the channel stays on it. |
| A round's winner is the best-ranked path among the handshakes completed by `RoundBetterPathWait`, 200 ms, after the round's first, the earliest among equals; the round stops waiting once no dial still running ranks higher ([transport.md](transport.md), "Where the port is reached"). | A `lan` answer a few milliseconds behind a virtual network's is the better channel, and a round whose first answer ranks highest waits for nothing. |
| A round on a `connected` hub takes the channel only when its winner's path ranks higher than the live channel's, or ranks the same and its handshake took less time than the live channel's took when it won. | A change of network is the moment a better path can appear, and moving the channel costs every stream on it. |
| A round on a `connected` hub sends one `ping` on the live channel. When its `pong` has not come within `RoundLiveCheckWait`, 1.5 s, the round's winner takes the channel whatever its path. A live channel the hub has sent no frame on yet gets no `ping`. | After a network change the live session can be dead while its socket still reads open, and the row would stay on a channel that carries nothing until the keepalive ends it. The hub refuses a session whose first frame is not `hello` with `hello_invalid`. |
| On Android 12 and later, the app watches the phone's best network that is not a VPN; before 12, the app's default network. | While the app's own VPN is up, the app's default network is that VPN, and a move between Wi-Fi and a mobile network does not change it. |
| A winner that is no better is closed before its `hello`, and the live channel stays where it is. | One admitted session per binding: a `hello` on the loser ends the channel that is working. |
| A better winner sends `hello`. The hub ends the old session with `refused {code: replaced}`, which the client expects on the session it moved off and never shows as the row's `replaced`. | The client replaced its own channel; the row's `replaced` is for another client taking the binding. |
| The row shows the new channel's `reached_through` and `rtt_ms` as after any round. | The row reads the channel, whichever round made it. |

A `connected` row shows two tags beside its dot, each one short token: the
state word `ui.state.connected_through` with the word for `reached_through`,
and `ui.state.rtt` with `rtt_ms` rounded to a whole number. The client sends
a `ping` frame of its own every `CLIENT_PING_INTERVAL_S`, 20 seconds, and once
right after the channel moves to a new session, and each `pong` whose `nonce`
is the last `ping` sent on that session sets `rtt_ms` to the time from that
ping to its pong, so the tag changes at every ping. The client sends no
WebSocket ping. No sentence goes with either tag.

The row's controls, from left to right:

| Control | Shown | Enabled | Does |
| --- | --- | --- | --- |
| **Details** | always | not while `is_leaving` | opens the hub's Details page ("Details") |
| **Configure** | always | not while `is_leaving` | opens the hub's dialog ("Configure") |
| **Panel** | when `is_panel_allowed` | when the hub is `connected` and not disabled | job `ui.job.opening`: asks `service {is_panel: true}` for a sign-in token, makes the panel's forward when the hub has none, then opens the system browser at `http://panel-<hub-id>.localhost:<local-port>/?tkn=<token>` (on macOS `http://localhost:<local-port>/?tkn=<token>`); a failure, `permission_denied` among them, writes the code on the row's error line |
| **Reconnect** | in `replaced` only | always | takes the binding back and starts a round |
| **Leave** | always | not while `is_leaving` | arms; the second press deletes the binding at once, whether or not the hub answers: the core stops that hub's forwards (the panel's among them), mounts and viewers, leaves its network when no other hub uses it, forgets the binding, and only then tells the hub once, in the background, trying the hub's addresses in turn with an equal share each of `CLIENT_LEAVE_TELL_TIMEOUT_S`, 5 seconds, a refusal or an unreachable hub changing nothing; the row shows `ui.job.leaving` and goes when the core has forgotten the binding, which never waits on the hub |

The panel's forward is a forward of the local port table whose far end is
`connect {is_panel: true}`; it listens from the first press of **Panel**
until the hub is left or the client quits. The panel answers through it
over plain HTTP, the channel being its encryption, and signs the browser
in with the token, so no panel password is asked; a token that no longer
spends lands on the ordinary login page. `<hub-id>` is the hub's id, so
each hub's panel keeps its own session cookie in the browser.

| Rule | Reason |
| --- | --- |
| The panel opens on a host no app opens on: `panel-<hub-id>.localhost`, and `localhost` on macOS and iOS, where every app opens on `127.0.0.1` or `[::1]` ("The Apps page"). | A browser sends a host's cookies to every port of that host. An app's server on the panel's host would receive the panel's session cookie and could act on the panel with it. WebKit resolves `localhost` and no other `.localhost` name. |
| The panel's forward listens on `127.0.0.1` and on `[::1]`, as every forward a browser opens does ("The local port table"). | macOS and iOS resolve `localhost` to `::1` and `127.0.0.1`, and a browser tries `::1` first. |

The row of the hub whose gateway the AI tools point at shows `ui.hub_is_exit`
under its mono line; the AI page sets it.

The join row is an input for the link and a **Join** button. On a phone the
row opens the Join page: a camera view that scans the hub's QR, and under it
the same input. The QR carries the whole link ([transport.md](transport.md),
"The links"), the same compressed form a person
pastes, so a scan and a paste are one path: the app inflates it, stores the
binding at once with every address and the overlays' material, and the
channel's rounds do the rest. The button shows `ui.job.joining` while the
link is checked and the binding written; a success adds the row, which
reads `ui.state.connecting` as its first round starts; a failure writes the
code (`link_unreadable`, `hub_untrusted`) under the input. A hub none of the
link's addresses reaches yet leaves the row on the waiting line the Hubs
table gives, with its ticket unspent.

A `neutrino://enroll/` link opened anywhere else on the machine, from a
browser, a chat or a QR reader, opens the client with the link in the join
input: on the Hubs page on a desktop and on Join on Android. The person
presses **Join**; iOS takes no link.

| Rule | Reason |
| --- | --- |
| Linux's packages install the desktop entry with `MimeType=x-scheme-handler/neutrino;` and `Exec=nclient gui %u`; the Windows msi registers the URL protocol `neutrino` under `HKLM\Software\Classes`, its command `"<install folder>\nclientw.exe" gui "%1"`; the macOS app claims the scheme with `CFBundleURLTypes` and takes the link in `application:openURLs:`; Android's MainActivity is `singleTask` and takes a `VIEW` intent of the scheme `neutrino` and the host `enroll`. | The link opens the client the system already knows, by the system's own mechanism. |
| One running client takes the link. `nclient gui <link>` that finds a client running hands it the link with `POST /api/show {link}` and exits; macOS and Android hand it to the running app themselves. A link that does not start with `neutrino://enroll/` is dropped. | A second client would hold nothing; a click goes to the window the person already has. |
| `nclient gui <link>` never runs the client itself. With no client running it writes the link to `join_link`, a 0600 file in the client's configuration directory, starts the installed client as `nclient gui` with no link, and exits; that client reads and deletes the file at its start, and one another account's client keeps from holding the machine deletes it and logs that a link was dropped. A checkout, with no installed client to start, runs with the link it was given. | The command line of a process is read by every local account for as long as it runs, and the link holds the ticket and the networks' secrets. |
| The state carries `join_link_serial`, how many links were handed over, and never the link; the window takes the link once with `POST /api/join_link/take` and puts it in the input. | The link holds the ticket and the virtual networks' material, and the state holds no secret. |
| A link fills the input and never joins by itself. | A web page could otherwise join the client to any hub without a press. |

### Joining before the hub is reached

| Rule | Reason |
| --- | --- |
| A join (a scanned QR or a pasted link) stores the binding at once, with the link's ticket kept and no token yet, and the Hubs page shows the hub's row in the same frame: the state line reads `ui.state.connecting` as its first round starts, the mono line is the link's first address, and the virtual network line is live from the link's `overlays`, with the picker and **Use** in **Configure**. | Nothing a person pastes or scans is refused for the hub being out of reach at that moment: a phone on 4G adds the hub now and reaches it later. The link carries the network's material at once. |
| The channel's rounds run as for any hub, each knock a join's while the binding holds no token. The first time a handshake completes under the link's key, the client spends the ticket there with the `join` frame, keeps the token, and only then knocks again as a bound peer and sends `hello`; from then on the binding is ordinary. | The join and the first channel share one reachable address, whichever path gave it. |
| A client holds at most one binding per hub id, and a join to a hub ends the binding held before for that hub as at a leave: its row goes, and what it held (forwards, mounts, viewers, its virtual network) stops. Right after the ticket is spent and before the `hello`, the client ends a binding holding the binding id the hub returned, as the hub returns for a client joining again from the same installation ([protocol.md](protocol.md), "Joining and leaving"), and the hub is not told. When a `welcome` names a hub id another binding holds, the client ends that binding before it takes the first `state`. If that binding holds a token, the client tells the hub it leaves as **Leave** does, in the background, and a refusal or an unreachable hub changes nothing. The Hubs page then has one row for the hub. | The hub id reaches the client only in the `welcome`, and before it the binding id the hub returned is the one sign of the same hub. A binding with the same id lost its token to the join, and its open session would read the new `hello` as `replaced` by another client. A binding with another id names a row the hub forgot, or a row the hub keeps until the client leaves it. |
| A client that starts with two or more bindings holding one hub id, as an older version left them, keeps the one joined last and ends each other one as a `welcome` ends it, telling the hub for each one that holds a token. | One binding per hub id holds from the start, so every lookup by hub id, the Hubs page's among them, finds one binding. |
| A ticket the hub refuses (`ticket_spent`, or any refusal of the join but `admission_paused`, `control_unavailable` and `channel_full`) puts the row on the `join_refused` line with that code's wording, **Leave** as its only action, and no further rounds; the person scans again. | A dead ticket cannot be revived; a loop on it is a hang with a name. |
| `admission_paused {retry_after_s}` keeps the ticket: the row reads the `admission_paused` line counting down `retry_after_s`, and the client joins again when it reaches 0. | The hub paused new enrolments after too many failures; the ticket behind the pause is still valid. |
| `control_unavailable` and `channel_full` keep the ticket as well. The row reads the `hub_silent` or `hub_off_overlay` line counting down the refusal's `retry_after_s`, or a minute when the refusal names none, and the client joins again when it reaches 0. The hub transport's `control_unavailable` names 5 seconds. | Neither refusal judges the ticket. The hub's transport makes `control_unavailable` while the hub's Python is away, as for a restart. A join that waits a minute comes back up to a minute after the Python. |
| A ticket lives 30 minutes, which the Clients page says beside the QR. | A phone that has to raise a network first needs more than five minutes. |

### The virtual network line

Under a hub's body sits one line for the engine this client runs for the
hub's virtual network: the engine, the state word with the client's address
when on, then the error line. Its controls are in **Configure**
("Configure"). The line says what this client's engine does, never whether
the hub is reached over the network: the rounds dial the hub's address on
every network the hub publishes whatever the line says ("The Hubs page").
The line has two states a person sees: `on`, the engine runs and has an
address, and `off`, `ui.overlay.off` (未使用), with `error` holding the
engine's code when it stopped. A step in progress is the job `overlay_job`:
`connecting` with `stage` `login`, drawn as `ui.overlay.connecting` (正在连接)
with the pulsing dot and the stage's reason line, and `disconnecting`, drawn
as `ui.job.disconnecting` with the pulsing dot:

| State | Event | Next | The line |
| --- | --- | --- | --- |
| `off` | **Save** with **Use** on | `off`, `overlay_job` is `connecting`, `stage` is `login` | `ui.overlay.connecting` and `ui.stage.login` |
| `off` | **Save** with **Use** on, the network's range overlapping one of the machine's networks | `off`, with `overlay_range_overlap`; nothing is joined | `ui.overlay.off` and the error line |
| `off`, at the start of a desktop client or at a later poll | the client daemon already runs the hub's network, with an address | `on`, with no connect and no job; `address` is set, and the round is told as for a connect | `ui.overlay.on` |
| `off`, connecting | the engine reports an address | `on`; `address` is set and the job ends; a network change, so a round starts at once ("A network change starts a round") | `ui.overlay.on` |
| `off`, connecting | the engine stops, or no address within 90 s | `off`, with error (`overlay_no_address`, or the engine's code) | `ui.overlay.off` and the error line |
| `off`, connecting | **Save** with **Use** off | `off` | `ui.overlay.off` |
| `on` | **Save** with **Use** off | `off` after the engine stops; `overlay_job` is `disconnecting` meanwhile | `ui.job.disconnecting`, then `ui.overlay.off` |
| `on` | the hub's frame no longer lists the network | `off`, with `overlay_withdrawn` | `ui.overlay.off` and the error line |
| `on` | the engine stops by itself | `off`, with the engine's code | `ui.overlay.off` and the error line |
| any | the person leaves the hub | `off` | row gone |

| Rule | Reason |
| --- | --- |
| The client never changes the chosen engine, never retries a failed connect and never moves to another network by itself. | The person chose; a client that changes the choice cannot be reasoned with. |
| A connect is one attempt with one stage, `login`: the engine starts, logs in and gets an address within 90 s, with the reason line `ui.stage.login` under the job's word. When the engine has an address the line reads `on`, whatever the hub's channel does. | A mobile network needs most of a minute for the login alone. The line says what the engine did, and the hub row says what the channel did. |
| The 90 s of `login` cover the engine's join. A join still running at the end of them is given up and the line goes `off` with `overlay_no_address`; a cancel or **Use** off gives it up at once. A given-up join that ends later stops its engine, unless a later connect or another hub's network holds it or the client is quitting. On the desktop every request to the client daemon, over the Unix socket or the Windows pipe, waits at most `CLIENT_DAEMON_REQUEST_TIMEOUT_S`, 10 s, for each write and each read of the answer; an EasyTier `join`, `join_console`, `leave` or `leave_console` waits `CLIENT_DAEMON_EASYTIER_TIMEOUT_S`, 30 s, the daemon's stop of the core, terminated and then killed, before its answer, and `files_up` waits `CLIENT_DAEMON_FILES_UP_TIMEOUT_S`, 115 s, the adapter's address step and its probe. | A join the daemon never answered kept the line at `ui.stage.login` for ever, and a Windows pipe read had no limit at all. |
| Nothing on the line depends on the hub's channel: the client sends no probe to the hub through the network, shows no wait for the hub, and never holds the channel to the network's address. | A line that waited on the hub read as a broken network while the network was up, and a channel held to one address missed the others of the round. |
| The `login` stage's start and end is one log line with its duration. | A connect that fails on a phone is explained from the log or not at all. |
| A status the engine gives no answer to leaves the line as it stands until the next poll, logged as `status not read`, on the desktop for all three engines: an `easytier-cli` that times out, fails, or prints no peer table while the daemon's core runs; a `netbird status --json` that times out or fails while its daemon answers; a `tailscale_status` request the client daemon does not answer in time. The network goes `off` when the engine says so, and `overlay_daemon_down` stays for a daemon that is not there. | On a loaded Windows machine the CLI took over its 10 s limit, and a line that read this as `off` lost a network the core still held. |
| In EasyTier's console mode the `login` stage's 90 s cover the registration with the console; after it the job stays `connecting` with the reason line `ui.reason.console_waiting` (registered with the console, waiting for it to assign a network) until the owner assigns one or the person saves **Use** off. | The console's owner decides when a new machine gets a network; the client cannot hurry that, and failing after a minute would read as a fault. |
| On the desktop the client daemon runs easytier-core with no secret on its command line: a manual network's secret in its file, and a console's address, its token in the path, in the core's environment as `ET_CONFIG_SERVER`, the one `ET_` variable the daemon lets through; no log line or state field carries it ([privilege.md](general/privilege.md), "The client daemon is the client's one privileged part"). | Every local account reads the process list, and EasyTier 2.6.4 takes the console's address from an argument or that variable alone. |
| At start, the one hub whose **Use at start** is on gets one connect; a failure leaves it `off` with the error and no retry. | A machine that should be on the network after a reboot comes back on it; a hub that is gone does not keep the machine trying. |
| At the start of a desktop client, a hub's network that the client's own engine already runs, with an address, reads `on` at once, whatever **Use at start** says, and **Use** off stops it as any other. The hubs last left `on` are asked first, each with its chosen engine first, and one network is taken. **Use at start** then connects only a hub whose line is still `off`, and another hub's is refused `overlay_other_network`. A network that has no address yet at the start reads `on` at the first later poll that finds the hub's address inside one of this computer's networks, by the same rules, unless the person turned that hub's line off since the start. | The client daemon keeps a network up across a restart of the client and of the computer, so the network is in use whatever the line says. A line that read `off` over it gave the person nothing to turn off. An upgrade on macOS restarts the client daemon in the same second the new client starts, and EasyTier had no address yet at that look. |
| The phones have no such case. On Android the engine's program and the VPN service live in the app's own process and end with it, so a network never outlasts the line that shows it; the iOS app runs no virtual network. | A phone has no daemon that keeps a network while the app is gone. |
| The hub's address on each network it publishes, the material's `address` (never the hub's name on that network), is a candidate of every round, `on` or `off`, and is dialled with the others at once, with no head start. A path's `result` is what its dial gave. | The computer is often on the hub's network another way: the hub runs on the same computer, the person runs the engine themselves, or another hub's network on the same account reaches this hub. The network is one more path to the hub, and the round picks the path as for every other address. The desktop runs NetBird without its DNS, so the name resolves nowhere. |
| A connect first checks the material's `hub_network`, the network of the hub's address with its prefix (NetBird `100.88.0.0/16`, EasyTier `10.144.0.0/24`, Tailscale the hub's address as a /32), against the machine's networks read at the connect: on a desktop all of them, on Android the phone's networks that are not a VPN. When it overlaps one, the connect ends `off` with `overlay_range_overlap {range, network, name}`: the `hub_network`, the machine's network and its interface. An empty or missing `hub_network` is not checked, and on a desktop neither is a network that already holds the hub's address here, whichever engine runs it ("Another engine on this computer"). | A network whose range is also one of the computer's networks takes the traffic of one of the two, and the person learns which network to change before anything is joined. Read at the connect, the adapter of a network the client has just left is no longer among them. |
| A machine is on one hub's virtual network at a time through the client's own engine, on the desktop as on the phone: while any hub's line is not `off`, **Use** in every other hub's **Configure** is disabled with the reason `overlay_other_network`, and the core refuses a connect for another hub with the same code. | Two hubs' networks on one machine would carry the same addresses two ways, and the machine's one NetBird daemon and one EasyTier console serve one network. |
| A hub that publishes no virtual network has no virtual network line, and its **Configure** has no virtual network part. | A client reaches a hub over its LAN, through Direct, a frp node or the relay, so a hub with no virtual network is an ordinary hub, and a line that names only what is absent tells the person nothing. |

#### Another engine on this computer

On the desktop, an engine of the hub's is `is_running_here` when this
computer is already on the hub's network through that engine and the client
did not start it: an address of this computer's own sits in a network that
holds the hub's address on that engine (the material's `hub_address`, else
the binding's address inside the engine's prefix), no hub's line of the
client's runs that engine (`on`, or a step running) nor was last left `on`
with it (`is_overlay_on` on a binding whose engine it is), and the client's
own engine's status does not read `on` for that network. The addresses are
the ones the client already reads for the `lan` path: `ip -j address show up`
on Linux, `ifconfig` on macOS, `Get-NetIPAddress` on Windows; the client
reads them each time its overlay poll looks at the networks. A read that
finds no network failed, and the networks last read stand; routes applied
before the first read wait for one.

| Engine | What holds the address | Linux | macOS | Windows |
| --- | --- | --- | --- | --- |
| NetBird | the WireGuard interface, the account's network as its prefix (a /16 in 100.64.0.0/10) | `wt0`, the client's own `nbclient0` | `utun100`, the client's own `utun109` | `wt0`, the client's own `nbclient0` |
| EasyTier | the TUN device, the network's prefix (a /24 by default) | `easytier` on a hub, a name EasyTier picks elsewhere | a `utunN` EasyTier picks | `easytier` on a hub, a name EasyTier picks elsewhere |
| Tailscale | one address with the prefix /32 in 100.64.0.0/10 | `tailscale0` on a hub, the client's own `tsclient0` | a `utunN` | `Tailscale`, the client's own `NeutrinoTailscale` |

| Rule | Reason |
| --- | --- |
| The check reads addresses and prefixes, never interface names. Tailscale's is the one exception to the network test: any address of this computer's with a full-length prefix in `100.64.0.0/10` or `fd7a:115c:a1e0::/48` makes the hub's Tailscale `is_running_here`. | Every engine on macOS is a `utunN`, a person's own EasyTier names its device as they like, and the hub's NetBird and the client's both use `wt0`; an address inside the hub's network says the computer is on that network, whatever its interface is called. |
| The address must sit in the network of the interface's own prefix, so a Tailscale address (a /32 in 100.64.0.0/10) never reads as NetBird. | Tailscale and NetBird share 100.64.0.0/10, and only the prefix tells the hub's NetBird network from a Tailscale address beside it. |
| A network the client's own engine runs, or left `on` at the last quit, is never `is_running_here`, whatever the line says. | The client's engine holds the same address while it runs, and the daemons keep a network up across a restart of the client. A line that went `off` while the daemon kept the network was hidden, and its connect at start refused `overlay_running_here`. |
| The chosen engine `is_running_here` hides the hub's line. In **Configure**, an engine `is_running_here` is greyed in the picker, and **Use** is disabled with `ui.reason.overlay_running_here` while it is the one chosen; with every engine the hub publishes `is_running_here`, **Configure** has no virtual network part. The core refuses a connect of an engine `is_running_here` with `overlay_running_here {engine}`. | The round dials the hub's address on that network anyway, so the path's result in **Details** says whether it reaches the hub, and a second engine on the same network would carry the same addresses twice. |
| The phones have no such check. | A phone cannot tell which engine another app's VPN runs. |

#### The client's tailscaled

| Rule | Reason |
| --- | --- |
| The client's tailscaled has its own state, socket, device and port: state in the client's state directory under `tailscale`, the socket `/run/neutrino/client/tailscaled.sock` on Linux, `/var/run/neutrino/client/tailscaled.sock` on macOS and the pipe `\\.\pipe\ProtectedPrefix\Administrators\Neutrino\tailscaled_client` on Windows, the device `tsclient0`, the next free `utunN` on macOS and `NeutrinoTailscale` on Windows, and the port 41642. | A hub on the same computer and a person's own install take Tailscale's defaults, `tailscale0` and 41641. |
| It starts with `--no-logs-no-support` on every system: the Linux unit, the macOS LaunchDaemon and the Windows child command. | Without it tailscaled uploads its logs to Tailscale's log server. |
| Its service runs only while Tailscale is in use, kept by the client daemon with the file `tailscale_in_use`, as NetBird's ("The client's NetBird daemon"); no package starts it. | The same mechanism as NetBird's, for the same reasons. |
| On Windows tailscaled is no service: the client daemon runs it as its own child with `--windows-mode=dev` while the file is there, restarted after an end as the core is, tied to the daemon's life by the daemon's job, with its output in `tailscaled.log` in the client's log directory. The installer makes its state folder and registers nothing for it. | tailscaled run by the service control manager drops the flags that keep it apart from a hub's and a person's own, and refuses a pipe outside the administrators' prefix; dev mode opens the pipe to SYSTEM alone ([network.md](hub_components/network.md), "Tailscale"). |
| Every `tailscale` command runs as root in the client daemon: `tailscale_on {tailnet, hostname, auth_key}` starts the service and runs `tailscale up --reset --accept-dns=false --accept-routes=false --hostname=<name>`, with `--netfilter-mode=off` on Linux and `--unattended` on Windows; `tailscale_off` runs `tailscale down`, which keeps the node and stops the service; `tailscale_routes {is_routes_accepted}` runs `tailscale set --accept-routes=<true or false>` as "The subnet routes" chooses; `tailscale_status` reads `tailscale status --json`. | tailscaled takes prefs from root alone, and the client runs as the person. |
| A key goes to `tailscale up` only while the daemon holds no node of the hub's tailnet: the key the client link carried, else one the hub makes when asked with `overlay_key`. A key Tailscale refuses, spent or expired, is replaced once by one the hub makes. A node of another tailnet is logged out first. The key reaches `tailscale up` in a file only root reads, deleted after it. | A turn of **Use** off and on again needs no key, and a key is worth nothing once used. |
| The key the client link carried stays on the binding's `tailscale` object when the hub's state names the tailnet without one. | A client joined on the hub's LAN that turns Tailscale on away from it reaches no hub to ask for a key. |
| The client takes no DNS from the tailnet, its subnet routes as "The subnet routes" says, and on Linux no firewall rules of the daemon's own. | The resolver stays the computer's own, and Tailscale's default rules drop the 100.64.0.0/10 traffic of every other engine. |

#### The client's NetBird daemon

| Rule | Reason |
| --- | --- |
| The client's NetBird daemon answers at an address of its own: the socket `netbird/netbird.sock` under the client's run directory on Linux and macOS, in a 0700 directory root owns, and the pipe `neutrino_client_netbird` on Windows ([files.md](general/files.md)). Every `netbird` command the client daemon runs names it with `--daemon-addr`, and the setup key reaches `netbird up` through a file only root reads, deleted after it. Its `up` takes the WireGuard interface `nbclient0`, `utun109` on macOS, and the port 51821. | The hub's daemon on Linux and a person's own install answer at NetBird's default socket with `wt0` and 51820. Two daemons on one socket leave the second unable to bind, and systemd restarts it every 5 s for ever. On Windows NetBird's unix socket breaks its own identification and a loopback port carries no identity, so the pipe is the one address it accepts, open to other local accounts for its unprivileged commands alone ([privilege.md](general/privilege.md), "The client daemon is the client's one privileged part"). |
| The daemon's service runs only while NetBird is in use. The client daemon, root or SYSTEM, keeps the file `netbird_in_use` in its state directory: **Use** sends it `netbird_on`, which writes the file and starts the service, before `netbird up`; a leave sends `netbird_off` after `netbird down`, which removes the file and stops the service, and on Linux disables it. At its own start the daemon starts the service when the file is there and stops it otherwise. | A NetBird the client does not use holds nothing open. The client daemon already runs as root on every desktop, and the client runs as the person, who cannot start a system service. |
| No package starts the service: the Linux unit is never enabled and an install runs `systemctl disable --now` on it, the Windows service starts on demand, and the macOS LaunchDaemon is not run at load. | An older package enabled it and left it restarting for ever; the install stops it, and a person who used NetBird before the upgrade turns **Use** on again, since no older package wrote the file. |

#### The subnet routes

A hub offers the networks it serves as subnet routes on every engine
([hub_components/network.md](hub_components/network.md), "The ways in from
outside"), and a NetBird or EasyTier peer or a tailnet device of the
person's own may offer more. The client takes them all or none, as one
setting says: `is_overlay_routes_wanted`, the switch
`ui.settings.overlay_routes` on the Settings page's **Network** card.

| Rule | Reason |
| --- | --- |
| One switch holds for every engine the client runs, NetBird, EasyTier and Tailscale alike. It is off until the person turns it on. The key of 0.7.6, `is_overlay_routes_accepted`, is ignored, so an upgraded client starts off too. | The hub keeps offering its routes, and the client decides whether it takes them, in one place for every engine. A route reaches every port of a machine behind the hub. 0.7.6 wrote its default `true` under the old key on every save, so the old key says nothing the person chose. |
| The default route, `0.0.0.0/0` and `::/0`, is never taken and is no overlap, whatever the switch says. | A default route through a virtual network took the whole traffic of the Android app before, and the computer's way out is its own network. |
| On the desktop, a route broader than a /8 is never taken by NetBird or EasyTier, and there it is no overlap: NetBird leaves it out of the selection, EasyTier leaves it out of the file's list, and the client daemon refuses a `join` whose `routes` name one with `overlay_request_invalid`. A /8 and every longer prefix is a route like any other. Tailscale's routes are accepted or refused as one, so a broad route there is taken with the rest and overlaps a machine's network as any route does. | A route that broad is a mistake: `0.0.0.0/1` and `128.0.0.0/1` together are the default route under another name. The guard keeps it out as the default route is kept out. | <!-- scan: allow -->
| A route inside the network's own range is no subnet route: NetBird's and Tailscale's `100.64.0.0/10`, Tailscale's `fd7a:115c:a1e0::/48`, and for EasyTier the network of this node's own address and the material's `hub_network`. It is never taken and is no overlap. | The hub is reached at its address on that network, and the network's own interface sits in that range. |
| While the switch is on, each overlay poll reads the routes the network offers, taken or not, and the machine's networks, as the `lan` path reads them. When no subnet route overlaps one of the machine's networks, every one is taken. When any one does, none is, and each overlapping route is reported with the network it overlaps and that network's interface. At the first poll after the overlap is gone, every route is taken again. | A route onto a network the computer sits on takes that network's traffic into the tunnel, and a person reads one clear state: all taken, or none and why. |
| While the machine's networks are not read, no route is taken, as with the switch off. | An overlap the client cannot see is no proof there is none. |
| A change takes effect at once on the network that is on: the switch wakes the overlay poll, and every poll after it applies the switch again. | The person sees the change without turning the network off and on. |
| The client state's `overlay_routes` reports it: null while the switch is off, no network is on, or the network's routes are not read yet; else `{is_routes_accepted, state, accepted, overlaps}`, `state` being `accepted` with `accepted` every route taken, empty when the network offers none, or `held` with `accepted` empty and `overlaps` one `{route, network, name}` per overlap, `name` the interface of the overlapped network (`wlp2s0`). The **Network** card draws it under the switch ("The Settings page"). It has the shape of the hub's `OverlayRoutesView`. | The person sees which routes the computer took, or which network holds them back, in the words the hub's panel uses for its own. |
| An EasyTier console's network takes what the console sets, and reports no `overlay_routes`. | The console's owner sets its routes. |
| On macOS, after each start or stop of the EasyTier core, the client daemon sets the address of each broadcast interface again, with its own mask, when no interface holds a route to its network, and the system adds the route with the address. | EasyTier removes a route with `route delete <network> -interface utunN`, and macOS deletes the route to that network whatever its interface, the LAN's own included. A Mac that joins a network an EasyTier route already covers gets no route of its own. A route added with the address goes when the address goes. |

How each engine reads the routes and takes them, on Linux, Windows and macOS
alike:

| Engine | What the poll reads | All taken | None taken |
| --- | --- | --- | --- |
| NetBird | `netbird networks list`, every route, selected or not, through `netbird_routes {is_routes_accepted, local_networks}`; the client daemon chooses and answers `{"routes": {state, accepted, overlaps}}`, or `{"routes": null}` while the switch is off | `netbird networks select` names every route but an exit route, one broader than a /8 and one inside NetBird's range; a route named by domains is selected with them | `netbird networks deselect all`; nothing runs while the selection already matches |
| Tailscale | `tailscale status --json`, the `PrimaryRoutes` of every peer, through `tailscale_status` | `tailscale set --accept-routes=true` through `tailscale_routes {is_routes_accepted}`, once the peers offer a route | `--accept-routes=false`: while held, while the switch is off, while no route or no status is read; `tailscale up` always states it, and the routes come with the check that follows the join; the client never names `--exit-node`, and `--reset` clears one |
| EasyTier, manual | `easytier-cli route`, the `proxy_cidrs` of the other peers, IPv4 alone | the file's `routes` list names every route taken | the file's `routes` list is empty; the list replaces every route the peers offer, and the file names no exit node |

For EasyTier a poll while the core lists no other peer leaves the file as it
is, a join names the list the core's table gives, else the list last given,
and the daemon restarts the core only when the file changes.

On Android the app decides for every engine in one place: each engine asks
for its device with every route its network offers, and the VPN service
builds the device with those that pass ("The Android app's virtual
network").

| Rule | Reason |
| --- | --- |
| A route inside the network's own addresses always goes in: the network of the phone's address, and for Tailscale all of `100.64.0.0/10`. The default route never goes in, and it is no overlap. Every other route is a subnet route. | The hub is reached at its address on its network, and a default route through a virtual network took the whole traffic of the app before. |
| A subnet route that holds EasyTier's peer or console address, as the material names it, resolved once, does not go in, and it is no overlap. | EasyTier hands the app none of its sockets to protect, so its own connection to the peer would enter its own tunnel. NetBird and Tailscale hand over every socket they open to the outside. |
| While the switch is on, the other subnet routes go in all or none: all of them when none overlaps a network the phone is on outside the VPN, as the phone's networks that are not a VPN name their addresses; none of them when one does. The **Network** card then reads `ui.settings.overlay_routes_held`, one `ui.settings.overlay_route_overlap` line per overlapping route naming the route, the phone's network and its interface, then `ui.settings.overlay_routes_return`. With every route in, it reads `ui.settings.overlay_routes_accepted` with the routes, or `ui.settings.overlay_routes_none` when the network offers none. While the switch is off no subnet route goes in and the card shows the switch alone. | A route onto the phone's own Wi-Fi would carry the phone's LAN into the tunnel, and the desktop's rule holds on the phone. |
| A change of the switch, or of the phone's own networks, sets the card again, and when it changes which routes go in it sends the running program `renew`, and the program asks for its device again; the program keeps running. The routes come back by themselves once the overlap is gone. | Android builds a new device for every change of a VPN's routes. |

### Configure

**Configure** opens the hub's dialog, in the shape of the AI page's
**Configure**: its title, `ui.configure`, with the hub's name beside it in
mono, the parts below, its frame lit amber while it differs from what the
client holds, and **Cancel** and **Save** at its bottom right. Nothing in it acts before **Save**, and a
press on the backdrop or Escape closes it as **Cancel** does.

| Part | Holds | Enabled |
| --- | --- | --- |
| **Paths** | one switch per entry of `paths[]`, named by `ui.through.<path>`, with its `address` in mono beside it | always, but the one switch left on: it is disabled with the reason `ui.reason.last_path` |
| **Virtual network**: the picker | the engines of `overlay.networks`, when it has two or more; on the desktop an engine `is_running_here` is greyed | while the line is `off` with no job; disabled, it shows the engine's name |
| **Virtual network**: **Use** (`ui.network_connect`) | a switch, on while the line is `on` or connecting | not while the hub is `disabled` (reason `ui.reason.disabled`), not while another hub's line is not `off` (reason `overlay_other_network`), and on the desktop not while the engine chosen `is_running_here` (reason `ui.reason.overlay_running_here`) |
| **Virtual network**: **Use at start** (`ui.config.auto_connect`) | a switch, `overlay.is_auto_connect` | not while another hub has it on: it is disabled with `ui.reason.auto_connect_other`, naming that hub |
| **Save** | sends what differs: `/api/hub/config {hub_id, paths, is_auto_connect}` for the switches of paths and **Use at start**, then `/api/overlay/pick`, then `/api/overlay/connect`, `/api/overlay/cancel` or `/api/overlay/disconnect` for **Use**; closes the dialog | while the dialog differs from what the client holds |
| **Cancel** | closes the dialog and keeps nothing | always |

| Rule | Reason |
| --- | --- |
| A **Save** that changes the paths gives the transport the candidates again. It is a network change, and a round starts at once ("A network change starts a round"), while the hub is not `connected`, when it switches a path on, or when it switches off the path the session runs on. A round already dialling keeps its candidates. | A round that dropped a dial halfway would be neither the old one nor the new one. |
| When **Save** switches off the path the session runs on, whatever the path (`lan`, `direct`, `netbird`, `easytier`, `tailscale`, `frps`, `sakurafrp`, `openfrp`, `chmlfrp`, `cloudflare`, `ssh_relay`), the client builds a new connection over the paths still on, and the session ends when none of them answers. When the path switched off is not the one the session runs on, nothing happens to the session. | The person switched the path off to stop using it. |
| **Use at start** is on for one hub at a time, and the core refuses a second with `overlay_auto_connect_other {hub}`. A **Save** that leaves no path on is refused `path_last`. | The machine is on one hub's network at a time, so two hubs asking for it at start would race for it. |
| The paths switched off and **Use at start** are kept with the binding, and a hub left takes them with it. | They are this client's choices for that hub. |
| **Use** applied at **Save** shows its progress on the row's virtual network line, never in the dialog. | The dialog closes at **Save**, and the line is where the network's state is read. |
| The picker does not change the engine of a network that is `on` or connecting. | Changing the engine under a running one is the switch that hangs. |

### Details

**Details** opens the hub's page, also for a hub the client cannot reach:
the back arrow and the hub's name in the top bar, then four cards. The page
draws from the hub's entry of the document, and sends nothing until the
performance test's **Start test**.

| Card | A `connected` hub | A hub that is not `connected` |
| --- | --- | --- |
| **Connection**, its title followed by the hub's dot and state line as on the Hubs page, and the hub's error line as on its row | five figures: the path (`reached_through`, with the path's `node`, `link` or IP version after ` · `), the round trip, how long the session has lasted, and the session's bytes up and down; under them the round trip of `rtt_history` as a line over the last 10 minutes, a lost heartbeat a gap in it | two figures: when the hub was last connected (`last_connected_at`, as time ago, or `ui.details.never`) and the last session's path |
| **Today's usage** | `usage_today` as one bar chart under three tabs, **By feature** first, then **By app** and **By path**, each bar's bytes at its end; **By app** has a row per app, `<app> · <machine>`, the largest first, eight rows in view and the rest scrolling inside the card | not drawn |
| **Paths** | a table of `paths[]`: the path with its address under it, its `result` (the dot and the word of the round's results table) and its `handshake_ms`; the title names `last_round_at` | the same |
| **Performance test** | "The performance test" | the same, reach-only |

| Rule | Reason |
| --- | --- |
| The figures, the round trips and the bytes come from the heartbeats and the streams the session carries anyway; the page asks for no number. | A page that measured as it opened would load the path it describes. |
| `usage_today` counts each stream's bytes by the feature that opened it: an app's web and port entries are `apps`, a viewer `desktops`, a share `files`, the AI gateway `ai`, a terminal `terminals`, the panel's forward `panel`; it counts an app's bytes again by the app, in `apps[]`, and the same bytes by the path the channel was on. The counts are kept with the binding and start again at local midnight. | A person asks what used the hub today, and which way it went; a count kept in memory alone is lost at every restart. |
| A hub left takes its counts with it. | The counts belong to the binding. |
| The core reads the counts from its transport's `usage` every `CLIENT_USAGE_INTERVAL_S`, 10 seconds ([transport.md](transport.md), "The client's local channel"), and maps each stream to its feature by the entry its `open` names. Every stream of every feature passes the client's transport, so every byte the hub carries for the client is counted; traffic on a virtual network that goes to a machine past the hub is no stream of the hub's and is not. | The transport carries every stream, a forward's and a window's alike, and the core keeps what the transport forgets at a restart. |
| `session_up_bytes` and `session_down_bytes` are what the session's TCP connection carried, its control frames and its encryption included. | The bytes the path carried are the bytes the path was paid in. |
| The tabs are the panel's AI tools tabs: a row of words over a faint rule, the chosen one in the text colour over a 2 px accent line, the others muted; their classes are `view_tabs` and `view_tab`. | One idiom for one view chosen of several, on the panel and on the client, and the client's AI dialog takes the same tabs. |

### The performance test

The test measures each path of the hub in turn, at a press of **Start
test**. It runs in the core: the button is its indicator (`jobs.is_testing`,
`ui.job.testing`), and the card shows one bar per path of `test_run` with
the step it is in, above the last finished test.

A path's steps, on a test connection of its own that does not replace the
live session (`hello {is_probe: true}`, which comes with the 0.7.0 protocol):

| Step | What it measures |
| --- | --- |
| `handshake` | the time from the dial to the completed handshake |
| `idle` | 200 round trips of `ping` and `pong` on the quiet connection, each waiting at most `RoundTripTimeout`, 3 s: p50, p95, p99, jitter (the mean difference between successive round trips that both came back) and the share that timed out |
| `download` | a `bench` stream from the hub for 10 s, or until the traffic chosen: the bytes moved over the time spent, in Mbit/s, 0 at the least, and the loss, the hub's own count that its bench result reports; round trips go on beside it, and their p95 is the round trip under download |
| `upload` | the same, to the hub, the loss from the client's own count |

The traffic picker beside **Start test** offers about 1, 10 or 100 MB per
path, 10 at first, and caps each direction at half of it. A path switched
off in **Configure** is not tested. A hub that is not `connected` gets a
reach-only test: each path's `handshake` step alone, its `result` and its
`handshake_ms`.

The results, under the card's title line `ui.test.last` (the date, the
number of paths, how long the test took):

| Part | Shows |
| --- | --- |
| the summary table | per path: the handshake, p50, p95, p99, jitter, timeouts, down, up, down loss (`ui.test.col_down_loss`, "Down loss", 「下行丢包」) and up loss (`ui.test.col_up_loss`, "Up loss", 「上行丢包」) in %, and the p95 under download and under upload; a path whose handshake failed shows its result's word across the numbers |
| **Speed** | per path, down and up on one log scale of Mbit/s, joined by a line |
| **Round-trip spread** | per path, a bar from p50 to p99 on one log scale of ms, p50 and p99 as dots and p95 as a tick |
| **Round trip under load** | per path, the p95 idle, under download and under upload on one log scale of ms, the three dots on the path's one line |
| **What it suits** | per path, a grade for each use, with the number behind it |
| **Export JSON** | the report, saved where the person chooses |
| **Export HTML** | after **Export JSON**: the whole page above as one `neutrino-path-test-<date>.html` that loads nothing and names nothing a person could be found by, as the report below: no hub name, address, port, device or account name, an app by its name alone; drawn in the client's language and dark palette and readable printed; every client fills one template, `client/desktop/frontend/report.html`, with the report **Export JSON** writes, the page's figures and its words, every `<` in them written `\u003c` |

A reach-only test shows a table of the path with its address, its result and
its handshake, as the **Paths** card does.

Every path is TCP, so a lost segment shows as a retransmission. The loss of
a direction is the sender's retransmitted over sent, from its TCP counters
taken at the step's start and end: Linux and Android `TCP_INFO`
(`tcpi_total_retrans` over `tcpi_segs_out`), macOS and iOS
`TCP_CONNECTION_INFO` (`tcpi_txretransmitpackets` over `tcpi_txpackets`),
Windows `SIO_TCP_INFO` (`BytesRetrans` over `BytesOut`, in bytes). The hub
is the sender of the download and reports its count in the bench result;
the client is the sender of the upload. On `ssh_relay`, `frps`,
`sakurafrp`, `openfrp` and `chmlfrp` the sender's TCP connection ends at the
relay server, so the loss
covers that leg alone; the page says nothing of it. **What it suits** does
not use the loss.

The grades, each a dot of the status colours with its word: good (green),
usable (amber), poor (red). A use with two measures takes the worse grade,
and the number shown is that measure's, the second's on a tie:

| Use | Measure | Good | Usable |
| --- | --- | --- | --- |
| **Terminal** | idle p95 | at most 100 ms | at most 250 ms |
| **Web apps** | idle p95; down | at most 80 ms; at least 10 Mbit/s | at most 200 ms; at least 3 Mbit/s |
| **Remote desktop** | down; p95 under download | at least 20 Mbit/s; at most 120 ms | at least 8 Mbit/s; at most 300 ms |
| **Files** | down | at least 50 Mbit/s | at least 10 Mbit/s |

The report is one JSON document, `neutrino-path-test-<date>.json`, that
names nothing a person could be found by: no address, port, hub id, device
or account name.

| Field | Holds |
| --- | --- |
| `format` | `neutrino-path-test/1` |
| `date` | the test's day, `YYYY-MM-DD`, and no time |
| `client` | `version`, `os`, `arch` |
| `hub` | `version`, `os` |
| `test` | `traffic_mb`, `round_trip_timeout_ms` (3000), `idle_round_trips` (200), `load_seconds` (10), `is_reach_only` |
| `paths[]` | per path: `path`, then `provider` and `node` for SakuraFrp, OpenFrp and ChmlFrp, `link` for NetBird and EasyTier, `ip_version` for `lan` and `direct`, then `result` and the numbers of `test.paths[]`: a figure past the timeout is null, as in `test`, and a figure the test did not measure is absent |

| Rule | Reason |
| --- | --- |
| The page draws the charts from `test` and grades the uses by the table above; the three clients grade alike. | A grade is a reading of the numbers, and two clients reading one test differently would contradict each other. |
| One test runs per hub at a time, and the hub serves one `bench` stream at a time; a second gets `bench_busy` on the hub's error line. The paths after it are not run, and the last finished test stays. | A second test at once halves what each measures. |
| The core runs the paths one after another in the rank order of "A network change starts a round", each through its transport's `path_test`, which measures every figure ([transport.md](transport.md), "The performance test, in the transport"). | One path at a time leaves each path the line to itself, and one transport measures for the three clients. |
| A hub whose `welcome` named `protocol` 4 gets the live path's test: the path the channel is on, its `handshake_ms` from the last round and its `idle` step on the live session, with no download, no upload and no other path. | A hub of 0.6 reads no probe and serves no `bench` ([transport.md](transport.md), "A client of 5 and a hub of 4"). |
| A test of a hub that is not `connected` dials each path's candidates and closes each connection at its handshake, before any `hello`. | A hub out of reach is asked nothing but whether each path reaches it. |
| A test survives a page switch and the Details page's closing; it ends with the hub's leaving or the client's quitting. | The test runs in the core, and the page is a view of it. |
| The charts' colours are `--color-series-1` (`#338ced`), `--color-series-2` (`#e76624`) and `--color-series-3` (`#00a888` dark, `#009479` light), checked for colour blindness and contrast on each theme's surface; every chart with two series or more has a legend, every mark a tooltip, every dot a 2 px ring in the surface colour so a later dot over an earlier one leaves both seen, and the summary table holds every number a chart draws. | Colour alone tells no series apart for a person who cannot see it, and a number read off a log scale is a guess. |

A round trip that has not come back within `RoundTripTimeout`, 3 s, is a
timeout. It counts in `timeout_pct` alone, and is given no value.

| Rule | Reason |
| --- | --- |
| p50, p95 and p99 are nearest-rank percentiles over every round trip, a timeout ranked longer than `RoundTripTimeout`. A percentile that falls on a timeout is null in `test` and reads `> 3000` on the page: p99 once more than 1% timed out, p95 once more than 5%, p50 once more than half. The p95 under download and under upload follow the same rule over their own round trips. | A made-up value for a lost round trip would set the figures, and a figure taken over the round trips that came back alone would make a path that loses them look fast. |
| Jitter takes the pairs of successive round trips that both came back, and is null when no pair did. | A pair with a timeout in it has no difference. |
| A path whose every round trip timed out reads `ui.test.all_timed_out` ("All timed out", 「全部超时」) across its numbers after the handshake in the summary table, and is left out of the charts and **What it suits**. | The summary table holds every number a chart draws. |
| A chart draws a figure past the timeout at the plot's right edge, as a hollow dot with a small arrow pointing right, and never past the edge; its tooltip reads `> 3000 ms`. | The figure has no place on the scale, and the edge says it is beyond it. |
| **What it suits** grades a figure past the timeout worse than any bound. | A round trip that never came back suits no use. |

## The Apps page

A row per app ([protocol.md](protocol.md), "Apps"): the app's title, the
machine and the app's source word (`ui.app_source.module`,
`ui.app_source.declared`, `ui.app_source.manual`) as the provider line, and
one mono line per entry, its kind and its local address: `<scheme>://<local
name>:<local port><path>` for a `web` entry, and `127.0.0.1:<local port>`
for a `port` entry, with `/udp` after it for a UDP one. A browser resolves
the local name; the system resolver does not on Windows, and on Linux gives
`::1` first, which no forward listens on, so a port entry names the loopback
address the forward listens on, the address a program is given. The local
addresses are fixed, so the row shows them before the app is used. The
controls, from left to right:

| Control | Shown | Enabled | Does |
| --- | --- | --- | --- |
| **Configure** | always | when the app is not in use | the local port dialog ("The local port table") |
| **Open** | while the app is in use, for an app with an `http` or `https` entry | always | job `ui.job.opening`: reads `{token}` with the `service` frame when that entry has `is_token_required`, and opens the system browser at the app's first `http` or `https` entry, in the order the hub lists them; a failure writes the code |
| **Use** | while the app is not in use | when some entry of the app is not unhealthy and the hub is not disabled | job `ui.job.opening`: makes every entry's forward the app has not got, and opens nothing; a failure writes the code, the forwards that started staying up |
| **Stop** | while the app is in use, in **Use**'s place | always | job `ui.job.disconnecting`: ends every forward of the app |

An app is in use from the first forward **Use** made until **Stop**, the
hub's leave, or the client's quit.

| Rule | Reason |
| --- | --- |
| The browser opens `<scheme>://<local name>:<local port><path>`, with `?tkn=<token>` added for an entry with `is_token_required`; `<scheme>` and `<path>` are the entry's url's own. On macOS and iOS the host is `127.0.0.1` for an entry with `is_token_required`, whose page a forwarder of the agent's serves, and `[::1]` for every other entry. | A browser resolves a `.localhost` name to the loopback by itself and keeps cookies per host, so two apps never overwrite each other's login; Safari and WebKit resolve no `.localhost` name, so on macOS and iOS every forwarder's page shares one host, and two apps whose cookies have the same name sign each other out. A forwarder takes every other entry's login cookie out of what it passes on ([agent/module_template.md](agent/module_template.md), "The run"), and a page no forwarder serves passes on every byte. In the lab such a page on `127.0.0.1` received code-server's login cookie. A browser keeps the cookies of `[::1]` apart from those of `127.0.0.1` and `localhost`. |
| On a Mac with no IPv6 loopback no forward listens on `[::1]` ("The local port table"), and **Open** opens every entry at `127.0.0.1`. | The page still opens, and receives the cookies of `127.0.0.1` as a forwarder's page does. |
| A token is read at every **Open**. | The token of VSCodium, code-server, CloudCLI, Codeg, DeepSeek Harness, CodeBuddy Code, Kimi Code, SiYuan, Hermes WebUI, Ayakaleaf, AstrBot and ComfyUI is spent once and dies after 60 seconds; VS Code's is read from the URL by VS Code's own page. |
| An entry the hub reports unhealthy keeps its forward and shows `ui.unhealthy` on its line. | The forward stays where the person put it; the service behind it can come back. |
| A declared app's `file` entries are on the Files page and not here, and an app whose entries are all `file` entries has no row. | A share is mounted, not opened in a browser, and the Files page holds every mount. |
| No Apps page shows an `ssh` entry, so the machine's SSH server, whose entries are all `ssh` entries, has no row ([protocol.md](protocol.md), "Apps"). A desktop forwards each `ssh` entry by itself ("The local port table") and reaches it with `nclient ssh` ("SSH for other programs"). | The SSH server is a function of every machine, as the terminal and the remote desktop are, and no program a person opens; a phone reaches a shell on its Terminals page. |
| A phone's Apps page is this page: Android forwards each entry in its foreground service, and iOS while the app is in front ("The iOS app"). | One page on every client; the ports the phones lacked are an app's entries like any other. |

A UDP entry's forward is one UDP socket bound to `127.0.0.1:<local port>`
while the app is in use, and one `connect` stream:

| Rule | Reason |
| --- | --- |
| The forward opens its stream at **Use**, and again at the first datagram that finds it has none, after the hub's session was replaced or the far end closed the stream. | A UDP program has no connection to start a stream with, and a stream that ended is opened again by the next datagram that needs it. |
| An open refused at **Use** ends that forward and writes the code on the row's error line, as a failed bind does. An open refused later writes the code on the error line; the forward goes on listening and tries again at a later datagram, at most once a second. The line goes when a datagram comes back on a stream opened after it. | A refusal at the press is the answer to the press; a refusal later is a state the hub can leave without the person pressing again, and a line left after the far end answers again says a fault that is gone. |
| Datagrams that arrive while an open waits for its `accept` are held, at most `UdpHeldDatagramsMax`, 16, and sent when it comes; more are dropped. No datagram waits anywhere else. | A program's first datagram is often its only one, and a bounded hold keeps it without a queue. |
| Each datagram goes into the stream with the port it came from as `source`. The forward remembers, per `source`, the address it last came from, for at most `UdpSourcesMax`, 64, sources, the one idle the longest giving way; a record for a `source` it no longer remembers is dropped. | A reply returns to the local program that asked, and two programs on one forward stay two peers. |

## The local port table

A forward is a listener on `127.0.0.1:<local-port>`, and on `[::1]` at
the same number for a forward a browser opens, that opens one
`connect` stream to the hub for every connection it accepts and relays the
bytes both ways, or, for a UDP `port` entry, one UDP socket with one stream
for every datagram it carries ([protocol.md](protocol.md), "The connect
stream"). The client's transport holds every forward, which the client
starts with `forward_start` ([transport.md](transport.md), "The local
channel"). No page of any client dials a service's own address; the hub's
agent port is the one address a client dials.

| Entry | The forward listens |
| --- | --- |
| an app's `web` or `port` entry | from the app's **Use** until its **Stop** |
| an `ssh` entry, on a desktop | while the client runs and the hub lists the entry, which it does while it grants this client `ssh` on that machine and the SSH server enables the account |
| `ai` | while the client runs and the hub is the exit of any tool |
| `rdp` | from **Connect** until the viewer ends |
| `file`, on Linux and macOS | from **Mount** until the share is unmounted |
| `file`, on iOS | from **Open** until the share page closes, on a port the system picks ("The share page") |
| an `ssh` entry for `nclient ssh proxy` | for as long as the proxy runs, on no port: the proxy's standard input and output are the stream |
| the hub's panel | from the first press of **Panel** until the hub is left or the client quits |

A `file` entry on Windows goes through the files adapter instead ("The
files adapter on Windows"), and on Android the in-app SMB client's sockets
are `connect` streams themselves; neither holds a local port. A client that
quits ends every forward.

While a hub has no channel, each of its TCP forwards stops accepting new
connections and stays bound to its port. The connections waiting in the
listen queue are accepted and served once the channel is back. The desktop
and the phone do the same. A forward that accepts with no channel can only
close each connection at once. A program such as the kernel's SMB client
then reconnects at once, again and again, for as long as the hub is away.

The local port is the client's to manage:

| Rule | Reason |
| --- | --- |
| An app entry's local port is the hub's `local_port` for it ([protocol.md](protocol.md), "The local name and the local port"), the same on every client. **Configure** opens a dialog titled `ui.app.port_dialog_title` with the app's machine beside it, of one line per entry: its name, its kind and a number field that starts at the hub's number, with **Cancel** and **Save**; a number of the person's, from 1024 to 65535, replaces the hub's on this client alone, and an empty field goes back to the hub's. **Configure** is disabled while the app is in use, with no line under it. | The port a tool is told to use must not change under it, and a number every client shares holds a saved address on all of them. |
| An `ssh` entry's forward listens at the hub's `local_port` for it, the address `nclient ssh list` prints, and has no **Configure**. A number another program or entry holds fails the forward `port_taken {port}`; the client writes the code to its log and tries again at the hub's next state. | A program given a host and a port keeps them, and every program that reads the SSH configuration needs no port at all. |
| A forward with no hub number, `ai`, `rdp`, every `file` entry, a declared app's among them, and the panel's, takes the first free port from 20000 to 23999, and the client keeps the pick for it and gives it the same port on every later forward and after a restart. | Those forwards are reached by the client's own programs, which read the port from the client. |
| A port is free only when nothing listens on it on any address of the machine: a probe binds it on the IPv4 wildcard address, and on the IPv6 one where the machine has IPv6, with no address-reuse option, and closes it; a TCP entry's probe binds TCP sockets and a UDP entry's binds UDP sockets. On Windows a UDP number is not bound at all: it is looked up in the system's own table of UDP endpoints (`GetExtendedUdpTable`, IPv4 and IPv6), and is free only when no endpoint on any address holds it. The forward itself listens on `127.0.0.1` alone. | A loopback listener beside a server on every address takes that server's local traffic, and on macOS a loopback bind succeeds beside it. A UDP socket bound to a wildcard address makes the Windows firewall ask the person whether to let the client reach their networks. |
| A forward a browser opens, an app's `web` entry's and the panel's, also listens on `[::1]` at the same number, on every client, where the machine has IPv6. A `[::1]` that another program holds fails the forward `port_taken {port}`, as a held `127.0.0.1` does, and a `[::1]` listener that ends ends the forward. | A browser reaches a `.localhost` name and `localhost` on `::1` before `127.0.0.1`. A program of another account listening on `[::1]` at the number would receive the page, its `?tkn=` and its cookies. |
| A number is probed again each time its forward is about to listen, with the address-reuse option off Windows so the client's own closed connections still on the port do not count. An app entry's number another program listens on, or another entry of the same protocol holds, is not listened on: that forward fails `port_taken {port}` on the app's error line, and the number never moves by itself. A kept pick of no app that another program now holds is picked again from 20000 to 23999. | A port moved silently breaks a saved address, a clone address or a tool's setting; the person moves it, in **Configure**. |
| The client keeps one table of local ports: the numbers the person set and the picks of forwards of no app, each with its protocol. The dialog refuses with `ui.reason.port_taken` a number that another entry of the same protocol holds in the table or has as its hub number; two entries whose hub numbers collide stay as they are until the person moves one. A TCP entry and a UDP entry can hold one number. The stored table reads an entry with no protocol as TCP. | One table is the only way two forwards never collide that the person can see, and a TCP port and a UDP port of one number are two ports. |

## The AI page

A row per hub's gateway: `ui.module_ai_gateway` as the title, the gateway
address as the mono line, and `→ 127.0.0.1:<local port>` after it while
the forward listens. The desktop controls, from left to right:

| Control | Enabled | Does |
| --- | --- | --- |
| **Configure** | as the chip | opens the configuration dialog, titled `ui.config_title` with the gateway's address beside it in mono: the AI tools block under the title `ui.ai_tools.coding_agent`, and **Cancel** and **Save** at its foot, its frame lit amber once a row differs from what it opened on; **Save** keeps the rows and, while the chip is on, switches at once |
| **AI tools use this gateway** (a chip) | when the entry is not unhealthy, the hub is not disabled and no switch runs | job `ui.job.switching`: makes the entry's forward, reads this client's key with the `service` frame, and points each tool whose row is on in **Configure** at `http://127.0.0.1:<local-port>` with that key ([hub_components/ai.md](hub_components/ai.md)); one hub is the exit at a time, and only a chip the person turned on makes it so: with no chip turned on no hub is the exit; the chip of the other hub turns off in the same push, and its forward ends |

The AI tools block is the panel's own block of an account's form
([ui_behavior.md](ui/ui_behavior.md), "The machine page"), drawn by the page's
own code in the same shape, with one tab and no tab bar:

| Part | Holds |
| --- | --- |
| The bar | **All on** and **All off**, ghost buttons at its right, turning every row of the list on or off |
| The list | one row per tool of [agent/ai_tools.md](agent/ai_tools.md), "The tools", in that order: a switch, the tool's icon, its name, and while the row is on its pickers in two aligned columns, Claude Code's four slots and the switch `ui.ai_tools.cache_time` under them, Codex's model and effort, every other tool's model, DeepSeek Harness none; each picker's first row `ui.gateway_default` |
| Its height | eight rows, the rest scrolled inside the list's frame |

| Rule | Reason |
| --- | --- |
| A tool the client holds no row for reads on for Claude Code, Codex, Gemini CLI and OpenCode, and off for every other tool. | A client of 0.6.4 pointed those four at the hub with one chip, and a new client's chip does what it did. |
| A row turned off keeps its models, and the next **Save** with it on uses them again. | A person turns a tool off for a while; the models are the person's choice. |
| The chip off switches every tool back; a row off with the chip on switches that tool back alone. | The chip says which hub is the exit, and a row says which tools follow it. |

A model left at `ui.gateway_default` is the hub's default model, the
`model` of the `ai` material of the `service` frame
([hub_components/ai.md](hub_components/ai.md), "The default model"). The
client fills each such model with it before it hands the configuration to
cc-switch, and sends the frame again at each state the exit hub sends, so a
new default model switches each tool whose model it fills, and leaves a
model the person picked as it is. Each tool is given its model's length from
the `ai` entry's `context_lengths`, and a changed length switches the tool
again ([hub_components/ai.md](hub_components/ai.md), "Each model's context
length").

Under the controls is the line `ui.ai_needs_client`: the tools reach the
gateway only while this client runs.

A desktop client on a machine the Neutrino agent is installed on leaves the
machine's AI tools to the agent ([hub_components/ai.md](hub_components/ai.md), "How a
managed machine's tools are pointed at the gateway"). The agent is
installed when its program directory exists: `/opt/neutrino/agent` on
Linux, `/Library/Application Support/Neutrino/agent/app` on macOS,
`C:\Program Files\Neutrino\agent` on Windows ([files.md](general/files.md)). The
resident checks at its start and each time it takes a state from a hub.

| Rule | Reason |
| --- | --- |
| With the agent installed, the chip and **Configure** are disabled, with the reason `ui.reason.ai_managed` under the controls; the row, its address and its forward line still show. | The agent and the client would both write the provider `neutrino` into the same account's tools, with different endpoints. |
| A client whose chip is on when it first sees the agent turns the chip off and runs its deactivation once, as a press of the chip would; the chip stays off and disabled from then on. | The person's tools go back to what they had, and the agent's setting is the one that points them at the hub afterwards. |
| `nclient ai set` exits with `ai_tools_managed`, the code worded as the reason is; `nclient ai show` still answers. | The command line is the same switch as the chip. |

A phone has no AI page.

## The Files page

A row per `file` entry: the share's name as the title, `<share>
(<account>)` for a folder share's entry, which carries `account`, so a folder
share has a row for each of its accounts ([protocol.md](protocol.md), "The
services section, one entry per published service"); `//host/share` as the
mono line, where the share is on the hub's networks; and the provider line. A share a machine's file share serves, a
Home share or a folder share, comes with its login: the client reads the
share's `{user, password}` with the `service` frame at every mount and asks
the person nothing ([protocol.md](protocol.md), "The service frame"). A
declared share, a NAS the hub does not manage, keeps the person's own login,
which **Configure** asks for. On a desktop the mount is a record with its own
state, and the row's button is the record's:

| Record state | Event | Next | The button |
| --- | --- | --- | --- |
| none | press **Mount** | `pending` | `ui.job.mounting` |
| `pending` | the core takes it | `queued`, then `mounting` | `ui.job.mounting` |
| `mounting` | the system mounts it | `mounted` | **Unmount** |
| `mounting` | a code | `failed`, with the error line; **Configure** keeps the values it saved | **Mount** |
| `mounted` | press **Save** in **Configure** with a new place | `mounted`, the place kept for the next **Mount** | **Unmount** |
| `mounted` | press **Unmount** | `unmounting`, then `detached`: the record stays | `ui.job.unmounting` |
| `detached` | press **Mount** | `pending`, mounting at the same place with the hub's login read again, or a declared share's kept login | `ui.job.mounting` |
| `detached` | press **Mount** with a place **Configure** saved | `pending`, a new record mounting at the saved place; the old record is dropped | `ui.job.mounting` |
| `mounted` | the entry turns unhealthy | `mounted` | **Unmount**; the state word is `ui.unhealthy` |
| `failed` | press **Mount** | `pending` | `ui.job.mounting` |
| `failed` with a login refusal on a declared share | press **Mount**, which opens **Configure** with the login it had, then **Save** with a new login | `pending`, mounting with the new login at once | `ui.job.mounting` |
| `failed` or `detached` | its entry leaves the hub's list, or another record is set to mount at the same place | none | a failed or detached record is dropped, with a declared share's login, and holds no place |

The row's buttons follow the Apps page's order, the record's button in
**Use**'s place:

| The share | The buttons, left to right |
| --- | --- |
| not mounted | **Configure**, **Mount** |
| mounted | **Configure**, **Open**, **Unmount** |

A mounted row keeps these three buttons whatever **Configure** saved, and no
press mounts a mounted share a second time.

| Control | Shown | Enabled | Does |
| --- | --- | --- | --- |
| **Configure** | always | when no job runs on the row and the hub is neither refreshing nor disabled, the share mounted or not | opens the share's dialog; a place it saves changes no button, and the next **Mount** mounts the share there |
| **Open** (`ui.app.open`) | while the share is mounted | as **Configure** | shows the place in the system's file manager at once, with no job; a place with nothing mounted writes `share_not_mounted`, and a file manager that does not start writes `folder_open_failed {path}`, on the row's error line |

**Open** shows the place the mounted row names:

| System | What **Open** shows |
| --- | --- |
| Linux | the mount folder, in the desktop's file manager, through `xdg-open` |
| macOS | the mount folder, in the Finder, through `open` |
| Windows | the drive letter's root, `<letter>:\`, in File Explorer, through the shell's `ShellExecute` |

**Configure** opens the share's dialog, in the shape of the hub row's
**Configure**: its title with the share's name beside it in mono, the
fields, its frame lit amber while it differs from what it opened on, and
**Cancel** and **Save** at its bottom right. For a machine's share it holds the place
alone; for a declared share it also holds a user name (a picker
over the share's `users`, with typed text accepted) and the password. The
place takes the system's own shape (`mount_location_shape` in the state
document):

| System | Shape | The dialog's control | The mounted row |
| --- | --- | --- | --- |
| Linux | `path`: a directory under the home | the path with **Browse…**; the default is `~/remote/<machine>-<share>`, and `~/remote/<machine>-<share>-<account>` for an entry whose `account` is set | the path |
| Windows | `drive_letter`: a drive | a picker over the free letters, the first free one by default, with the caption that the share appears as that drive in File Explorer | the letter |
| macOS | `path`: a directory under the home | the path with **Browse…**; the default is `~/remote/<machine>-<share>`, and `~/remote/<machine>-<share>-<account>` for an entry whose `account` is set | the path, and `ui.mount_finder` under it with the server's address |

`<machine>`, `<share>` and `<account>` are the entry's `device_name`, share
name and `account`, each with every character outside letters, digits, `-`
and `_` turned into `-`.
**Mount** needs no **Configure**: every field has its default, so a
machine's share mounts at the first press. **Save** keeps what the dialog
holds for the next **Mount**, and is enabled while a declared share's dialog
has a user name; **Mount** on a declared share is disabled until
**Configure** saved one, with the reason on the row. **Cancel** keeps
nothing.

At its start the desktop client unmounts every share an earlier run left
mounted on the file handler's own thread, before that thread mounts
anything: the hubs are dialled without waiting for it, and a share asked for
meanwhile is mounted once it is done, never over a leftover still being
unmounted. An unmount can wait on a system prompt for its whole timeout,
60 s for `diskutil unmount` on macOS, and every hub read connecting through
it while the start waited.

Every system mounts the share from the hub's channel, never from the
share's own address:

| System | The mount |
| --- | --- |
| Linux | the entry's forward, mounted by the client daemon: the resident reads the share's login from the credentials file and asks `mount {share, port, location, user, password}`, the host always `127.0.0.1`. The daemon writes a 0600 credentials file of its own, runs `mount.cifs` with the fixed options that end `nosuid,nodev`, and checks the share landed on the holder's folder, unmounting at once when it did not ([privilege.md](general/privilege.md), "The client daemon is the client's one privileged part"). A machine with no `mount.cifs` refuses the mount `mount_tooling_missing`, a `failed` the timer does not retry; a request whose share, port, user, password or location cannot be used, or that carries a field the verb does not take, is `mount_request_invalid {field}`; a client that does not hold the machine is `client_not_holder`, which the timer does retry |
| macOS | the entry's forward, mounted by the system as below, with the place a symbolic link to the volume |
| Windows | the files adapter's address for the share's machine and SMB user, `net use <letter>: \\<fake-address>\<share>` ("The files adapter on Windows"); a share of the client's own machine (`is_own_machine`) is mounted from the machine's own SMB server directly, through no adapter, at `\\127.0.0.1`, `\\localhost` or `\\<host name>`, one server name per SMB user |

On macOS the client does not mount the share itself: it asks the system to
mount the volume through `osascript`, with the one-line script on its
standard input and never on an argument:

```text
mount volume "smb://<user>@127.0.0.1:<local-port>/<share>" as user name "<user>" with password "<password>"
```

The volume is the one the Finder's **Connect to Server** would make, listed
under the server in the Finder's sidebar. The record's mount point is read
back from the mount table once the system has mounted it
(`//<user>@127.0.0.1:<local-port>/<share> on /Volumes/<name> (smbfs, …)`),
and the client makes the place a symbolic link to it, removed at the
unmount; **Unmount** ejects that mount point with `diskutil unmount`, which
needs no administrator. A volume the system already has mounted for the
same address, port and share is taken as mounted, not mounted twice.
Whether a place is mounted, and which volume an unmount ejects, is read from
the link itself and the mount table, and nothing inside the volume is
touched: a first touch of a network volume by a new client program waits on
the system's prompt to reach network volumes. The `diskutil unmount` of a
share the last run left mounted waits on the same prompt after an upgrade,
off the path that dials the hubs (above).

The system's own dialogs belong to the system, and the client waits for
them rather than answering or killing them: the first connection to a server
asks the person to confirm the server once; a wrong password opens the
system's login dialog; a share that does not exist or a server that cannot
be reached shows the system's alert and the script returns only once the
person has dismissed it. So the script's timeout is ten minutes
(`MOUNT_SCRIPT_TIMEOUT_S`), the row shows `ui.job.mounting` throughout, and
a script the client had to kill is followed by nothing else until the
person mounts again. The script's errors map to the refusals: `-5014` and
`-43` are `share_not_found`; `-128`, the person cancelling the system's
dialog, is `mount_not_authorized`; `-5023` and `-5000` are the login
refusals; `-36` and "Connection failed" are `share_unreachable`; anything
else is `mount_failed` with the script's words, the password masked; a script that ran out its ten minutes is
`mount_timed_out`, a `failed` the timer never retries by itself.

A phone has no mount, and the buttons and **Open** above are the desktop's
alone. Its row shows **Open in Files**, which makes the share
a location in the system's Files app through the client's file provider, and
the iOS app's row opens its share page ("The share page"). A machine's share
logs in with the hub's login at every open; a declared share's password is
asked once in a sheet and kept in the keystore, and **Forget password** on
its row arms and removes it. The app's SMB client reaches the share through
its socket factory, which hands it sockets whose bytes are `connect`
streams naming the file entry.

## The files adapter on Windows

The Windows SMB client dials port 445 alone, and the system holds the
machine's own 445, so a forward on a loopback port cannot carry a share.
The Windows client puts every machine that provides a share on a virtual
adapter, at an address of its own for each SMB user it mounts the machine's
shares as, and sends the adapter's SMB connections to the hub.

| Part | What it is |
| --- | --- |
| The adapter | `neutrino_files`, a wintun adapter at `198.19.255.1/24`, with no gateway and no DNS server, connected to no network <!-- scan: allow --> |
| The fake addresses | one per pair of a machine other than the client's own that provides a `file` entry and an SMB user a mount logs in to it as, from `198.19.255.2` to `198.19.255.253`, kept per hub, machine and user in the client's store, so a drive letter keeps naming the same pair; the machine is the entry's `device_id`, or its host for a declared record, and the user is the `user` the hub gives for a machine's share, or the user name of a declared share's login <!-- scan: allow --> |
| tun2socks | the MIT-licensed executable the client's package includes, credited on the About card, run with the adapter as its device and the SOCKS endpoint as its proxy; it hands every TCP connection entering the adapter to that endpoint |
| The SOCKS endpoint | a SOCKS5 listener of the resident on `127.0.0.1`, behind a user name and password the resident generates at each start; it accepts a connection to `<fake-address>:445` of a pair it knows and opens a `connect` stream naming a `file` entry the client mounts from that machine as that user, and refuses any other address or port |

Windows connects to one server as one SMB user at a time, and refuses a
mount as a second user name to the same server with error 1219. Two
accounts' Home shares of one machine, or a folder share's entries for two
accounts, are two pairs, and so two servers to Windows, each mounted at
its own fake address.

The adapter and tun2socks need administrator rights, and the resident has
none. The privileged part is the client daemon, the same SYSTEM service as
on every desktop ("One client per machine"): the resident asks it `files_up`
with the endpoint's port, user name and password before its first Windows
mount, and the daemon makes the adapter, gives it its address and runs
tun2socks as its child, and answers only once a connection of its own
through the adapter is answered, because the adapter drops what enters it in
its first seconds. A mount made before that moment times out inside Windows'
SMB client. The resident asks `files_down` when it quits and at no other
time: Windows' SMB client keeps its connection to a fake address past an
unmount, and an adapter taken away and made again under that connection
fails every mount that follows. The daemon then stops tun2socks and removes
the adapter.

The adapter follows the machine's one hold, since a drive letter of one
person must never reach another person's endpoint:

| Rule | Reason |
| --- | --- |
| `files_up` and `files_down` are the holder's alone, as every daemon verb but the open three is ("One client per machine"); a resident that does not hold the machine is refused `client_not_holder`. | The adapter serves the one client that holds the machine, and the hold already pins that to one process the daemon trusts from the kernel. |
| The daemon looks at the holder every second and, once it has ended by a quit, a crash or the end of its session, stops tun2socks and removes the adapter. | A crashed resident never asks `files_down`, and the hold's own handle frees the machine when its process ends ("One client per machine"). |

A mount the refusal stops goes `failed` with `client_not_holder` on the
row's error line and is tried again on the remount timer, so it mounts once
the client's own daemon has taken its hold.

A share of the client's own machine never goes through the adapter.
Windows refuses a login that leaves the machine and comes back to it
(`0xC000006D`), and a mount at a fake address of the machine itself would
read on the row as a wrong password. An entry with `is_own_machine` is
mounted from the machine's own SMB server on its own 445, takes no fake
address and brings the adapter up for nothing; its row reads as any mounted
row. On Linux and macOS such a share takes its forward like any other:
neither system's SMB client is the Windows one that the server recognises
as its own.

| Rule | Reason |
| --- | --- |
| The first SMB user that mounts a share of the client's own machine mounts it from `\\127.0.0.1\<share>`, the second from `\\localhost\<share>`, and the third from `\\<host name>\<share>`, the machine's host name. | Windows connects to one server as one SMB user at a time. `localhost` and the host name reach the machine's own server as two more servers; `127.0.0.2` and `[::1]` do not reach it. |
| A mount record keeps the server name it took and mounts from it again. A record with no name, or whose name another user's mounted share uses, takes the name a mounted share of its own user uses, else the first name no record of another user keeps, else the first name no mounted share of another user uses. | A drive letter keeps naming the same server, and two users never mount from one name at once. |
| A fourth user, while a mounted share of every name logs in as another user, is refused `share_session_conflict`, a `failed` the timer does not retry. | Windows has no fourth name for its own server. |

When the adapter cannot be made, because the service is missing, stopped or
refuses, the mount record goes `failed` with `files_adapter_unavailable
{detail}` on the row's error line, and nothing else changes on the system.

## The Terminals page

The page is, from top to bottom: a card with the machine chips, the
account picker and **New terminal** after them, the tab strip, the
terminal, the status line, and on a phone the key row. The status line holds the two switches
at the right, and on a phone the **Keyboard** and **Keys** buttons at its
left end.

| Rule | Reason |
| --- | --- |
| Tabs stay mounted while hidden; switching tabs loses no output. | A terminal redrawn from scratch loses its scrollback. |
| The chips name every machine in the state's `terminals`, each with its provider line; the picked chip is the one a new terminal opens on. | The person opens a terminal on a machine, and the machine is the first choice to make. |
| The account picker lists the picked machine's enabled accounts, the Terminal module's on that machine, the first one chosen; it is drawn only when the machine enables two or more, and a new terminal runs as the account it shows, with no password asked. | A terminal is one of the machine's accounts the person enabled, and a choice of one is no choice. |
| **New terminal** is disabled with no chip picked, with the picked machine offline, or with no account enabled on it, with the reason under the chips, `ui.reason.terminal_no_account` for the last. | Nothing opens on a machine that cannot answer, nor as an account nobody enabled. |
| Keys reach the machine in the order they were pressed: a tab has one sender that writes its bytes in sequence, on every client. | A letter that overtakes the one before it types another word. |
| **Clear**, wherever a client offers it, sends Ctrl+C, clears the screen, drops what had arrived and was not yet drawn, and goes on dropping what arrives until the stream has been quiet for half a second, for twenty seconds at most. While it drops, the terminal's own box shows `ui.job.clearing` ("Clearing…", 「清屏中…」) where the output would be, and the word goes when the dropping ends. The desktop and the phone behave the same. | A clear that is followed by the rest of the flood clears nothing, and how long the flood's tail takes to cross the hub is not a number a client can know. |
| A plain session ends when its tab closes; a persistent or shared session's **×** arms and the second press ends the session with `stop_session`. | Ending a session others can see takes two presses, like every destructive action. |

### The colours

Every client's terminal draws the 16 ANSI colours from one fixed palette, the
Tango palette, which is also xterm.js's own default:

| Colour | Normal | Bright |
| --- | --- | --- |
| black | `#2e3436` | `#555753` |
| red | `#cc0000` | `#ef2929` |
| green | `#4e9a06` | `#8ae234` |
| yellow | `#c4a000` | `#fce94f` |
| blue | `#3465a4` | `#729fcf` |
| magenta | `#75507b` | `#ad7fa8` |
| cyan | `#06989a` | `#34e2e2` |
| white | `#d3d7cf` | `#eeeeec` |

| Rule | Reason |
| --- | --- |
| The 16 colours are the same in the light and the dark theme. None is taken from the client's accent or status colours, and none is inverted. The 256-colour cube and truecolour are drawn as the terminal library draws them. | A prompt draws a segment as text in one of these colours on a fill in another. A theme's text shades put in their place lose the pair's contrast, and the person's own terminal draws the same prompt in these colours. |
| The default foreground, the default background, the cursor and the selection follow the client's theme (System, Light or Dark), taken from the client's own theme colours. Every open terminal takes the new ones at once when the theme changes. | Plain text reads like the rest of the page in either theme. |
| Bold text keeps its colour: a bold character in one of the eight normal colours is drawn bold in that colour, never in its bright twin. In xterm.js, `drawBoldTextInBrightColors` is `false`. | A program asks for a bright colour by its own code. Drawn bright, the bold green of a shell prompt and the bold blue of a directory turn pale on the light background. |

### The session list

The hub sends `terminals.sessions`: every session this client is the owner of,
and every shared session on a machine this client has terminal rights on.
Each has `session_id`, `device_id`, `owner`, `is_owned`, `is_persistent`,
`is_shared`, `attached_count` and `title`. The hub stamps `owner` on the
`shell` open, and `is_owned` is true for the sessions this client opened
(protocol.md).

| Event | What the strip does |
| --- | --- |
| a session is in the list and in no tab | a tab appears at the end; it attaches when first selected |
| a session is listed while an open on its machine waits for its answer | it gets no tab until the answer |
| a tab's session is gone from the list | the tab's label becomes `ui.terminal_ended`; the terminal keeps its last output; **×** removes the tab |
| the page opens with listed sessions | tabs for all; the first one is active and attaches as the page opens, with its kept output replayed |
| a tab's session reports `attached_count` | the tab shows the count as a badge when above one |
| a tab's stream is closed `session_not_owned`, as when the owner stops sharing the session | the tab keeps its output and writes the code's words below it, as for every stream the hub closes with a code; the next state frame no longer lists the session, and the tab's label becomes `ui.terminal_ended` |
| the hub's channel drops and comes back | a persistent or shared session's tab whose session is in the new list attaches again by itself and replays the kept output, its terminal keeping what it showed until the replay's first bytes arrive; one whose session is gone reads `ui.terminal_ended` and keeps its last output; a plain session's tab ended when the channel dropped, as the table below says; nothing stays on "not connected" after the hub and the tab's machine are back |

A tab's stream ends with no `close` when its hub's session ends, and the
tab's status line then says why, in the same words on every client
([ui_text.md](ui/ui_text.md), "The 0.6.0 channel and the clients' words"). A
tab that ends keeps its output and these words, attaches no more, and its
label reads `ui.terminal_ended`; a tab that waits attaches again when its
hub lists its session.

| Case | A plain session's tab | A persistent or shared session's tab |
| --- | --- | --- |
| the hub switched this client off (`refused client_disabled`) | ends: `ui.terminal.disabled` | waits: `ui.terminal.detached`, and attaches again after an Enable |
| the hub no longer knows this client (`binding_unknown`) | ends: `ui.terminal.unknown_device` | ends on this client: `ui.terminal.unknown_device_running`; the session still runs on its machine |
| the channel dropped | ends at once: `ui.terminal.detached_ended` | waits: `ui.terminal.detached`; when the hub and its machine are back it attaches again or ends, as "the hub's channel drops and comes back" says |

| Rule | Reason |
| --- | --- |
| The words say what happens to the shell. A refusal of the session or a dropped channel closes each of its streams, and the machine ends a plain session when its last stream closes, so a plain session's tab says it ended. A persistent or shared session runs on: its tab waits while its hub can take it back, and says the shell still runs once the hub keeps no record of this client. | A tab that waits for a shell the machine ended waits for nothing, and a tab that ends a shell the machine keeps loses it. A hub with no record of this client never lists its sessions to it again. |
| A tab is judged by its hub's row, `disabled` or `unknown_device`, when its stream ends, and again when the row changes while the tab waits or reads `ui.terminal.detached_ended`. | The refusal and the end of the stream reach the client by separate ways, in either order. |
| A hub whose row reads `disabled` lists no sessions, and a tab's session missing from that list ends no tab. | A persistent session ended on that empty list would be lost to its tab after the Enable. |
| A machine whose terminals entry reads `is_online` false lists no sessions, and a tab's session missing from that list ends no tab; the tab is judged at the first list that has its machine online. | A persistent session ended on that empty list would be lost to its tab when its machine comes back. |

A tab's label is `<machine> · <n>`, `<n>` its place in the tab strip from 1,
the same on the desktop, Android and iOS, and `ui.terminal_ended` once its
session ended; **×**'s `ui.terminal_close` names the tab by that label.
A tab shows these badges after its label: `kept` for a persistent session,
`shared` for a shared one, the count of attached windows when above one.
The active tab is marked the way the panel marks a selected chip: the
accent as its border and text, the elevated surface as its fill; the other
tabs have the plain border. A tab without that mark is a defect.

### The two switches

| Switch | Enabled | Does |
| --- | --- | --- |
| **Persistent** | the tab is open and `is_owned` | sends `persist` with `is_persistent`; the session outlives every window |
| **Shared** | the tab is open and `is_owned` | sends `persist` with `is_shared`; every client with terminal rights on the machine lists the session |

A tab that is not owned shows both switches disabled, drawn with no accent:
the track's border and the thumb in the faint text colour, the thumb's
position still telling the value, the label in the muted text colour; and
the reason line `Opened by <owner>`, where the name is the row's `owner_name` (the hub's
name, or the owning client's name) and the raw `owner` stamp when that is
empty. Every window shows the values from the last state frame,
so the owner's flip reaches the other windows with the next frame; in the
owner's window the flip shows the new value at once.

A shared session behaves as one tmux session: every attached window shows
the same output, input from any window reaches the shell, and the shell's
size is the smallest attached window's columns and rows. A window that
attaches receives the kept output first, then the live stream.

### The desktop terminal

| Rule | Reason |
| --- | --- |
| A right click opens a menu at the pointer: **Copy** (enabled with a selection), **Paste**, **Select all**, **Clear**. **Clear** is the page's rule: Ctrl+C, the screen cleared, and the output dropped under `ui.job.clearing` until the stream is quiet. Escape or a press elsewhere closes the menu. | A menu is what a right click opens on every desktop; a clear that leaves the flood running clears nothing. |
| Ctrl+Shift+C copies the selection and Ctrl+Shift+V pastes; on macOS Cmd+C and Cmd+V do the same. On Linux a middle click pastes the selection. | Each system's own terminal habit holds. |
| The copy goes through the resident with `POST /api/clipboard`, and the paste reads `GET /api/clipboard`. | The web view's clipboard permission differs by system; the resident's does not. |
| The wheel and the scrollbar move through the scrollback; the view follows new output only when it is at the bottom; Shift+PageUp and Shift+PageDown page. | Reading history while a build prints is the common case. |
| Ctrl+`+` and Ctrl+`-` change the font size, kept per client. | A person's eyes do not change per machine. |
| The font is MesloLGS NF, loaded through the resident, so powerline prompts draw. | A prompt in boxes is unreadable. |
| A middle click on a tab closes it as **×** does; a double click on the strip's empty space opens a new terminal on the picked machine. | The two gestures every tabbed window has. |
| A draw with the keyboard in a terminal leaves its surface in the page and replaces the machines card, the tabs and the status line. | Taking the surface out of the page takes the keyboard from its terminal, and a key pressed until the terminal takes it back is lost. |

`nclient terminal` is the same terminal on the command line ("The command
line").

### The phone terminal

| Rule | Reason |
| --- | --- |
| A key row sits at the foot of the terminal's card, under the status line, whether the keyboard is shown or not: Esc, Tab, Ctrl, Shift, Alt, the four arrows; a modifier is sticky for one key and shows pressed while held. With the keyboard shown, the page is scrolled to its end, so the key row sits right above the keyboard. | The system keyboard has none of them, and a key row that comes only with the keyboard is gone whenever the keyboard is. |
| At the left end of the status line, left-aligned, sit two round buttons in the look of the remote desktop viewer's, with its icons, sized to the line: **Keyboard** opens and closes the keyboard and shows pressed while the keyboard is shown; **Keys** hides and shows the key row and shows pressed while the row is shown. **Persistent** and **Shared** stay at the right. The key row starts shown, and the terminal's box grows by the row's height while it is hidden. A tap on the terminal still opens the keyboard. | One press opens the keyboard where a tap on a small terminal can miss, and a person who types no special keys gives their row to the terminal. |
| With the keyboard shown, the terminal's box shrinks to the space left above the key row, which stays above the keyboard, and the terminal refits its rows; the prompt line stays in view and nothing collapses. The top bar is drawn in every orientation. A phone in landscape with the keyboard up has room for the key row and little else, which is accepted: a tablet is the device for a landscape terminal. | A key row under the keyboard cannot be pressed, and a prompt below the fold cannot be read. |
| The font falls back to a face that has the box-drawing, geometric and powerline symbols for every glyph the monospace face lacks. | A prompt in boxes is unreadable. |
| The terminal's viewport scrolls by touch and shows a thin bar; the view follows output only at the bottom. | History on a phone is reached by the finger, and a bar says there is some. |
| A long press opens the same menu as the desktop's right click, with **Copy** and **Paste** through the system clipboard. | The phone's clipboard is the system's. |

## The Remote desktops page

A row per shared desktop: the machine's name, the provider line, the state
word. The controls, from left to right:

| Control | Enabled | Does |
| --- | --- | --- |
| **Configure** | on a phone, when the entry is not unhealthy | a dialog titled with the entry's name beside it, with two pickers: **Codec** (Auto, then each codec the core offers) and **Quality** (Balanced, Low bandwidth, Best); **Cancel** and **Save**; the choice is kept per entry in the app's settings and applied at the next connect |
| **Connect** | when the entry is not unhealthy, the hub is not disabled and no viewer runs on it | job `ui.job.connecting`: reads `{password}` with the `service` frame and makes the entry's forward; on a desktop starts the viewer at `127.0.0.1:<local-port>` with the seat password on its command line, the one channel RustDesk 1.5.5 has for a connect password (its peer file takes only a hash salted by the host), and follows the viewer process, on Windows the copy the bundled viewer starts of itself from its own data directory; on a phone opens the viewer page, whose core dials the same forward. The forward ends with the viewer. The command line is `nclient rdp connect <machine>` |
| the viewer | | on a desktop a separate window, and the row then shows `ui.rdp_open`; on a phone a page of the app whose three round buttons open the keyboard, the key bar of Esc, Tab, Ctrl, Shift, Alt, Win, **Paste** and the arrows, and close the session |

One entry has one viewer at a time. A Connect while that entry's viewer
runs, from the command line as from the window, is refused
`rdp_viewer_open` and leaves the running viewer and its forward as they
are; the person closes the viewer, and the next Connect makes a new one.
Two viewers on one forward would end it under each other, since the forward
ends with the viewer.

The forward lives as long as the viewer window that shows it: a viewer the
client starts whose process ends within `RDP_HANDOFF_S` (5 s) while another
viewer it started still runs has handed its connection to that viewer's
window, as RustDesk does with a second `--connect` (a tab in the running
window), so its forward stays, the row reads `ui.rdp_open`, and both end when
that window's process ends; the rule is the same on every system.

The row's mono line is the entry's host and port, where the desktop is on
the hub's networks; the viewer dials the forward on the loopback and never
that address. The row's state word is the entry's health, and `ui.rdp_open` while the
viewer runs.

The phone's viewer page is built for the picture first:

| Rule | Reason |
| --- | --- |
| The page is immersive: the system's bars are hidden and come back on an edge swipe, and the picture fills the screen. | A phone's screen is small; every bar on it is taken from the desktop. |
| No title bar. Three translucent round buttons sit at the top right and stay: **Keyboard** raises the phone's keyboard and takes typing, and shows the keyboard's own state, so a keyboard the system floats over the picture counts as shown and the next press closes it; **Keys** shows the key bar; **Close** ends the session. Both the keyboard and the key bar start off, so the page opens on the picture alone. | A title the person already knows and bars that hide on a timer take the picture away and make the way back hard to find; three buttons that never move are found by feel. |
| The keyboard and the key bar never shrink the picture or change its zoom. The key bar sits right above the keyboard, or at the bottom edge with the keyboard down. While either is up, the picture's space is the screen above them. As they come up, the picture moves up by the height they take, and as they go, back down by that height. In either space, a picture that fits is centred. A larger one stops where an edge would leave a gap, and a pinch reaches every part of it. | A picture squeezed to a strip above the keyboard cannot be worked on, and one left under the key bar hides the remote taskbar. |
| Typing goes through an input connection of the page's own, not through a text field that is diffed: the text the keyboard commits is sent as text, the text it is still composing is sent nowhere, a delete is sent as Backspace, Enter as Enter, and a single key with a modifier held is sent as that key. The connection keeps the focus while the keyboard is up. No ASCII-only keyboard type, no autocorrect, no suggestions. | The person's own keyboard, in its own language, is the input; a Chinese keyboard composes before it commits, and a field diffed on every change sends the composition and loses the focus when the page redraws. |
| A connection that showed a picture and then ends with `rdp_closed` is dialled again, the page reading as connecting, 1 second after each end, for 10 seconds from the first end since the picture last showed; the picture showing again starts a new 10 seconds. A refused password, and a connection that never showed a picture, end at once with their words. | A login at a Linux login screen ends the login screen's session, and the desktop the person logged into answers a few seconds later; a page that stopped there made the person press **Connect** again. |
| The app going to the background ends the connection and keeps the page, its zoom and its position; coming back to the page dials the same forward again. | Android stops drawing an app off the screen, and a session held there kept the remote screen taken and the line busy for nothing, and came back broken. |
| Committed text with any character outside ASCII goes to a Linux host (`platform_os` `linux` on the entry) as a paste: the text is put on the remote clipboard and Shift+Insert is pressed once. ASCII-only text, and every text to a Windows or Mac host, is typed as before. | RustDesk types a character X11 has no key for by remapping a spare key, pressing it and mapping it back, and the programs read the map late, so a run of Chinese comes out doubled or with characters missing whatever the pace; a paste lands whole, and Shift+Insert pastes in terminals, browsers, GTK and Qt programs alike where Ctrl+V does not. |

A row whose entry is unhealthy shows the code's wording on the reason line:
`rdp_nobody_seated`, `rdp_screen_not_allowed`. A row whose entry's
`platform_os` is `darwin` shows a standing hint under the provider line,
`ui.rdp_mac_hint`: a black picture or a mouse that does nothing means that
Mac has not granted RustDesk screen recording and accessibility; the agent
cannot read those grants, so the client says it every time.

The viewer shares the clipboard both ways: text copied on the remote machine
is on this device's clipboard, and a paste in the viewer sends this device's
clipboard. On a desktop the viewer's **Transfer file** window copies files
both ways, which the agent's host allows; the viewer window itself takes no
drop. On a phone the viewer page keeps its session through a rotation.

## The SSH page

The desktop client's **SSH** page (`ui.panel_ssh`) stands under the rule
above **Settings**. It holds three cards, each with the card header's bold
title, as the Settings page's cards wear it.

The first card, **Jump hosts** (`ui.ssh.jump_hosts`, 跳转主机), lists the
hosts outside the hubs that this person reaches through a machine with SSH,
such as a university's servers. **Add** sits at the right of its header,
disabled with `ui.reason.jump_no_machine` while no machine has an `ssh`
entry. Each jump host is a row: its name, which SSH programs reach it by,
then the mono line `[<account>@]<host>:<port>`, with ` · <key file>` when it
has one, then `ui.ssh.via` (`via <machine>.nt · <hub>`); **Edit**, then
**Delete**, armed on the first press. A jump host whose machine no connected
hub lists keeps its row, its dot amber and its state line `ui.ssh.via_gone`,
and writes no block. With no jump host the card holds its header and **Add**
alone.

The second card, **Port forwards** (`ui.ssh.forwards`, 端口转发), lists
the local ports this client carries to a host and a port through a machine
with SSH or through a jump host, such as a notebook server on the machine
itself or a web page on its network. **Add** sits at the right of its
header, disabled with `ui.reason.jump_no_machine` while no machine has an
`ssh` entry. Each forward is a row: its name, then the mono line
`ui.ssh.forward_line`, the far side first and this computer last:
`<target host>:<target port> → this computer 127.0.0.1:<local port>`
(`→ 本机 127.0.0.1:<local port>`), the target host written as
`<machine>.nt` or the jump host's name when it is `127.0.0.1`, and an IPv6
target host in brackets, then the way it goes through: `ui.ssh.via` (`via
<machine>.nt · <hub>`, the machine written `<account>@<machine>.nt` when it
has more than one account with an `ssh` entry) or `ui.ssh.via_jump` (`via
<jump host>`). Its dot is green while it runs, grey while it is stopped and
amber while it fails, the state line then naming the failure, such as
`ssh_forward_port_in_use {port}`. A forward whose way is gone is drawn as a
jump host whose machine is gone: it keeps its row, its dot amber and its
state line `ui.ssh.jump_gone` for a jump host deleted, `ui.ssh.via_gone` for
a machine, or a jump host's machine, that no connected hub lists with the
account; it is stopped, and **Start** is disabled with
`ui.reason.forward_gone`. Its buttons: **Edit**, then **Start**
(`ui.ssh.start`) while it is stopped or **Stop** (`ui.ssh.stop`) while it
runs or fails, then **Delete**, armed on the first press. A refused press
writes its code's wording on the row's error line. With no forward the card
holds its header and **Add** alone.

The third card, **Machines** (`ui.ssh.machines`), holds the switch **SSH
programs reach the machines** (`ui.settings.ssh_include`) and its hint,
which act at once with no **Save**, then one row per machine with an `ssh`
entry, as `nclient ssh list` prints them: its name, `ui.machine_provided_by`,
and one mono line per account, the default first,
`<account>@<machine>.nt · 127.0.0.1:<local port> · <key file>`, the key
file the full path of `~/.ssh/neutrino/<host>_<account>` ("SSH for other
programs").

**Add** and **Edit** open one dialog, its title `ui.ssh.jump_add_title` or
`ui.ssh.jump_edit_title` with the jump host's name beside it. Its fields, in
order: **Name**, **Host**, **Port** (22), **Via**, a picker of the machines
of the second card, each `<machine>.nt · <hub>`, then **Account** and **Key
file**, both optional. **Save** acts once the name, the host, the port and
the machine are given and the form differs from what it opened on; the first
value it does not take is named on the reason line above the buttons.

| Rule | Reason |
| --- | --- |
| A jump host's name is letters, digits, `.`, `-` and `_`, ends in no `.nt`, and no other jump host has it; its host holds no space, `@` or quote; its port is 1 to 65535; its account holds no space, `@` or quote; its key file holds no quote. Anything else is refused `ssh_jump_invalid {field}` or `ssh_jump_name_taken {name}`. | Each is one word of an SSH configuration line, and a name ending in `.nt` would stand in for a machine's. |
| The client keeps the jump hosts in its store and writes each, after the machines' blocks in `~/.ssh/neutrino_config`, as `Host <name>` with `HostName`, `Port`, `User` only with an account, `IdentityFile "<key file>"` only with a key file, and `ProxyJump <machine>.nt`. | `ProxyJump` reaches the far host through the machine's own block, which names its default account, its key and its `ProxyCommand`. With no account `ssh` takes the one typed on its command line or the local login name, and with no key file its usual keys. |
| A jump host keeps its machine by `via_hub_id` and `via_device_id`, and the block names the machine's host as the configuration names it then. A save whose machine no connected hub lists is refused `ssh_jump_via_unknown`. | A machine's host changes to `<machine>.<hub>.nt` when a second hub lists a machine of the same slug. |
| A machine a jump host goes through runs agent 0.7.2 or later, whose SSH server forwards a `direct-tcpip` channel to any address ([agent/modules/ssh_server.md](agent/modules/ssh_server.md)). | `ProxyJump` opens such a channel to the far host from the machine. |
| The page posts `/api/ssh/jump/set {original, name, host, port, account, key_file, via_hub_id, via_device_id}`, an empty `original` adding and a name changing the jump host of that name, refused `ssh_jump_unknown {name}` for a name no jump host has, and `/api/ssh/jump/remove {name}`; each answers the whole state. The switch posts `/api/settings/set {is_ssh_include_enabled}`. | One route per press, as every page's. |

A forward's **Add** and **Edit** open one dialog, its title
`ui.ssh.forward_add_title` or `ui.ssh.forward_edit_title` with the forward's
name beside it. Its fields, in order, the far side first: **Via**, a picker
of each account of each machine of the third card, as the row's via line
names it, then each jump host by its name; **Target host**, its hint the
machine's `<machine>.nt` or the jump host's name, which an empty field
reaches as `127.0.0.1`; **Target port**; **Local port** (本机端口);
**Name**; and the switch **Start when the client starts**
(`ui.ssh.forward_autostart`). No field names the local address. **Save**
acts once every field but the target host is given and the form differs
from what it opened on; the first value it does not take is named
on the reason line above the buttons. A forward a save adds is stopped, and
one it changes keeps running or stopped as it was.

A running forward is one system `ssh` process the resident starts, with
no shell and, on Windows, no window:

```text
ssh -N -F ~/.ssh/neutrino_config -o ExitOnForwardFailure=yes
    -o ServerAliveInterval=15 -o ServerAliveCountMax=3 -o BatchMode=yes
    -L 127.0.0.1:<local port>:<target host>:<target port>
    <account>@<machine>.nt | <jump host>
```

Its errors go to `ssh_forward_<name>.log` in the client's log directory,
written again at each start. Start, Stop, Edit and Delete act on the
resident's one thread that watches every forward, which also looks at each
process every second.

| State | When | Code |
| --- | --- | --- |
| `running` | started, and its `ssh` runs | none |
| `stopped` | never started, or Stop, or its way gone | none |
| `failing` | started, and its `ssh` cannot start or ended | `ssh_forward_port_in_use {port}`: the probe of "The local port table" finds the port held before the start, or `ssh` says so as it ends; `ssh_forward_ssh_missing`: the search path finds no `ssh`; `ssh_forward_denied` or `ssh_forward_host_key`: the last line `ssh` wrote names the refused login or the key; `ssh_forward_exited {detail}`: any other end, `{detail}` that line |

| Rule | Reason |
| --- | --- |
| A failing forward starts again after 5 s, then 10, 20, 40 and 60 s, and every 60 s after, while it stays started; a run of 60 s or more starts the waits over. Stop ends its process and every wait. | A machine that sleeps or a hub that restarts comes back by itself, and a forward that cannot start does not run `ssh` in a loop. |
| A forward whose machine leaves every connected hub's `ssh` entries, whose account the machine no longer lists, or whose jump host is deleted or loses its machine, is stopped: its process ends and nothing retries. **Start** and `nclient ssh forward start` are refused `ssh_forward_via_gone` or `ssh_forward_jump_gone {name}` until the way is back, and a way back starts nothing. | A client that loses the `ssh` grant loses what the grant reached, and a forward that comes back by itself would reach a machine whose grant came back for another purpose. |
| A forward with **Start when the client starts** starts at the client's start once its way is there, since the hubs answer after the client starts. | The person asked for it to run whenever the client runs. |
| The resident ends every forward's process when it shuts down. A child started by the watching thread gets `SIGTERM` from the kernel when the resident ends on Linux (`PR_SET_PDEATHSIG`), and on Windows it is in the resident's kill-on-close job. On macOS a crashed resident's `ssh` ends when its `ProxyCommand`, `nclient ssh proxy`, loses the resident. | A crashed resident leaves no `ssh` holding a port. The parent-death signal follows the thread that started the child, so one thread that lives as long as the resident starts them all. |

| Rule | Reason |
| --- | --- |
| A forward listens on `127.0.0.1` alone. | A machine's private port reaches this computer's own programs alone. |
| A forward goes through a machine's `ssh` entry, or through a jump host, which goes through one. | The hub lists an `ssh` entry only while it grants this client `ssh` on that machine, so a client without the SSH server's grant reaches nothing a machine alone reaches. |
| A forward's name is letters, digits, `.`, `-` and `_`, and no other forward has it; its local port is 1024 to 65535 and no other forward holds it; its target host holds no space, `@` or quote; its target port is 1 to 65535. The page names the first value it does not take with `ui.reason.forward_name_shape`, `ui.reason.forward_name_taken`, `ui.reason.port_range`, `ui.reason.port_taken`, `ui.reason.jump_host_shape` or `ui.reason.jump_port_range`. | The local port follows the local port table's range ("The local port table"), and a host is one word of an SSH line, as a jump host's is. |
| The client keeps the forwards in its store, and its state carries `ssh_forwards[]`, each `{name, local_port, target_host, target_port, via_kind, via_hub_id, via_device_id, via_account, via_jump, is_autostart, state, code, params}`: `via_kind` `machine` with the machine and its account, or `jump` with the jump host's name; `state` `running`, `stopped` or `failing`, and `code` and `params` the failure while it fails. | One state document draws every page ("One state, pushed"). |
| The page posts `/api/ssh/forward/set {original, name, local_port, target_host, target_port, via_kind, via_hub_id, via_device_id, via_account, via_jump, is_autostart}`, an empty `original` adding and a name changing the forward of that name, `/api/ssh/forward/remove {name}`, `/api/ssh/forward/start {name}` and `/api/ssh/forward/stop {name}`; each answers the whole state. A save is refused `ssh_forward_invalid {field}`, `ssh_forward_name_taken {name}`, `ssh_forward_port_taken {port}`, `ssh_forward_via_unknown` for a machine no connected hub lists with that account, or `ssh_forward_jump_unknown {name}`; a name no forward has is refused `ssh_forward_unknown {name}` on every route. `nclient ssh forward list`, `add`, `edit`, `start`, `stop` and `remove` post the same routes. | One route per press, and the codes of the jump hosts' routes. |

## SSH for other programs

The desktop client lets every program that speaks SSH reach the machines'
SSH servers ([agent/modules/ssh_server.md](agent/modules/ssh_server.md)):
`ssh`, `scp`, `sftp`, `rsync`, `git`, VS Code's Remote-SSH and JetBrains
Gateway through an SSH configuration of the client's own, and a program that
takes only a host and a port, such as FileZilla, WinSCP or Termius, through
the fixed local address of the account's `ssh` entry, `127.0.0.1:<local
port>`, which `nclient ssh list` prints and the client forwards while it
runs ("The local port table"), and the account's key file, whose path
`nclient ssh list` and the SSH page print beside the address and never its
content. The SSH server is no app, and no Apps page
shows it ([protocol.md](protocol.md), "Apps"). A phone has none of this; it
reaches a shell on its Terminals page.

The client writes `~/.ssh/neutrino_config` again whenever the machines it
reaches by `ssh` change: one block for each machine that has an entry of the
type `ssh` this client is allowed, across every hub it is bound to.

```text
Host lab-gpu.nt
    User "iris"
    IdentityFile "~/.ssh/neutrino/lab-gpu_%r"
    IdentitiesOnly yes
    UserKnownHostsFile ~/.ssh/neutrino/known_hosts

Match originalhost lab-gpu.nt user "iris"
    HostKeyAlias iris@lab-gpu.nt
    ProxyCommand /opt/neutrino/client/nclient ssh proxy iris@lab-gpu.nt

Match originalhost lab-gpu.nt user "John Smith"
    HostKeyAlias +john+-+smith@lab-gpu.nt
    ProxyCommand /opt/neutrino/client/nclient ssh proxy 'John Smith@lab-gpu.nt'

Match originalhost lab-gpu.nt
    ProxyCommand /opt/neutrino/client/nclient ssh proxy '#@lab-gpu.nt'
```

| Rule | Reason |
| --- | --- |
| A machine's host is the machine part of its apps' local names, followed by `.nt`; two hubs that hold a machine of one slug give each `<machine>.<hub>.nt`, the hub's name by the same slug. `User` is the machine's first `ssh` entry's account, the SSH server's first enabled account, which is the machine's default account ([agent/accounts.md](agent/accounts.md), "The default account"), since the hub lists the entries in that order. | One short name per machine, and the account a person most often means is the machine's default account. |
| `ProxyCommand` is `nclient ssh proxy`, which connects the program's standard input and output to the account's `ssh` entry through the running client; it takes `<account>@<host>.nt`, so `ssh lab@lab-gpu.nt` reaches the instance of `lab`. Each account's `Match` block carries its own `ProxyCommand` with the account written out, quoted for the system as one argument: for `sh` on Linux and macOS, in double quotes on Windows. The machine's last `Match` block gives an account the machine has no entry for the account `#`, which no entry holds and `nclient` refuses; no `ProxyCommand` holds `%r`. `nclient` is the installed program's absolute path, quoted for the system's shell when it holds a space and each `%` doubled; a checkout writes the bare name. | The connection goes through the hub as every stream does, and each account has an instance of its own. `ssh` puts `%r` into the shell's line unquoted, so a Windows account's name with a space would reach `nclient` as two words, and a user name a program asks for, such as a submodule's URL, would run as a command on an `ssh` older than 9.6. A client opened from the Finder or an upgrade runs with a `PATH` that holds no `nclient`, and the macOS path, `Neutrino Client.app`, holds a space. |
| An account's name may hold a space inside it, as a Windows account's can, and `User` and each `Match` line quote it; any other white space, a control character, `#`, a quote, a backtick, `$`, `\`, `%`, `/`, `,`, `!`, a character no Windows file name holds, and a space or a `.` at either end leave that account's entry out. | A name a hub passes on from a machine becomes part of a configuration line, a command line and a file name, and `,` and `!` make `Match user` a pattern list; any other machine's entries are written all the same. |
| The client reads each account's key with the entry's `service` frame when the entry first appears, at each rewrite, and when the entry's `account_key_fingerprint` changes, as a **Rotate** on the Credentials page changes it, and writes it to `~/.ssh/neutrino/<host>_<account>`, `<host>` the machine's host without `.nt`, mode 0600, and the host key of each account's instance, which the same frame carries, to `~/.ssh/neutrino/known_hosts`, Neutrino's own, as `<alias> <key>`, one line for each account, `<alias>` the account's `HostKeyAlias` below. An `ssh` entry stays listed while its account is enabled, so a restart of the instance keeps its key; the client deletes the key of an entry that leaves its list. | `ssh` refuses a key file others can read, and a known_hosts of the client's own keeps the person's file as it is. |
| Each account's host key is bound to that account. After the machine's `Host` block, one `Match originalhost <host>.nt user "<account>"` block per account names `HostKeyAlias <account>@<host>.nt`, each capital letter of the account written as `+` and the letter in lower case, a space as `+-` and `+` itself as `++`. A session to an account checks the instance's key against that account's line alone, and an account the machine has no entry for matches no account's block and no line. `ssh <host>.nt` with no account takes `User` from the `Host` block first, so it matches the default account's block. | Each instance has a host key of its own, which its account reads ([agent/modules/ssh_server.md](agent/modules/ssh_server.md), "Keys"), so with one alias per machine any account's key passed for every account's session. `ssh` lowercases a `HostKeyAlias`, and two accounts whose names differ in case alone would share one alias without the `+`; a known_hosts line ends its alias at a space. `nclient ssh open` and every program that reads the configuration, VS Code's Remote-SSH among them, go through the same blocks with no step from the person. |
| On Windows the files are the same under `%USERPROFILE%\.ssh`, the key's access list granting the person's account alone, and `ProxyCommand` names `nclient.exe` in double quotes. | Windows' OpenSSH reads the same configuration and checks the key file by its access list. It starts `ProxyCommand` with no shell, and a line that opens with a quote keeps its first word whole. |
| The client never edits `~/.ssh/config` by itself. `nclient ssh config install`, or the **SSH** page's switch **SSH programs reach the machines** (`ui.settings.ssh_include`), adds `Include ~/.ssh/neutrino_config` as its first line, once; `uninstall` and the switch turned off take that line out and nothing else. | The person's SSH configuration is the person's, and an `Include` at the top is the one line that makes `<machine>.nt` known to every program. |
| `~/.ssh/neutrino_config`, the keys and the known_hosts go when the client's last hub is left. | Nothing of a hub stays after the client leaves it. |

## The command line

`nclient` is the client's command line, one command for each button of the
window. Every command but `gui` reaches the hub through the running client
and exits 1 with `client_not_running` when no client runs. Its groups
follow the window's pages, with the program itself and `ssh` above them:

| Command | Does | Exit status |
| --- | --- | --- |
| `gui [<link>]` | runs the client and its window, or brings a running client's window to the front; a `neutrino://enroll/` link goes in the join input ("The Hubs page") | 0 |
| `quit` | stops the running client: closes the window, and ends every forward and mount | 0 |
| `ssh list` | prints each machine with an `ssh` entry and its accounts, the default first, each account followed by its entry's local address `127.0.0.1:<local port>` and the full path of its key file | 0 |
| `ssh open [<account>@]<machine> [-- <command>]` | runs the system's `ssh` with `-F ~/.ssh/neutrino_config` against `<account>@<machine>.nt`, the first account when none is named; with `--` it runs the command alone and exits with its code | `ssh`'s own |
| `ssh config show` | prints the path and the text of `~/.ssh/neutrino_config` | 0 |
| `ssh config install`, `ssh config uninstall` | adds or takes out the `Include` line ("SSH for other programs") | 0 |
| `ssh proxy [<account>@]<machine>` | joins its standard input and output to the account's SSH server, for `ProxyCommand`; `<machine>` can end in `.nt` | 0 when the stream ends, 1 for a refusal |
| `ssh jump list` | prints each jump host: its name, `[<account>@]<host>:<port>`, the machine it goes through as `<machine>.nt`, and its key file ("The SSH page") | 0 |
| `ssh jump add <name> <host> --via <machine> [--port <port>] [--account <account>] [--key <file>]` | adds a jump host, as **Add** does; `--via` names a machine as `ssh list` prints it, with or without `.nt`, and `--port` is 22 when not given | 0, 1 for a refusal |
| `ssh jump edit <name> [--name <name>] [--host <host>] [--port <port>] [--via <machine>] [--account <account>] [--key <file>]` | changes a jump host, as **Edit** does: what is not named stays, and an empty `--account` or `--key` takes it out | 0, 1 for a refusal |
| `ssh jump remove <name>` | removes a jump host and its block, as **Delete** does | 0, 1 for a refusal |
| `ssh forward list` | prints each port forward: its name, `<host>:<port> -> 127.0.0.1:<local port>`, the machine or the jump host it goes through, and its state, a failure or a gone way in its code's words ("The SSH page") | 0 |
| `ssh forward add <name> <local port> <target port> --via <machine\|jump host> [--host <host>] [--account <account>] [--autostart on\|off]` | adds a port forward, stopped, as **Add** does; `--via` names a jump host by its name first, then a machine as `ssh list` prints it; `--host` is `127.0.0.1`, the machine or the jump host itself, and `--account` the machine's default account, when not given | 0, 1 for a refusal |
| `ssh forward edit <name> [--name <name>] [--local-port <port>] [--host <host>] [--port <port>] [--via <machine\|jump host>] [--account <account>] [--autostart on\|off]` | changes a port forward, as **Edit** does: what is not named stays | 0, 1 for a refusal |
| `ssh forward start <name>`, `ssh forward stop <name>`, `ssh forward remove <name>` | as **Start**, **Stop** and **Delete** do | 0, 1 for a refusal |
| `hub list` | prints each hub: its name, its connection, the way it is reached, and the round trip | 0 |
| `hub join <link>` | joins a hub with a link, as **Join a hub** does | 0, 1 for a refusal |
| `hub leave <hub> [--yes]` | leaves a hub, as **Leave** does, after a `[y/N]` question that `--yes` answers | 0, 1 for a refusal |
| `hub open <hub>` | opens the hub's panel in the browser, as **Panel** does | 0, 1 for a refusal |
| `hub show <hub>` | prints the hub's **Details**: its connection, the live session's path, round trip, length and bytes, today's usage by feature, each path's address and result in the last round, and the last test's summary | 0, 1 for a hub that matches nothing |
| `hub set <hub> [--path <path>=on\|off] [--auto-connect on\|off]` | changes the switches of the hub's **Configure** but **Use**: the paths a round dials and **Use at start**; `--path` repeats | 0, 1 for a refusal |
| `hub test <hub> [--traffic 1\|10\|100] [--export <file>]` | runs the performance test, as **Start test** does, prints the summary table once it ends, and with `--export` writes the report to the file | 0, 1 for a refusal |
| `update check` | reads the release sites for a newer client, as **Check for updates** does, and prints this client's version and the newer one | 0, 1 for a refusal |
| `update install [--yes]` | downloads the newer client and hands it to the system's installer, as **Update** does, after a `[y/N]` question that `--yes` answers | 0, 1 for a refusal |
| `app list` | prints each machine's apps: the app, its source, each entry's kind and local address, and whether it is in use | 0 |
| `app use <app>` | uses an app, as **Use** does: makes every entry's forward and prints each entry's local address, opening nothing | 0, 1 for a refusal |
| `app open <app>` | opens the browser at the app's first `http` or `https` entry, as **Open** does; refused `app_not_in_use` for an app not in use and `app_no_page` for an app with no such entry | 0, 1 for a refusal |
| `app stop <app>` | ends an app's forwards, as **Stop** does | 0 |
| `app set <app> --port <entry>=<port>` | sets an entry's local port on this client, as **Configure** does; `--port` repeats; an empty port goes back to the hub's | 0, 1 for a refusal |
| `ai show` | prints each AI tool's gateway address and whether it is the hub's; a desktop alone | 0 |
| `ai set` | points the AI tools at the hub's gateway, as the AI page's chip does, and again to refresh them; a desktop alone | 0, 1 for a refusal |
| `file list` | prints each machine's shares: the share, with its account for a folder share's entry, where it is mounted here, and whether it is mounted | 0 |
| `file mount <machine>[/<share>] [--account <account>] [--path <path> \| --drive <letter>]` | mounts a share, as **Mount** does, at the place given or the default ("The Files page"); the share's name can be left out where the machine has one share, and `--account`, which picks a folder share's entry, where the share has one account | 0, 1 for a refusal |
| `file unmount <machine>[/<share>] [--account <account>]` | unmounts it | 0, 1 for a refusal |
| `file open <machine>[/<share>] [--account <account>]` | shows a mounted share's place in the system's file manager, as **Open** does; refused `share_not_mounted` for a share not mounted | 0, 1 for a refusal |
| `terminal list <machine>` | prints the machine's sessions: the session id's first eight characters, the account, how long it has been open, whether it is persistent, whether it is shared, and who is attached | 0 |
| `terminal open <machine> [--account <account>]` | opens a new shell in this terminal, as the account named or the first enabled one; the shell ending ends the command | 0 once the shell closed, 1 for a refusal, 2 for a machine that is not offered |
| `terminal attach <machine> <session>` | attaches to a kept session, one this client owns or a shared one, its kept output first; Ctrl+] leaves it running | as `open`, and 2 for a session the machine does not list |
| `terminal exec <machine> [--account <account>] -- <command>` | runs one command through an `exec` stream ([protocol.md](protocol.md), "The exec stream"): this process's stdin goes up as it is and ends with `eof`, the remote stdout comes out on stdout and the remote stderr on stderr, unchanged | the remote command's exit code; 125 for a refusal, from the hub, the agent or the client itself; 126 when no hub offers the machine |
| `terminal set <machine> <session> [--persist on\|off] [--share on\|off]` | changes a session: whether it stays after its last window closes, and whether other clients can attach | 0, 1 for a refusal, 2 for a session the machine does not list |
| `terminal stop <machine> <session>` | ends a session and every program in it | as `set` |
| `rdp list` | prints each machine sharing its desktop: who is at the screen, and how many viewers it has | 0 |
| `rdp connect <machine>` | opens the viewer on the machine's desktop, as **Connect** does, the seat password read from the hub | 0, 1 for a refusal |
| `settings show` | prints each setting of the **Settings** page: its name, its value and the values it takes | 0 |
| `settings set <name> <value>` | changes one setting: `language`, `theme`, `overlay_routes` or `ssh_include` | 0, 1 for a value it does not take |

| Rule | Reason |
| --- | --- |
| Every level prints its help with `-h`: the first line what it does, then one line per argument, then an example. The words are the same in meaning as the window's English. | A person finds the next word where they stand. |
| `nclient` prints English only, its help, lines and refusals alike, whatever language the window speaks ([ui_text.md](ui/ui_text.md), "Localization"). | A command line is copied into scripts, issues and searches, where one language reads the same for everyone. |
| A machine, a hub, an app and a share are named as `list` prints them; an app two machines hold under one name is named `<machine>/<app>`, and a hub's ordinal from `hub list` names it as well. A name that matches nothing prints the names there are and exits 1. | The name a person reads is the name they type. |
| `--hub <hub>` names the hub where several hold the same machine. `exec` also takes `--tty`, which opens it with `is_tty` on a pseudo-terminal of this terminal's size, for programs such as `top` and `vim`. | Two hubs can manage machines of one name, and a full-screen program needs a terminal. |
| A refusal prints one line, the code's English words, and no stack: `client_not_running`, `permission_denied {kind}` as "the hub gives this client no `<kind>` permission", `agent_offline {device}` as "`<machine>` is offline". | A command line is read by a person or a script, and both want the one line that says why. |
| A session id is matched by prefix among the sessions the state lists on that machine, as git matches a commit id: one match is the session; none exits 2 with `session_unknown`; several print every candidate and exit 2. | Eight characters are short enough to type, and a prefix that matches two sessions is never guessed at. |
| `exec` takes no session id, never opens a persistent or shared session, exits 125 and 126 for its own outcomes and never 1 or 2, and without `--tty` puts neither stdin nor stdout in raw mode. | A script's input reaches no session another window sees, the remote command's own 1 and 2 stay apart from the client's, as ssh and docker keep them, and a pipe has no terminal mode. |
| `terminal set` changes a session for its owner only; any other client gets the hub's `session_not_owned` and exits 1. | The person who opened a session decides whether it stays and who sees it. |
| The hidden `client-daemon` is what the client daemon's service runs, which the package installs beside the services of the client's NetBird and Tailscale, and no person types it. The hidden `update-runner` is what an **Update** runs on Linux ("The Settings page"), and no person types it either. | It is the client's one privileged part ("One client per machine"), and the runner is the update's outlasting half. |

## The Settings page

Four cards, and two on iOS, which has no **Update** card and no **Network**
card. The first is **About**, the panel's About
card: a card header with the title, then two groups, each under a section
label (the panel's `section_label`: small, uppercase, muted): **This
machine** (the machine's name and its platform) and **Carried**, drawn as
the panel's credits rows: the first row is the client itself (`Neutrino
client <version>` at the left, `<licence> — Source` at the right), then one
row per core the client carries (`<name> <version>` at the left, `<licence>
— Source` at the right, with ` · Patch` after it where the client carries a
patch), where **Source** and **Patch** are short link words that open the
repository or the patch in the browser; no URL is ever written out. The
client's own **Source** and its patches open its repository on GitHub,
`https://github.com/iffiX/neutrino`, in every client: CNB only distributes
the files ([../agent_work_rule/release.md](../agent_work_rule/release.md),
"Release sites"). A carried core's **Source** opens its upstream repository
at its tag. A row
is the label at the left in the muted colour and the value in mono at the
right, rows parted by the panel's faint rule. The **Network** card,
titled `ui.network_title`, stands above the last card and holds one switch,
`ui.settings.overlay_routes` (尝试接受该虚拟网的路由, Try to accept this
network's routes), acted on at once as the SSH page's switch is ("The
subnet routes"). While the switch is on and `overlay_routes` is set, a
line under it draws the state: `ui.settings.overlay_routes_accepted` with
the routes taken, `ui.settings.overlay_routes_none` when the network offers
none, or, while held, `ui.settings.overlay_routes_held` in the error colour,
one `ui.settings.overlay_route_overlap` line per overlap, and
`ui.settings.overlay_routes_return`. The last card, titled
`ui.settings_title`, holds a **Language** picker, a **Theme** picker (System, Dark, Light),
**Save** enabled while the draft differs from the saved values, and
**Cancel** beside it. Each control is one setting `nclient settings` names:
`language`, `theme` and `overlay_routes`; `ssh_include` is the switch of the
SSH page ("The SSH page"). There is no About page. Leaving a hub is on the Hubs page and nowhere
else.

On a desktop and on Android, an **Update** card stands under About, after
the hub panel's Update card: its title, then the row `ui.update.current`
with this client's version, and `ui.update.newer` after it once
`client_update.version` names a newer client, then one button at the
card's bottom right. While no newer client is known the button is **Check
for updates** with the refresh glyph, its job `ui.job.checking`; once one is
known it is **Update to `<version>`** (`ui.update.to`). While the package
downloads, its bar stands under the row with `ui.update.progress` at the
left, `ui.update.speed` at the right and `ui.update.site` under them, and the
button row is the spinner with `ui.job.downloading` at the left and **Cancel**
(`ui.cancel`) at the right. Once the installer has the package, the button is
the job's indicator, `ui.job.updating`. A check that ends with nothing newer
leaves the line `ui.update.on_newest` under the row, and a failure writes its
code there.
The four cards, About, Update, Network and the settings card
(`ui.settings_title`), wear one title: the card header's bold title in the text colour, as the hub
panel's Settings cards do.

| Rule | Reason |
| --- | --- |
| The core reads `latest.json` from every release site its build stamped, GitHub and CNB ([../agent_work_rule/release.md](../agent_work_rule/release.md), "Release sites"), as the hub's update reads its own ([architecture.md](general/architecture.md)), at start, every 24 hours and at **Check for updates**, and sets `client_update.version` when the newest client is newer than itself. A check at start or on the 24 hours that no site answered is tried again after 10 seconds, doubling, five times, then waits for the next 24 hours. Until its last try fails, its job stays `checking` and the card shows no error. A press during a wait reads at once and ends the job with that read, and a check the person pressed is not tried again. A build that stamped no site, a checkout among them, checks nothing and writes `update_not_packaged`. A version of its own that does not parse, or that ends in `+dev`, is never older than a release. | A person learns of a new client where its version is written, without a server of Neutrino's. Both sites hold the one client, which works with a hub of either edition, and a test build is never offered a release. A phone or a computer whose network is not up yet when the client starts would otherwise show `download_failed` for a day: on the emulator, an app started before its network gave `Unable to resolve host` for both sites. |
| A check reads `latest.json` from every site at once and takes the first valid answer, as the hub's does; `checked_at` is set when the check ends, and a failure writes its code in `last_error`, `download_failed {file}` when no site answered. | The check is the hub's own read of the same file. |
| The core fetches `SHA256SUMS` and the package from the same sites, ranked and moved between as every download is ([agent/module_install.md](agent/module_install.md), "Choosing a source"). | A person in the mainland reaches CNB faster, and anyone else GitHub; the digest makes the two equal. |
| On a desktop, **Update** reads the release's `SHA256SUMS` and picks the package of this system, its family and its architecture by the name `install.sh` and `install.ps1` match: the deb, the rpm or the Arch package on Linux by `/etc/os-release`, the `.msi` on Windows, the `.pkg` on macOS. A release with none for this machine writes `update_no_package {os, arch}`. It downloads the package into a directory of its own under the system's temporary directory and checks it against `SHA256SUMS`; a package no site served whole writes `download_failed {file}`. | The update is the package the install scripts would pick, checked as they check it. |
| A download ends whole or cancelled. **Cancel** sends `/api/client/update/stop`, ends the job at once, deletes what came and leaves the card as it was before the press. It is there until the installer has the package. | A person on a dead line gets the card back, and a half package is of no use. |
| The numbers are told twice a second, the speed over the last 5 seconds. | A download that receives nothing reads `0 B/s`. |
| It then hands the package to the system's installer, which asks for the administrator's consent as any install does ("How each system takes the package"); the installer closes the client and brings it back ("A client upgraded while it runs comes back"). A consent refused writes `update_declined`; an installer that ends in an error while the client still runs writes `update_install_failed {exit_code}`. The job ends when the installer ends or the client quits for it. | The update is the install a person would run by hand, with its one consent. |
| `nclient update install` asks its `[y/N]` before it posts, and both `update` commands wait for the job's end and print its code or the version. | A command line is read by a person or a script, and both want the outcome. |
| On Android, **Update** downloads the release's APK, checks it against `SHA256SUMS`, and hands it to the system's package installer, which asks the person once to allow installs from the app and to confirm every install. | Android installs an app's update only through its own installer and with the person's confirmation. |
| The iOS app has no **Update** card. | The person signs the `.ipa` with their own Apple ID, and only they can install it again ("The iOS app"). |

How each system takes the package:

| System | The client runs | The consent | Follows |
| --- | --- | --- | --- |
| Linux | its runner, the hidden `nclient update-runner`, in a process group of its own, which runs `pkexec` over the family's package tool as `install.sh` runs it under sudo: `env LC_ALL=C apt-get install -y -o DPkg::Lock::Timeout=300 <file>`, `dnf install -y <file>`, `env LC_ALL=C pacman -U --noconfirm <file>`; the runner writes the tool's exit status beside the package, and after a 0 starts `nclient gui` again, as the person, in the session it was started from | polkit's administrator authentication for `pkexec`; `pkexec`'s own 126 and 127 are `update_declined`, and a machine with no `pkexec` writes `update_pkexec_missing` | `install.sh` |
| Windows | `msiexec /i <file> /qn /norestart`, started with the `runas` verb, which `install.ps1` runs elevated | User Account Control; a refusal is `update_declined` | `install.ps1`, and the installer's own quit and relaunch ("A client upgraded while it runs comes back") |
| macOS | `open -W <file>`, which hands the `.pkg` to Installer | Installer's own administrator prompt, as when the person opens the package | the package's own preinstall and postinstall |

| Rule | Reason |
| --- | --- |
| The Linux runner is a process apart from the resident, and its command line is not the resident's. | The package's scripts end every resident before they replace its files, and the runner outlives that to start the new client. |
| The downloaded package's directory is removed at the client's next start. | A finished update leaves no copy of the package behind. |

## Phone differences

| Feature | Desktop | Phone |
| --- | --- | --- |
| join | paste the link, or open a `neutrino://enroll/` link, which fills the input | scan the QR, or paste the link; either adds the hub at once; on Android a `neutrino://enroll/` link opened elsewhere fills Join's input |
| app | **Use** forwards every entry; **Open** opens the system browser at the first web entry, with the token for an entry with `is_token_required` | the same: the app forwards in its core, and **Open** opens the system browser, the in-app browser on iOS |
| file entry | mount the forward, or the files adapter's address on Windows, with the share's user and password from the hub | a location in the system's Files app on Android and the share page on iOS, their sockets `connect` streams, with the user and password from the hub |
| SSH for other programs | the SSH page, `~/.ssh/neutrino_config`, `nclient ssh` and each `ssh` entry's local port | none; a shell is on the Terminals page |
| AI entry | point the tools at the forward, configure them | none: no **AI** page |
| remote desktop | the viewer process, at the forward | the viewer page, at the forward |
| hub's panel | **Panel** on the hub row | the same |
| terminal input | right-click menu, shortcuts, middle click | the key row, long press |
| frame | sidebar, tray | bottom bar in portrait; a sidebar in landscape, and in portrait on a tablet at least 720 dp wide |
| a hub's Details | two charts side by side where the card holds two at least 360 px wide, one under the other otherwise | one chart per line; a table wider than its card scrolls inside its own box, and the page never scrolls sideways |
| **Export JSON** and **Export HTML** | the system's save dialog, opened in the person's Downloads folder (the home folder where there is none) | the system's share sheet on Android, and the system's export picker on iOS |
| **Update** | the release's package, through the system's installer | Android: the release's APK, through the system's package installer; iOS: none |

Everything else is the same: the order of the pages a phone has, the words,
the state machines, the badges, the dots and the reasons on disabled
buttons.

The Android app keeps its connections when the person switches apps:

| Rule | Reason |
| --- | --- |
| While any hub is bound, the app core runs in one foreground service with one notification line; the hub channels, the share connections and the forwards live in it, and nothing closes when the app leaves the screen. | A process the system freezes answers no ping, and the hub closes the channel within a minute; a service is what the system keeps running. |
| Returning to the foreground reconnects a dropped channel at once, with no backoff. | The person is looking; a wait they can see is a fault. |
| A share's root stays listed in the system's Files app for 60 s after its hub's channel drops, marked as reconnecting. | A root that vanishes mid-copy fails the copy. |
| There is no setting for this. | A connection that holds is the product, not an option. |

## The Android app's virtual network

The Android app runs a hub's NetBird, EasyTier or Tailscale network itself,
as the phone's one VPN. Each engine is a program of its own that the app
starts beside it: `libnetbird.so`, `libeasytier.so` and `libtailscale.so`
([third_party/netbird.md](third_party/netbird.md),
[third_party/easytier.md](third_party/easytier.md),
[third_party/tailscale.md](third_party/tailscale.md)). The app holds the VPN
service, builds the TUN device and decides its routes; the program runs the
network on that device.

| Rule | Reason |
| --- | --- |
| One `VpnService` runs one network at a time, the engine the hub's line names, and the programs share one Kotlin class, `ProgramOverlayEngine`. | A phone has one VPN at a time ("The virtual network line"), and one class is one behaviour for the three engines. |
| Each program is a process of its own, started from the app's native library directory, which the APK fills only with `useLegacyPackaging`. With it off, the directory was empty and the start failed. | Android executes an app's file only from there. An app loads one gomobile library, and the transport is the app's ([transport.md](transport.md)), so NetBird's and Tailscale's Go runtimes cannot be libraries beside it. A program's crash leaves the app and its hub channels running. |
| The program listens on a unix socket in the app's cache, `<provider>.sock`, prints `ready`, and takes the first connection from its own user id, the app's. Lines are JSON, one per line, and a descriptor rides beside its line. | Only the app may drive the program, and a descriptor crosses only a unix socket. |
| Each `tun_request` is built into a device with `VpnService.Builder` and its descriptor handed to the program; each socket the program opens to the outside is handed to the app, protected, and closed. | Only the VPN service may build the device and protect a socket. |
| **Use** off sends `stop` and waits 10 s for the program to exit, then kills it. The program also exits when the socket closes, and Android kills it with the app's process. A program that exits on its own ends the line with `overlay_engine_stopped`. | A program never outlives the app, and the line says when the network went away. |
| A key the program ends on (`overlay_key_needed`, `overlay_key_refused`) is asked of the hub once with `overlay_key`, and the program started again with it; a hub out of reach ends the line with `overlay_key_failed`. The link's Tailscale key stays on the binding when the hub's state names the tailnet without one. | The desktop client's rule ("The client's tailscaled"). |

The control channel's lines:

| From | Kind | Fields |
| --- | --- | --- |
| app | `start` | `overlay` (the hub's object for the provider), `hostname`, `version`, `sdk_int`, `host_dns` (the phone's resolvers), `config` (a manual EasyTier network's TOML) |
| app | `tun` | `is_ok`, with the device's descriptor when it is true |
| app | `protected` | `is_ok` |
| app | `interfaces` | `text`, the phone's interfaces, one line each |
| app | `host_dns` | `host_dns`, sent when the phone's resolvers change |
| app | `renew` | none: the program asks for its device again with the shape it holds |
| app | `stop` | none |
| program | `tun_request` | `addresses`, `routes`, `dns_servers`, `search_domains`, `mtu` |
| program | `protect` | none, with the socket's descriptor |
| program | `interfaces` | none: asks for the phone's interfaces |
| program | `status` | `phase` (`joining`, `waiting`, `on`), `address` (`address/prefix`), `peers` (the members' addresses) |
| program | `failed` | `code`, `detail` |

The routes the device carries follow "The subnet routes".

### Android 12 and later

Android 12 counts each program the app starts as a phantom process of the app.

| Rule | Reason |
| --- | --- |
| Android kills phantom processes past 32 on the whole phone (`max_phantom_processes`, unset on the API 35 emulator, so 32), and those of an app in the cached state that use much CPU. The app runs one program at a time, under its foreground service, so it is never cached. On the API 35 emulator no program was killed while the app ran. | A program killed under the app would end the network with no fault of its own. |
| Killing the app's process took its program with it within 50 ms on the API 35 emulator, and killing the program left the app running with the line `off` and `overlay_engine_stopped`. | A program outliving the app would hold the phone's VPN device with no app to stop it. |

## The iOS app

The iOS app is the client on an iPhone. Every rule this page gives for a
phone holds for the iOS app, except where this section says otherwise. Its
floor is iOS 16 ([min_support.md](general/min_support.md)), and the person installs it by signing
the release's unsigned `.ipa` with their own Apple ID
([release.md](../agent_work_rule/release.md), "iOS app").

| Feature | Android | iOS |
| --- | --- | --- |
| pages in the bar | **Hubs**, **Apps**, **Files**, **Terminals**, **Remote desktops** and **Settings**, in that order | the same |
| join | scan the QR, or paste the link | the same |
| virtual network | the line under the hub's body, with its picker and **Use** in **Configure**; the app runs NetBird, EasyTier or Tailscale ("The Android app's virtual network"); no `is_running_here` | no line and no virtual network part in **Configure**; the app runs no engine, and a person who wants a virtual network on the iPhone joins it with that network's own app |
| the Settings page | the **Update** card under About, and the **Network** card | no **Update** card and no **Network** card |
| an app's web entry and the hub's panel | the system browser, at the entry's forward | the in-app browser, at the entry's forward inside the app ("The in-app browser") |
| an app's port entries | forwarded at their local ports in the foreground service | forwarded at their local ports while the app is in front, and closed with every other forward when it leaves the screen ("In the background") |
| file entry | a location in the system's Files app | the share page inside the app ("The share page") |
| remote desktop | the viewer page | the same, with the RustDesk core linked into a device build ("The remote desktop viewer") |
| terminal | the key row and the long-press menu | the same, drawn by SwiftTerm |
| the app's icon | an adaptive icon: the wink inside the safe circle on the icon's black, `#000000`, and the wolf in one colour as its monochrome layer, for a themed launcher and the notification's small icon | the wink at 992 px, centred on an opaque black 1024 px square that iOS rounds. iOS lights the square's outer pixels, and at 992 px the coloured corners stay inside them |
| the app's name under its icon | 微子 with the phone's language Chinese (`app_name` in `values-zh-rCN/strings.xml` and `values-b+zh+Hant/strings.xml`), Neutrino otherwise | the same, from `CFBundleDisplayName` in each language's `<language>.lproj/InfoPlist.strings`: 微子 in `zh-Hans` and `zh-Hant`, Neutrino in `en`, `ja`, `ko`, `tr`, `ru` and `de` |
| background | a foreground service keeps every connection | the app closes every connection before iOS suspends it ("In the background") |

The in-app browser and the share page are reached from another page, as
**Join** is: a back arrow and the page's title in the top bar, and no bar
entry.

### Reaching the hub

| Rule | Reason |
| --- | --- |
| The app speaks the channel at the same `PROTOCOL` as the other clients, through the transport it embeds: one session to the hub's agent port under the binding's `hub_key`, and every service a stream on it. | One protocol for every client is one protocol to test, and the hub treats a client the same on every system. |
| A round dials the hub's name, the binding's `urls`, and the hub's address on every virtual network the hub publishes (the `address` of each `overlays` entry), all at once. | The app cannot see whether another app's virtual network is up, so it dials the address, and the round keeps whichever connection completes first. |
| A VPN that another app connects or disconnects is a change of the device's connectivity, and starts a round ("A network change starts a round"). | The hub's address on that network becomes reachable, or stops being reachable, at that moment. |
| Away from the hub's LAN, the app reaches the hub at the agent port open to the internet: Direct, with IPv6 or a port forward on the router, the person's own frp server, SakuraFrp, OpenFrp, ChmlFrp, the hub's Cloudflare Tunnel, or the SSH relay. | Each of these is an address in `urls`, and the app dials it as it dials any other. |

### The in-app browser

| Rule | Reason |
| --- | --- |
| **Open** on an app in use reads the token as on Android, and **Panel** on a hub row makes the panel's forward and reads its token; each then opens the in-app browser, an app at `<scheme>://127.0.0.1:<local-port><path>` with `?tkn=<token>` where the entry has `is_token_required` and at `<scheme>://[::1]:<local-port><path>` where it has not, and the panel at `http://localhost:<local-port>/?tkn=<token>`. | iOS suspends the app while another app is in front, and a suspended app's forward answers nothing, so the system browser cannot use it. WebKit resolves no `.localhost` name but `localhost`, so the hosts are those of macOS ("The Hubs page"). |
| The in-app browser is a WebKit web view under the top bar. Its back arrow closes the page; the forward listens until **Stop**, as on every client. | A page closed by mistake opens again with **Open**, on the same port. |
| Every page the in-app browser opens shares one cookie store. Every forwarder's page has the host `127.0.0.1` and every other app's page `[::1]`, and a cookie belongs to its host whatever the port, so two instances whose cookies have the same name sign each other out, as on macOS. | iOS 16 gives an app one persistent web data store. |

### The share page

The share page reads and writes one share with AMSMB2 4.0.3, the SMB2 and
SMB3 client the app carries, which builds libsmb2 from its source. Both are
LGPL-2.1, and the app carries them as one framework of their own, linked
when the app starts.

| Rule | Reason |
| --- | --- |
| The file entry's row shows **Open** and, for a declared share while a login is held, **Forget password**, which arms and removes it. A machine's share logs in with the user and the password the `service` frame hands at every **Open** and every later login, shows no sheet and keeps nothing; a login it refuses writes `share_hub_login_rejected` on the row's error line, and the next **Open** reads the hub's login again. | The Android row's password rules, on a page of the app's own, and a machine's share needs no password from the person. |
| The first **Open** of a declared share shows a sheet: the user name (a picker over the entry's `users` when it names several, else a field holding the one it names), the password, **Remember** (on at first), **Cancel** and **Connect**. **Connect** logs in to the share, its button showing `ui.job.connecting`. A login the share takes is kept, in the Keychain with **Remember** on and until the app quits with it off, and the share page opens at the share's root. A refusal is worded in the sheet, and nothing is kept. | A login is kept only once the share has taken it, so a mistyped password is never kept. |
| **Open** with a login held logs in under `ui.job.opening` and opens the share page; a failure writes its code on the row's error line. `share_login_rejected`, on **Open** or on any later login of the open declared share, forgets the held login, so the next **Open** shows the sheet. | A password the share rejects has changed, and keeping it would fail every **Open** after it. |
| While the share page is open, AMSMB2 dials `127.0.0.1:<port>` and the share's name. The port is a forward of the app's own: a listener on `127.0.0.1` at a port the system picks, each accepted connection a `connect` stream naming the file entry, accepting nothing while the hub has no channel ("The local port table"). The port is in no local port table. | The share is reached through the hub, as on every client. Only the app's own SMB client dials the port, so no person needs its number to stay put. |
| The page lists one folder: folders first, then files, each sorted by name; a file's row shows its size and the time it changed. A tap on a folder opens it. The back arrow goes up one folder, and at the share's root closes the page, its connection and its forward. A pull on the list or the refresh button reads the folder again, after logging in again when the share's connection ended, as when the hub's channel dropped under it. | One folder per screen is how a phone lists files. |
| A tap on a file reads it into the app's temporary directory, its row showing `ui.job.opening`, the bytes read of the file's size, and **Cancel**. The system's preview (Quick Look) then shows the file, and its share button saves it to the Files app or sends it to another app. | The system's preview and share sheet open every kind of file the phone can open, and move it anywhere the person chooses. |
| Each row has a menu: **Rename**, **Save to Files** on a file, and **Delete**. **Rename** opens a dialog with the name to change. **Save to Files** reads the file as a tap does, under `ui.job.downloading`, then opens the system's export picker. **Delete** arms the row: an armed button, `ui.delete_armed`, takes the menu's place, and a press on it within 5 s deletes the file, or the folder with everything in it, as on Android. | The button rule's arming, reached from a menu, the place a phone keeps a row's actions. |
| The page has three actions, **Upload from Files**, **Upload from Photos** and **New folder**: in the menu of the one floating **+** button at the page's bottom right, in both layouts. **Upload from Files** opens the system's document picker for one or more files, copies each into the app's temporary directory, and writes each into the folder on a row of its own above the folder's rows, showing `ui.job.uploading`, the bytes written of the file's size, and **Cancel**. **New folder** opens a dialog for the name. | One button holds the page's actions in every layout, and every action starts from it. |
| **Upload from Photos** opens the system's photo picker (`PHPickerViewController`) for one or more photos and videos. Each item comes as its original, a HEIC photo as HEIC and a video as it was taken, as **Save to Files** in Photos gives it. Its file is copied out of the picker's temporary place into the app's temporary directory before the picker's callback returns, and is named by the name Photos suggests with the extension of that file, or by the file's own name when Photos suggests none. It is then written as a file from **Upload from Files** is, with the same row, numbering, **Cancel**, **Retry** and background rules. An item the picker does not hand over writes `share_photo_unavailable` on the page's error line, and the other items upload. | The photo picker runs outside the app, so the app reads no photo library and asks for no permission. The original is the file the person sees in Photos. |
| An upload or a new folder whose name the folder already holds takes the first free name of `<name> (1).<ext>`, `<name> (2).<ext>` and on, the number before a file's extension and at the end of a folder's name, as on Android. A rename to a name the folder holds is refused `share_name_taken`. | A copy never overwrites, and a rename does what the person typed or nothing. |
| One transfer runs at a time per open share, in the order the transfers were added: a read for a tap or for **Save to Files**, an upload from Files or from Photos, and a **Retry** of any of them. Every other transfer's row shows `ui.share_waiting` and **Cancel**, and the next one starts when the running one ends. | The share's one connection carries one request at a time, so transfers side by side only take turns inside it, and none of them shows how far it is. |
| A running transfer's row shows how many bytes the share's forward has carried since the transfer started, up for an upload and down for a read, while that is more than AMSMB2 has reported. That count stays below the file's size until AMSMB2 reports the end, and the row is drawn again about four times a second. | AMSMB2 moves a file in pieces of the server's largest read or write, 8 MiB on Samba and on Windows, and reports only after each piece; the forward also carries the requests of a listing or a rename, which the cap keeps out of the end. |
| **Cancel** stops a running transfer after the piece AMSMB2 is moving: a cancelled read leaves no file, and a cancelled write deletes the part it wrote. **Cancel** on a waiting row removes it at once. | A cancelled file is a file the person did not want. |
| A failure writes its code on the row's error line, or on the page's error line for a listing, a new folder, an item from Photos or the login on the return to the foreground: `share_login_rejected`, `share_hub_login_rejected`, `share_access_denied`, `share_not_found`, `share_unreachable`, `share_name_taken`, `share_photo_unavailable`, or the hub's code when the hub refused the forward's `connect` stream. | The codes the desktop and Android word, and the hub's code where the hub is what failed. |

A File Provider extension, the way an app adds a location to the system's
Files app, runs in a process of its own while the app is suspended, and so
needs a session of its own to the hub. A binding holds one session: a second
one replaces the first with `replaced`
([transport.md](transport.md), "Where the port is reached"). The app
therefore has no such extension, and a share is read on the share page
alone.

### The terminal

| Rule | Reason |
| --- | --- |
| SwiftTerm draws the 16 colours and the theme's colours as "The colours" gives them, and the 256-colour cube and grey ramp as xterm draws them (`ansi256PaletteStrategy` `.xterm`), as xterm.js does on the desktop and on Android. | SwiftTerm's own default derives the cube and the ramp from the theme's background and foreground, so one colour code would draw differently in the two themes and in the other two clients. |
| On iOS, SwiftTerm draws bold text in colours 0 to 6 in the bright colour, and `useBrightColors` stays on. This is the one place where the iOS terminal differs from "The colours". | With `useBrightColors` off, SwiftTerm draws every text colour above 7 eight places lower, the bright colours and the cube included. |
| A tap on the terminal opens the keyboard, and also brings back a keyboard iOS took away while the terminal kept the focus, as after a switch of keyboards with the globe key. One tap on empty space closes it: anywhere on the Terminals page outside the terminal and outside a control, such as the page's background, the cards' margins, the empty part of the tab strip and the status line's space beside its buttons. A tap on a control, a chip, a tab, a switch or a key, does what it does and leaves the keyboard as it is. Join's paste field, a share's login sheet and the local port dialog close the keyboard the same way; a system alert with a field, as for a new folder's name, keeps it until its buttons. When the keyboard goes, the Terminals page stays scrolled to its end, so the status line and the key row stay in view. | A tap beside what is being typed into is how a phone puts its keyboard away, and a terminal that holds the focus with no keyboard shown takes no typing. |
| With the keyboard shown, a switch of tabs keeps it shown, and the typing goes to the tab now shown. | A tab switch is no request to stop typing, and a keyboard taken down and put up again moves the whole page twice. |
| As the keyboard comes or goes and as the key row shows or hides, the terminal's card moves as one, in step with the keyboard's own slide: in every frame the terminal, the status line and the key row keep their order, and none is drawn over another. The app follows the slide frame by frame and lays the page out once per frame, with the Terminals page kept at its end; the terminal's new size goes to the hub once, when the slide ends. | A status line that moves later than the terminal sits over its text for a moment, and a shell told every size of a slide redraws for each. |

### The frame

| Rule | Reason |
| --- | --- |
| In the sidebar layout the sidebar's and the page header's backgrounds and dividers run to the screen's edges, under the camera housing and beside the home indicator. With the housing at the left, the sidebar's name box and entries start at the edge of the safe area iOS gives, with no space added to it; with the housing at the right, where iOS insets the left edge as much, they start 8 points from the screen's edge. The page and the header keep the safe area on the right. Remote desktops' icon in both bars is a monitor's outline with an empty screen, as the other icons are outlines. | A strip of another colour beside the housing reads as a gap, the safe area already clears the housing and the rounded corners, and a blank as wide as a housing that is not there is a gap too. |

### The remote desktop viewer

| Rule | Reason |
| --- | --- |
| The RustDesk core, RustDesk 1.5.5 with the patch the Android core has, is a static library linked into a device build alone. A Simulator build carries no core, and its viewer stops at once with `rdp_core_missing`. | RustDesk publishes no library for an app without Flutter, and the unit tests on the Simulator need no core. |
| **Connect** reads `{password}` with the `service` frame and makes the viewer's forward, a forward of the app's own as the share page's is: a listener on `127.0.0.1` at a port the system picks, each accepted connection a `connect` stream naming the entry, accepting nothing while the hub has no channel, in no local port table, and ended with the viewer. The core dials `127.0.0.1:<port>`. One viewer is open at a time. | Only the core dials the port, so no person needs its number to stay put, and the share page and the viewer hold a forward the one way. |
| The space above the keyboard and the key bar ends at the key bar's top edge while the key bar shows, and at the keyboard's top edge while the keyboard alone does. A keyboard iOS floats over the picture, as on an iPad, takes no space, and only the key bar does. | The key bar sits on a docked keyboard, or above the home indicator with the keyboard down, and a floating keyboard covers no strip of the screen's bottom. |
| **Configure** offers Auto, VP8, VP9 and AV1, and no H264 or H265. | RustDesk decodes H264 and H265 in software on iOS, so they bring no hardware decoder to choose. |
| The viewer's text input keeps what the keyboard marks, such as a pinyin composition, and sends only what the keyboard commits. | UIKit's marked text is the composition the phone rules send nowhere. |
| **Paste** on the key bar is the system's paste control. | iOS 16 reads the clipboard for that control without asking the person, and asks on every read the app makes on its own. |

### In the background

| Rule | Reason |
| --- | --- |
| While the app is on the screen, its channels, its forwards and its share connections run in the app. | iOS runs an app's code while the app is in front. |
| When the app leaves the screen, it starts a background task (`beginBackgroundTask`) and keeps every connection for the time iOS gives the task, about 30 s on iOS 16. Before that time ends, the app closes every channel and every share connection, stops every forward's listener, and ends the task. | A frozen session answers no keepalive, and the hub holds it until the keepalive times out, up to a minute; a closed one ends its streams at once. iOS takes back the listening sockets of a suspended app. |
| A channel closed this way has the effect of any dropped channel: a plain terminal session ends, and a persistent or shared one stays, its tab attaching again on return ("The session list"). | The machine keeps the sessions the person asked it to keep. |
| Returning to the foreground reconnects every hub at once, with no backoff, and every forward that listened before listens again on its port. An in-app browser whose page iOS ended in the background loads it again. | The person is looking; a wait they can see is a fault. |
| A transfer of the share page that the close cut, the running one and every waiting one, shows `share_interrupted` on its row, with **Retry**. On the return the open share's forward listens again, the app logs in to the share again and reads the folder again. **Retry** on an upload deletes the part the cut write left, then writes the file again under the same name. | A transfer cannot outlive the connection iOS takes back, and the person decides whether it starts again. |
| An open viewer stops drawing when the app leaves the screen and keeps its session; on the return the core asks the machine for a fresh keyframe. | iOS shows no picture of an app off the screen, and a fresh keyframe draws the whole picture at once instead of waiting for the next one. |
| When the background time ends, the viewer closes and its forward ends with every other connection, and the return opens no viewer. | The channel the session runs through closes then, and a session opened again unasked takes the remote screen without a press of **Connect**. |
| There is no notification line and no setting for this. | iOS keeps an app running in the background only for a few kinds of work, such as playing audio, navigation and calls, and this app does none of them. |

### The About card

| Rule | Reason |
| --- | --- |
| **This machine** on the About card shows the device name iOS gives the app, which on iOS 16 and newer is the model, such as `iPhone`. | iOS gives the name the person set only to an app holding an entitlement Apple grants on request. |
| The **Carried** group on the About card lists SwiftTerm, the MIT-licensed terminal view the Terminals page draws with, then AMSMB2 and libsmb2, the LGPL-2.1 SMB client of the share page, each with its version and its **Source** link, then RustDesk 1.5.5, the AGPL-3.0 core of the remote desktop viewer, with its **Source** and **Patch** links as on Android. | A library the app contains is credited where the app's own version is. |

### The pickers

| Rule | Reason |
| --- | --- |
| The **Language** and **Theme** pickers of the Settings page, the **Codec** and **Quality** pickers of **Configure**, and the user name picker of a share's login sheet are rows: the picker's name at the left, and at the right the chosen value in the same text size, in the accent, with the system's up-and-down chevrons. A press opens the system's menu of the choices, the chosen one checked. | The system's menu is the dropdown iOS shows in its own settings, and a value drawn larger than its name reads as a heading. |

## An interaction this page does not cover

A control, a state or a gesture that none of the tables above name is not
invented in one client. It is written here first, for all three, and built
after it is written.
