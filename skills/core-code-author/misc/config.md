# Using `config/`

`config/` is the single source of truth for the whole appliance. Every daemon's
real configuration is generated from these JSON files: the gateway renders them
into `/var/lib/neutrino/hub/generated/`, validates, and applies. Back up `config/` and
you can rebuild the box; change a file (by hand or through the web panel) and a
render+apply makes it live.

This page is the operator's guide to those files. The engineering rules about
*how code reads* `config/` live in
[design/general/architecture.md](../design/general/architecture.md).

On an installed hub `config/` is `/etc/neutrino/hub` on Linux,
`/Library/Application Support/Neutrino/hub/config` on macOS and
`C:\ProgramData\Neutrino\hub\config` on Windows, and the state root holding
`generated/` and the working vault key is beside it on each system
([../design/general/files.md](../design/general/files.md)).

## Real files vs. `.example.json`

Every configurable file ships as `config/<module>/<name>.example.json`, which is
**committed** and documents every field with placeholder values. The real file
(`<name>.json`) is what the gateway reads. Files that hold secrets are
`.gitignore`d and never committed, so no node password, admin hash or device
key ever reaches git history.

An example's records are placeholders: a step that writes a real file from
an example copies its shape and none of its records, so no `_example_` id
of `clients.example.json` is ever a client. Its default permission names
every kind but `panel`, which signs a client into the panel without the
password and is turned on for one client at a time.

