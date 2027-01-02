# The security review

A security review checks the code against the checklist of this page, by
reviewers, the tools in CI, the fuzz targets and the lab. A major or a minor
release gets the full review; a patch release and a commit get a review of
what changed.
How a finding is judged and scored is in [model.md](model.md).

## The reviewers

| Reviewer | Categories | Code it reads |
| --- | --- | --- |
| `entry` | network entry, resource limits, cryptography | the transport library (`transport/`), `agent/sshserver/`, the hub's channel code (`hub/neutrino_hub/modules/channel/`, `modules/transport/`) |
| `browser` | browser and web, authentication | `hub/neutrino_hub/web/`, `hub/frontend/`, `share_page/`, `client/desktop/frontend/`, `demo/`, the agent's HTTP forwarder |
| `access` | authorization, revocation | the channel's entry, state and guest code under `hub/neutrino_hub/web/`, `routers/`, `modules/clients/`, `modules/devices/`, `modules/credentials/`, the agent's streams |
| `local` | local privilege, file system, secrets and logs, injection | `hub/neutrino_hub/system/`, `platforms/`, `cli/`, every `ops.py` and renderer, `agent/neutrino_agent/` outside the modules' settings, `client/desktop/neutrino_client/`, the packages' scripts |
| `exposure` | defaults and third-party programs, AI tools | each module under `agent/neutrino_agent/modules/` with its manifest, the unit templates, the hub's modules for programs of other projects, the firewall and router code |
| `supply` | supply chain, privacy ([privacy.md](privacy.md)) | the manifests' sources and digests, the installers and updates, `packaging/`, `.github/workflows/`, the lock files, `third_party/`, every URL literal |
| `phones` | every category, inside the phone apps | `client/android/`, `client/ios/`, the engine programs under `third_party/` |

| Rule | Reason |
| --- | --- |
| Before a major or a minor release (0.8.0), the seven read the whole of their code. | Revocation, origins and file ownership show in no single diff, and faults older than the last release are found here. |
| Before a patch release (0.7.9) one reviewer reads the change since the last release, and before a commit one reviewer reads the diff, each with the code the change calls, against the whole checklist. A commit that changes only pages, tests or translations gets none. | The rest was read by the last full review. |
| A finding of 7.0 or higher is checked by a second reviewer who did not find it, and again after its fix. | One reviewer's reading of a race or a quoting rule can be wrong both ways, and a fix can leave a second path open. |
| Reviewers are divided by category. A file two categories apply to is read by two reviewers. | A split by folder leaves a credential's whole life with nobody. |
| The rows of local privilege are checked once for Linux, once for Windows and once for macOS. | Each system has its own account switch, access lists and service manager. |
| A reviewer of a full review starts from the code and the checklist, without the earlier findings. | A reviewer handed a list confirms the list. |
| A reviewer changes no machine and no tracked file. A scenario runs in the lab alone. | A review leaves the working copy as it was. |
| A report ends with what its reviewer did not read. | An unread folder otherwise counts as clean. |

## The checklist

Each row is a weakness class that can score 7.0 or higher here. A class that
scores under 7.0 goes to the record and blocks nothing.

