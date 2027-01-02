# The Ollama module

The `ollama` module runs Ollama, the server its publisher builds (MIT), one
instance per machine, on Linux, macOS and Windows. It runs language models
on the machine and serves them on Ollama's HTTP API on the machine's
loopback. One applier per system sits behind one runner in
`agent/neutrino_agent/modules/ollama/`, and the layout, the environment, the
port and the model list are the same on every system.

| | Linux | macOS | Windows |
| --- | --- | --- | --- |
| Program | `ollama/bin/ollama` under the module's directory, its libraries in `ollama/lib/ollama/` beside it, where Ollama looks for them | `ollama/ollama` under the module's directory, its libraries beside it | `ollama\ollama.exe` under the module's directory, its libraries in `ollama\lib\ollama\` |
| Data: the models, Ollama's key | `ollama_data/` under the state root, owned by the account, mode 700 | `ollama_data/` under the state root, owned by the account, mode 700 | `ollama_data\` under the state root, the account's to change by inheritance beside SYSTEM and the administrators, its access list set on its handle |
| Runs as | the system account `neutrino_ollama` the module makes with `useradd --system`, the comment `neutrino ollama`, no login shell and the data directory as its home, in the groups `render` and `video` where the machine has them | the hidden account `neutrino_ollama`, made with `sysadminctl` the way Gitea makes its account, with the full name `Neutrino Ollama`, the shell `/usr/bin/false` and the data directory as its home | the hidden local account `neutrino_ollama` the module makes, with the full name `Neutrino Ollama` ([../module_template.md](../module_template.md), "A service's own account on Windows") |
| Service | `neutrino_ollama.service`, disabled at **Stop** and enabled at **Start** | the LaunchDaemon `com.neutrino.ollama` with `UserName`, its output in `/Library/Logs/Neutrino/agent/ollama.log`, disabled with `launchctl disable` at **Stop** and enabled at **Start** | the scheduled task `neutrino_ollama` under the account's login, started at boot and again a minute after it stops, with no time limit, at the normal priority; disabled at **Stop** and enabled at **Start**; its output in `ollama_data\ollama.log` |
| Listens on | `127.0.0.1` alone, at the first free port from 11434 up | the same | the same |

In every list of modules Ollama comes after Gitea, and the catalog lists it
under `code`, after OpenCode ([../../ui_behavior.md](../../ui/ui_behavior.md),
"The machine page").

**The environment is the module's.** The service starts `ollama serve` with
`OLLAMA_HOST=127.0.0.1:<port>`, `OLLAMA_MODELS` the `models` folder of the
data directory and `OLLAMA_NO_CLOUD=1`, and on Linux and macOS `HOME` the
data directory, where Ollama keeps its own key in `.ollama`. Beside these it
carries the variables of the hub's settings ("The settings are the hub's").