| Real file (read at runtime) | Committed example | Secret? |
| --- | --- | --- |
| `config/xray/nodes.json` | `nodes.example.json` | no — secrets live in the vault |
| `config/xray/routing.json` | `routing.example.json` | no |
| `config/router/network.json` | `network.example.json` | no |
| `config/router/connections.json` | `connections.example.json` | yes — wireless passphrases |
| `config/web/settings.json` | `settings.example.json` | yes — password hash |
| `config/web/identity.json` | `identity.example.json` | no — the hub's own id and name, generated at setup |
| `config/web/panel_tls/` | none | yes: the panel's certificate authority, `authority.pem` in the clear and `authority_key.sealed` under the vault's data key, generated at setup |
| `config/transport/` | none | yes: the hub's static key, `static_key` in the clear, mode 0600 and readable by the transport's account alone, and `public_key`; the guest path's DTLS certificate, `dtls_certificate.pem`, its key `dtls_key.pem` in the clear with the static key's mode, and `dtls_fingerprint`; the transport generates them, and the backup carries both private keys sealed ([../design/transport.md](../design/transport.md), "The hub's static key" and "The DTLS certificate") |
| `config/devices/devices.json` | `devices.example.json` | yes — device SSH creds; each row's `client` keeps the token's hash, the agent's static `public_key` and its `agent_version` |
| `config/clients/clients.json` | `clients.example.json` | yes: each client's token hash, its static `public_key` and its gateway key's id, and the permissions, the default's and each client's own, each `{kinds, devices, entries}` ([../design/protocol.md](../design/protocol.md), `/api/hub/client`) |
| `config/clients/web_shares.json` | `web_shares.example.json` | yes: each App share's ticket hash, its ufrag and its pwd sealed under the vault's data key, and a guest account's password and token secret sealed the same way ([../design/protocol.md](../design/protocol.md), "App shares") |
| `config/devices/<id>/accounts.json` | none | yes: `default_account`, the machine's default account, empty while it has none, and the machine's available accounts, each `{account, login_id, share_path, shell_path, tool_configs}`, `login_id` naming the vault login of a Windows account and `tool_configs` its AI tools rows ([../design/agent/accounts.md](../design/agent/accounts.md), "Available accounts") |
| `config/devices/<id>/terminal.json` | none | no: the Terminal module's enabled accounts, `{accounts: [{account}]}`; absent enables none |
| `config/devices/<id>/samba.json` | none | yes: the file share's enabled accounts and each one's SMB password, sealed under the vault's data key, and `shares`, the folder shares, each `{name, path, accounts}` ([../design/protocol.md](../design/protocol.md), "The account layer in the state") |
| `config/devices/<id>/vs_codium.json`, `code_server.json`, `cloudcli.json`, `codeg.json`, `dsh.json`, `codebuddy_code.json`, `kimi_code.json`, `openidea.json`, `siyuan.json` | none | yes: each module's enabled accounts and the secrets it generated for each, SiYuan's access code and SiYuan's and DeepSeek Harness's gateway keys among them, sealed under the vault's data key ([../design/protocol.md](../design/protocol.md), "The account layer in the state") |
| `config/devices/<id>/remote_desktop.json` | none | no: the Remote desktop module's `{is_enabled}`; absent is off |
| `config/devices/<id>/ollama.json` | none | yes: the key the AI gateway sends this machine's Ollama, `engine_key_sealed`, sealed under the vault's data key ([../design/agent/module_template.md](../design/agent/module_template.md), "An engine of the AI gateway"); the Ollama module's settings, `{keep_alive, context_length, answers, gpus}`, absent for `30m`, 65536, 1 and every GPU, and `kept_models`, the models the person loaded, which the hub loads again after a restart ([../design/agent/modules/ollama.md](../design/agent/modules/ollama.md)) |
| `config/devices/<id>/comfyui.json` | none | yes: the ComfyUI module's forwarder token secret, sealed under the vault's data key, and its settings, `{torch_build, idle_unload}`: `torch_build` the PyTorch build the hub picked at **Install** or the person chose, absent on a Mac, and `idle_unload` absent for `30m`; its ports are the agent's ([../design/agent/modules/comfyui.md](../design/agent/modules/comfyui.md), "The settings are the hub's") |
| `config/devices/<id>/modules.json` | none | no: each module's `want`, `is_settled`, chosen `version`, `is_taken_over` and `is_auto_update`, an empty `version` following the tested one and an absent `is_auto_update` the catalog category's default ([../design/protocol.md](../design/protocol.md), "The sections"; [../design/agent/module_install.md](../design/agent/module_install.md), "Module versions") |
| `config/devices/<id>/<module>.json` of a container module that uses the AI gateway | none | yes: the module's gateway key on that device, sealed under the vault's data key |
| `config/devices/<id>/hermes_webui.json` | none | yes: the Hermes WebUI module's token secret, the webui's password and its gateway key, each sealed under the vault's data key; its port is the agent's ([../design/agent/modules/hermes_webui.md](../design/agent/modules/hermes_webui.md)) |
| `config/devices/<id>/ayakaleaf.json` | none | yes: the Ayakaleaf module's token secret, its administrator's password, the app's session and invitation secrets and its gateway key, each sealed under the vault's data key; its model is the default account's `ayakaleaf` row, and its port is the agent's ([../design/agent/modules/ayakaleaf.md](../design/agent/modules/ayakaleaf.md)) |
| `config/devices/<id>/astrbot.json` | none | yes: the AstrBot module's token secret, its dashboard user's password and its gateway key, each sealed under the vault's data key ([../design/agent/modules/astrbot.md](../design/agent/modules/astrbot.md)) |
| `config/devices/<id>/ssh_server.json` | none | yes: the SSH server module's enabled accounts, each with the private half of its key sealed under the vault's data key ([../design/agent/modules/ssh_server.md](../design/agent/modules/ssh_server.md)) |
| `config/devices/<id>/vscode.json` | none | yes: the VS Code module's enabled accounts, each with its connection token sealed under the vault's data key, and `terms_accepted_at` |
| `config/ai/providers.json` | `providers.example.json` | no — keys live in the vault |
| `config/ai/context_lengths.json` | `context_lengths.example.json` | no: the context lengths a person set on the AI page, `{lengths: {<name>: <tokens>}}` by served name, absent or empty while every name has its default ([../design/hub_components/ai.md](../design/hub_components/ai.md), "Each model's context length") |
| `config/ai/prices.json` | `prices.example.json` | no: the input and output prices a person set on the AI page's Models panel, `{prices: {<name>: {input, output, currency}}}` by served name, per million tokens, `currency` `USD` or `CNY`, absent or empty while every name has its default; the price list models.dev serves is state, not configuration ([../design/hub_components/ai.md](../design/hub_components/ai.md), "A price a person sets") |
| `config/cliproxyapi/cliproxyapi.json` | `cliproxyapi.example.json` | yes: the AI gateway's client keys, device keys and the hub's own key, sealed; `default_model`, the default model the AI page's Access panel saves, empty until one is picked ([../design/hub_components/ai.md](../design/hub_components/ai.md), "The default model"); and `plugins`, the switch of each gateway plugin a person moved |
| `config/netbird/netbird.json` | `netbird.example.json` | yes: the reusable setup key clients join the overlay with, sealed |
| `config/easytier/easytier.json` | `easytier.example.json` | yes: the mode, the network secret and the console address with its token, both sealed |
| `config/overlay/access.json` | `access.example.json` | no: `added`, the ways in the person added to the Access page, in the order added ([../design/hub_components/network.md](../design/hub_components/network.md), "The list of the ways in") |
| `config/overlay/direct.json` | `direct.example.json` | no: Direct's `is_enabled`, `public_host` and `public_port` |
| `config/overlay/ddns.json` | `ddns.example.json` | yes: DDNS's `secret`, Cloudflare's API token, Aliyun's AccessKey Secret, DNSPod's SecretKey or Hurricane Electric's DDNS key, sealed, beside `is_enabled`, `provider`, `key_id`, `zone`, `subdomain`, `hostname`, `public_port`, `is_ipv4_enabled` and `is_ipv6_enabled` ([../design/hub_components/network.md](../design/hub_components/network.md), "DDNS") |
| `config/overlay/tailscale.json` | `tailscale.example.json` | yes: the Tailscale OAuth client's `client_secret_sealed`, beside `client_id` and `tag` ([../design/hub_components/network.md](../design/hub_components/network.md), "Tailscale") |
| `config/overlay/relay.json` | `relay.example.json` | no: the relay's `is_enabled`, `host`, `ssh_port`, `account`, `public_port`, and `key_id` or `login_id`, the id of the SSH key or of the login in the vault |
| `config/overlay/sakurafrp.json`, `config/overlay/openfrp.json`, `config/overlay/chmlfrp.json` | `sakurafrp.example.json`, `openfrp.example.json`, `chmlfrp.example.json` | yes: each frp vendor's `credential`, SakuraFrp's access key, OpenFrp's `Authorization` or ChmlFrp's refresh token, sealed, beside `is_enabled` and the picked tunnel's `tunnel_id`, `node_name`, `local_port`, `public_host` and `public_port` ([../design/hub_components/network.md](../design/hub_components/network.md), "SakuraFrp, OpenFrp and ChmlFrp") |
| `config/overlay/frps.json` | `frps.example.json` | yes: the own frp server's `token`, sealed, beside `is_enabled`, `host`, `server_port`, `public_port` and `is_tls_enabled` ([../design/hub_components/network.md](../design/hub_components/network.md), "The own frp server") |
| `config/overlay/cloudflare.json` | `cloudflare.example.json` | yes: Cloudflare Tunnel's API `token` and the `tunnel_token`, both sealed, beside `is_enabled`, `account_id`, `zone`, `zone_id`, `subdomain`, `tunnel_id`, `tunnel_name` and `record_id` ([../design/hub_components/network.md](../design/hub_components/network.md), "Cloudflare Tunnel") |
| `config/overlay/routes.json` | `routes.example.json` | no: each virtual network's `is_routes_accepted`, the switch **Try to accept this network's routes** ([../design/hub_components/network.md](../design/hub_components/network.md), "Two overlays at once") |
| `config/services/declared.json` | `declared.example.json` | no: `apps`, the apps declared on the Services page ([../design/protocol.md](../design/protocol.md), `/api/hub/service`) |
| `config/credentials/vault.json` | `vault.example.json` | yes — every sealed secret |
| `config/devices/packages/*` | — | no (build artifacts, just large) |

