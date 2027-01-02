# Privacy and outbound traffic

Outbound traffic is every connection a Neutrino program opens to an address
on the public network. [PRIVACY.md](../../../../PRIVACY.md) is the public
statement of it, and this page holds the rules, the inventory a developer
updates, and the checks.

## Rules

| Rule | Reason |
| --- | --- |
| The hub, the agent and the clients contact a public address on their own for one purpose: reading the latest version of a release, a module, or a public list of prices or exchange rates. | A version lookup is how a person learns of a security fix. |
| Every other contact follows a feature the person turned on, and goes to the service that feature is for. | The person chose that service. |
| Neutrino has no telemetry, no analytics and no crash reporting. | Nothing in the product needs data about the person. |
| A request Neutrino makes on its own holds no name, no account and no identifier of a machine, in its address, its headers, its body or its `User-Agent`. | The answering server then cannot tie two requests to one install. |
| A credential the person gave for one service is sent to that service alone. | A redirect or a fallback must not move a key to another host. |
| A page Neutrino serves loads its scripts, styles and fonts from its own files. | A file from another host tells that host who opens the page. |
| Every program Neutrino includes or installs has its telemetry, update and report switches read when it is added, and each switch Neutrino can turn off is off. Each one it cannot is a row of [limitation.md](limitation.md), "Outbound traffic". | A third-party program's defaults are its project's choice. |
| A change that adds, removes or changes a destination updates this page and [PRIVACY.md](../../../../PRIVACY.md) in the same commit. | The public statement is true only while both follow the code. |
| A destination in neither inventory fails the checks of this page, and that failure blocks a release whatever its severity score. | The statement is a promise. |

## What Neutrino contacts on its own

| Request | Program | When | Destination | What is sent |
| --- | --- | --- | --- | --- |
| Release lookup | the desktop client, the Android app | at start, then every 24 hours | the release sites ([release.md](../../agent_work_rule/release.md), "Release sites") | a read of `latest.json` |
| Module versions | the hub | once a day | each module's public source: its code host, package index, container registry or publisher's release page | a read of a public version list |
| Model prices | the hub | once a day | the public price list the AI page names | a read of one public file |
| The exchange rate | the hub | once a day | the first of three public hosts that returns the file ([ai.md](../hub_components/ai.md), "Cost") | a read of one public file |

The hub reads its own release when the administrator selects **Check for
updates**. The iOS app has no release lookup.

A download of the hub's from GitHub that is slow or finds GitHub unreachable
also reads the public hosts file at `raw.hellogithub.com`, for GitHub's
addresses, and asks `api.github.com` for the file's download address
([module_install.md](../agent/module_install.md), "A slow download"). Such a
download follows an update, a module's install or a geodata update the person
started. The requests name the file and nothing of the person or the machine.

## What a feature contacts

| Feature | Destination | What is sent |
| --- | --- | --- |
| Installing a module | the module's sources and their mirrors ([module_install.md](../agent/module_install.md), "Sources") | reads of public files |
| The AI gateway | each provider the administrator adds, and the vendor of each account signed in | the account's prompts, with that provider's key or that account's token |
| A virtual network | the coordination server of the network in use | that network's own signalling, with the key given |
| A way to the hub from outside | the tunnel, frp or DDNS provider set up; DDNS also reads the hub's public address from a public address service every 5 minutes | the provider's account or token, and the records to write |
| The proxy | each node, and the test address each node is checked through | one read through the node every minute |
| Geodata | the public lists' project, when the administrator selects **Update** | a read of two public files |
| An App share | the share page's site, from the visitor's browser | reads of the page's static files; the link's address and key are after `#`, which a browser sends to no server |

## What Neutrino turns off in third-party programs

| Program | Turned off |
| --- | --- |
| code-server | its update check and its usage reports |
| ComfyUI's MCP server | its tracking |
| Hermes WebUI | its update check |
| The remote desktop host | its automatic update |

## The checks

| Check | What it does | Passes when |
| --- | --- | --- |
| The host scan | Reads every URL and host literal in the tracked source, the manifests and the pages, and compares the hosts with a list kept beside the scan. | Every host is in the list, and every list entry names its row of an inventory on this page. |
| The request tests | Read the request each lookup builds, in the hub's, the client's and the Android app's tests. | The request has a fixed `User-Agent`, no identifier, and drops a credential at a redirect to another host. |
| The fresh install capture | In a release that changes a connection Neutrino makes on its own, records the DNS lookups and the connections of a machine with the hub, an agent and a client installed and no feature turned on ([review.md](review.md), "Lab checks"). | Every destination is a row of "What Neutrino contacts on its own", or belongs to the system before Neutrino is installed. |
| The feature capture | Records the same while a module the release adds, or a feature whose connections it changes, is turned on. | Every new destination is in that feature's row, in the module's page, or in [limitation.md](limitation.md). |