| Rule | Reason |
| --- | --- |
| The server listens on `127.0.0.1` alone, and the module opens no port in any firewall. | Ollama's API has no login: anything that reaches the port can chat, pull and delete models. |
| The port is the first free one from 11434 up at the first `configure`, kept in the module's record `ollama.json`, which root alone reads. An install with no record keeps 11434. It is picked again only when another program holds it while the server is stopped. | 11434 is the port every tool and `ollama launch` use with no setting, and another engine or program can hold it. |
| `OLLAMA_NO_CLOUD=1` turns off Ollama's cloud models. | The hub's AI gateway already serves cloud models; this module is for the models on the machine. |
| The models are in the module's own data directory, never in an account's home. | One server serves every account, and the models are the module's data. |
| On Windows the server runs as a scheduled task under the login of the module's own account, through the agent's PowerShell host, as `cmd.exe` running a script under the module's directory that sets the environment, with its output appended to the log. A **Stop** ends the task and every process of the module's program it started. | `ollama.exe` is no Windows service program, and the service control manager ends a program that does not answer it. A server that runs as SYSTEM turns any file write a request can cause into one of SYSTEM's, and the port has no login. Task Scheduler sets no environment of its own. |
| On Windows the `account` step gives the data directory to the account where its own entries do not name it: its access list is set whole on its handle, and what it holds takes the account's entry by inheritance. The task is registered again under the account at the next `configure`. | An earlier build ran the server as SYSTEM and kept the data directory to SYSTEM and the administrators. |
| On Windows the account lists the state root and the agent's folder above it, an entry for the account on each, inherited by nothing, which the uninstall takes off before it removes the account. | Ollama resolves the path of each model's manifest through every folder above it, listing each one for the folder's name. In the lab, without the entries, Ollama read every manifest as "Access is denied" and listed no model; with them it listed and ran the model. The Users group passes through those two folders and lists neither. |
| On Linux the module's unit carries `OOMPolicy=continue`: when the kernel ends one of Ollama's runners for memory, only that runner's model leaves memory, and the server goes on serving the others. A person's unit keeps its own policy, since its drop-in holds the settings' variables alone. | systemd's default for a service, `OOMPolicy=stop`, stops the whole unit when the kernel ends any process of it. In the lab, with 4 GiB of memory, a model too large for it at 65536 tokens had its runner ended three times out of three, and twice systemd stopped the server for it and started it again 3 seconds later with no model in memory, cutting every request in flight. The agent's own unit carries the same policy. |
| A `configure` that runs the server waits until `GET /api/version` answers on its port, at most 60 seconds, and otherwise fails `apply_failed {detail}`, the detail naming the port and the last line of the server's output. | In the lab a restart answered in 0.11 seconds; a server that does not answer in a minute has failed. |