`.gitignore` ignores the real names, `config/transport/` and `config/devices/packages/` wholesale,
while keeping every `*.example.json` tracked.

The EasyTier engine's start line is a systemd drop-in,
`/etc/systemd/system/neutrino_hub_easytier.service.d/arguments.conf`, mode
0644, and names no secret: systemd shows every unit's start line to any local
user over D-Bus, as `ps` shows any process's arguments. In console mode the
console address with its token is the one line `ET_CONFIG_SERVER=<address>`
of `generated/easytier_console.env`, mode 0600 and readable by root alone,
which the drop-in names as its `EnvironmentFile=`; EasyTier 2.6.4 reads the
console address from that variable or from `--config-server` and from no
file of its own. On macOS and Windows no drop-in exists: the supervising
service reads the same file at each start of EasyTier and adds its variable
to the process's environment, and `services.json` holds the file's path
alone. Manual mode deletes the file. A 0.7.6 drop-in or start line that
named the token differs from the rendered one, so the first converge after
the upgrade, the package's `nhub apply` among them, writes it again without
the token.

The relay's start line is the drop-in
`/etc/systemd/system/neutrino_hub_relay.service.d/arguments.conf`, mode 0644.
It names the host, the ports, the account and the paths of the key file and
the known-hosts file under the state root, and no secret: the key file is
mode 0600 and readable by root alone.

