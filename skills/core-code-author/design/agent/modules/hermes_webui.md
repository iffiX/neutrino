# The Hermes WebUI module

The `hermes_webui` module runs Hermes WebUI (MIT), a web page for Hermes
Agent, Nous Research's AI agent (MIT), as two containers on the Containers
module. One container runs the agent's gateway, and the other runs the webui,
which imports the agent's Python code from a volume the two share. The
module's software is container images, installed by the `container` method
([module_install.md](../module_install.md), "From container images").

`agent/neutrino_agent/modules/hermes_webui/` holds `config.py`,
`constants.py` and `hooks.py`: the forwarder's login, the gateway keys and the
health read, which the `container` runner calls. The configuration is
`{secret, password, cookie_name, local_name, model, context_lengths}`: the
token secret, the webui's password, the name of the webui's login cookie
("The page"), the app's local name, which the forwarder checks the `Host`
against ([../module_template.md](../module_template.md), "The run"), the
default model, empty while the gateway serves none, and each served name's
context length ("The gateway"). The hub
generates the secret and the password the first time the module is
installed, and seals both in
`config/devices/<id>/hermes_webui.json`, beside the module's gateway key. The
module runs wherever Containers runs ([containers.md](containers.md)).

## The two images

| Image | Version | Index digest | Sources |
| --- | --- | --- | --- |
| webui | 0.52.492 | `sha256:e507cafa7b112de9abd58348423ded28a8182539e6ebb5f95be603f20aff52e6` | `ghcr.io/nesquena/hermes-webui`, `ghcr.nju.edu.cn/nesquena/hermes-webui`, `ghcr.m.daocloud.io/nesquena/hermes-webui` |
| agent | v2026.9.24 | `sha256:fca358f12efd65bfaaca05884166f15c0e2788375ca30d77061ac1ebc96452b7` | `docker.io/nousresearch/hermes-agent`, which Podman reaches through the docker.io mirrors the Containers module names |

Each index covers amd64 and arm64. The manifest's four `container` entries,
`linux`, `windows-amd64`, `darwin-arm64` and `darwin-amd64`, name the same two
artifacts.

| Rule | Reason |
| --- | --- |
| The two images are one tested pair. The module's version is the webui's, `0.52.492`, and the agent image is pinned beside it by its digest. | The webui imports the agent's code at its first start. The `exp-0.52.555` webui with the agent of its day stopped there with uv's `No solution found when resolving dependencies`. |
| The module's `container` entries name no `releases`, so the tested pair is the one version a machine can install. `GET /api/agent/module/version` returns `is_locked: true`, and `version/set` rejects the module with `version_locked {module}`. | The webui publishes prereleases every day, and neither publisher states which webui runs with which agent. A new pair reaches the machines in a hub release, after it is tested. |

## The containers

Both containers join the network `neutrino_hermes_webui` and have the label
`neutrino.module=hermes_webui`, as every hub container does
([containers.md](containers.md), "Hub containers").

| Container | Image | Command | Ports |
| --- | --- | --- | --- |
| `neutrino_hermes_webui_agent` | agent | `gateway run` | none |
| `neutrino_hermes_webui` | webui | the image's own | the webui's 8787, published on `127.0.0.1` at a port the agent picks ("The page") |

| Volume | Holds | In the agent container | In the webui container |
| --- | --- | --- | --- |
| `neutrino_hermes_webui_home` | data: `config.yaml`, sessions, memory, skills, and the webui's state under `webui/` | `/opt/data` | `/home/hermeswebui/.hermes` |
| `neutrino_hermes_webui_workspace` | data: the files the person works on in the page | none | `/workspace` |
| `neutrino_hermes_webui_agent` | cache: the agent image's `/opt/hermes`, which Podman copies into the volume at its first mount | `/opt/hermes` | `/home/hermeswebui/.hermes/hermes-agent`, read-only |
| `neutrino_hermes_webui_app` | cache: the webui's virtual environment, built at its first start | none | `/app` |

| Variable | Container | Value |
| --- | --- | --- |
| `HERMES_UID`, `HERMES_GID` | agent | `1024` |
| `WANTED_UID`, `WANTED_GID` | webui | `1024` |
| `HERMES_WEBUI_STATE_DIR` | webui | `/home/hermeswebui/.hermes/webui` |
| `HERMES_WEBUI_PASSWORD` | webui | the module's password |
| `HERMES_WEBUI_COOKIE_NAME` | webui | `hermes_session_` and the first 12 characters of the device id ("The page") |
| `NEUTRINO_GATEWAY_URL`, `NEUTRINO_GATEWAY_KEY` | both | the gateway's address and the module's key ("The gateway") |
| `PIP_INDEX_URL`, `UV_DEFAULT_INDEX`, `UV_INDEX_URL` | both | the fastest source of the `pypi` source set ("The first start") |