**The settings are the hub's.** The module's configuration is
`{keep_alive, context_length, answers, gpus}`. The hub keeps it in
`config/devices/<id>/ollama.json` and sends it as the module's `config` in
the state ([../../protocol.md](../../protocol.md), "The modules section, one
entry per module"), and the service starts with its variables:

| Setting | Values | Variables |
| --- | --- | --- |
| `keep_alive`, how long a model a request loaded stays in memory after its last request | `5m`, `30m`, `1h`, `4h`, or `-1` for never; `30m` while the file names none | `OLLAMA_KEEP_ALIVE` |
| `context_length`, the most tokens one request to a loaded model holds: the prompt, the conversation and the answer | a whole number from 4096 to 262144; `65536` while the file names none | `OLLAMA_CONTEXT_LENGTH` |
| `answers`, how many requests a loaded model answers at once | 1, 2 or 4; 1 while the file names none | `OLLAMA_NUM_PARALLEL` for 2 and 4; none for 1 |
| `gpus`, the GPUs the server uses | absent for every GPU; otherwise the machine's GPUs in the order its last report lists them (`machine.metrics.gpus`), each `{vendor, is_used}` | `CUDA_VISIBLE_DEVICES` for the NVIDIA cards, with `CUDA_DEVICE_ORDER=PCI_BUS_ID`; `ROCR_VISIBLE_DEVICES` for the AMD cards; `GGML_VK_VISIBLE_DEVICES` for every card that is neither NVIDIA's nor Apple's, which Vulkan serves. Each names the places, counted from 0 among the cards of its group, of the cards used, `-1` when none of its group is, and is set only while a card of its group is not used |

| Rule | Reason |
| --- | --- |
| A changed setting changes the unit, the LaunchDaemon or the task, and the `configure` restarts the server that runs. Models in memory leave it, and the kept ones are loaded again ("The model list is the hub's, through a forward of its own"). | Ollama reads its environment once, at its start. |
| `keep_alive` is `30m` by default, not Ollama's own 5 minutes. | A model of several gigabytes takes longer to load again than a pause in a conversation lasts; half an hour keeps it through a session of work. |
| `context_length` is 65536 by default, not Ollama's own length, which is 4096 on a machine with less than 24 GB of GPU memory or none, 32768 from 24 GB and 262144 from 48 GB. | A coding tool sends a long system prompt with every request: OpenCode's first request alone is about 7300 tokens. Ollama answers a request longer than the context in one of two ways. A model whose chat template llama.cpp renders gets the request rejected, `request (7348 tokens) exceeds the available context size (4096 tokens)`, after which OpenCode sent 24 requests in 15 seconds. A model whose template Ollama renders, as `qwen2.5:0.5b` and its `hf.co` GGUF were in the lab, gets the prompt cut to half the context, its first tokens and its end kept, with `truncating input prompt` in the log: in the lab a 7927-token request reached `qwen2.5:0.5b` as 2050 tokens and answered 200. The gateway reaches Ollama through its OpenAI-compatible API, which carries no context length per request, so the server's length is the one every tool gets. 65536 holds such a prompt and a long session of work beside it. |
| `context_length` is a whole number from 4096 to 262144. The hub rejects any other with `ollama_context_length_invalid {context_length, min, max}`, the agent with `config_invalid {field}`. | The two ends are the shortest and the longest length Ollama's own app offers, and the lengths Ollama's server picks by itself for the least and the most GPU memory. Below 4096 no coding tool's prompt fits, and the memory saved is small: `qwen2.5:0.5b` keeps 48 MiB of cache at 4096. Above 262144 a number changes only a model trained for more, whose cache there outgrows any machine: Qwen3-Coder 30B's is 24 GiB at 262144. Ollama itself takes any whole number, raises one below 4 to 4 and a vision model's to 2048, and starts with its own length when the variable is not a number. |
| `answers` is 1 by default, and 1 sets no variable. | Ollama answers one request at a time while `OLLAMA_NUM_PARALLEL` names no number. Each further answer takes the memory of one more conversation, which a person chooses. A stored file that names no `answers` gives the same unit, LaunchDaemon or script, byte for byte, as one that names 1, so an update alone restarts no server. |
| `answers` is 1, 2 or 4. The hub refuses any other `body_invalid`, as it does a `keep_alive` outside its choices, and the agent `config_invalid {field}`. | The panel offers the three in a picker, and each takes twice the cache of the one before. |
| Each of the requests answered at once has the whole `context_length`, and `GET /api/ps` names that length, whatever `answers` is. A request beyond them waits until one ends. A model that answers no chat, such as one for embeddings, takes one request at a time. | Ollama starts llama.cpp's server with `-np` `answers` and `-c` `answers` times the length, which that server divides evenly (`llm/llama_server.go` and `server/sched.go` of 0.40.21). In the lab, `qwen2.5:0.5b` at 8192 got two prompts of 6017 tokens at once: under 1 the second answer began after the first ended; under 2 both were written at the same time, each from all 6017 tokens. |
| A model trained for fewer tokens than `context_length` loads at its own length, and `GET /api/ps` names the length each loaded model holds as `context_length`. | Ollama lowers the length to the one the model's file names and logs `requested context size too large for model`. In the lab, under 65536, `qwen2.5:0.5b`, trained for 32768, loaded at 32768, and `llama3.2:1b`, trained for 131072, at 65536. |
| One length holds for every model of the machine, and a loaded model's memory grows with the length it loads at. Its cache takes 2 × its layers × its key-value heads × the head's size × 2 bytes per token, for `context_length` × `answers` tokens, and its working buffer grows beside the cache. | Measured as `/api/ps` names it, Ollama 0.40.16 on the lab's CPU: `qwen2.5:0.5b` 463 MiB at 4096 and 896 MiB at 32768; `llama3.2:1b` 1452 MiB at 4096, 2476 MiB at 32768, 3828 MiB at 65536 and 6132 MiB at 131072, its cache 128 MiB, 1 GiB, 2 GiB and 4 GiB of it. Ollama 0.40.21 there: `qwen2.5:0.5b` at 8192 561 MiB under 1, 657 MiB under 2 and 851 MiB under 4, and at 32768 897 MiB under 1 and 1420 MiB under 2. By the models' shapes the cache under 65536 and one answer at once is 1.75 GiB for Qwen2.5 7B (it loads at 32768), 5.6 GiB for Qwen3 8B (at 40960), 6 GiB for Qwen3-Coder 30B and 8 GiB for Llama 3.1 8B. |
| A length the memory cannot hold is not lowered. What does not fit on a GPU runs in system memory, and **Memory** on the Models panel shows the split. A model that fits neither on the GPU nor in system memory fails its load. On Linux the kernel ends Ollama's runner and the request fails, through the gateway with `llama-server process has terminated: signal: killed`, while the server goes on ("The environment is the module's"). | Ollama starts llama.cpp's server with the length as set, and that server fits the number of layers on a GPU to its memory but keeps a length it was given (`context size set by user to 65536 -> no change`). Ollama lowers only a length of its own choosing. In the lab, with 4 GiB of memory, `llama3.2:1b` at 65536 was ended three times out of three. A lower length or fewer answers at once is the person's way out. |
| A GPU's place in its group is its order in the report: `nvidia-smi`'s for NVIDIA cards, the PCI bus order that `CUDA_DEVICE_ORDER=PCI_BUS_ID` gives CUDA, and the order of `/sys/class/drm` for AMD cards on Linux. | The report is the one list of the machine's GPUs the hub has, and the person ticks the cards it shows. |
| `gpus` lists every reported card with its tick, not the ticked ones alone. | Vulkan counts the cards of every vendor in one list, and the agent places a card in it only from the whole list. |
| A card the stored list does not name, such as one added after the settings were saved, is not used while a list is stored, and the panel draws it unticked. | The variables name the cards to use, and the panel draws what the server does. |
| macOS takes `keep_alive`, `context_length` and `answers` alone: the agent sets no GPU variable there, and the panel draws no GPU. | A Mac's GPU is Apple's one GPU, which Ollama reaches through Metal. |

**The archives come from the publisher's GitHub release.**
`data/manifests/ollama.json` names one artifact, `ollama`, at one tested
version, the newest stable release on the day: `ollama-linux-amd64.tar.zst`
and `ollama-linux-arm64.tar.zst` of kind `tar_zst`,
`ollama-windows-amd64.zip` of kind `zip`, and `ollama-darwin.tgz` of kind
`tar_gz` for both Mac architectures, each with the digest GitHub's API
gives the asset. Its versions come from a `github` feed on
`ollama/ollama`. Its sources are the GitHub release, then SourceForge's
`ollama.mirror` project, which holds the same files under `v{version}/`;
no mirror in mainland China serves them, and the hub's cache takes
whichever of the two its probe finds faster. The hub's cache fetches each archive and
sends it down `package {module: ollama, artifact, digest}`.

| Rule | Reason |
| --- | --- |
| The Linux entries name `packages: ["zstd"]`, as Gitea's name `git`, and the module unpacks its `tar_zst` artifact itself: the system's `zstd -dc` writes the tar to Python's `tarfile`, which unpacks it under `ollama/` in the module's directory with the checks and the seal of every archive ([../module_install.md](../module_install.md), "Artifacts"). | The agent's Python has no zstd, and Ollama publishes its Linux builds as `.tar.zst` alone. The kind keeps its name, and the system's `zstd` reads the file. |
| A version switch on Linux unpacks the new archive in a staging directory and replaces `ollama/` in one rename while the server is stopped, as an install does; the old files are gone once the rename took. | The engine stages archive kinds alone, and a `tar_zst` artifact is the module's to place. |
| The macOS entry names `min_version` 14. | Ollama's floor is macOS 14, above the agent's 13 ([../../min_support.md](../../general/min_support.md)). |
| No entry names the ROCm archive. | An AMD GPU runs on the main archive through Vulkan, and the ROCm archive adds 1 GB to every Linux install. |
| Each archive passes through the hub's cache under its 2 GiB limit: 1.68 GB on Linux amd64, 1.74 GB on arm64, 1.74 GB on Windows and 191 MB on macOS for 0.40.21. | The cache refuses a larger file `module_fetch_too_large`. |
| The tested version is one SourceForge's mirror still holds. | The mirror keeps the newest releases alone: on 2026-12-09 it held 0.40.17 to 0.40.21, and the tested 0.40.16 answered 404, so it downloaded from GitHub alone. |

**A person's own Ollama is a conflict**
([../../agent.md](../../agent.md), "A conflicting copy"). Ollama is a server
that holds one port and the GPU, so two copies cannot run on one machine.
The agent reports a person's copy on the module's row as `conflict {name:
Ollama, version, source}`, every press on the module is refused
`module_conflict`, and **Remove the conflicting install** on the tab removes
the copy the way it came, after which the module installs its own server.

| | Linux | Windows | macOS |
| --- | --- | --- | --- |
| What is found | the publisher's `install.sh`: `/usr/local/bin/ollama` or the unit `/etc/systemd/system/ollama.service`, `source` `script`; a distribution's package owning `/usr/bin/ollama`, `/usr/local/bin/ollama` or the unit's file, by `dpkg-query -S`, `rpm -qf` or `pacman -Qo`, `source` `package` | the publisher's app, `AppData\Local\Programs\Ollama\ollama.exe` in any profile, `source` `app` | `/Applications/Ollama.app`, `source` `app` |
| Its version | the package's | the file version resource of `ollama.exe` | `CFBundleShortVersionString` of the app's `Info.plist` |
| The models moved | the folder the unit's `OLLAMA_MODELS` names, else `.ollama/models` in the `ollama` account's home | `.ollama\models` in each profile that holds the app | `.ollama/models` in the home of each account |
| The removal | `systemctl disable --now ollama.service`; a package through the package manager; for the script, the unit, its drop-in folder, the program, `/usr/local/lib/ollama`, the account and group `ollama` and its home; then `daemon-reload` and `reset-failed` | per profile the app ended, then the app's folder, its `AppData\Local\Ollama` and its `Ollama.lnk` in the Start menu and in the Startup folder deleted where they stand, each entry on a handle no junction or link led to, and its uninstall entry and its folder in the user `PATH` taken out of the account's hive, loaded for the change while nobody has it loaded; the app's `unins000.exe` is not run | the login job `com.ollama.ollama` booted out of each account's `gui` domain, the app ended, `/usr/local/bin/ollama` deleted while it points into the app, and the bundle deleted |

| Rule | Reason |
| --- | --- |
| A report reads the copy from files alone: the package database, the file version resource or `Info.plist`, and runs nothing of the person's. Where they name no version, the version is the one the server on the module's port answers while the module's own program is absent, and empty otherwise. | A report runs every few seconds as root, and a program of the person's is no program the agent runs. |
| The removal on Windows runs nothing from a profile. | The account writes its profile, so `unins000.exe` there can be any program of the account's, and the agent runs as SYSTEM. |
| The models move into the module's `models` folder before anything is removed, file by file, as a rename on one filesystem and a copy then a delete across two. A blob or a manifest the module's folder already holds stays and the copy's is dropped; a link and a file with a second name are never followed or carried along. Each folder of the copy is opened below the one above it, with `O_NOFOLLOW` on Linux and macOS and on a handle Windows resolves to the path asked, and each file is moved by name inside its folder's descriptor or on its own handle. The moved files are given to `neutrino_ollama`, and on Windows take the folder's inherited access. | Ollama's blobs are named by their digest and its manifests by the model's name, so the two folders merge with nothing downloaded again. The copy's account can swap a folder of it for a link while the move runs, and a path checked once holds only until then. |
| The removal fails `conflict_remove_failed {detail}` while the copy still stands. | The person reads why the module is still held back. |

| Every `verify` and every read of the program's version runs with `OLLAMA_MODELS` naming the module's `models` folder ([../module_install.md](../module_install.md), "One presence check"). | Ollama's `--version` stops with `$HOME is not defined` while neither names a folder, and the agent's LaunchDaemon on macOS has no `HOME`: on the lab Mac the first install ended `install_unconfirmed`. |
| The Linux entries' `verify` is the module's program with `--version`. | The module's own program is the one it runs. |
| The hub takes no Ollama over at a report. | A person's Ollama has no configuration to import. |

**What a report reads.** `details` is `{version}` with the module's `engine`
beside it ([../module_template.md](../module_template.md), "An engine of the
AI gateway"). `version` is the one the server answers, else the module's
program's `--version`, read once per program file. `engine` is there while
the module's own service runs, its port answers and its models were read:

| Field | Where it comes from |
| --- | --- |
| `port` | the module's record `ollama.json` under its directory |
| a model's `name` | `GET /api/tags`, but for a model whose `POST /api/show` answer lists `capabilities` without `completion` |
| `setting_context_length` | the `num_ctx` line of `parameters` in the `/api/show` answer, else the module's `context_length` setting |
| `trained_context_length` | `<architecture>.context_length` of `model_info` in the same answer, `<architecture>` being its `general.architecture`; 0 where it names none |

| Rule | Reason |
| --- | --- |
| The agent reads the list again when a file under `models/manifests/` changed since the last good read, when the last read failed, and when it is 10 minutes old. A report with none of the three takes the list it has. | Ollama keeps one manifest per model there, so a pull or a removal by any program changes it, and the next report, at most 5 seconds later, carries the new list. Every request is a line in the server's journal, and a report every 5 seconds would fill it. |
| `/api/show` is asked once per digest of a model. | It reads the model's file, and its answer stays until a pull of a new version changes the digest. |
| A read runs on a thread of its own, and a report waits for it a second at most. | A server loading a large model on a CPU can answer late, and a late report reads as a machine in trouble. |
| A model whose `/api/show` was not read, or whose answer lists no `capabilities`, counts as one that answers a chat. | Ollama names `embedding` alone for an embedding model. The Models panel of this tab still lists one. |
| Ollama takes no key: it ignores `engine_key`, and the gateway's requests carry it all the same. | In the lab 0.40.21 answered the chat, Messages and Responses formats with a bearer token, an `x-api-key` and neither alike. |

The module publishes no app and no entry: its models reach a person through
the hub's AI gateway.

**The model list is the hub's, through a forward of its own.** The hub's
Python asks its own transport for a forward on the hub's loopback,
`forward_start {binding_id, listen, protocol, open}` with `listen`
`127.0.0.1:0` and `open` `{kind: connect, port: <the reported port>,
protocol: tcp}`
([../../transport.md](../../transport.md), "The hub's local channel"), and
calls Ollama's own API through it with a plain HTTP client: `GET /api/tags`
and `GET /api/ps` to list, `POST /api/pull` streamed to pull,
`DELETE /api/delete` to remove, and `POST /api/generate` with `keep_alive` -1 to
load and 0 to unload. No verb of the agent's is about a model.

| Rule | Reason |
| --- | --- |
| The hub keeps one forward per machine whose Ollama row reports its `engine`, starts it at the report that first does and stops it at the report that does no more, at the machine's leave and when the module is uninstalled. A new control connection to the transport finds no forward, and the hub starts them again. | A forward lasts while the control connection that started it is open, and the transport keeps only what is live. |
| A pull is a background task of the hub's, one at a time per machine, in the order the person pressed **Pull**; a further **Pull** waits behind the running one. Closing the page or leaving it does not stop it, and the page shows its progress when it comes back. **Cancel** ends a running pull by closing its connection, and takes a waiting one off the queue. | A model is gigabytes, and a pull outlives the page that asked for it. Ollama keeps the layers a cut pull fetched, so a pull of the same name later goes on from them. |
| The pull's progress is the sum of each layer's `completed` and `total` that `/api/pull` streams, and its speed the bytes of the last 5 seconds. The panel reads the view every 2 seconds while a pull runs or waits ([../../ui_behavior.md](../../ui/ui_behavior.md), "The machine page"). | The hub holds the progress, so a page that comes back draws it at once. |
| A pull that fails stays a row with its code, `ollama_pull_failed {name, detail}` and Ollama's own words, until the person dismisses it with **Cancel**. | The person reads why the model is not there. |
| A name is any name Ollama takes: a library name such as `qwen2.5:7b`, `hf.co/<owner>/<repository>:<quantization>` or `modelscope.cn/<owner>/<repository>:<quantization>`. The hub refuses `ollama_model_name_invalid {name}` for a name that is empty, longer than 200 characters, or holds a character other than a letter, a digit, `.`, `_`, `-`, `:` and `/`. | ModelScope serves Ollama's registry protocol for its GGUF repositories, the way in mainland China. The hub keeps no catalog of models of its own. |
| A call that does not reach Ollama answers `ollama_unreachable {detail}`. | The machine's row says whether the module runs; this code says the call itself failed. |
| A model in memory carries the length it loaded at, `context_length` as `/api/ps` names it, and the Models panel shows it under the model's memory. | The length a model holds can be shorter than the setting: a model trained for fewer tokens loads at its own, as `qwen2.5:0.5b` at 32768 under 65536, and the panel shows what a tool gets. `ollama ps` shows the same number in its `CONTEXT` column. The hub reads it with the rest of `/api/ps`. |
| **Load** loads a model with `keep_alive` -1, which keeps it in memory until **Unload**, and the hub adds its name to `kept_models` in the machine's `ollama.json`. **Unload** and **Remove** take the name off. A request that names no `keep_alive`, as every request through the AI gateway, leaves a loaded model's time as it is, so a kept model stays and a model a request loaded leaves memory after the idle unload time. | Ollama sets a loaded model's time from a request that names one and keeps it otherwise. |
| The hub loads every kept model the machine's `/api/ps` does not list: at once when its forward to the machine starts, and every 10 seconds for a machine that holds a kept model. A kept model is back within 10 seconds of a restart of the server, whoever restarted it, and at the machine's first report after a reboot, plus the time it takes to load. | A settings change, a person, a crash and a reboot each restart the server with nothing in memory, and `/api/ps` is where the hub sees it. One call through the forward every 10 seconds costs nothing beside a load. |
| A load runs on a thread of its own, at most one per model. The press does not wait for it: the view marks the model `is_loading` until it ends. One that fails is tried again 5 minutes later, or at the next **Load**. A load that ends after its name was taken off unloads the model. | A large model takes minutes to load on a CPU, and one that does not fit in memory fails the same way each time. |
| `kept_models` is the hub's alone: the module's `config` never carries it, and changing it pushes nothing to the machine. | A model the person keeps changes nothing the server starts with. |

**Every machine's Ollama feeds the hub's AI gateway** as every engine does
([../../hub_components/ai.md](../../hub_components/ai.md), "Every machine's
engines" and "An engine name's length"). Ollama starts a model with the
server's length, then the Modelfile's own parameters, then the request's,
each one replacing the one before (`server/routes.go` of 0.40.16), and
lowers a length above the trained one to it; a request through the gateway
names no length, so the length the tools are given is the one the model
loads at.

**Uninstall takes the module's software, and the data the person checks**:
the unit, the LaunchDaemon or the task, its script and the program always
go. The row's `data_paths` are the data directory `ollama_data` (`data`),
its `models` folder apart (`models`), and the account `neutrino_ollama`
(`service_account:neutrino_ollama`) on every system, and the Uninstall
dialog deletes the checked ones ([../module_install.md](../module_install.md),
"What an uninstall removes"). Unchecked models stay, so an install
afterwards serves them; on Windows a removed account takes its password file
and its profile with it, and the next install's `account` step gives the
data directory to the new account. An `account` step that
finds the data directory owned by another uid, as after the account was
removed by hand and made again, gives it to the account by open descriptor,
following no link, as Gitea's handover does
([gitea.md](gitea.md), "The data belongs to the server's account"); on
macOS it gives `models` and `.ollama` alone, since the data directory is the
account's home. Every other read and write in the data directory runs as
the account ([../../agent.md](../../agent.md), "Acting for an account"). The
module's journal is the unit's journal on Linux and the end of its output
file on macOS and Windows, then the agent's lines that name it
([../../agent.md](../../agent.md), "Which modules each system runs").