## Credentials

The secrets the gateway uses on your behalf are managed in the panel's
**Credentials** tab, not by editing files.

**SSH keys** — pasted once, validated, and sealed in the vault as `ssh_key`
objects; the key type and fingerprint stay readable beside the ciphertext.
Devices and the relay reference a key by its id, `key_id`, so one key can
serve many devices and the material never sits in a device's config or in
`relay.json`. Deleting a device leaves its key in place; the tab warns before
deleting a key still in use, the relay's included.

**Logins** — one account each, a password with an optional username, sealed
as `login` objects. A device's SSH password and sudo password reference them
by id, and so does an available account's `login_id` on Windows; the tab warns before
deleting a login something still uses.

**Tokens** — one bare secret string each, sealed as `token` objects. AI
providers reference them by id, and so does each proxy node's `secret_id`;
the tab warns before deleting a token either still uses. Values never come
back out through the API.

**AI providers** — named API endpoints (Anthropic, OpenAI, Gemini, Vertex AI,
xAI, Meta, or a custom relay) and the levels they and the machines' engines
serve in, in `config/ai/providers.json` (gitignored; example committed),
managed on the AI page. A provider holds no key of its own: its `secret_id`
references a token from the Credentials page, and deleting the provider
leaves the token where it is.

**The vault** — every secret sits sealed in
`config/credentials/vault.json`, whose only readable member is the wrapped
data key: the records ride as one AES-256-GCM ciphertext, names and kinds
included, so the file says nothing about what it holds. The data key rides
wrapped under the master passphrase chosen at setup, and the working copy is
state at `/var/lib/neutrino/hub/vault.key` (mode 0600) — so `config/` holds no
unsealed secret, and a box without the state key is a locked vault that
refuses with `vault_locked`, listings included, until a restore supplies the
passphrase. `nhub vault rekey` wraps the data key under a new passphrase;
nothing sealed is re-encrypted.

## First-run flow

1. `sudo nhub setup` (see [docs/reference/nhub.md](../../../docs/reference/nhub.md)), or `nhub setup` in
   an administrator PowerShell on Windows. It prompts for the
   panel password, copies each missing `<name>.json` from its `.example.json`,
   renders everything and starts the panel.
2. Add the proxy nodes on the panel's Proxy page, which decodes `ss://` and
   `vless://` share links into `config/xray/nodes.json`.
3. After editing anything by hand, `sudo nhub apply`. This renders, runs
   `xray run -test` / `nft -c` / `dnsmasq --test`, and restarts the daemons.

## Day-to-day changes

Two equivalent paths, both driven by the same render pipeline:

- **Web panel** (normal path): a change in the UI writes `config/`, then renders
  and applies automatically.
- **Edit the JSON, then run** `sudo nhub apply`. Useful over
  SSH or for bulk edits.

Either way, once the file is written it is already the backup-worthy state.
Never hand-edit files under `/var/lib/neutrino/hub/generated/` — they are regenerated
and your edit will be lost.

## Backup and migrate

- The Settings tab exports one plain `.tar.gz`: a manifest naming what it is,
  a `SHA256SUMS` digest list, then the `config/` tree without
  `config/clients/web_shares.json`. Safe to store as it
  stands: the vault's data key travels only wrapped under the master
  passphrase, and the hub's static key and the DTLS certificate's key only
  as `config/transport/static_key.sealed` and
  `config/transport/dtls_key.pem.sealed`, sealed under that data key, and
  each Wi-Fi passphrase only sealed in `config/router/connections.json`; the
  export is refused `vault_locked` while the vault is locked.