| Category | Class | Where | Check |
| --- | --- | --- | --- |
| Browser and web | Cross-site WebSocket (CWE-1385) | `hub/neutrino_hub/web/ws.py`, `shell_bridge.py`, `task_stream.py` | Test: every WebSocket route closes a foreign `Origin` before the accept. |
| | Request forgery (CWE-352) | `web/routers/`, `setup_app.py`, `origin_guard.py` | Test: every route that is not `GET` rejects a foreign `Origin`. No `GET` handler changes state. |
| | One origin for several owners; a cache or a worker another page writes (CWE-346, CWE-345) | `share_page/`, the app forwards | The lab's browser check. Worker test: only the build's own files come from the cache. |
| | Frame with no sandbox (CWE-1021) | `share_page/`, panel pages that embed an app | `grep -rnE '<iframe\|createElement\(.iframe'`; each hit names its sandbox tokens. |
| | Script injection from a peer's value (CWE-79) | `hub/frontend/src/`, `share_page/shell.js`, `client/desktop/frontend/app.js` | `grep -rnE 'dangerouslySetInnerHTML\|innerHTML\|insertAdjacentHTML\|new Function\|eval\('`. Test: a name with markup shows as text. |
| | Loopback HTTP listener with no `Host` check and no token (CWE-346) | the panel on loopback, the agent's forwarder, the client's page server | Test: `Host: other.example` is rejected. |
| | Message handler with no origin test (CWE-346) | `share_page/` | `grep -rnE 'addEventListener\(.message\|postMessage\('`. |
| | Session cookie an app reads or sets (CWE-1275, CWE-384) | `web/panel_sign_in.py`, `web/app_forwards.py`, the agent's forwarder | Test: the cookie's attributes; no `neutrino_` cookie passes a forwarder either way. |
| | Token in a URL's query (CWE-598) | app, setup and client links | `grep -rnE '[?&](tkn\|token\|key\|password)='`; each is single-use and short-lived. |
| Revocation | A credential Neutrino checks or can rotate outlasts a member (CWE-613) | the removal and permission routes, the modules with a login of their own | The revocation drill. Test: a removal calls each rotation. |
| | A direct path past the hub with an old credential (CWE-288) | every listener of a module and of a third-party program | The port sweep and the drill, from a second machine. |
| | Live streams survive a removal (CWE-613) | `streams_close` in the hub's channel code and the transport library's relay | A test for each stream kind. The drill. |
| | One ticket used twice (CWE-362) | `web/channel_serve.py`, `modules/channel/` | Test: two joins with one ticket give one binding. |
| | A binding readable on a lost device (CWE-922) | the desktop client's state; the Keystore and Keychain use of the phone apps | The mode sweep. `phones` reads the storage class of each secret. |
| | An app's own pairing, tunnel or member list (CWE-420) | each module app | `exposure` lists each such feature and the setting that turns it off. |
| Local privilege | A privileged process runs or loads from a writable place (CWE-427, CWE-428) | the packages' layouts, the service definitions, programs started by a bare name, the folders the AI gateway loads its plugins and their copies from | The privilege audit. The owner checks of `packaging/ci/check.py`. |
| | A local channel that serves any caller (CWE-306) | `agent/neutrino_agent/control/`, the client daemon, the transport library's local channel | Test: a caller of another account is rejected. |
| | A client that sends a secret to an unproven server (CWE-940) | the client side of each named pipe; a socket outside a private folder | Test on Windows: a pipe of the name created first by a standard account receives no line, at a start, a restart and an upgrade. |
| | The privileged identity as the fallback (CWE-636) | the account switches in `agent/neutrino_agent/platforms/` and `modules/shared/account_service/` | Tests: an unknown account and an empty one end in a refusal. |
| | A service or task a lesser account controls, or with privileges it does not use (CWE-732, CWE-250) | each service and scheduled task | The privilege audit: access list, privileges, task principal. |
| | A privileged verb with open bounds (CWE-441); NSEC-2026-001 was one | the client daemon's and the agent's verbs | A bounds test for each verb. A request with an unknown field is rejected. |
| | An elevation rule open to any session (CWE-269) | `packaging/`, the packages' scripts | `grep -rnE 'polkit\|pkexec\|sudoers\|setuid'`. The setuid files before and after the install. |
| | A third-party server with root and a port local accounts reach (CWE-250) | the unit templates, each module's service | The lab lists each process with its account. Each root process is named in [privilege.md](../general/privilege.md) or its module's page. |
| | A phone component any app can call (CWE-926, CWE-939) | `AndroidManifest.xml`, the iOS URL handlers | `phones` reads each exported component and link handler. |
| File system | Root follows a link, or checks a path and then uses it, in a folder a lesser account writes (CWE-59, CWE-367, CWE-1386) | the folders [files.md](../general/files.md) gives a service account or an account | `grep -rnE 'chown\|chmod\|write_bytes\|write_text\|os\.replace\|shutil\.(move\|copy)\|islink\|realpath'` in root code; name each folder's writer. Test: a link, a junction on Windows, at each name a privileged step writes in an account's folder leaves its target's content, mode and owner unchanged, for a start, a setup, a backup, a restore, a reset, an upgrade and an uninstall. |
| | A recursive operation over an account's tree (CWE-59) | setup, reset, upgrade and uninstall steps | `grep -rnE '"-R"\|rmtree\|\.glob\(\|-Recurse'`. |
| | A secret file with an open mode, or restricted after its write (CWE-276, CWE-378) | generated configuration, the vault, bindings, keys | The read sweep. A test reads the mode each writer creates. |
| | An archive or a restore that writes outside its folder (CWE-22) | the unpack code in `agent/neutrino_agent/modules/shared/`, the hub's restore | A test archive: a parent path, an absolute path, a link then a write through it, a device node, a setuid member. |
| | A fixed name in a shared temporary folder (CWE-377) | install and update steps | `grep -rnE '/tmp/\|gettempdir\|\$env:TEMP'`. |
| | A mount with device or setuid files (CWE-269) | the client daemon's mount, container volumes | A test reads each mount's options. |
| | A path check Windows reads differently (CWE-41) | every path a request names on Windows | Tests with a UNC path, a device path, another case and a trailing dot. |
| Defaults and third-party programs | A listener on every address (CWE-1327) | module runners, unit templates, renderers, published container ports | The port sweep over IPv4 and IPv6. A test reads each rendered bind address. |
| | A management interface with no login that a setting can close (CWE-306) | the hub's daemons of other projects, module apps | The lab sends each listener one request with no credential. |
| | A default or shared first login (CWE-1392) | each module's first start | Module test: the first start writes a random credential. |
| | Settings that drift (CWE-15) | each module's reconcile code | A reconcile test for each module and system. The lab changes one setting and reads it restored. |
| | A firewall that leaves a side or an address family open (CWE-284) | `hub/neutrino_hub/modules/router/`, `firewall/`, `platforms/` | Tests of the rendered rules. The port sweep from the WAN side. |
| | An app feature that runs code for a client outside its permissions (CWE-829) | module apps with plugins, installers or terminals | `exposure` lists the features. A module test reads the setting that turns each off. |
| Network entry | A fault in a parse before admission (CWE-20, CWE-129, CWE-248) | the transport library's door, knock, handshake, gate and session code; the hub's channel reader; `agent/sshserver/` | The fuzz targets. The static scanner's bounds rules. |
| | Work or state spent before a keyed check (CWE-405, CWE-770) | the transport library's door and ledger | Limit tests with an injected clock ([transport.md](../transport.md), "What an unadmitted peer can cost the hub"). |
| | A reply, or a close that differs, before authentication (CWE-406, CWE-203) | the transport library's door and gate | A test for each refusal kind: zero bytes, the same hold, a reset. The refusal probe. |
| | A trusted address the sender wrote; a loopback source taken as signed in (CWE-348, CWE-291) | `hub/neutrino_hub/web/`, `utils/peer_address.py`, the forwarders | `grep -rniE 'x-forwarded\|forwarded\|is_loopback'` in access decisions. A test for `::ffff:127.0.0.1`. |
| | A replayed first message (CWE-294) | the transport library's replay window | Property test: a time accepted for a key is rejected at every later arrival. |
| | The connecting side reads an unproven hub's bytes as root (CWE-20) | the transport library's connecting side | The fuzz targets of priority 2. |
| Resource limits | A shared cap an unadmitted peer fills (CWE-770) | the transport library's memory, session and stream counts; the hub's task pool | Test: unadmitted peers at their limits leave room for an admitted stream. |
| | A queue with no maximum toward a slow reader (CWE-770) | the transport library's gate and relay; `web/ws.py`, `events.py`, `task_stream.py`; the agent's streams | A test with a reader that reads nothing. `grep -rnE 'asyncio\.Queue\(\)\|queue\.Queue\(\)'`. |
| | An allocation the peer sizes; a body or a decompression with no limit (CWE-789, CWE-409) | the readers, the panel's routes, `utils/brotli_decode.py`, the unpack code | The fuzz allocation invariant. Test: an oversized body with no session is rejected. |
| | Work that grows faster than the input (CWE-407, CWE-1333) | frame and line readers, name validators | A work-count test at the frame limit. |
| | A fault that ends the process for every member (CWE-248) | the transport library on the hub, the hub's channel loop | The fuzz targets. Test: malformed frames leave the loop running. |
| | A resource kept after its session (CWE-772) | the ledger, forwards, UDP sockets, kept shells | Test: every count is zero after many sessions. |
| | A log that grows at an unadmitted sender's rate (CWE-400) | log lines reachable before admission | The refusal probe, a thousand times: a bounded number of lines. |
| Authorization | A path with no permission check (CWE-862) | `web/channel_entry.py`, `channel_serve.py`, `client_access.py`, `web_share_access.py`, `routers/`; the transport library's stream handling by role | A table test: each role opens each stream kind and reads the expected refusal. |
| | An object named by the caller (CWE-639) | the same files, kept shells, each account's module instance | Tests with two clients. |
| | The guest path reaches the panel, another app or another hub's share (CWE-863) | `web/channel_guest.py`, the transport library's guest path | The guest tests of the hub and the transport library. |
| | The hub connects where a lesser party said (CWE-918) | declared services, port entries, `web/app_forwards.py`, the AI providers' addresses | A test of the address check with loopback, link-local and mapped addresses. |
| | An agent's report that grants (CWE-863) | the report handling in `web/channel_serve.py` and `modules/devices/` | Test: an agent that opens a client's stream kind is refused. The reviewer lists each report field a decision reads. |
| | A peer's fields under a trusted name (CWE-915) | the local channel's questions, the request models, `config/` writers | `grep -rnE 'extra *= *"allow"\|\*\*fields\|\*\*body'`. Test: a join frame with a trusted field name changes nothing. |
| Injection | Argument or shell injection, `.cmd` launchers included (CWE-88, CWE-78); NSEC-2026-001 was one | every privileged command line: `hub/neutrino_hub/system/`, each `ops.py`, `agent/neutrino_agent/platforms/`, the appliers, the daemons' verbs | Validator tests: a leading `-`, a comma, `=`, a quote, a line break. `grep -rnE 'shell=True\|os\.system\|os\.popen\|Invoke-Expression'`. |
| | A name that becomes a path (CWE-22) | the hub's stores, `agent/neutrino_agent/streams/`, the package cache | Property test: the joined path stays under its root. |
| | A line added to a generated file (CWE-93) | every `renderer.py`, the unit and task templates, `modules/shared/desktop_entry.py` | A renderer test for each string field with a line break and the format's separator. |
| | A registry's answer in a command or a path (CWE-20) | the version lookups, the installers, `utils/version_number.py` | Property test: a version outside the pattern is dropped. |
| | Unsafe deserialization (CWE-502) | readers of a file or a frame another party writes | `grep -rnE 'pickle\|marshal\.loads\|yaml\.load\(\|\beval\(\|\bexec\('`. |
| | A fetch of an address the caller chose (CWE-918) | the AI provider checks, `utils/source_fetch.py`, the installers | Test: another scheme, a loopback host and a redirect to one are rejected. |
| Secrets and logs | A secret on a command line where the program takes it another way (CWE-214) | every place a program is started | The process list check. `grep -rnE '(--password\|--token\|--secret\|--setup-key\|[?&]token=)'`. |
| | A secret file any account reads (CWE-732) | the writers of generated files, the agent's and the client's state | The read sweep. |
| | A secret in a log, a status or an error (CWE-532) | `LOGGER` calls near a credential, `modules/shared/log_tail.py` | Test: each log tail masks token patterns. The lab searches the logs for the run's secrets. |
| | A secret in a backup, or in a state sent to a party with no need of it (CWE-530) | `config/` writers, the backup, the state sent to agents and clients | The backup's file list against [config.md](../../misc/config.md). Test: a client's state holds no secret of a service it cannot open. |
| Supply chain | A file run with no integrity check, or with a digest from its own mirror (CWE-494, CWE-354) | the manifests, the installers, the self-updates, `packaging/install/`, `packaging/shared/download.py` | Manifest test: every fetched entry names a digest. Test: a mirror with a changed file and a matching checksum file is rejected. |
| | A file replaced between check and use (CWE-367) | install scripts, installers, update steps | The reviewer reads each verify step's folder owner and second open. |
| | A dependency fault the code reaches (CWE-1395) | the lock files, the Python environments, the pinned programs | The dependency scanners. At a release, each pinned program's security notices since its pin. |
| | A workflow an outsider steers (CWE-829) | `.github/workflows/` | `grep -nE 'pull_request_target\|\$\{\{ *github\.event\.'`. Each job's permissions and action pins. |
| | An update to a lower or another version (CWE-757) | the hub's, the agent's and the clients' updates | Tests: a lower version, another edition and a wrong digest are rejected. |
| Authentication | A route or WebSocket with no authentication (CWE-306) | `web/app.py`, `routers/`, `ws.py`, `setup_app.py`, the forwarders, the client's page server | The route inventory test: each route is in the public list or rejects a request with no session. |
| | A setup anyone can finish (CWE-306) | `web/setup_app.py`, `routers/hub/setup.py` | Test: every setup route rejects a missing and a spent token. |
| | Identity read from the message (CWE-290) | `web/channel_serve.py`, the transport library's first frame check, the daemons' verbs | Test: a `hello` that names another binding is rejected. |
| | A session or a link token that outlives its reason (CWE-613) | `web/auth.py`, `panel_sign_in.py`, the link tokens | Tests: a password change ends every session; a token is rejected at its second use. |
| | Guessing with no limit (CWE-307) | the panel's sign-in, a share's ticket | Test: a rejection after the failure limit. |
| | A weak or built-in secret (CWE-338, CWE-1392) | every generator of a token, a password or a key | `grep -rnE 'random\.(choice\|randint\|random)\|Math\.random\|java\.util\.Random'`. |
| AI tools | Approvals switched off by the integration (CWE-1427) | each AI tool module's settings and runner, `agent/neutrino_agent/ai_tools/` | A module test reads every setting Neutrino writes against the tool's approval switches. |
| | A gateway key that opens more than model requests (CWE-1220) | `hub/neutrino_hub/modules/ai/`, `cliproxyapi/`, the files written in a home | Test: an account's key is rejected by the management interface and by another account's usage. |
| | A tool server any caller reaches (CWE-306) | the tool servers the modules register | Test: a call with no token is rejected. |
| Cryptography | A peer's identity check switched off (CWE-295) | the hub's SSH to machines, the download code, `utils/tls_trust.py`, the update fetchers, the install scripts | `grep -rnE 'verify *= *False\|InsecureSkipVerify\|InsecureIgnoreHostKey\|known_hosts *= *None\|StrictHostKeyChecking=no'`. |
| | A pin the peer replaces (CWE-353) | the machines' host keys, the hub's key in a binding, the panel's certificate in a client | Test: a changed key is rejected and the pin is unchanged. |
| | A nonce or a key used twice (CWE-323) | the vault's sealing in `modules/credentials/`, the transport library's cookie | The reviewer reads each nonce's source. The test vectors. |
| | A verification with a fallback (CWE-636) | every call that verifies a signature, a digest, a certificate or a tag | `grep -rnE 'except[^:]*:\s*(pass\|continue)$'` near each verify call. |

| Rule | Reason |
| --- | --- |
| A fix of a finding whose class is in no row adds the row, in the commit of the fix. | The next review then looks for the same mistake elsewhere. |
| A row names a class, a place and a check. It names no open finding. | The repository is public. |
| A row that fails only by a third-party program's design, after Neutrino has narrowed it, goes to [limitation.md](limitation.md). | Such a case is a known limitation ([model.md](model.md), "Judging a finding"). |

## The finding

```text
id: <reviewer>-<number>
class: the checklist row
where: path:line, one line for each step of the code path
attacker: an identity of model.md, "The attackers"
needs: what the attacker holds before the first step
scenario: the steps, from the attacker's first action to the effect
vector: the CVSS 3.1 vector
score: the base score
status: verified, or suspected
evidence: the command and its output, or the code path line by line
design: the design page and section read, and what it states
kind: bug, design question, or known limitation
fix: the smallest change
test: the test, fuzz target or lab check that fails before the fix
```

| Rule | Reason |
| --- | --- |
| Before a finding is written, its behaviour is looked up under `skills/core-code-author/design/`. Behaviour a page states is a `design question`. | The design pages hold decisions already made. |
| A finding has a scenario from one attacker of [model.md](model.md) to an effect, with a file and a line for each step. | A weakness no identity reaches is a note. |
| `verified` means the scenario ran in the lab, or a second reader followed every cited step. Everything else is `suspected`. | A guess reads like a fact. |
| The coordinating session gives each finding at 7.0 or higher to a second reader that did not write it. | One reader's mistake otherwise blocks a release. |

## What blocks

| Event | Blocked by |
| --- | --- |
| A commit | a verified finding at 7.0 or higher that the diff introduces; a suspected one until it is verified or refuted |
| A release | an open or suspected finding at 7.0 or higher; a design question at 7.0 or higher the person who releases has not confirmed; a failing blocking tool; a crashing fuzz input; a failing lab check of a checklist row; a destination outside [privacy.md](privacy.md) |

The person who releases confirms every design question and accepts every
risk by name. No reviewer and no coordinating session accepts a finding at
7.0 or higher.

## The tools

The transport library, the SSH server and the engine programs are Go at
present. A rewrite of one replaces its tools with that language's tools for
the same jobs.

| Job | Present tool | Runs | Blocks on |
| --- | --- | --- | --- |
| Secret scan | `packaging/ci/scan_secrets.py` | every commit | every finding |
| Static scan of the Python packages | `bandit` with the skips of `.bandit` | every commit, the `python` job of `ci.yml` | high severity with medium or high confidence |
| Static scan of the transport library and the SSH server | `gosec` in each Go module | every commit, the `go` job | high severity with medium or high confidence |
| Known vulnerabilities the code reaches | `govulncheck` in each Go module, and on each built program at a release | the `go` job; the `go_programs` job of `release.yml` | a vulnerable function the code calls |
| Known vulnerabilities by version | `osv-scanner`, `pip-audit`, `cargo audit` | every commit, the `dependencies` job | nothing; at a release `supply` states for each entry at 7.0 or higher whether the code reaches it |
| Code scanning with data flow | CodeQL in its default setup | every push to `main`, and weekly | a release, while an alert of high or critical severity is open |
| Race and memory checks | `go test -race ./...` on Linux and Windows | every commit, the `go` and `go_windows` jobs | every report |
| Fuzzing | `go test -fuzz` | a push that changes a parser's code, in the `go` job; before a release, on the releasing person's machine | every crashing input |

| Rule | Reason |
| --- | --- |
| The `version` job of `release.yml`, which every other job waits for, fails on a tag unless the `ci` workflow passed for the tagged commit. It waits for a run still in progress. | A release from a commit whose tests failed publishes the failure. |
| The tag goes on a commit that was the head of a push to `main`. | The `ci` workflow runs for the head of each push. |
| The `draft` job of `release.yml` waits for the scan of the built programs. | No draft opens while it fails. |
| The release's fuzz run is a step of the security check on the releasing person's machine, and stays out of `release.yml`. | It takes no time of the hosted runners. |
| A tool blocks on the rules that map to a checklist row, and reports the rest. | A gate that fails on low findings gets switched off. |
| A line examined and safe gets a marker on that line with the rule and the reason. No rule is switched off for the whole tree. | A marker says somebody looked at that line. |
| The reviewers run on the working copy and never in CI, and no job prints an unfixed finding. | The workflows' logs are public. |

## Fuzz targets

A target feeds one parser generated bytes and asserts its invariants.

| Priority | Parser | Who sends its bytes | Invariants beyond "no fault" |
| --- | --- | --- | --- |
| 1 | The guest path's first frame | any sender, while a share is live | Reads no more than the frame's stated length. Accepts only under the live share's password. |
| 1 | The knock: header, body, the split into message 1 and the two MACs | any sender | Allocates no more than the knock's maximum. An encoded knock parses back the same. |
| 1 | Message 1 of the handshake and its payload | a sender with the hub's public key | Rejects bytes no initiator made under the hub's key. |
| 1 | The encrypted session's message reader | a sender past the handshake | Every length prefix opens or ends the connection. |
| 1 | The hub's session under arbitrary bytes | a sender past the handshake, before its `hello` | The memory accounted returns to zero. The streams held stay under the unadmitted limit. |
| 1 | A stream's record reader, and a guest's open record | the same | Allocates no more than one record's maximum. An encoded record reads back the same. |
| 1 | The control stream's frame reader and the first frame's checks | the same | The bytes pending stay under the frame's maximum. The work is proportional to the bytes. |
| 1 | The STUN consent checks after the first | a share's visitor | Replies only to a request that verifies under that connection's share. |
| 2 | The connecting side's read of the hub's reply | whoever answers at the hub's address | Every reply that does not open under the expected keys is an error. |
| 2 | The replay window, as a sequence of keys and times | a sender with the hub's public key | A time accepted once is rejected afterwards. The window stays under its maximum. |
| 3 | An admitted peer's open records and UDP datagram records | a client, an agent, a visitor | A short or wrong record is dropped. |
| 4 | The SSH server's session and forward requests | a client past key authentication | The environment keeps accepted names under its limit. A forward yields a port from 1 to 65535 or a rejection. |
| 5 | The local channel's lines | the Python beside the transport library | A line over the limit is an error. A malformed line ends no process. |

Property tests in Python generate values for the parsers that run as root:

| Parser | Statement |
| --- | --- |
| The hub's handling of a peer's frames and of the local channel's questions | Any JSON value in any field gives a refusal or a valid answer, and the loop keeps running. |
| The checks of a name that becomes a path, an argument or a line of a generated file | Any string is rejected, or stays inside its root, its argument and its line. |
| The member check of an archive at a restore and an unpack | Any member is rejected or written inside the target folder. |
| The requests of the agent's control socket and of the client daemon | An unknown field or a value out of range is rejected with nothing run. |

| Rule | Reason |
| --- | --- |
| A push that changes a parser's code runs each target for 10 seconds in the `go` job. Before a release, every target runs on the releasing person's machine, 5 minutes for all targets together. A change to a parser runs its target for 3 minutes, on one machine, before the commit is asked for. | A crashing input is a fault a sender can reach. |
| A new parser of bytes from an unadmitted sender arrives with its target in the same commit. | A parser with no target is first tested by a stranger. |
| A work invariant counts the bytes examined and compares the count with the input's length. | Wall time on a shared runner is noise. |
| A crashing input is committed under the package's `testdata/fuzz/<target>/` folder with its fix, and the ordinary test run replays it. The generated corpus is not committed. | The input is a regression test from then on. |
| A crash a sender can reach is a finding, and its bytes stay out of the commit message. | A reachable crash is scored like any finding. |

## Lab checks

The checks run on the packages a release candidate built, installed through
the install scripts on Linux, Windows and macOS, in the lab's machines
([tests.md](../general/tests.md), "The integration block"). The recheck is the
run of the release candidate on the three systems that every release already
makes; a check named there runs inside it and adds no run of its own.

| Check | When | How | Passes when |
| --- | --- | --- | --- |
| Privilege audit | inside the recheck | Windows, as a standard account: PrivescCheck with `-Extended -Audit`; `sc.exe sdshow` and `sc.exe qprivs` for each service; each scheduled task's principal; `icacls` on the two Neutrino folders. Linux: `systemd-analyze security` for each unit, `namei -l` on each `ExecStart` path, the setuid files before and after the install. macOS: `launchctl print` for each job and `ls -leO@` on its path. | No result of medium or high severity names a path, a service, a task or a pipe of Neutrino's. Rights to change a service or a folder are SYSTEM's and the administrators' alone. No unit's exposure level is higher than in the last release. Every path component is root's with no write bit for others. Each new setuid file is named in a design page. |
| Mode and read sweep | inside the recheck | `find` over the roots of [files.md](../general/files.md) for entries writable by others or owned by another account than root. As an account with no rights, `grep -rIlE 'private_key\|password\|token\|secret\|psk\|PRIVATE KEY'` over the same roots. A search of every log for the secrets the run created. | Every `find` line is an entry [files.md](../general/files.md) gives that account. The `grep` prints no path. No log holds a secret of the run. |
| Process list | inside the recheck | During a setup, a join, a module install and one connection of each kind, a standard account samples `ps -eo user,args` once a second, or `Win32_Process` on Windows, for `token=`, `passw`, `secret`, `key` and `psk`. | No sample holds a credential, apart from the rows of [limitation.md](limitation.md). |
| Port sweep | inside the recheck | From a second machine on the LAN, and from the WAN side in a gateway mode: `nmap -Pn -sT -p-` over IPv4 and IPv6, and `nmap -Pn -sU --top-ports 200`. On the machine, the process behind each listener. One request with no credential to each open port. | The open ports are the ones the design pages name for the mode and the features on. Each returns a sign-in page, a rejection or no byte. |
| Refusal probe | inside the recheck | Send the agent port bytes that fit no door, once and then a thousand times. | The probe reads 0 bytes and a reset inside the hold range. A member's session stays open, and the log grows by a bounded number of lines. |
| Traffic captures | a release that adds a module or changes an outbound connection | On the lab host's bridge, only the new part: 10 minutes for each module added or each connection changed, with it turned on, and 10 minutes of a fresh install with one restart when a connection Neutrino makes on its own changed. List the DNS names, the TLS server names and the destinations. | [privacy.md](privacy.md), "The checks". |
| Revocation drill | a release that changes a credential, a permission or the removal of a client | Join a client with every permission and open one stream of each kind. Record every credential its machine holds. Remove the client, then present each credential to its service, directly and through the hub, from its machine and from a second one. Repeat with one permission withdrawn. | Every stream closes within seconds. Every credential is rejected on every path, apart from the rows of [limitation.md](limitation.md). |
| Browser check | a release that changes `share_page/` | Two hubs, each with an App share of a test page, in one browser profile: the first share's script lists the storage, caches, workers and cookies it reads, and writes a cache entry for the second share's files. From a forwarded app's origin, with the administrator signed in, open each WebSocket route of the panel. | Neither share reads or changes anything of the other. Every WebSocket from the app's origin closes before the accept. |

| Rule | Reason |
| --- | --- |
| A check runs in the lab's machines and never on a person's own machine. | The checks stop services and remove members. |
| The results stay in `tmp-docs/security/` with the commands' output. | A result names the weakness it found. |
| A tool the lab fetches is pinned by version and digest. | The lab runs it as an administrator. |
