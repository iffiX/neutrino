# The security model

The security model is what Neutrino protects, who attacks it, and the rules
that say whether a weakness counts and how it scores. A release contains no
known finding that scores 7.0 or higher. The review that holds this bar is in
[review.md](review.md), what leaves a machine in [privacy.md](privacy.md),
and the risks that stay by design in [limitation.md](limitation.md).

## What is protected

| Asset | A loss means |
| --- | --- |
| Root on the hub's machine, and root or SYSTEM on each managed machine | The attacker runs any program there. |
| A person's account on a machine, and that account's files | The attacker reads and changes what that person can. |
| The credentials: the hub's static key, each binding's key and token, the panel's password and sessions, the vault, the virtual networks' keys, the AI providers' keys | The attacker joins as a member, or spends the person's accounts. |
| The services behind the hub: apps, files, terminals, remote desktops, the AI gateway | The attacker uses a service nobody granted. |
| The agent port and the panel | An outage cuts every member off from every service. |
| The LAN, where the hub is its gateway | The attacker reads or redirects the traffic of every device behind the hub. |
| What a machine sends to the public network | A third party learns what the person runs ([privacy.md](privacy.md)). |

## The attackers

An attacker is named by what it holds. A reviewer checks each identity in
turn: what it reaches, and what it gets there.

| Attacker | Holds | Looks for |
| --- | --- | --- |
| A sender on the internet | a route to an open port | a parse fault before admission, work the hub spends on it, a port that identifies the product |
| A network position: a LAN neighbour, or the operator of a relay, a tunnel node or a proxy node | packets in transit, and ARP, DHCP and mDNS on the LAN | a listener on every address, a protocol in clear text, an unauthenticated peer |
| The holder of a link or a QR code, used or leaked | the hub's public key, a ticket, the virtual network's key | what a spent link still opens |
| A removed member | an old binding, old passwords, old network keys | a credential that still works |
| A client with few permissions | a valid binding | a stream, an app or a terminal outside its permissions |
| The owner of another hub | a share on the shared page origin | another hub's pages, cache and storage in the same browser |
| A page, an app or a container the administrator opens | script in the administrator's browser, or a process behind the hub | the panel's session, an unprotected WebSocket, a loopback port |
| A managed machine under another's control | an agent's binding, root on that machine | the hub's trust in what an agent sends |
| A local account | a sign-in on a machine that runs the hub, an agent or a client | a root or SYSTEM step that trusts a path, a pipe or a command line the account controls |
| A service account taken over | the transport's, the proxy's or a module's identity | a root step that follows a link in a folder the service account writes |
| The supply chain | an upstream package, a download source, a mirror, a CI workflow | a file that runs with no digest check, a known vulnerable dependency |
| Content an AI tool reads | a web page, a document, a repository | commands the tool runs, and the reach of the gateway's key |
| The holder of a lost device | a phone or a computer with a binding | the binding file, and the time until the hub removes it |
| A third-party program's own defaults | the settings the program starts with | a management port with no login, a listener on every address, a report sent home |

A share's visitor is no attacker. A share is given only to a person the
owner knows and trusts, and a share link opens the shared app as a person at
the machine opens it.

| Rule | Reason |
| --- | --- |
| A share link counts as access from the machine itself. What the shared app lets its visitor do, such as installing an extension or reading the files the app reads, is no finding. | The owner chooses what to share and with whom. |
| A share still reaches the one shared app and nothing else of the hub: the panel, another app and another hub's share are findings. | The owner trusts the visitor with that app alone. |

## Severity

Severity is the CVSS 3.1 base score, from 0.0 to 10.0.

| Score | Band | Meaning here |
| --- | --- | --- |
| 9.0 to 10.0 | Critical | A sender with no credential takes over a machine or a member's services. |
| 7.0 to 8.9 | High | One attacker step reaches root, another member's services, or an outage of the port for everyone. |
| 4.0 to 6.9 | Medium | The attack needs a second condition, or its effect is partial. |
| 0.1 to 3.9 | Low | The attack is costly and its effect is small. |