- Restore uploads it on the Settings tab and always asks for the vault
  passphrase: everything is verified in memory — manifest, every digest, the
  wrapped key opening — before a byte lands, and the unwrapped data key is
  written to `/var/lib/neutrino/hub/vault.key` last. The static key and the
  DTLS certificate's key are unsealed into `config/transport/static_key`
  and `config/transport/dtls_key.pem`, owned by the transport's account,
  and the transport reads them again, so the restored hub answers every
  binding the backup holds.
- A restore leaves the hub with no App share. It removes
  `config/clients/web_shares.json` once the archive is unpacked, a copy in
  the archive included, and ends each share the box stored as a revoke ends
  it ([../design/protocol.md](../design/protocol.md), "App shares").

## Field reference

Each `*.example.json` is annotated field-by-field. The load-bearing ones:

- **`nodes.json`** — `nodes[]` (each with `id`, `name`, `address`,
  `is_enabled`, `protocol`, `secret_id` — the vault `token` holding the node's
  password or uuid — and a `shadowsocks` or `vless` block) plus `balancer`
  (`probe_url`, `reference_url`, `probe_interval_s`). Every node whose
  reference resolves is rendered, switched on or off, so the hub measures all
  of them; `is_enabled` states which ones the hub may pick as the exit. A node
  whose reference does not resolve is dropped from the rendered config.
- **`routing.json`** — `is_geoip_split_enabled` (default `true`: CN domains/IPs
  go direct, everything else through the proxy), `is_local_proxy_enabled`
  (the gateway's own traffic through the proxy, default `false`; setup given
  exit nodes turns it on in `server` mode unless its answers say `is_local:
  false`), and the
  proxy's two resolver lists, `remote_dns` and `direct_dns`, each a list of
  `{address, port}` asked in order. An empty `direct_dns` follows the
  network's resolvers ([../design/hub_components/proxy.md](../design/hub_components/proxy.md),
  "Where names resolve").
- **`connections.json`** — `connections[]`, one per wireless network the box
  knows: `ssid`, `key_mgmt` (`WPA-PSK` | `SAE` | `NONE`), `psk_sealed` (the
  passphrase or the 64-character key derived from it, sealed under the vault's
  data key and bound to the network's SSID), `priority` (higher wins between
  two in range), `is_hidden`, and `source`. An empty `psk_sealed` on a known
  network that is not open means its key was held somewhere that could not be
  read; the panel asks for it once. A `psk` an earlier version kept in the
  clear is read as it is, and the panel seals it at its next start.
