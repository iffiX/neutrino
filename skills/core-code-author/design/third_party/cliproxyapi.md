# CLIProxyAPI

`third_party/cliproxyapi/` holds the hub's build of its AI gateway, CLIProxyAPI,
in `gateway/`, and the gateway's plugins, one Go module each. A plugin is a
shared library the gateway loads. The gateway's own source stays as its release
holds it. How a plugin is declared, named, configured and ordered is in
[ai.md](../hub_components/ai.md), "The gateway's plugins".

## The gateway's program

`gateway/` is a small program around a CLIProxyAPI release. It starts the
gateway's service as the release's own program starts it, and leaves out what no
hub uses. The hub's packages carry it as `cli-proxy-api`.

| Part | What it is |
| --- | --- |
| `main.go` | The start: the steps of the release's `cmd/server/main.go` for a gateway with a configuration file, in the same order. |
| `go.mod` | The release, and the modules that take the place of others. |
| `tokenizer/` | In place of `github.com/tiktoken-go/tokenizer`: its interface with the one table `o200k_base`. |
| `redis/` | In place of `github.com/redis/go-redis/v9`: every call fails with "not available" and opens no connection. |
| `dns/`, `zeroconf/` | In place of `github.com/miekg/dns` and `github.com/libp2p/zeroconf/v2`: the types, and a message that does not pack. |

| Rule | Reason |
| --- | --- |
| The module's path lies under CLIProxyAPI's own, in its `cmd/neutrino_gateway`. | Go opens a module's `internal` packages to the paths under it. The release comes from the module proxy with its checksum in `go.sum`, and no file of it is copied or changed. |
| A module put in place of another has the part of its interface the gateway calls, and no more. | A release that calls more of it stops the build and is read before the hub takes it. |
| The program reports the release's own version. | The panel and the management interface's `X-CPA-VERSION` name the release. |
| `-config` is the one flag. | The hub's unit passes no other. |
| A checkout takes the release's own program. | It serves the same, and a checkout builds nothing. |

### What is left out

| Left out | What it was for | How a hub stands to it |
| --- | --- | --- |
| The token tables `cl100k_base`, `p50k_base` and `r50k_base` | The gateway counts a request's tokens itself where a vendor gives no count, in the API's count route and in a stream with no usage. `cl100k_base` is for GPT-4, GPT-3.5 and a request with no model, and nothing asks for the other two. | Those counts come from `o200k_base`, the table of GPT-4o and later, and are estimates. The gateway already takes that table for Claude, Grok and Meta. |
| The stores for accounts in PostgreSQL, Git and object storage | Several gateways with one set of accounts. They are turned on by environment variables. | The hub keeps the accounts in files, and its unit sets none of the variables. The program reads none of them. |
| The Redis client | Home, a control plane for many gateways. It is turned on by the command line or an environment variable. | The hub sets neither, and the program reads neither. |
| The terminal interface, and the sign-ins on the command line | A person at a terminal. | The panel signs accounts in through the management interface, which stays whole. |
| `discover`, the search for other gateways on the LAN | A person at a terminal. | The hub starts one gateway and knows its address. |
| MessagePack in the web framework, by its own build tag `nomsgpack` | Requests in MessagePack. | No vendor's API and no AI tool sends it. |

The gateway's announcement on the LAN stays in the program and off: it is the
release's own code, and `discovery` stands in no file the hub writes. The voice
of Codex over WebRTC stays and works.

### The build of the program