The webui image sets `HERMES_WEBUI_HOST=0.0.0.0` and `HERMES_WEBUI_PORT=8787`
itself, and the module leaves both as the image sets them. Each container's
environment is in its root-only environment file, never in its unit or on a
command line ([containers.md](containers.md), "Linux").

| Rule | Reason |
| --- | --- |
| Both containers start as root and step down to uid and gid 1024, the number each image's own variables give its user. | Both write `home`, so the volume needs one owner. Each image renames its user to the number it is given and exits on a `--user` of another. |
| The webui's unit names the agent container's unit in `Requires=` and `After=`, through the hub container's `after`. | Podman fills `agent` from the agent image at the volume's first mount. A webui that mounts the empty volume first finds no agent code to install. |
| A version change comes with a hub release whose manifest names a new tested pair, and reaches each machine at its next apply. The agent stops both containers, removes `agent` and `app` and makes them again, and keeps `home` and `workspace`. | Podman copies an image's files into a new volume alone, so a kept `agent` holds the old agent, and `app` holds a virtual environment built against it. |
| The module reads `running` while both containers run and the webui's `/health` returns 200 at its published port. | Neither image declares a health check. `/health` returns 200 with no login, and only after the webui's first start has ended. |
| The module's journal is the two containers' journals, the agent container's first. | Each container's journal is read as Containers reads any container's journal. |
| An uninstall removes both containers and the network; the four volumes, `home` and `workspace` among them, are its `data_paths` and go where the Uninstall dialog checks them. | The software goes whole, and its data is in its volumes ([../module_install.md](../module_install.md), "From container images"). |

The agent container starts first, and the webui starts after it. The agent
writes the gateway keys while the webui's first start runs, and the module's
entry appears only after both ("The first start").

## The page

The page is the `web` entry of the app `hermes_webui_<device id>`, titled
`Hermes WebUI`, the entry's id `hermes_webui_<device id>_web`, with
`is_token_required: true` and `description_code` `hermes_webui_module`. The entry exists while the module reads `running`.

| Rule | Reason |
| --- | --- |
| The agent's forwarder listens on `127.0.0.1` at a port the agent takes from 8787 up at the first apply and keeps in the module's record, where the agent's end of a `connect` stream reaches it, and reports it as `port`. | The page's port is the agent's, as a program run as an account has its forwarder at a port the agent takes ([../module_template.md](../module_template.md), "The run"). |
| The webui's 8787 is published on `127.0.0.1` at a free loopback port the agent picks at the first apply. The agent keeps it in the module's record, root-only under the state root, and writes it into the container's unit. It picks the port from 15000 up. A render picks again when the system refuses the kept port, as Windows does for a port it reserved at boot. A module whose page is silent behind running containers at such a port plans `render` before `start`, with no press. | The forwarder holds its own port. A port picked one time keeps the container's unit the same across applies. Every system's dynamic ports, the range Windows reserves from at boot, start above 15000. |
| The published port is in no entry, and the `connect` stream does not serve it. | Every request from a client reaches the webui through the forwarder's check. |
| The webui's own password stays set. | A program on the machine that finds the published port still meets the webui's login. On macOS every container in the Podman machine reaches the Mac's loopback. |

The forwarder turns the hub's token into the webui's own login:

| A request | The forwarder |
| --- | --- |
| holds `?tkn=<token>` that verifies | sends `POST /api/auth/login` to the webui with the JSON body `{"password": <password>}`, sets the login cookie the webui returns on the browser, and redirects to `/` |
| holds `?tkn=<token>` that does not verify, has expired or was spent | 401 |
| holds the login cookie | passed on unchanged, `Host` and `Origin` as the browser sent them, and the webui checks the cookie |
| asks for `/api/auth/login`, whatever else it holds | 401; the browser's login request never reaches the webui |
| holds neither | 401 |

| Rule | Reason |
| --- | --- |
| The forwarder passes `Host` unchanged. | The webui rejects a browser's POST whose `Origin` differs from its `Host` with 403. In the lab a forwarder that rewrote `Host` got 403. |
| The login is the forwarder's own request to the published port, with the password as JSON and no `Origin`. | The webui rejects a form post with 400, and accepts a POST with no `Origin`, as a program sends it. The browser holds the cookie and never the password. |
| The cookie is the webui's, HttpOnly and SameSite=Lax, and lasts 30 days. | The webui checks it on every request, and the forwarder keeps no login state of its own. |
| The login cookie is named `hermes_session_` and the first 12 characters of the device id: the hub sets the name in the webui's `HERMES_WEBUI_COOKIE_NAME` and sends it as `cookie_name`, and the forwarder reads and sets that name. | A browser keeps a cookie per host, not per port. Two Hermes WebUI pages of two machines, open at two local ports of one client, keep both logins only under two names: under the webui's default, `hermes_session`, the second login replaces the first one's cookie. |
| The token is the one every page behind a forwarder takes, made from the module's secret, verified on the device and spent once ([module_template.md](../module_template.md), "The run"). | The hub generates a token on each `service` ask, and the device checks it with no call to the hub. |