- **`network.json`** — `mode` first, one of `router`, `one_arm_router`,
  `side_gateway` or `server`: it says what the whole machine is, and whether
  the hub addresses its interfaces at all. Then one entry per interface with a
  `role`: `wan` (uplink, DHCP or static, optional cloned MAC for
  MAC-registration networks; a static uplink lists its resolvers in `dns`,
  `[{address, port}]`, and with none listed the built-in fallbacks answer), `lan` (served network with its address and DHCP
  range — set `upstream_gateway` to an existing network's router to run as a
  side gateway, where that router is the box's way out over the same wire),
  `split` (an 802.1Q trunk), or `disabled`. Each also carries
  `is_ipv4_exposed` and `is_ipv6_exposed`: whether the hub's own ports answer
  the senders inside its IPv4 segment and inside its IPv6 segment. A row
  stored with the earlier `is_exposed` reads as both set to its value. A VLAN is a further interface
  entry named `<trunk>.<id>` with a `vlan: {parent, id}` block and a role of
  its own; the trunk's untagged traffic is the `<trunk>.main` entry
  (`id: null`), created with the split and configured like any other interface.
  Top-level `static_leases` lists the devices that always get one address,
  each `{mac_address, address, name}`: the address lies in a network that
  assigns addresses, and `name` is optional and resolves on the served
  networks.
  Global switches: `uplink_policy` (`failover`/`balance`) and
  `is_inter_lan_allowed` (off fences the served networks from each other; every
  network still reaches the internet and the overlay).
  Top-level `overlays` holds one row per overlay engine,
  `{provider, is_enabled, is_exposed}`, `provider` being `netbird` or
  `easytier`; every row with `is_enabled` runs, and any set of them, none
  included, is allowed. A row without `is_enabled`, the 0.4.0 shape where the
  list named the one engine the box ran, reads as enabled, so an upgraded box
  runs that engine and no other; the next write stores `is_enabled` on every
  row. A file with no `overlays` at all reads as one enabled, exposed NetBird
  row.
- **`access.json`**, in `config/overlay/`: `added`, the keys of the ways in
  the person added, in the order added; a key the hub does not run is
  dropped, and a missing file reads as the list derived from the ways in that
  are on or have settings stored
  ([../design/hub_components/network.md](../design/hub_components/network.md), "The list of the ways in").
- **`direct.json`**, in `config/overlay/`: `is_enabled`, `public_host` (empty
  for none) and `public_port` (default 8443); a missing file reads as Direct
  off ([../design/hub_components/network.md](../design/hub_components/network.md), "Direct").
- **`ddns.json`**, in `config/overlay/`: `is_enabled`, `provider`
  (`cloudflare`, `aliyun`, `dnspod` or `he`), `key_id`, `secret` (sealed),
  `zone`, `subdomain` (`@` for the domain itself), `hostname` (Hurricane
  Electric's full name), `public_port` (default 8443),
  `is_ipv4_enabled` (default true) and `is_ipv6_enabled` (default false); a
  missing file reads as DDNS off and not configured
  ([../design/hub_components/network.md](../design/hub_components/network.md), "DDNS").
- **`tailscale.json`**, in `config/overlay/`: `client_id`,
  `client_secret_sealed` and `tag` (`tag:<name>`); whether Tailscale runs is
  its row in `router/network.json`, and a missing file reads as no OAuth
  client ([../design/hub_components/network.md](../design/hub_components/network.md), "Tailscale").
- **`relay.json`**, in `config/overlay/`: `is_enabled`, `host`, `ssh_port`
  (default 22), `account`, `key_id`, `login_id` and `public_port` (default
  8443). At most one of `key_id` and `login_id` is set, the relay's
  credential kind. The relay is configured when `host`, `account` and one of
  the two are set; a missing file reads as a relay that is off and not
  configured
  ([../design/hub_components/network.md](../design/hub_components/network.md), "The relay,
  the third way in").
- **`clients.json`**, in `config/clients/`: `default_permission` and each
  client's `permission`, null while it follows the default, each
  `{kinds, devices, entries}`: `kinds` the kinds that are on, `devices` a
  list of device ids per kind, and `entries` a map from a row's id to
  `true` or `false`, the fine mode's exceptions to the kinds; `devices` and
  `entries` are written only when they name something
  ([../design/protocol.md](../design/protocol.md), `/api/hub/client`).
- **`web_shares.json`**, in `config/clients/`: `shares`, each `{id, name,
  app_id, entry_id, created_at, expires_at, ticket_sha256, ufrag,
  pwd_sealed, guest}`, `expires_at` null for a share that lasts until it is
  revoked and `guest` present for an app shared with a guest account; a
  share past its `expires_at` is removed by the hub, so the file holds the
  live shares alone; a backup leaves the file out, and a restore removes it
  ([../design/protocol.md](../design/protocol.md), "App shares").
- **`identity.json`** — the hub's own `id` (a uuid generated at setup) and
  `name` (the hostname until the Settings page changes it); the `welcome`
  frame carries both, and `nhub reset all` deletes the file.
- **`settings.json`** — panel port (`listen_port`, HTTP), panel HTTPS port
  (`https_listen_port`, default 443, served whether HTTPS is on or off),
  agent port, password hash, session TTL, and `is_https_enabled`, false
  until the Settings page or setup turns it on; while it is on the HTTP port
  redirects to the HTTPS port. The session secret is state at `/var/lib/neutrino/hub/session.secret`,
  generated by the panel when missing. The HTTP port is also state at
  `/run/neutrino/hub/panel_port`, mode 0644, written at setup, at a change on
  the Settings page and at each start of the panel. The application entry
  `Neutrino Hub` reads it there as the person who opened it
  ([../design/general/files.md](../design/general/files.md), "/run/neutrino: what is true
  until the next boot").
  The agent package the panel installs over SSH rides inside the hub
  package; drop a ``.deb``/``.rpm`` into ``config/devices/packages/`` to pin
  a different build.