| Case | Vector | Score |
| --- | --- | --- |
| A sender with no link runs code on the hub | `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H` | 9.8 |
| A page the administrator opens takes the panel's session | `AV:N/AC:L/PR:N/UI:R/S:U/C:H/I:H/A:H` | 8.8 |
| A client with few permissions opens a terminal it was not granted | `AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H` | 8.8 |
| A file is fetched and run with no digest, and a network position replaces it | `AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:H/A:H` | 8.1 |
| A removed member on the LAN still controls a desktop | `AV:A/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H` | 8.0 |
| A local account becomes root or SYSTEM | `AV:L/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H` | 7.8 |
| A sender with no link stops the port for every member | `AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:H` | 7.5 |
| A local account becomes root through a race it must win | `AV:L/AC:H/PR:L/UI:N/S:U/C:H/I:H/A:H` | 7.0 |
| The holder of a link stops the port for every member | `AV:N/AC:L/PR:L/UI:N/S:U/C:N/I:N/A:H` | 6.5 |
| A local account reads one secret that opens nothing further | `AV:L/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N` | 5.5 |

## Judging a finding

| Rule | Reason |
| --- | --- |
| A release contains no known finding that scores 7.0 or higher. Such a finding blocks the release, and a patch release fixes one found in a published version. | At 7.0 one step separates an attacker from a machine. |
| Only the latest release receives security fixes. A fix ships in the next release, and no older release gets one. | Every release upgrades the one before it in place, and the AI tools Neutrino joins change quickly. |
| A finding under 7.0 is recorded and fixed when someone reports it or when the code around it changes. It blocks nothing. | Review time goes to the high classes. |
| A finding counts, and gets a score, only when an attacker of this page can exploit it under normal use of Neutrino. | Security is judged within reason. |
| An attack that needs the person to act outside the model is no finding: giving a link, a share or a network key to someone they do not trust. | The person chooses whom to trust. |
| A behaviour a third-party program is designed with is no finding where Neutrino has narrowed it as far as the program permits: a secret the program takes only as an argument, a lookup it always makes, one key that a network's members share, a management interface with no setting that closes it. | Neutrino cannot change another project's design. |
| A case of either kind is a known limitation in [limitation.md](limitation.md), written as what the person does and why it stays, with no steps of an attack. | The person acts on an instruction and weighs the reason; attack steps serve an attacker. |
| A third-party program's own fault goes to its project. Neutrino's finding is the integration: the listen address, the login, the account the program runs as, the version pinned. | Neutrino controls how it starts a program. |
| A finding is written with its CVSS vector, for the worst case a default install permits. | A vector is checked metric by metric. |
| Privileges Required is None for a sender with no link, Low for the holder of any link, binding or local account, and High for the panel's administrator. | One scale gives two findings of one kind one score. |
| An action inside one identity's own authority is no finding: the administrator running a command as root, or a person's program using that person's client. | The panel is root by design ([privilege.md](../general/privilege.md)). |
| A step from a service account to root scores as a local attack with low privileges. | The service account exists so that a parse fault gains that account alone. |
| A behaviour a design page states is reported as a design question that names the page and the section. At 7.0 or higher it blocks until the design is confirmed or changed. A design confirmed at 7.0 or higher is listed among the known limitations in [limitation.md](limitation.md), as what the person does about it and why it stays, with no steps of an attack. | A design that scores 7.0 is a risk somebody accepts by name. |
| A finding stays out of tracked files, commit messages, issues and CI logs until its fix is released. The working copy keeps it under `tmp-docs/security/`, which git ignores. | The repository is public. |
| A finding at 7.0 or higher in a published version gets the next `NSEC-<year>-<n>` number and follows [SECURITY.md](../../../../SECURITY.md), as a report from outside does. | People who installed that version need the advisory. |