`packaging/build/build_gateway.py --target <target>` builds the program into
`dist/go/<target>/`, with cgo and the C compiler of the plugins ("The build of
the plugins"). Both editions carry it.

| Program, linux-amd64 | Unpacked | Compressed with xz |
| --- | --- | --- |
| the release's own | 88.5 MB | 21.6 MB |
| the hub's | 64 MB | 16.7 MB |

| Rule | Reason |
| --- | --- |
| The compiler inlines functions, as Go does by default. | Without it the package is 3 MB smaller, and a request takes 30 to 40 % more of the processor. |
| Go is the repository's pinned one, and the release's own program is built with an older one. | One toolchain builds every Go program of a package. |
| The model catalogs inside are those of the release's source. | The release's build takes the newest catalogs, and a running gateway fetches them at its start and every 3 hours. |

### Taking a new release

1. Set the version in `gateway/go.mod` and in the plugins' `go.mod`, then run
   `go mod tidy` in both.
2. Compare the release's `cmd/server/main.go` with the one before, and carry
   each new step of the plain start into `gateway/main.go`.
3. Set `CLIPROXYAPI_VERSION` and the two pinned archives of a checkout in
   `hub/neutrino_hub/modules/cliproxyapi/constants.py`, and the source archive
   in `packaging/build/build_sources.py`.
4. Build the program and the plugins, run `check_gateway_plugins.py together`,
   and write the modules linked in, with their licences, into
   `licenses/cliproxyapi_notices.txt`.
5. In the lab, run the same requests through the release's own program and the
   hub's, against stand-ins for the vendors, and compare the answers.

## The plugins

| Plugin | What it does | Where it is |
| --- | --- | --- |
| `incremental` | Sends Claude the new messages of a Claude Code conversation in place of the whole one, through the Messages API's message threads. | in every hub package |
| `schema_guard` | Rejects a request whose JSON schema would crash a local engine. | built and tested, in no package |

| Package | What it holds |
| --- | --- |
| `cmd/neutrino_incremental/`, `cmd/neutrino_schema_guard/` | One library each: its one exported function, `cliproxy_plugin_init_v2`. |
| `registration/` | What every plugin returns when the gateway loads it, with the version the build stamps. |
| `incremental/` | The plugin's side of the plugin interface: routing, sending, the stream back to the tool, and the list of continued requests. |
| `incremental/thread/` | Comparing a request with the answers kept before, and the bodies of the create and the continue request. |
| `schemaguard/` | The limits on the patterns in a JSON schema, and the interceptor that holds a request against them. |
| `jsonscan/` | A scanner over JSON text that copies nothing. |

## The build of the plugins

`packaging/build/build_gateway_plugin.py --target <target>` builds the plugins of
the table into `dist/go/<target>/plugins/`, and `--command <folder>` builds any
other command folder. The hub's version goes into each library with `-ldflags
"-X"`, and the gateway shows it in its plugin list.

| Target | C compiler | System |
| --- | --- | --- |
| `linux-amd64`, `linux-arm64` | the pinned Zig, for glibc 2.17 | the gateway's own glibc |
| `windows-amd64` | the same Zig, for the Universal C Runtime | Windows 10 |
| `darwin-arm64`, `darwin-amd64` | the Mac's own `clang`, with `-mmacosx-version-min=13.0` | macOS 13 |

| Rule | Reason |
| --- | --- |
| Zig is the `ziglang` wheel of `PACKAGING_ZIG_WHEELS`, checked against its SHA-256 before it is unpacked. | One archive compiles C for every Linux and Windows target and names the glibc it links against. |
| The build reads the library's symbol versions and refuses one above its target's glibc. | A newer symbol would keep the gateway from loading the plugin on an older system. |
| The macOS libraries are built on a Mac. | Go's `net` and `crypto/x509` link Apple's frameworks, which come with Apple's SDK alone. |
| The `darwin-amd64` libraries are built by a copy of the pinned Go with `packaging/build/build_gateway_plugin.patch` applied. The patch gives the library's Go runtime a thread slot of its own. The build makes the copy, and refuses a library that reads the common slot. | On macOS amd64 every Go program keeps the running goroutine in one fixed slot of the thread, `%gs:0x30`. The gateway and a plugin are two Go runtimes in one process, and a plugin with the same slot takes the gateway's goroutine for its own and crashes. On every other target Go gives each library its own slot. |
| The module requires the version of CLIProxyAPI the hub pins. | The plugin interface belongs to a release. |

The gateway loads plugins on all five targets, and both editions carry it.

## In a package

The libraries lie in `plugins/`, beside the gateway's own program
([files.md](../general/files.md)).

| Rule | Reason |
| --- | --- |
| The folder holds the libraries and an empty file named `.shadow`. | The gateway loads a copy of each library, which it makes in a folder of that name. With a file in its place it writes nothing into the package's folder, and makes its copies in its temporary folder. |
| The gateway's temporary folder is `cliproxyapi/tmp/` under the state root on Linux and macOS. | The gateway runs as root and loads what lies there. In the system's own temporary folder another account could put a file in its place. |
| On Windows it is `C:\Windows\SystemTemp`, the folder Windows gives a program of SYSTEM. One copy of each library stays there after an uninstall. | Only SYSTEM and the administrators can open it, and no variable changes it. |
| On macOS the libraries are signed with every other program of the package, ad hoc and with no hardened runtime. | The gateway's own signature then asks for no library of the same team. |

One more plugin adds 8 to 9 MB to the installed files, about 3 MB to a package
and 9 to 11 MB to the gateway's memory while it is on.

## Turning a plugin on or off

The gateway watches its configuration file and reads a changed switch within a
second, with no restart. The hub writes the file and then reads the gateway's
plugin list until it shows the change. A gateway that has not read it after 5
seconds is restarted.

| Change | Effect on the answers in flight |
| --- | --- |
| A plugin turns on | None. |
| `incremental` turns off | An answer it is sending ends with an error event, and Claude Code sends the turn again by itself. Every other answer goes on. |
| A key or a provider changes | None. |
| The port changes | The gateway restarts, and every answer ends. |

The gateway releases a plugin's memory when its process ends. A plugin turned off
and on again adds about 12 MB until then.

## The incremental plugin

The plugin's model router takes a request, and its executor sends it through the
gateway's own execution (`host.model.execute_stream`). An interceptor alone
cannot do this: the gateway tries a refused continuation no second time.

1. The router takes a streamed Claude Code request whose top-level fields are all
   known, when Claude accounts at `api.anthropic.com` alone serve the model.
   Every other request passes as it does without the plugin.
1. The executor compares the request with the kept answers. A match goes as
   `continue`, and everything else as `create` with the whole conversation.
1. The answer's bytes pass to the tool as they come. The answer is kept before
   its last event passes, because the next turn can follow at once.

### What is compared

A kept answer is a message id under a SHA-256 over the caller, the fixed fields,
every message and the answer. No text is stored. At most 4096 answers stay, each
for 5 minutes, and each is used once.

| Rule | Reason |
| --- | --- |
| Messages are compared as opaque values over their decoded JSON, in order. No rule names a kind of content block. | A kind the plugin has never met is handled like any other. |
| Every top-level field marked fixed in `threadFields` is the same. | The vendor keeps most of them fixed, and the others could change what the history means. |
| `max_tokens`, `metadata`, `safeguards`, `service_tier` and `stop_sequences` can change, appear and go away. Each continue request carries the turn's own. | They belong to one turn. In auto mode Claude Code writes the folder, the state of git and the refused calls into `safeguards`, so it differs on most turns. |
| The caller, the session header, the `anthropic-version`, the user agent and the set of `anthropic-beta` values are the same. | One caller never reaches another's conversation, and the vendor keeps the beta set fixed. |
| A top-level field outside `threadFields` sends the request without the plugin. | An unknown field can change what the history means. |
| `cache_control` is left out at any depth of a message, when it is an object or `null`. | Claude Code moves its cache marks from turn to turn, and the vendor keeps the marks it has. |
| Under a member named `input`, `cache_control` counts. | There the name is the tool's own data. |
| A content that is a string equals one text block with that text. | Claude Code writes one message in both forms. |
| An answer counts as kept after `end_turn`, `tool_use` or `stop_sequence`, from one model, when every event and delta in it is known. | The vendor stores no other answer for certain. |

The first thinking block in a history makes the gateway add
`thinking.block_binding` to a whole request. `thinking` is fixed in a thread, so
the plugin repeats the value the create request had. Its list of those models,
`boundThinkingModels`, is checked against the gateway's at each new version.

### What happens on a refusal

| Event | What follows |
| --- | --- |
| A continuation fails | The whole conversation goes as `create`, once. |
| A `create` fails with 400, 404, 409 or 422, or its text names threads | The request goes as the tool sent it, once. When that passes, the model goes without the plugin for 30 minutes. |
| A conversation's continuations are refused twice in a row | That conversation goes without threads for 30 minutes. |
| Every attempt fails | The tool gets the first error that names no thread. The model goes without the plugin for 1 minute, so the next try carries the gateway's own `Retry-After`. |

Each attempt is one usage record of the gateway. A refused one is a record with
`failed` true.

### What the hub counts

An account row of the **Sources** panel shows the share of a Claude account's
Claude Code turns that went as `continue`, over the last 7 days
([ai.md](../hub_components/ai.md), "Quota on an account row"). The two numbers
have two sources:

| Number | Source |
| --- | --- |
| the turns | the usage records the hub's collector already takes from the gateway every 10 seconds |
| those of them that continued | `GET /v0/management/plugins/neutrino-incremental/continued-requests`, the plugin's route of the gateway's management API: `{"requests": [<request id>]}` |

An id is the gateway's own id of the tool's request, `trace_id` in the
executor's call and `request_id` in every usage record of the request. The
plugin lists an id before the continuation goes, and removes it when the
continuation is refused. At most 4096 ids stay listed, the newest ones.

The hub reads the queue first and then the route, and adds the turns to
`cliproxyapi/thread_turns.json` under the state root, `{accounts: {<token file>:
{<UTC hour>: [total, continued]}}}`.

| Rule | Reason |
| --- | --- |
| The account, the time and the outcome come from the usage record. The plugin adds the ids alone. | The record has everything but the kind of the turn. The gateway gives a plugin no field of a nested request's record to write: `usage_measurements` belong to the record of the plugin's own execution, and the gateway queues none for an execution that calls `host.model.execute_stream`. |
| A turn is one request of Claude Code with an attempt that succeeded: `provider` `claude`, `endpoint` `POST /v1/messages`, a `user_agent` from `claude-cli/` and an `auth_index` of a signed-in account. Its failed attempts add nothing, and a request with no success is no turn. | A refused continuation and the whole conversation after it are one turn of the person. |
| A turn the plugin left alone counts in the total. | A new top-level field of Claude Code makes the plugin pass every turn by, and the share falls to 0. |
| A request to a Haiku model counts in neither number. | Claude Code sends its titles and summaries there, each a conversation of one request with nothing to continue. No field of the record tells one from a turn of a person who chose Haiku. |
| The gateway has the route while the plugin is on. Without the route the hub counts no turn and the row has no number. | The route is then the one answer to whether the plugin is on. Turns sent with the plugin off would lower the share of the plugin's own work. |
| A poll whose route does not answer counts none of its turns. | Their kind is unknown, and both numbers leave them out. |
| The hub keeps two counts per account and hour, for 7 days. An account removed in the panel loses its counts. | An hour's counts take about 25 bytes, so an account's file part stays under 6 KB. No id and no text is stored. |

## The schema guard

`rules` in the plugin's configuration lists rules. Each names models, with a `*`
at the end for a prefix, and sets `pattern_depth_max`, `pattern_length_max` or
both.

A rule covers each `pattern` and each name under `patternProperties` in every
schema of a chat, responses or Claude request. A request over a limit gets 400
with the measured value and the limit, and no engine is called. A body that is no
valid JSON gets 400 too, because no limit was checked in it.

Either order of priority beside the incremental plugin gives the same answers.
The gateway runs the guard's interceptor on the tool's request and again on what
the incremental plugin sends, and both carry the same schemas.

## The checks

`packaging/ci/check_gateway_plugins.py` loads the built libraries into the
gateway `--program` names.

| Check | Where it runs | What passes |
| --- | --- | --- |
| `together` | the `go` job of `ci.yml`, on Linux | A conversation against a stand-in for the vendor continues with both plugins on, in either order of priority, and the guard refuses its schema. One switched off leaves the other working, and a switch needs no restart. A library cut short and one of another kind leave the gateway and the other plugin working, with the reason in the gateway's log. |
| `installed` | the container of every Linux hub package | The gateway of the package runs every plugin of the table at the package's version, and the folder stays as it was. |
| `hub_macos` and `hub_windows` of `check.py` | the hub's macOS and Windows jobs | The panel of the hub that was set up shows every plugin on and with no fault. A failure prints the lines of the gateway's log about its plugins. |
