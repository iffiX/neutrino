# The AI gateway's plugin

`neutrino-gateway` is a shared library CLIProxyAPI loads into the hub's AI
gateway. It sends Claude the new messages of a Claude Code conversation in place
of the whole one, through the Messages API's message threads. It rejects a
request whose JSON schema would crash a local engine. It is a prototype: no
package carries it, and the hub writes no configuration for it.

`third_party/cliproxyapi/` holds the plugin, its own Go module and its tests. The
gateway's own source stays as its release holds it.

| Package | What it holds |
| --- | --- |
| `cmd/neutrino_gateway/` | The library's one exported function, `cliproxy_plugin_init_v2`. |
| `gateway/` | The plugin's side of the plugin interface: registration, routing, sending, the stream back to the tool, and the list of continued requests. |
| `thread/` | Comparing a request with the answers kept before, and the bodies of the create and the continue request. |
| `guard/` | The limits on the patterns in a JSON schema. |
| `jsonscan/` | A scanner over JSON text that copies nothing. |

## How a turn goes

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

## What is compared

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

## What happens on a refusal

| Event | What follows |
| --- | --- |
| A continuation fails | The whole conversation goes as `create`, once. |
| A `create` fails with 400, 404, 409 or 422, or its text names threads | The request goes as the tool sent it, once. When that passes, the model goes without the plugin for 30 minutes. |
| A conversation's continuations are refused twice in a row | That conversation goes without threads for 30 minutes. |
| Every attempt fails | The tool gets the first error that names no thread. The model goes without the plugin for 1 minute, so the next try carries the gateway's own `Retry-After`. |

Each attempt is one usage record of the gateway. A refused one is a record with
`failed` true.

## What the hub counts

An account row of the **Accounts** panel shows the share of a Claude account's
Claude Code turns that went as `continue`, over the last 7 days
([ai.md](../hub_components/ai.md), "Quota on an account row"). The two numbers
have two sources:

| Number | Source |
| --- | --- |
| the turns | the usage records the hub's collector already takes from the gateway every 10 seconds |
| those of them that continued | `GET /v0/management/plugins/neutrino-gateway/continued-requests`, the plugin's route of the gateway's management API: `{"requests": [<request id>]}` |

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
| The plugin offers the route while `thread.is_enabled` is true. Without the route the hub counts no turn and the row has no number. | The route is then the one answer to whether the plugin is on. Turns sent with the plugin off would lower the share of the plugin's own work. |
| A poll whose route does not answer counts none of its turns. | Their kind is unknown, and both numbers leave them out. |
| The hub keeps two counts per account and hour, for 7 days. An account removed in the panel loses its counts. | An hour's counts take about 25 bytes, so an account's file part stays under 6 KB. No id and no text is stored. |

## The guard

`guard.rules` in the plugin's configuration lists rules. Each names models, with
a `*` at the end for a prefix, and sets `pattern_depth_max`,
`pattern_length_max` or both.

A rule covers each `pattern` and each name under `patternProperties` in every
schema of a chat, responses or Claude request. A request over a limit gets 400
with the measured value and the limit, and no engine is called. A body that is no
valid JSON gets 400 too, because no limit was checked in it.