The module runs one instance per machine, for one person. Its sessions,
memory, workspace and gateway key are the same for everyone who signs in, so
no instance runs per account. The webui's share links, `/share/<id>`, open
with no login of the webui's own. The forwarder returns 401 to a request with
neither a token nor the cookie, so a share link opens only in a browser that
signed in through the page, from a client the hub allows this entry or
from an App share of it ([../../protocol.md](../../protocol.md), "Web
shares").

## The gateway

The agent points Hermes at the hub's AI gateway by writing six keys into
`config.yaml` in `home`:

| Key | Value |
| --- | --- |
| `model.provider` | `custom` |
| `model.base_url` | `NEUTRINO_GATEWAY_URL` with `/v1` after it: `http://host.containers.internal:8317/v1` on a managed machine, and the gateway's `listen_port` in place of 8317 on the hub's own machine |
| `model.key_env` | `NEUTRINO_GATEWAY_KEY` |
| `model.api_key` | `${NEUTRINO_GATEWAY_KEY}`: the variable's name in the reference form Hermes expands, and never the key |
| `model.default` | the configuration's `model`: the default model, the one every AI tool defaults to ([../../hub_components/ai.md](../../hub_components/ai.md), "The default model") |
| `model_overrides.custom` | `{<name>: {context_window: <tokens>}}` for every name of the configuration's `context_lengths`, `{<name>: <tokens>}`: each served name's one number ([../../hub_components/ai.md](../../hub_components/ai.md), "Each model's context length") |

| Rule | Reason |
| --- | --- |
| The agent writes each key with `podman exec -u hermes -e HERMES_HOME=/opt/data neutrino_hermes_webui_agent hermes config set <key> <value>`. | Hermes reads a custom endpoint from `config.yaml` alone; `OPENAI_BASE_URL` picks no custom endpoint. `hermes config set` keeps every other line of the person's file. |
| The first four keys are written after the install, when `config.yaml` exists in `home`, and again whenever the base URL differs from the one the module's record holds. | The agent image writes `config.yaml` at its first start, about 5 seconds in. The base URL changes with the gateway's `listen_port` on the hub's own machine. |
| `model.default` is written once the other four keys hold the current base URL, and again whenever the configuration's `model` differs from the one the module's record holds; the record keeps the model written. While the configuration holds no model, nothing is written and the record keeps the last one. | A new chat opens on `model.default`, and the agent image's own, `anthropic/claude-opus-4.6`, is a model the gateway does not serve. The default model is the one every AI tool of the hub defaults to. |
| `model_overrides.custom` is written once the first four keys hold the current base URL, and again whenever the configuration's `context_lengths` differ from the ones the module's record holds; the record keeps the lengths written. The agent writes the whole section as one JSON value, `hermes config set model_overrides.custom '<json>'`, and an entry a person wrote under `custom` is replaced. While the configuration holds no length, nothing is written. | Hermes takes a model's window from `model_overrides.<provider>.<model>.context_window` before any probe, and `custom` is the gateway's provider in this `config.yaml`. `hermes config set` parses a value that reads as a JSON mapping into one, and one value spares the dots of names such as `gpt-6.2-astra`, which a dotted key splits. Hermes reads the section from the file at each lookup, with no restart. |
| Each name's window in `model_overrides.custom` is its real one, under 64000 too, and Hermes refuses a model whose window is under 64000. | Hermes v2026.9.24 refuses such a model with "has a context window of 12,345 tokens, which is below the minimum 64,000 required by Hermes Agent ... Your message was not sent." (`MINIMUM_CONTEXT_LENGTH`, lab of 2026-11-23). Without the window Hermes assumes 131072 or 256000 and sends the request, and Ollama cuts a prompt longer than its window with no error. The refusal names the reason, and the cut prompt gives a wrong answer with no sign. |
| A default the person saves in the page's settings stays until the hub's default model changes, and a model the person picks in a chat stays that chat's. | The webui saves its settings' default into `model.default` with `POST /api/default-model`, keeps a chat's pick in that chat with `POST /api/session/update`, and reads `config.yaml` again whenever the file changes. In the lab a `model.default` the agent wrote reached the next new chat with no restart. |
| `model.api_key` names the variable beside `model.key_env`. | The webui lists a bare `custom` provider's models from the gateway's `/v1/models` with `model.api_key` alone. In the lab, with `model.key_env` alone, the page listed only the image's own `model.default`, which the gateway does not serve, and a chat ended `unknown provider for model`; with both, it listed the gateway's models and a chat reached the provider. |
| The key is in the containers' environment alone, and `config.yaml` names only its variable. | The hub rewrites the environment at every apply, so a new or voided key reaches Hermes with no edit of the person's file. |
| At each start of the module while `is_gateway_used` is true and `model.base_url` holds the record's base URL, the agent reads `model.api_key`, with `env -u NEUTRINO_GATEWAY_KEY` ahead of `hermes`, and writes the variable's name back when it holds anything else. | A default saved in the page's settings writes the key itself into `model.api_key` (lab of 2026-11-24), and `hermes config get --raw` prints a `${VAR}` reference expanded while the variable is set. |
| The webui container is the one that calls the gateway, with the key from its own environment. | The webui runs the agent's code in its own process: in the lab a stand-in gateway saw every chat request come from the webui's address. |
| While the configuration's `is_gateway_used` is false, the hub composes neither variable into the two containers ([../accounts.md](../accounts.md), "The AI tools and what follows them"). At the module's start, while the record holds a base URL, the agent reads each of the six keys with `hermes config get <key> --raw` and unsets each that still holds the value the record says the agent wrote, with `hermes config unset <key>`, `model_overrides.custom` whole. An exit of "Config key not set" counts as done. The record's base URL, model and lengths are then cleared. | `hermes config unset` deletes a nested key and drops the parent blocks left empty, and Hermes then falls back to its own empty `model`. `config.yaml` is Hermes's own file, written by its image at the first start, so there is no copy of the person's to put back. |
| A default the person saved in the page, one that differs from the record's model, stays, and so do a chat's own model, a provider the person set and every other key. | The agent takes out only what it wrote, and a key the person changed is the person's. |
| With `is_gateway_used` true again, the agent writes every key as after the install. | The record then holds no base URL, so the base URL differs from it. |
| For a few seconds between the containers' restart and the unset, `config.yaml` names `${NEUTRINO_GATEWAY_KEY}` while the variable is unset, and a chat sent then fails. | The containers start with their new environment before the module's start reaches Hermes's CLI. |

The containers reach the gateway at `host.containers.internal` through the
agent's relays ([../../agent.md](../../agent.md), "The listeners a container
reaches"). The gateway accepts the module's key while its row on the
default account is on ([containers.md](containers.md), "Reaching the machine").

## The first start

The webui's first start runs `uv pip install` into `app` for about 100 Python
packages, the agent's dependencies among them. uv reads its index from
`UV_DEFAULT_INDEX`, and an older uv from `UV_INDEX_URL`; pip reads
`PIP_INDEX_URL`.

| Rule | Reason |
| --- | --- |
| The module's `container` entries list one source set, `source_sets: ["pypi"]`. Before the agent writes a container's environment file, it probes the set and writes each of the set's three variables, with the fastest index, into the container's environment ([module_install.md](../module_install.md), "Source sets"). | The index is the one download of the first start, and which index is fastest depends on the machine's own network. |
| The `pypi` set holds PyPI and its mirrors at Tsinghua, Aliyun and Tencent, the publisher's first. | Each serves the same packages under the same hashes, and every module that fetches Python packages chooses from the same list. |
| From the install, and after a version change, the module reads `installing` until `config.yaml` holds the first four keys with the current base URL and `/health` first returns 200; while `is_gateway_used` is false, until `/health` first returns 200 alone. The module's task checks every 30 seconds in its step `first_start` meanwhile ([agent.md](../../agent.md), "The steps"). | The first start took 30 seconds on the lab machine with pypi.org, and a slow index takes minutes. The entry appears when the page can serve a chat. |
| Once `/health` first returns 200 after the install or a version change, the agent signs in as the forwarder does and saves the webui's own setting `check_for_updates: false` with `POST /api/settings` in the step `update_check`, planned at each start of the module while the module's record does not hold it saved. A failed save is a line in the agent's log, and the module's state does not wait on it. | The webui's update check asks GitHub for its tags and shows a banner that tells the person to `docker pull` a new image and recreate the container, while the module's version comes with a hub release. The webui reads the setting from its `settings.json` in `home` alone. |
| The manifest's `memory_mib` is 1024 ([containers.md](containers.md), "Memory for the container modules"). | In the lab on Ubuntu 22.04 the first start's own memory peaked at 410 MiB, 254 in the agent container and 156 in the webui's, and settled at 326 MiB. The page cache of the two containers peaked at 1.9 GiB beside it, mostly files copied into the volumes. 1024 leaves room for the imported code in the cache and for the agent's tools. |
| The two images take about 3.2 GB, and the two caches about 2.4 GB, on the disk of Podman's storage. | The agent image is 2.8 GB, and `agent` and `app` hold copies of its code and of the packages built for the webui. |
