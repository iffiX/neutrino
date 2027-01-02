# The network the hub builds

The hub is a minimal routing frontend. It decides what a machine's interfaces,
routes and name service should be, and it drives three engines that already
exist on every Linux to make that true: `ip` for addressing and routing,
`wpa_supplicant` for joining a wireless network, `dhcpcd` for a lease. It does
not build on NetworkManager, netplan or systemd-networkd, and this page is why,
what it does instead, and what it refuses to touch.

## The person this is for decides the design

Whoever sets this box up is a developer, not a network engineer. Somebody who
has configured OpenWrt and a managed switch is still not a network engineer,
and still does not want to spend an evening on it. So:

- **Roles, not routing.** The wizard asks what the machine is *for* (a
  server, a router, a side gateway) and works out the interfaces, the routes,
  the NAT and the DNS from that. There is no configuration language to learn
  and none to invent.
- **Three modes are the whole vocabulary.** Anything a mode cannot express is
  a thing this does not do, on purpose.
- **The defaults have to be right**, because most people will press through
  them. That is why the address a port is offered is the one it already has,
  and why the mode a machine cannot be is not on the list.

A configuration surface wide enough to express every network is a surface
nobody in that description can cross.

## Three modes, and which of them addresses the machine

| Mode | Addressing | What the machine is | What the hub owns |
| --- | --- | --- | --- |
| `server` | the machine's own | somebody's machine on the LAN, a desktop or a laptop | **nothing**: no port holds a role, and it answers on the address each already has |
| `side_gateway` | the machine's own | a machine on a network somebody else routes | **nothing**: forwarding, masquerade and DNS are all in our own nftables and dnsmasq |
| `router` | the hub's | this box *is* the router | the network stack |

Three, and `config/router/network.json` stores one of exactly these three.
Linux runs all three. macOS and Windows run `server` alone: there the hub
owns nothing, renders no nftables table, starts no dnsmasq and writes no
route, and the mode list it offers holds `server` and nothing else
([protocol.md](../protocol.md), `NetworkView`).
Router mode is wired two ways and both are supported: the ordinary one, an
uplink port and a served port; and the **one-arm router**, a single trunk
port going out untagged and serving on a VLAN tag of the same wire. The
wizard offers that as a fourth choice because it has different questions to
ask, but what it plans is a router and what it writes says `router`. The
difference is wiring, which the interface panel already describes, and it
ends there.

A machine is wholly one or the other. There is no half-managed state, because
every bug worth having found so far came from sharing an interface with
another manager.

`server` gives no port a role at all, which is what keeps the rest of the
layer from treating it as a router: nothing is served, so dnsmasq answers
nowhere; nothing routes, so the forward chain has no policy to enforce and is
left `accept`: docker, libvirt and whatever else forwards across that machine
are not the hub's to police, and a drop policy there cuts every one of them off
without saying so.

The exposed IPv4 segments are how the hub reaches the machines around it, in
every mode: a Wake-on-LAN packet is broadcast on each of them, and never on an
overlay, which has no broadcast domain.

**`server` and `side_gateway` touch nothing at all.** No connection is edited,
no manager is stopped, no file outside the hub's own roots is written. The
hub's package disables one unit in every mode, the dhcpcd unit its own
dependency enabled ("The system's dhcpcd unit"). A
kernel switch is flipped only for a rule that needs it: `server` forwards
nothing and leaves `ip_forward` alone, while `side_gateway` forwards and asks
for exactly that. `side_gateway`
needs no interface configuration whatsoever: the box already has an address
and a way out (that is how it was reached), and everything it adds is a
forward rule, a masquerade, and a resolver, all of which are the hub's own:

```text
oifname "enp1s0" ip daddr != 192.168.1.0/24 masquerade
```

Masquerade rather than plain forwarding, because a device and the network's
real router are on one subnet: without it the router answers the device
directly, the reply never passes back through the box, and conntrack (which
the proxy interception depends on) never sees the other half of the session.
The `ip daddr !=` guard keeps traffic between the network's own hosts alone.

**`router` owns the stack**, and says so before anything is done. The
mode is stored in `config/router/network.json` and is the first thing the
Network page asks; changing it there re-plans every interface, and taking a
machine over starts from the addresses it already has. Leaving router mode
hands the network back the way a reset does: the managers that were stood
down are started again, and no address is taken off anything.

## Switching shapes, and what each one costs

A box is re-purposed by switching its mode, and every transition is ordinary:
none may strand the box, and each has a cost that is the transition's nature
rather than a defect. What follows is the contract the mode-matrix
integration tests hold the code to.

| Transition | What happens | What breaks, by design |
| --- | --- | --- |
| `server` ↔ `side_gateway` | roles change, addressing does not | leaving `side_gateway`, the machines that named this box as their gateway lose their way out |
| into `router` | the stack is taken over: the machine's manager is stood down, its addresses carried, and a DHCP uplink re-leases under the hub's own client identity | the uplink's address can change with the new lease, and the session that asked comes back on the new one |
| out of `router` | the hand-back: the hub's engines stop, the managers that were stood down start again, no address is taken off anything | the served networks end, and their devices lose DHCP, DNS and their gateway, and live out their leases |
| two-arm ↔ one-arm | the LAN moves between a port of its own and a VLAN tag | every LAN device drops and re-leases; on a switch that does not pass tags, the one-arm LAN looks configured and carries nothing |
| one uplink ↔ several | the plan re-ranks, and balance installs or removes the multipath route | connections pinned to an uplink that lost its role break; re-balancing spreads new connections only |

The proxy's switches survive every one of these. They are the person's
answers, not the mode's: what each one *does* follows the mode (the LAN
switch means nothing on a box serving no network, and reads as `unused` on
the strip), and the diversion is re-rendered on every mode apply, so entering
`server` takes the TPROXY rules out of the kernel and returning to `router`
puts them back, with nothing retyped on the Proxy page.

## What answers, and where

The hub's firewall governs the hub's own ports, in every mode, `router`
included: the ports the hub serves, which the exposure opens, and the ports
the hub opens itself with no switch, the overlay engines' peer ports and
DHCP. No other service's port is touched: SSH, a file share and every other
service the hub does not run are the system firewall's matter. The one
exception is an uplink in `router`, which answers the hub's ports and
nothing else ("An uplink in router" below). The exposure renders the input
rules alone; the forward chain and the masquerade follow the roles, as
below.

| The hub's port | Present |
| --- | --- |
| the panel's HTTP port, `listen_port` | always |
| the panel's HTTPS port, `https_listen_port` | always |
| the agent port, `agent_listen_port`, 8443 by default | always |
| DNS, 53 over UDP and TCP | in `router` and `side_gateway` |

The AI gateway's port is not among them: the gateway listens on the hub's
loopback alone ([ai.md](ai.md), "What serves"). Nor are the app forwards,
which listen on the loopback alone as well ([../protocol.md](../protocol.md),
"The app forwards"). Neither are the ports the
hub's own agent relays on the Podman bridges, the gateway's among them, so
the chain's accept policy admits a container's connection to them
([../agent.md](../agent.md), "The listeners a container reaches").

A hub port answers a sender whose address is inside an exposed segment, and
no other sender. A segment is a set of networks the hub holds addresses in.
Each segment is one chip under the **Network** page's **Exposure**
(开放范围), and the chip is its switch:

| Segment | What it is | Starts |
| --- | --- | --- |
| an interface's IPv4 segment | every IPv4 network of the addresses the interface holds | as the interface's default below |
| an interface's IPv6 segment | every IPv6 network the interface holds an address in: global, unique local, and the link-local `fe80::/64` | as the interface's default below |
| an overlay's segment | the network of the engine's device, one per engine, matched by the sender's address; Tailscale's is its whole range, since its device holds one `/32` | exposed |

| Rule | Reason |
| --- | --- |
| A rule names the sender's network, never the wire it arrived on. | An interface with a public IPv6 address reaches the whole internet on that wire, so a rule by interface opens the hub's ports to every host on it. |
| `fe80::/64` is the one network matched together with the interface the packet arrives on: nft's `iifname`, pf's `on`, and a Windows `_link` rule. | Every link holds `fe80::/64`, so the network alone names no single link. |
| A switch is stored per interface and per family, never per network: `is_ipv4_exposed` and `is_ipv6_exposed` on the interface's row in `config/router/network.json`. A row stored with the earlier `is_exposed` reads as both set to its value. The rule follows the networks the interface holds now, so a changed IPv6 prefix keeps its switch. | A prefix the provider changes is the same segment to the person who switched it on. |
| The rules are rendered again whenever an exposed interface's addresses change, on every system: on Linux by the router service, which applies on every link, address, route and rule event ("Three engines, uniform everywhere" below); on macOS and Windows by the routing pass the address sampler runs. | A rule that names a prefix the interface no longer holds opens the hub to nobody, or to another network. |
| The segments are the ones the hub holds addresses in, and nobody types one in. | A network the hub has no address in is not a network its ports answer on. |
| An interface's two chips start the same, from the interface's default: on Linux an interface the configuration does not name is closed until it is turned on ("An interface the configuration does not name" below); in `router` a served network is exposed and an uplink is closed; in `server` and `side_gateway` every interface `nhub setup` found is exposed; on macOS and Windows every interface is exposed. | A Linux hub opens nothing its person did not choose, a router serves its own networks, and a person's own computer stays reachable on the network it is on. |
| Opening the agent port to every sender is Direct's alone, on the **Access** page ("Direct" below). | The agent port writes nothing until a knock made with the hub's static key, or a Binding Request signed with a live share's pwd, arrives; it admits a peer by its own key and binding, and a guest to one app by its share's ticket. The panel admits a browser by a password. |

The ports that open with no switch:

| Port | Where | Reason |
| --- | --- | --- |
| each running engine's peer port, the engine table's `peer_port`: NetBird's WireGuard port, 51820 over UDP, and EasyTier's 11010 over TCP and UDP | from every sender, on every system | An overlay's peers reach the box from anywhere on the internet. |
| DHCP, 67 over UDP | on the interface of each network whose DHCP the hub serves | A DHCP client has no address yet, so no segment holds it. |

On Linux the hub's port rules live in an input base chain of their own,
`input` in the hub's table, which no engine edits. Its policy is accept: it
accepts a packet to a hub port from loopback and from an address inside an
exposed segment, and drops every other packet to a hub port. A packet passes
only when every base chain on its hook accepts it, so an accept an engine
inserts into another chain cannot pass a packet this chain drops.

| Rule | Reason |
| --- | --- |
| The chain is a nat chain at priority 100, the kernel's source NAT priority on the input hook. | NetBird 0.78.1 inserts its `iifname "wt0" accept` into every filter chain on the input and forward hooks outside its own table and firewalld's. Its `isExternalChain`, in `chains_linux.go`, selects filter chains alone. |
| Each drop matches `ct state new`. | A nat chain sees only the first packet of each connection. On a box where no other rule uses conntrack, this match is what has conntrack follow the chain's packets. |
| A connection open when a segment or an overlay's chip closes keeps running until it ends. | The chain sees no later packet of that connection. |

A served network whose segment is closed keeps DHCP and forwarding, and
loses the hub's DNS, the panel and the agent port unless Direct is on, in
the family whose segment is closed. Wake-on-LAN and the LAN
scan follow the exposed IPv4 segments; the proxy's scopes follow the roles,
whatever the exposure.

The forward chain is rendered from the roles, and its `iifname "wt0" accept`
carries no `oifname`, so a packet arriving from the overlay is forwarded
anywhere this box routes, a closed uplink's network included, and
postrouting masquerades it on the way out. The one exception is another
overlay: with two running, a chain of its own, `forward_overlays`, drops
what arrives on one overlay's devices and leaves by the other's ("Two
overlays at once" below). Which peers reach which network is the overlay's
management plane (NetBird's routing peer and its network resources): NetBird
filters again in its own table and inserts its own `iifname "wt0" accept` at
the top of the input and forward chains it edits, which the hub's port chain
is not among. So a closed uplink
segment closes the hub's ports to the senders on it, and a sender on an
exposed overlay still reaches the hub's ports at that uplink's address.

Containers on the hub's own machine sit on Podman bridges, which take no
role and no exposure. The chains know a bridge by its name:

| Rule | Reason |
| --- | --- |
| The forward chain accepts every packet that arrives on or leaves by a Podman bridge, `podman*` and `cni-podman*` (`ROUTER_PODMAN_BRIDGE_PATTERNS`, `modules/router/nft_renderer.py`). | Each Podman network is a bridge of its own: netavark names them `podman0`, `podman1` and on, and CNI `cni-podman0` and on. Where the chain's policy is drop, a container on a module's network otherwise reaches nothing beyond the box. |
| The input chain accepts a packet that arrives on a Podman bridge for port 53, over UDP and TCP, ahead of its drops (`modules/router/nft_renderer.py`). | A container's resolver is its own network's, aardvark-dns or CNI's dnsname on the bridge's gateway. Port 53 is a hub port in `router` and `side_gateway`, and its drop for a sender outside every exposed segment takes the container's queries. |

An overlay's chip starts exposed: joining one is joining your own network,
which is the whole reason somebody set it up. It answers the same single
question and gets no matrix of its own, because a second mental model for
one kind of network costs more than the control is worth. What it does get
is the cost of closing it, said before the press: how many managed devices
are reaching this hub across it right now. Closing an overlay's chip closes
the hub's ports to that overlay's senders. It also takes the overlay's
devices out of the forward chain's accepts, so where that chain's policy is
drop, no new connection is forwarded to or from the overlay. Its peer port stays open while its
engine runs, and every other port on the overlay is the engine's and the
system firewall's matter.

Overlays live in `overlays`, beside `interfaces` rather than in it, and are
keyed by provider, one row per engine with `is_enabled` and `is_exposed`. Any
set of engines runs at once, the empty set included, and every rule below is
rendered over the devices of the enabled rows only. A row turned off keeps
its `is_exposed` for the day it is turned on again. A row stored without
`is_enabled`, the 0.4.0 shape, is an enabled one, so a hub upgraded from
0.4.0 runs the one overlay it ran and no other. Both halves of the keying
matter. Switching modes rebuilds the interface list, and an overlay kept in
there would be dropped by a change that has nothing to do with it; and the
device name belongs to the provider, so a configuration storing `wt0` would
render rules for an interface that no longer exists the day somebody
renamed it, matching nothing. A configuration written before the switch
existed reads as one exposed overlay, which is what the firewall did
unconditionally until then: who can reach a machine is not a thing to change
behind somebody's back.

The firewall names no overlay of its own. A device name or a peer port
written into `nft_renderer.py` is the next overlay's rules being written by
hand, and a test reads the module's source to keep it that way.

EasyTier in console mode is the one provider whose device the hub does not
name: the engine brings up its own, `tun0` on Neutrino. The overlay's
interface is then the one holding the address the engine reports for the
console's network, found at run time by `overlay/ops.py` and handed to the
renderer in place of `easytier`, for the input chain and the forward chain
alike. Each routing pass records which devices the loaded
ruleset names; every half minute the panel compares the devices found with
that record and runs the pass again when they differ. With no network from
the console yet, the rules name no device for it. The found name is run-time
state and never reaches `config/`.

### An uplink in router

In `router` the input chain sends every packet that arrives on an uplink
through a regular chain, `input_uplinks`, before any accept of a sender. It
returns a new connection to one of the hub's ports, to each running
engine's peer port, and to the uplink's own DHCP client, 68 and 546 over
UDP, and drops every other new connection. A returned packet then meets the
exposure, so a closed uplink segment still keeps the hub's ports from its
senders.

| Rule | Reason |
| --- | --- |
| SSH, RustDesk's port, a container's published port and every other service on the box answer no sender on an uplink in `router`. | A router's uplink faces a network the person does not control, often the internet, and a service someone started on the box for the served networks would answer it too. |
| A packet of a connection already open passes, and so does an ICMPv6 neighbor or router message. | The chain is on the nat hook, which sees the first packet of each connection; a neighbor or router message opens no connection, so the uplink's IPv6 keeps working. |
| `side_gateway` and `server` render no such chain. | Neither has an uplink of the hub's: the box sits on a network someone else routes, and its other services stay the system firewall's matter. |

### An interface the configuration does not name

An interface the box has and `config/router/network.json` does not name, such
as a card plugged in after setup, is read through
`RouterNetworkConfig.interface_or_new`, the one reading the firewall, the
links, Wake-on-LAN, Direct and the **Network** page share.

| System | Such an interface | Reason |
| --- | --- | --- |
| Linux, every mode | is shown on the **Network** page with its switches off and a badge saying it is not in use until turned on and applied. Until then neither of its segments is exposed and it is not enabled: no rule opens a hub port to its segments, Direct opens nothing on it, it is in no link's `urls` and it is no wake target. Turning it on and applying writes it into the configuration. | A Linux hub is a machine whose network the person set up; a port appearing on its own is not a reason to open it, and a card plugged into the wrong network would otherwise answer there at once. |
| macOS and Windows | has both its segments exposed, and so is enabled, until the person closes them on the **Network** page. | The hub there is a person's own computer whose network the system manages. A fresh install names no interface, and it must stay reachable on the network the computer is on; an adapter the system adds is the person's own. |

Router mode reads it the same way on Linux: an interface the configuration
does not name has the role `disabled` and neither of its segments is exposed.

In router mode a port with an exposed segment never carries the role
`disabled`, because a port with that role is stopped: its link is down and
its addresses are gone. On the **Network** page, turning on a chip of a port
whose role is `disabled`, a card plugged in after setup among them, puts the
role choice in
the same row, the roles a router gives a port in one step: WAN, and LAN for
a wired port, which takes the free network the page proposes. **Apply
exposure** sends the role with the exposure, and the hub writes and applies
both. The hub refuses a configuration that exposes a segment of a port whose
role is `disabled` with `network_invalid {field, name}`, `field` being
`role`: on `POST /api/hub/network/set`, and on
`POST /api/hub/network/interface/set` when it gives a port with an exposed
segment the role `disabled`. In `server` and `side_gateway`, where no port is
the hub's to stop, a port with the role `disabled` keeps its exposure.

### An overlay's daemon edits the firewall

NetBird's daemon edits the input chains it finds. Measured on a running
NetBird 0.77.1 client on 2026-09-07: within ten seconds of any reload it
inserts `iifname "wt0" accept` at the top of whatever input chain it finds,
this hub's `inet neutrino` included, and it keeps its own `ip netbird` table
where its own decision is made: `iifname "wt0" jump netbird-acl-input-rules`
followed by `iifname "wt0" drop`, so the floor is deny and the management
plane's policy is what opens it.

So the hub's port rules live in a base chain no engine edits ("What
answers, and where" above), and a closed NetBird chip is that chain dropping
the hub's ports for NetBird's senders. NetBird's own inbound block stays off:
every `netbird up` carries `--block-inbound=false`, and the hub brings the
session up again when the stored profile holds `BlockInbound` on. NetBird's
rules govern every other port on the overlay.

NetBird listens on no device the box made itself. Every `netbird up` carries
`--extra-iface-blacklist` with the prefixes `podman`, `veth`, `docker`,
`br-`, `virbr`, `cni` and `lxc`, EasyTier's device, and the proxy's TUN on a
system that has one. An ICE candidate on a container bridge sends the box's
replies from an address the upstream NAT drops. The daemon only adds to its
stored `IFaceBlackList`, so the hub also brings the session up again when
the stored list lacks one of these names. `netbird up` is a no-op while the
client is connected, so the session is taken down first, as an enrolment
does.

The hub never runs NetBird with `--disable-firewall`: NetBird's own rules
are what make this box usable as a routing peer, which is the thing the
NetBird page sends people to the console to set up.

A routing peer's daemon also marks packets. Measured on NetBird 0.78.1 on
2026-09-23: `netbird-mangle-prerouting`, at the mangle priority, sets
`meta mark 0x1bd22` on every new connection whose source is a network the
peer routes, whatever its destination, so that it can masquerade what
leaves through the overlay. The proxy's diversion chain sits at the same
hook and sets mark 1 on the packets it hands to xray, and the policy route
that delivers them locally looks for that mark. Two chains at one priority
run in the order they were registered, which changes whenever either side
reloads its table; with the daemon's chain last, every diverted SYN from the
served Wi-Fi network lost its mark and was dropped, and the network read as
having no internet while the panel on the same box answered. The diversion
chain is therefore rendered at `mangle + 1`: it runs after the daemon's
whatever the order of reloads, and the mark it sets is the one that stands.

Running later does not save a mark the diversion chain reads. The box's own
connections are marked 1 by the `output` chain and come back in on `lo`, and
their source is the box's uplink address, which sits in a network the peer
routes; the daemon's chain replaces that mark before the diversion chain
sees the packet. So no rule of the diversion chain matches on a mark it did
not set. The `lo` rule takes a packet by where it is going: an address
outside `reserved_v4` that is not the box's own (`fib daddr type != local`)
reaches `lo` only through table 100. It sets mark 1 after the tproxy, as the
served networks' rule does. Without the `fib` test, a connection from xray
to one of the box's own public addresses would be sent back into xray, again
and again: measured on the lab box, one connection became 15,020.

`server` and `side_gateway` start with both segments of every interface
exposed. That is what the machine was already doing before the hub arrived,
and a hub that answers on nothing after an install is a hub nobody can
reach.

### Outside Linux, the system firewall

macOS and Windows run the hub in `server` mode alone, and have the same
exposure as Linux: the same segments and the same switches, drawn on the same panel, with every interface's segments
exposed until somebody closes them. No nftables table exists there, so the
routing pass renders the answer into the system's own firewall:

| System | How | What |
| --- | --- | --- |
| Windows | `New-NetFirewallRule`, one allow rule per purpose named `neutrino_hub_<purpose>`. A hub port's rule names the exposed segments as its remote addresses, `-RemoteAddress`; a peer port's rule takes any remote address. Beside each hub port's rule, `neutrino_hub_<purpose>_link` allows `fe80::/64` on the interfaces whose IPv6 segment is exposed, `-InterfaceAlias`. Direct's rule is `neutrino_hub_agent_direct`. A port change rewrites the rule and an uninstall removes it. The profile's default inbound block is what closes a hub port to every other sender. The rules are written again whenever an exposed segment's networks change, from the pass that follows the overlay devices and the addresses | the panel's HTTP and HTTPS ports, the agent port, NetBird's UDP port, EasyTier's 11010 over TCP and UDP, Tailscale's 41641 over UDP |
| macOS | `/usr/libexec/ApplicationFirewall/socketfilterfw --add <program>` and `--unblockapp <program>`, since that firewall allows programs rather than ports, and the pf sub-anchor `com.apple/neutrino_hub`, loaded from a file under the state root at each routing pass and when the service starts. The anchor holds the exposed segments in address tables, passes a hub port's packet from an address in them and from loopback, and blocks it from every other address, the way the agent's `com.apple/neutrino_smb` fences the file share | the programs `nhub`, `netbird`, `easytier-core`, `tailscaled`, and the same port list as Windows in the anchor |

Before setup the Windows firewall holds one rule of the hub's,
`neutrino_hub_setup`: the setup wizard's port over TCP, open to every sender
in every profile. The wizard's service writes it when it starts, and setup's
firewall step removes it with every other rule of the hub's it does not
render. An uninstall removes it with the rest. macOS opens nothing before
setup: the pf anchor exists from setup's firewall step on, and the
application firewall is off on a fresh macOS.

`nhub reset network` takes the hub's programs back out of macOS's
application firewall with `socketfilterfw --remove`: each program the hub
allows, and every program the list names inside the hub's program directory,
`/Library/Application Support/Neutrino/hub/app`, however it came to be
listed. A program outside that directory stays listed. The anchor is emptied
as well.

An uninstall on Windows, and every `nhub reset` there, also removes every
rule whose program is under the hub's install folder,
`C:\Program Files\Neutrino\hub`, whatever the rule's name. easytier-core
makes an inbound and an outbound rule for itself when it brings its device
up, and Windows makes a rule for a program a person allowed at its prompt.
The reset on Windows and macOS also deletes the record of the last pass,
`generated/firewall_networks.json`, so a hub installed again over its kept
state writes every rule at its first check.

An overlay's peer port is open there while its engine runs, whatever its
chip, as on Linux. A routing pass there looks up no `xray` account, sets no sysctl, adds no
`ip rule` and loads no nftables table. It still writes
`generated/router_overlay_devices.json`, and `OverlayRoutesKeeper` looks for
no default route.

The network facts come from psutil: `device_addresses()` from
`net_if_addrs()` and `net_if_stats()`, traffic counters from
`net_io_counters(pernic=True)`, listening ports from `net_connections()`,
memory from `virtual_memory()`. The default route is `route -n get default`
on macOS and the IPv4 forward table on Windows, and the machine id is
`IOPlatformUUID` and the registry's `MachineGuid`. An overlay's device is
still found by its address, `utunN` on macOS and the adapter's name on
Windows. The LAN scan returns nothing there, and the panel draws it empty.
Linux keeps its `ip -json` path.

Windows reads the forward table through iphlpapi and adds each route's
metric to its interface's metric from the interface table. The IPv6
addresses Direct lists come from the unicast address table, and the
system's resolvers from the adapters table. Each of these reads is a call
inside the hub's own process.

### firewalld on Linux

On a Linux hub where firewalld runs, the routing pass also writes the hub's
ports into firewalld. A packet passes only when every table on its hook
accepts it, so the hub's own accept is not enough while firewalld's zone
drops the port. EPEL's fail2ban brings firewalld onto RHEL and its rebuilds,
where it starts at the next boot, and a RHEL or Rocky installed from its own
image runs it already. The hub's `fail2ban` dependency stays as it is.

| Rule | Reason |
| --- | --- |
| Each hub port is one rich rule per network of each exposed segment, in the zone of the segment's interface, its source address the network. The peer ports and Direct's agent-port rule are rich rules with no source address, in the zone of each enabled interface. DHCP is one in the zone of each network whose DHCP the hub serves. An interface in no zone is in the default zone. | firewalld decides by zone, and a zone holds the interfaces the person put in it. |
| Each rule is written to the runtime and to the permanent configuration, and holds a marker the hub finds its own rules by. | A rule in one alone is lost at firewalld's next reload or at the next boot, and the marker keeps the person's own rules out of every change. |
| The marker is the rich rule's priority, 32123. | A rich rule has no comment field. A positive priority places the rule after the zone's own rules and before its target. |
| The router unit starts after firewalld (`After=firewalld.service`). | The first pass of a boot finds firewalld running and writes into it. |
| The half-minute check that compares the overlay devices also compares the hub's rules in firewalld with the ones the pass wrote, and runs the pass again when they differ. | firewalld started at a later boot, or reloaded, holds none of the hub's runtime rules. |
| Removing the package and a reset take the hub's rules out of firewalld, with the hub's nftables table. | The machine's firewall is the person's again. |
| Before setup the hub's one rule is the setup wizard's port with no source address, in the zone of every interface and in the default zone, runtime and permanent, with the hub's marker. The wizard's service writes it when it starts. | The address the install prints for the browser is on that port, and firewalld's zones drop it from another machine until the hub's own rules exist. |
| The first routing pass after setup removes the wizard's rule with every rule of the hub's it does not render, and removing the package removes it with the rest. | The hub's own rules take over the panel's port from setup on, and the wizard's port is open only while the wizard serves. |

## Two overlays at once

NetBird, EasyTier and Tailscale each bring an address range, the routes
their peers publish and a daemon that edits the kernel, and none knows the
others or the LAN. EasyTier in console mode takes its routes from the
console, which the hub does not control. What keeps them apart is these
rules:

| Rule | Mechanism |
| --- | --- |
| No two networks overlap before an engine starts | Turning an engine on is refused with `overlay_subnet_overlap {title, subnet, conflict}` when its network overlaps the other overlay's or any network this box holds an address on, the served ones included. NetBird's network is the network of the address its running daemon reports, and while it holds none there is nothing to compare: a NetBird account takes one /16 of `100.64.0.0/10`, or the range its console sets, so the whole /10 would refuse a carrier's CGNAT address or another VPN that NetBird never meets, and a network recorded earlier would keep refusing after the person changed the range in NetBird's console. EasyTier's is the stored address's network in manual mode and the running instances' in console mode. Tailscale's is the one address its running daemon reports, as a `/32` ("Tailscale"). Saving an EasyTier address while EasyTier runs is checked the same way. |
| A manual EasyTier range on one of the box's networks does not start | The converge step starts no EasyTier in manual mode whose stored network overlaps a network this box holds an address on, and stops one that runs, with the change `overlay_range_blocked {title}`. The half-minute pass stops one too, as soon as a network on the box overlaps its range, and takes none of its routes. The range table shows it `blocked`. The others' ranges are read from the running engine, so they are only shown. |
| Every range is shown beside every other | After every converge step and every half minute, the hub compares the range of every virtual network switched on with the box's networks and with every other virtual network's range, pairwise, EasyTier included. The Access page's range table holds one row per network: its range, for Tailscale the address its device holds, and each overlap in red with where the range is changed: the hub itself for a manual EasyTier, and the console for NetBird (Settings > Networks > Network Range), Tailscale and EasyTier's console. |
| A fresh manual EasyTier range is a random /24 | The suggested network, and **Pick another range** (`easytier/range/rotate`), give the first host of a random /24 in `10.0.0.0/8` outside `10.0.0.0/24` and `10.0.1.0/24`, the first networks other software picks, and so far from `192.168.0.0/16` and `172.16.0.0/12`, where home routers and containers sit. The /24 overlaps none of the box's networks, the other virtual networks' ranges, the routes they offer, and for **Pick another range** EasyTier's range now. **Pick another range** acts at once after its confirm: every device on the network takes a new address. |
| Routes are taken all or none, by a switch per network | Each virtual network has its switch **Try to accept this network's routes** (尝试接受该虚拟网的路由), `config/overlay/routes.json`, off on a new hub. While it is on, every half minute and at once after a change, the hub reads the routes the network offers without taking them: NetBird's `netbird networks list`, the `PrimaryRoutes` of Tailscale's peers in `tailscale status --json`, the `proxy_cidrs` of EasyTier's other peers in `easytier-cli route`. A route inside the network's own range is not a subnet route. When none of the rest overlaps the box's networks or another virtual network's range, all are taken; when one does, none is, and the panel names each overlapping route and what it overlaps; when the offered routes cannot be read, what the engine takes stays as it was and the panel says the routes could not be read; the routes come back at the first pass after the overlap is gone. While the switch is off, none is taken. NetBird selects exactly the taken routes, a route named by domains among them, with `netbird networks select`, or runs `netbird networks deselect all`; Tailscale runs `tailscale set --accept-routes` true only while it takes routes; a manual EasyTier's file names the taken routes in its `routes` list, which takes the place of every route the peers offer, and the engine restarts when the list changes; a console EasyTier takes what the console sets, so on Linux the hub deletes its kernel routes outside its own range while it takes none, and restarts the engine once to bring them back; the file `easytier_routes_withheld` under the state root records the deletion, so a restart of the panel still brings them back. Each pass holds the router lock, so no converge starts or stops an engine while the pass reads and restarts it. |
| No default route | The default route is never taken and is no conflict. A route for `0.0.0.0/0` through an overlay's device is deleted, and the page shows `overlay_default_route_refused`. The hub's way out is its own uplink. |
| No forwarding between overlays | `forward_overlays`, at `filter - 1`, drops every packet entering on one overlay's devices and leaving by another's. It runs ahead of `forward` because NetBird inserts its own `iifname "wt0" accept` at the top of `forward`. |
| The resolver stays the hub's | NetBird runs with `--disable-dns` on every `netbird up`, and Tailscale with `--accept-dns=false` on every `tailscale up`. EasyTier's magic DNS is off unless a flag turns it on: the hub's manual-mode file never does, and in console mode the console's network settings decide it, so Magic DNS stays off there. `/etc/resolv.conf` is written by the hub alone ([proxy.md](proxy.md)). |

| Rule | Reason |
| --- | --- |
| The switch is off on a new hub, and takes all or none. | A route reaches every port of a machine, which is the advanced use the person chooses; a half-taken set reads as a broken network, and the three engines behave as one. |
| A console EasyTier outside Linux takes what the console sets, whatever the switch says; the panel still shows what the switch would give. | The console pushes the network, the engine there has no route list the hub can write, and the hub reads no kernel routes outside Linux. |

## The ways in from outside

A way in is how a client or an agent away from the hub's LAN reaches the
agent port. The hub offers NetBird, EasyTier, Tailscale, the SSH relay,
Direct, DDNS, the own frp server, SakuraFrp, OpenFrp, ChmlFrp and Cloudflare Tunnel, the
keys of `OVERLAY_ACCESS_KINDS`. The panel draws
the ones the person added on one page, **Access** (外部访问 in Chinese), as
one card each in the order added ([../ui/ui_behavior.md](../ui/ui_behavior.md),
"The cards on the Access page"); the configuration, the routes and the
protocol keep the word `overlay` ([ui_text.md](../ui/ui_text.md), "Names that
are fixed"). Where each way reaches the port is
[../transport.md](../transport.md), "Where the port is reached".

| Rule | Reason |
| --- | --- |
| The hub stands on the LAN of the machines it manages and is not placed on a public address. No way in needs an uplink exposed, and from outside a person opens the panel through a client's **Panel** entry. | The hub dials every machine's services on its own LAN for the clients; a hub on a public address is a panel and an agent port open to every scanner on the internet. |
| Every way in reaches the one channel: the agent port, or for each frp way in and Cloudflare Tunnel a loopback listener of the same channel ("The loopback listeners" below). The link's and the state's `urls` hold one address per way in. | A peer reaches the set as [transport.md](../transport.md), "Where the port is reached", says and pins one static key, so a way in adds an address and nothing else. |
| The served networks stay offered as routes on every overlay engine: the NetBird page names them for the routing peer the person sets up in its console, the EasyTier form lists them to export, and Tailscale offers them for the person to approve in its console. The hub withdraws none, and each client decides with its one routes switch whether it takes them ([../client.md](../client.md), "The subnet routes"). The hub takes the routes of its own virtual networks as their switches say ("Two overlays at once"). | A client reaches a published service as a stream through the hub and needs no route. A route reaches every port of a machine, which is the advanced use the person chooses. The hub keeps offering, and the client decides. |

### The list of the ways in

`config/overlay/access.json` holds `added`, the keys of the ways in the
person added, in the order added. It names ways in and nothing else: whether
one is on stays in its own file.

| Rule | Reason |
| --- | --- |
| A new hub's list is empty. A hub with no file derives the list from what is on or has settings stored, in the order of `OVERLAY_ACCESS_KINDS`: NetBird on or a setup key kept; EasyTier on or a network name, secret or console address stored; Tailscale on or an OAuth client ID stored; the relay on or a server stored; Direct on or an external address stored; DDNS on or a secret, a domain or a hostname stored; the own frp server on, or a server or a token stored; a frp vendor on, signed in or with a tunnel picked. The first write of the list stores what was derived. | An upgraded hub shows what it already used, and a new one starts empty. |
| `POST /api/hub/overlay/kind/add` puts a way in at the end, switched off; `kind/remove` takes it off and keeps its settings. Removing one that is on is refused with `overlay_kind_enabled {title}`. | A way in that runs is one a client may be using; it is turned off first, through the apply bar that names the clients it cuts off. |
| A way in turned on that the list does not name joins its end, and the view adds one that is on and missing the same way. | Every way in that runs has a card, whatever path turned it on. |
| The view's `kinds` holds a row for every way in this hub runs, added or not. A key this hub does not run is refused with `overlay_kind_unknown {key}` and dropped from a stored list. | The catalog lists `kinds`, so a new way in shows in it once its backend adds its key to `OVERLAY_ACCESS_KINDS` and its row to the view, and a panel that already draws its section shows nothing of it before. |

## Tailscale

Tailscale is the third virtual network beside NetBird and EasyTier: a
tailnet on Tailscale's coordination server, which the hub joins as a device
tagged by an OAuth client the person pastes on the **Access** page. The same
OAuth client makes every client's key, so a client joins the tailnet without
a Tailscale account of its own.

`config/overlay/tailscale.json` holds the OAuth client; whether Tailscale
runs is its row in `config/router/network.json`, as for every engine.

| Key | Holds |
| --- | --- |
| `client_id` | the OAuth client's ID, empty for none |
| `client_secret_sealed` | its secret, sealed under the vault's data key |
| `tag` | the tag the hub's device and every client's key carry, `tag:<name>` |

The person makes the OAuth client in Tailscale's console under **Trust
credentials** with the scope `auth_keys` write and the tag, after naming the
tag in the tailnet policy's `tagOwners`. A tagged device has no user as its
owner, and its key does not expire.

### What the hub runs

| Rule | Reason |
| --- | --- |
| The package carries `tailscaled` 1.104.5 with its CLI in the same program ([third_party/tailscale.md](../third_party/tailscale.md), "tailscaled of the hub and the desktop client"), built from the pinned source for every system the hub runs on (`packaging/build/build_tailscale.py`); a checkout on Linux takes the vendor's static build of the same release, its hash pinned in `modules/tailscale/constants.py`. | 1.104.5 was the newest release whose `go.mod` Go 1.27.3 built when it was pinned; tailscaled is BSD-3-Clause. |
| On Linux the daemon runs under `neutrino_hub_tailscale.service`, with its state in `/var/lib/neutrino/hub/tailscale`, its socket at `/run/neutrino/hub/tailscaled.sock`, the device `tailscale0` and the UDP port 41641. On macOS and Windows it is the child `tailscale` of the hub's one service, its state under the state root, its socket under the runtime root on macOS and the named pipe `\\.\pipe\ProtectedPrefix\Administrators\Neutrino\tailscaled_hub` on Windows; macOS takes the next free `utunN`. Every `tailscale` command names the hub's socket. On every system the daemon runs with `--no-logs-no-support`. | A person's own tailscaled keeps its default state and socket, and the hub never reads or writes them. Without the flag tailscaled uploads its logs to Tailscale. |
| On Windows tailscaled is never a service of the service control manager: the hub's one service starts it as a plain child with `--windows-mode=dev`, and its pipe sits under `\\.\pipe\ProtectedPrefix\Administrators\`. The client's tailscaled runs the same way, as the client daemon's child ([client.md](../client.md), "The client's tailscaled"). Each requests the Wintun adapter GUID of its own `--tun` name ([third_party/tailscale.md](../third_party/tailscale.md), "tailscaled on Windows"). | tailscaled 1.104.5 exits at once on a pipe outside that prefix unless `--windows-mode=dev`. Started by the service control manager, it serves from a child it starts as `tailscaled.exe /subproc <log id>`, so `--statedir`, `--tun`, `--port` and `--socket` never reach the daemon that serves; a child of any other process reads itself as no service and serves with its own flags. Without dev mode the pipe is open to every user, and a CLI of another account switches the daemon to that account's empty profile: the hub dropped off its tailnet and joined again as a new device. Dev mode changes two things only, the socket check and a pipe owned by and open to the daemon's own account, SYSTEM. The prefix keeps another account from taking the pipe's name first. |
| Turning Tailscale on stops and disables the vendor's `tailscaled.service` where it runs or is enabled; its unit file and state stay. | Both daemons take `tailscale0` and port 41641, and the vendor's default firewall rules drop the hub's NetBird peers. |
| Every join uses a new key the OAuth client makes at that moment: used once, approved in advance, carrying the tag, not ephemeral, working 24 hours. `tailscale up` reads it from a file only root reads, deleted after the command, never from the command line. | A key that admitted the hub admits nothing else, and a key in a command line is in every process listing and in every failure's words. |
| The hub's device runs with `--netfilter-mode=off` on Linux. The hub's own nftables table answers for `tailscale0`: Tailscale's segment is its whole range, `100.64.0.0/10` and `fd7a:115c:a1e0::/48`, its chip opens the hub's ports to the tailnet, its forward rule is the other overlays', and what a tailnet peer sends on through an offered route is masqueraded, as Tailscale's own subnet router does. | Tailscale's default rules drop every packet from `100.64.0.0/10` that arrives on another device. That cuts the hub's NetBird peers on `wt0` and a carrier's CGNAT uplink. The policy-side `disable-linux-cgnat-drop-rule` attribute would need the person to edit their policy, and the hub's own table already governs every other engine. |
| `--accept-dns=false` on every `tailscale up` of the hub's, and `--accept-routes` as the daemon already holds it, which the routes switch sets with `tailscale set` ("Two overlays at once"). A client's tailscaled takes the tailnet's routes as its routes switch says ("Tailscale's clients"). | The resolver stays the hub's, as NetBird's `--disable-dns` keeps it. A `tailscale up` that changed the pref would undo the switch at every converge. |
| `--advertise-routes` offers every IPv4 network the box is on outside its overlays, the served ones first; the person approves them in Tailscale's console, and the routes panel lists them with the console's steps. | The tailnet reaches the LAN only where the person chose to; a client reaches a published service through the hub and needs no route. |
| The converge step reads `tailscale debug prefs` and runs `tailscale up --reset` with every pref only when they differ; a daemon with no node joins with a new key while a complete OAuth client is stored. | A `tailscale up` that changes a pref re-establishes the session, so an apply that changed nothing of Tailscale's costs no reconnection. |
| Saving the OAuth client joins while Tailscale is on: at once when the daemon holds no node, after `tailscale logout` when the client ID or the tag changed. A new secret alone keeps the device. | A device carries its tag from its key; a new tag is a new device. |
| **Leave** runs `tailscale logout`, which takes the hub's device offline, and forgets the whole OAuth client; the device stays in the tailnet until the person deletes it in Tailscale's console. On Windows **Leave** stops the daemon, deletes its state folder and starts it again with no node, since tailscaled refuses `logout` and `down` from SYSTEM for a profile SYSTEM made; the device goes offline and stays in the console the same way. **Forget** on the secret forgets the secret alone; the hub stays on the tailnet and new clients get no key. | The two actions the section's settings name. The OAuth client holds only the scope to create keys, and deleting a device needs a scope of its own. |

### The Tailscale states

| State | When |
| --- | --- |
| `disabled` | Tailscale is off |
| `not_configured` | the daemon holds no node and no complete OAuth client is stored |
| `vault_locked` | the daemon holds no node and the secret cannot be unsealed |
| `connecting` | the daemon holds a node or a client is stored, and it has no address yet |
| `connected` | the daemon is `Running` with an address |
| `oauth_refused` | Tailscale refused the OAuth client at the last join: a 400, 401 or 403 from the token endpoint, or from the keys endpoint without the word tag |
| `tag_refused` | Tailscale refused the tag at the last join: a 400 or 403 from the keys endpoint naming the tag |
| `unreachable` | Tailscale's API did not answer, or answered anything else |

The last refusal is kept in the panel's memory and reset by the next good
join; `last_error` is Tailscale's or the daemon's words for it.

### Tailscale's clients

| Rule | Reason |
| --- | --- |
| The state's `overlays` names the tailnet, the hub's MagicDNS name and its IPv4 address there, and no key. A client link carries a key made for that link. A client that has no node asks the hub for a key with the `overlay_key` frame when **Use** is pressed ([../protocol.md](../protocol.md), "The control stream"). | A state is pushed again and again, and a key in it would be a new key in every push or a spent one; a key made when it is needed is worth nothing once used. |
| While the daemon starts or does not answer, the state names the tailnet, the name and the address it last ran with, kept in `material.json` in its state directory; a daemon that holds no node names none. | A client takes a state without the tailnet as the tailnet withdrawn and stops its own daemon; a restart of the hub's daemon, as an upgrade makes, cut every client that reached the hub through Tailscale alone. |
| A client's key carries the hub's tag, so a client is a tagged device of the same tailnet, one of the tailnet's tagged devices. | The person needs no Tailscale account on the client, and Tailscale's console lists every client beside the hub. |
| The overlap check takes Tailscale's network as the address its running daemon reports, a `/32`, compared as NetBird's ("Two overlays at once"). | Tailscale's addresses and NetBird's share `100.64.0.0/10`; only the address the tailnet actually gave can overlap anything. |
| A client takes the tailnet's routes as its routes switch says, off by default, all or none, and never runs `--exit-node` ([../client.md](../client.md), "The subnet routes"). | One switch on the client decides for NetBird, EasyTier and Tailscale alike; the default route never, since it broke the Android app before. |
| `reached_through` is `tailscale` for a peer inside Tailscale's range while `tailscale0` holds its address, after NetBird's network: a peer in NetBird's `/16` reads `netbird`. | Tailscale's device holds a `/32`, and a peer comes from anywhere in the range. |

## Direct

Direct opens the agent port to every sender on every enabled interface, and
adds the public address the person states for the hub to `urls`. One switch on the **Access**
page turns it on.

`config/overlay/direct.json` holds it:

| Key | Holds |
| --- | --- |
| `is_enabled` | whether Direct is on; written by the **Access** page's switch together with the other ways in |
| `public_host` | the host name or IP address the person states for the hub, empty for none |
| `public_port` | the port at that address, 8443 by default |

| Rule | Reason |
| --- | --- |
| An enabled interface is one the hub uses. Where the hub addresses the machine, `router`, that is every interface whose role is not `disabled`. Where it addresses nothing, `server` and `side_gateway`, no role says whether a port is used, so it is every interface the configuration names. An interface the configuration does not name is enabled exactly where its segments start exposed: never on Linux, always on macOS and Windows ("An interface the configuration does not name" above). `RouterNetworkConfig.is_interface_enabled` answers it in one place. | One notion serves the firewall, `urls` and the page alike. |
| Direct opens the agent port alone, to every sender on an enabled interface, whatever the sender's address. On Linux the input chain gains `iifname { <enabled> } tcp dport <agent-port> accept`; on Windows a rule of its own takes any remote address on those interfaces, and the pf anchor passes the port from any address on them. Every other rule is left as it is. | The panel and the hub's other ports keep the exposure the **Network** page gives them. |
| Turning Direct off renders the same rules without that addition. | The converge step takes exactly what Direct added. |
| Direct exposes no segment. Wake-on-LAN and the LAN scan follow the exposed IPv4 segments, the proxy's scopes follow the roles, and Direct changes none of them. | An exposed segment opens every hub port to the senders inside it; Direct opens one port to every sender. |
| While Direct is on, `urls` holds, in this order: the hub's IPv4 addresses in the exposed IPv4 segments and on the exposed overlays, then its IPv6 addresses in the exposed IPv6 segments, then every enabled interface's other IPv4 addresses, then its other IPv6 addresses, then NetBird's name for the hub, then `tcp://<public-host>:<public-port>`, then DDNS's name ("DDNS" below), then the own frp server's address, SakuraFrp's, OpenFrp's, ChmlFrp's and the SSH relay's ("The frp addresses" below), and last Cloudflare Tunnel's `cf://` address ("The Cloudflare Tunnel address" below). An IPv6 address or host is written in brackets. While Direct is off, `urls` holds IPv4 addresses alone, as without it. | The hub's own addresses are tried first and the paths through another server last. Within a group an IPv4 address comes first, because every network the hub is on carries IPv4. |
| A stated host name needs nothing of the hub's key. | A peer pins the hub's static key, which names no host. |
| An IPv6 address joins `urls` only when a peer elsewhere can keep using it: global scope, so not loopback, link-local, site-local or multicast; and not temporary, deprecated, tentative or failed in duplicate detection. Linux reads it from `ip -json addr show`, an address's `scope` and its `temporary`, `deprecated`, `tentative` and `dadfailed` flags. macOS reads it from `ifconfig`, an `inet6` line's `temporary`, `deprecated`, `tentative`, `duplicated` and `detached` words. Windows reads it from the unicast address table through iphlpapi: a `DadState` of `IpDadStatePreferred`, and a `SuffixOrigin` other than `IpSuffixOriginRandom`, which is how Windows marks a temporary address. Where the reading fails, no IPv6 address joins. | A temporary address is replaced within a day and a link-local one reaches one link, so a peer that stored either loses the hub. |
| The agent port listens on IPv4 and IPv6 on Linux, macOS and Windows: one socket for each family, the IPv6 one set to IPv6 alone (`IPV6_V6ONLY`). A machine where the IPv6 socket cannot be made serves IPv4, and the log has one line saying so. | Two sockets keep each peer's address in its own family on every system. Which senders reach the port stays the firewall's matter. |
| The nft table is `inet`, so one table holds the rules of both families: an exposed IPv4 segment's rule matches IPv4 senders, an exposed IPv6 segment's rule IPv6 senders, and Direct's rule names no family. | An exposed IPv6 segment answers on IPv6 exactly as an exposed IPv4 segment answers on IPv4, and Direct answers on both. |

A host is refused at save with `direct_host_invalid {host}` unless it is an
IP address or a host name of letters, digits, hyphens and dots.

## DDNS

DDNS keeps one name's A and AAAA records at the person's DNS host on the
hub's public addresses, and adds `tcp://<name>:<public-port>` to `urls`. The
person forwards the public port to the agent port on the router, or for
IPv6 reaches the hub's own address. One switch on the **Access** page turns
it on.

`config/overlay/ddns.json` holds it:

| Key | Holds |
| --- | --- |
| `is_enabled` | whether DDNS is on; written by the **Access** page's switch together with the other ways in |
| `provider` | `cloudflare`, `aliyun` (Alibaba Cloud DNS), `dnspod` (Tencent Cloud DNSPod) or `he` (Hurricane Electric's free DNS, dns.he.net) |
| `key_id` | Aliyun's AccessKey ID or DNSPod's SecretId, plain; empty for Cloudflare and Hurricane Electric |
| `secret` | sealed under the vault's data key: Cloudflare's API token, Aliyun's AccessKey Secret, DNSPod's SecretKey or the DDNS key of Hurricane Electric's record; empty for none |
| `zone` | the domain the records sit in, one the credential lists; empty for Hurricane Electric |
| `subdomain` | the name under it; `@` names the domain itself; empty for Hurricane Electric |
| `hostname` | Hurricane Electric's full name of the record, such as `home.example.com`; empty for the others |
| `public_port` | the port clients reach at the name, 8443 by default |
| `is_ipv4_enabled`, `is_ipv6_enabled` | whether the A record and the AAAA record are written |

DDNS is configured when the secret is stored, the key ID as well for Aliyun
and DNSPod, a domain and a subdomain are set, or for Hurricane Electric the
hostname, and one of the two records is on. Forgetting the secret forgets
the key ID with it. A hostname that is not two host name labels or more is
refused at save with `ddns_hostname_invalid {hostname}`.

### The domains

The section's domain picker lists the domains the stored credential reads,
for Cloudflare, Aliyun and DNSPod. The hub reads the list when a credential
is saved or replaced, and once after the hub starts while DDNS is on; the
view reads the kept list and calls nobody. Hurricane Electric has no picker
and no list ("Hurricane Electric" below).

| Provider | The list | The records at the name |
| --- | --- | --- |
| Cloudflare | `GET /zones`, every page | `GET /zones/{id}/dns_records?name=<name>`; `POST` to create, `PATCH` to update, `proxied` false, TTL 60 |
| Aliyun | `DescribeDomains`, every page | `DescribeSubDomainRecords` of `<RR>.<domain>`, line `default`; `AddDomainRecord`, `UpdateDomainRecord`, TTL 600 on a new record |
| DNSPod | `DescribeDomainList` | `DescribeRecordList` of the subdomain, line 默认; `CreateRecord`, `ModifyRecord` on line 默认, TTL 600 on a new record |
| Hurricane Electric | none | none read; `POST https://dyn.dns.he.net/nic/update`, a form of `hostname`, `password` (the record's DDNS key) and `myip`, one post per record |

Aliyun's requests are RPC queries signed with HMAC-SHA1, signature version
1.0. DNSPod's are Tencent Cloud API 3.0 posts, version `2021-03-23`, signed
with TC3-HMAC-SHA256 over `content-type;host`. Every request carries
`User-Agent: Neutrino/<version>` and follows the hub's own traffic through
the proxy like any other request of the hub. DDNS's Cloudflare calls and
Cloudflare Tunnel's go through one client, `CloudflareApi` in
`modules/cloudflare/api.py`, with one table of the codes of a refused token.

A provider that refuses the credential the list, an HTTP 401 or 403, a
Cloudflare token error, or an Aliyun or DNSPod authentication or permission
code, sets `is_zone_list_refused`. The section then shows, in the picker's
place, the permission the list needs: Cloudflare's Zone / Zone / Read,
Aliyun's `AliyunDNSReadOnlyAccess` or the `DescribeDomains` action, DNSPod's
`DescribeDomainList`.

### The update

| Rule | Reason |
| --- | --- |
| The hub writes the A and AAAA records at the one name and no other record and no other name. A record of the type there is updated; none there is created, at Cloudflare, Aliyun and DNSPod. Hurricane Electric's rules are below. | The person's DNS host holds their other names, and DDNS is given one. |
| A name holding a CNAME, or Aliyun's or DNSPod's URL forward, fails the update with `last_error` naming it; the hub never replaces it. TXT, MX and the other types stay beside the A and AAAA records. | A CNAME is a record the person made for something else. The apex holds MX and TXT records on most domains. |
| A name holding more than one record of the type on the default line fails the update with `last_error` naming the count. | A client given the name could resolve the stale one. |
| A record that already holds the address is not written. A Cloudflare record served through Cloudflare's proxy is written unproxied. | A proxied name reaches Cloudflare's HTTP proxy, which does not carry the channel. |
| The public IPv4 address is read past the proxy's exit: on Linux the socket takes xray's egress mark, on macOS and Windows it is bound to the uplink, as the exit measurement's reference fetch is (proxy.md, "The two measurements"); the name resolves at the direct resolver. A hub without the proxy fetches it plainly. | Through the exit the services name the exit's address. |
| The services are `https://1.1.1.1/cdn-cgi/trace`, `https://api.ipify.org` and `https://ipv4.icanhazip.com` for the international edition, `https://myip.ipip.net`, `https://ddns.oray.com/checkip` and `https://ipv4.ddnspod.com` for the cn edition, the edition's own set tried first and the other after it, until one names a global IPv4 address; its TLS is verified. | Each edition's set answers from where that edition is used, and Cloudflare's trace at an IP address needs no lookup. |
| The public IPv6 address is the first global, stable address an enabled interface holds, by Direct's rule above; a unique local address, `fc00::/7`, is not global. | A temporary address is replaced within a day. |
| The updater ticks every `DDNS_TICK_S`, 30 seconds, and runs an update every `DDNS_UPDATE_INTERVAL_S`, 300 seconds, at once when the settings move, when the IPv6 address changes, when the channel's address set moves, and when the section's apply or the switch runs. | An address change reaches the record within a tick where the hub sees it, and within five minutes where only a router sees it. |
| While DDNS is on the agent port is open to every sender on every enabled interface, as Direct opens it. | A forwarded connection arrives from a public address, which an exposed segment's rule does not take. |

### Hurricane Electric

The person adds the zone at dns.he.net, a domain or a delegated subdomain,
makes the A record, the AAAA record or both at one name with **Enable entry
for dynamic dns** ticked, and generates the DDNS key with the refresh icon.
The section takes that full name as **Hostname** and the key as a kept
secret.

| Rule | Reason |
| --- | --- |
| The section shows no domain picker for Hurricane Electric, and the hub creates no record there. | Hurricane Electric has no API that lists zones or records or creates one; the DDNS key updates the records of its one name only. |
| An address is sent only when it differs from the one Hurricane Electric last answered for the same settings, whatever the five-minute cycle, a wake or a restart of the update asks; a hub just started sends once. | The hub cannot read the record to compare, and Hurricane Electric answers updates that come too often with `abuse`. |
| A refusal of an address, `badauth`, `nohost`, `notfqdn` or `numhost`, is kept and the same address is sent again an hour later, or at once when the key or the hostname changes. | The same request gets the same answer until the person changes something at dns.he.net or in the section. |
| `abuse` stops every send to Hurricane Electric for an hour, whatever the settings. | Hurricane Electric blocks a sender that updates too often. |
| `911`, another answer, or no answer is sent again on the next cycle. | It is Hurricane Electric's own failure, which passes. |
| The post is a form over HTTPS, its TLS verified, with the key as `password`; the hub never sends HTTP basic authentication. | The key is in no URL and no log line, and Hurricane Electric answers basic authentication with a 401 for some clients. |
| The hub sends the A and the AAAA address in two posts. | Hurricane Electric takes one address per update, the record type following the address's family. |

| Answer | `DdnsProviderError` code | The update |
| --- | --- | --- |
| `good <ip>`, `nochg <ip>` | none | the record holds the address |
| `badauth`, or HTTP 401 | `ddns_credential_refused` | fails; a wrong key and a name with no dynamic record both answer `badauth` |
| `nohost`, `notfqdn`, `numhost` | `ddns_record_refused` | fails |
| `abuse` | `ddns_update_throttled` | fails, and nothing is sent for an hour |
| `911`, any other word or status | `ddns_provider_unreachable` | fails, and is sent again on the next cycle |

### The DDNS states

| `state` | When |
| --- | --- |
| `disabled` | `is_enabled` is false |
| `not_configured` | on, and the credential, the domain, the subdomain, Hurricane Electric's hostname or both records are missing |
| `vault_locked` | on and configured, and the vault cannot open the secret |
| `updating` | no update has finished since the settings moved or the hub started |
| `updated` | the last update wrote or found every record on |
| `update_failed` | the last update failed; `last_error` holds the provider's words, as `Cloudflare API 403: Authentication error (10000)`, `Forbidden.RAM: ... (AddDomainRecord)` or `badauth: Hurricane Electric refused the DDNS key of home.example.com (A)`, or the hub's reason |

The view's `ipv4` and `ipv6` are the addresses the records hold after the
last update, and `updated_at` the last good update's time.

### DDNS's address

While DDNS is on and configured, `tcp://<name>:<public-port>` is in `urls`,
in every link and in every agent's and client's state, whatever its state.
It follows Direct's public address and comes before the frp addresses and
the relay's.

| Rule | Reason |
| --- | --- |
| DDNS's name sits after every address of the hub's own and Direct's public address, before the paths through another server. | It reaches the hub with no server between, as Direct's does, and a client ranks a direct path above a relayed one. |
| A peer through DDNS arrives from its own public address. Its `reached_through` is `direct`, and DDNS's `client_count` on the **Access** page counts the online clients whose `reached_through` is `direct`, as Direct's does. | The hub cannot tell a connection to DDNS's name from one to Direct's public address: both arrive at the same port from the same senders. |
| The provider's records are not removed when DDNS is turned off, its secret forgotten, or the hub reset. | The name is the person's; a client given it keeps it until the next state. |

## The relay, the third way in

The relay is a reverse SSH forward from the hub to a server the person owns,
called the VPS on this page. The hub logs in to the VPS with an SSH key or a
password from the Credentials page and has the VPS's sshd listen on a public
port; every connection to that port reaches the hub's agent port on loopback.
The Noise handshake and the session run end to end, so the VPS forwards ciphertext.

A person reads the method's name as **SSH relay**, in Chinese **SSH 中继**:
the card, the section, the clients' hub row and the guide. The value a client
reads, `reached_through` and the state's `ssh_relay_url`, is `ssh_relay`; the
configuration, the files, the routes and the codes keep `relay`.

`config/overlay/relay.json` holds the relay:

| Key | Holds |
| --- | --- |
| `is_enabled` | whether the relay runs; written by the **Access** page's switch together with the overlay engines' |
| `host` | the VPS's name or address |
| `ssh_port` | its sshd's port, 22 by default |
| `account` | the account the hub logs in as |
| `key_id` | the id of an SSH key on the Credentials page, the same key a device's `ssh.key_id` names; empty when the relay logs in with a password |
| `login_id` | the id of a login on the Credentials page whose password the hub logs in with, the same login a device's `ssh.login_id` names; empty when the relay logs in with a key |
| `public_port` | the port the VPS listens on for peers, 8443 by default |

At most one of `key_id` and `login_id` is set, and which one is set is the
relay's credential kind, as a device's `ssh` block records it. The relay is
configured when `host` and `account` are set and the key or the login it
names exists. `host` and `account` reach a command line that runs as root, so a
value that is empty, holds whitespace or starts with `-`, and an `account`
holding `@`, is refused at save.

### What the hub runs

The hub keeps one `ssh` process running while the relay is on and
configured: the unit `neutrino_hub_relay.service` on Linux, and a child of the
supervising service on macOS and Windows. The start line is rendered from
`relay.json`; on Linux it is the drop-in
`/etc/systemd/system/neutrino_hub_relay.service.d/arguments.conf`, and on
macOS and Windows the supervisor holds it as it holds EasyTier's:

```text
ssh -N -T -o ExitOnForwardFailure=yes -o ServerAliveInterval=15 -o ServerAliveCountMax=3
    -o ConnectTimeout=15 -o BatchMode=yes -o IdentitiesOnly=yes
    -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile=<state>/relay/known_hosts
    -i <state>/relay/key -p <ssh-port>
    -R 0.0.0.0:<public-port>:127.0.0.1:<agent-port> <account>@<host>
```

`<state>` is the hub's state root ([files.md](../general/files.md)), `<agent-port>` is
`agent_listen_port`, and the other placeholders are the `relay.json` keys of
the same names. With a login, the line logs in with its password and offers
no key:

```text
ssh -N -T -o ExitOnForwardFailure=yes -o ServerAliveInterval=15 -o ServerAliveCountMax=3
    -o ConnectTimeout=15 -o BatchMode=no -o PubkeyAuthentication=no
    -o PreferredAuthentications=password,keyboard-interactive -o NumberOfPasswordPrompts=1
    -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile=<state>/relay/known_hosts
    -p <ssh-port> -R 0.0.0.0:<public-port>:127.0.0.1:<agent-port> <account>@<host>
```

and runs with `SSH_ASKPASS=<state>/relay/askpass`, `SSH_ASKPASS_REQUIRE=force`
and `DISPLAY=neutrino` added to its environment. ssh then reads the password
from the askpass program, which prints the password file, and never from a
terminal: the password is on no command line and in no environment.
`SSH_ASKPASS_REQUIRE` is OpenSSH 8.4's; an older client takes `SSH_ASKPASS`
when it has no terminal and `DISPLAY` is set, which is why the line sets
`DISPLAY` ([../general/min_support.md](../general/min_support.md)). The program is the system's OpenSSH client: `ssh` on
Linux and macOS, `%SystemRoot%\System32\OpenSSH\ssh.exe` on Windows. A process
that exits is started again: by the unit's `RestartSec=10` on Linux, and on
macOS and Windows by the supervisor's backoff, `SYSTEM_CHILD_RESTART_MIN_S` 1
doubled up to `SYSTEM_CHILD_RESTART_MAX_S` 60.

| File | Written | Holds |
| --- | --- | --- |
| `<state>/relay/key` | by the converge step from the vault, mode 0600, with a key; deleted when the relay stops or logs in with a password | the private key in OpenSSH form, without the passphrase it was stored with |
| `<state>/relay/password` | by the converge step from the vault, mode 0600, with a login; deleted when the relay stops or logs in with a key | the login's password, no newline |
| `<state>/relay/askpass` (`askpass.cmd` on Windows) | by the converge step with the password file, mode 0700; deleted with it | `exec cat <state>/relay/password` (`@type "<state>\relay\password"` on Windows): the program ssh asks for the password |
| `<state>/relay/known_hosts` | by `ssh` on its first connection, mode 0600 | the VPS's host key |

The password file and the askpass program are root-only as the key file is,
through the same `make_root_only`. On Linux the unit starts only while the key
file or the password file exists, `ConditionPathExists=|` on each, so a relay
that was stopped does not start with the machine. A locked vault leaves the key file or the
password file unwritten and the relay in `vault_locked`.
A save that changes `host` or `ssh_port` deletes `known_hosts`, so the next
connection records the new server's key. A recorded key that no longer
matches stops every connection, and the card's **Forget host key** deletes
the file.

### The VPS is the person's

The hub runs no command on the VPS and changes nothing there: `-N` opens no
session and `-T` no terminal. The VPS's own setup is the person's: an account
for the forward, `GatewayPorts clientspecified` in its sshd,
`ClientAliveInterval 15` and `ClientAliveCountMax 3` in its sshd, the key in
that account's `authorized_keys` behind
`restrict,port-forwarding,permitlisten="<public-port>"`, or a password for
that account with `PasswordAuthentication yes` for it, and the public port
open in the provider's firewall. A guide page lists these steps and sends the
person to their provider's terms on forwarded traffic.

sshd's own `ClientAliveInterval` is 0, so it never ends a session whose hub
went away without closing it, as when the hub's network changed. That session
keeps the public port, and every new `ssh` of the hub ends
`forward_refused`: on 2026-12-17 a hub's relay found 8443 held so for two
and a half days. With the two settings sshd ends such a session within 45
seconds, and the hub's next start takes the port.

### The states

The hub checks the relay from outside. `OVERLAY_RELAY_CHECK_FIRST_S` 5
seconds after the process starts, and every `OVERLAY_RELAY_CHECK_INTERVAL_S`
60 seconds after that, it runs `neutrino_transport probe` against
`<host>:<public-port>` with its own static public key, which completes a
handshake within `OVERLAY_RELAY_CHECK_TIMEOUT_S` 10 seconds when the address
reaches this hub ([../transport.md](../transport.md), "The handshake"). The
check closes after the handshake and sends no frame. The three constants
are in `modules/overlay/constants.py`.

| `state` | When |
| --- | --- |
| `disabled` | `is_enabled` is false |
| `not_configured` | on, and `host` or `account` is missing, or neither `key_id` nor `login_id` is set, or the key or the login it names is gone from the vault |
| `vault_locked` | on and configured, and the vault cannot open the key or the login |
| `connecting` | `ssh` runs and no check has finished since it started |
| `connected` | `ssh` runs and the last check met the hub's own key |
| `port_closed` | `ssh` runs and the last check got no answer or another key: the VPS's sshd binds loopback only, or a firewall closes the port |
| `auth_failed` | `ssh` exited after writing `Permission denied`: the server refused the key or the password |
| `host_key_changed` | `ssh` exited after writing `REMOTE HOST IDENTIFICATION HAS CHANGED` or `Host key verification failed` |
| `forward_refused` | `ssh` exited after writing `remote port forwarding failed`: the sshd refuses the forward, or the port is taken, as by an earlier session of the hub's own that sshd has not ended |
| `unreachable` | `ssh` exited for any other reason: no answer, a refused connection, a name that does not resolve, a keepalive left unanswered |

An exit is judged by the last lines `ssh` wrote to its standard error, which
the hub reads from the unit's journal on Linux and from `relay.log` on macOS
and Windows. Between an exit and the next start the state stays the exit's.
The state view carries the last of those lines, or the failed check's
reason, as `last_error`, and the recorded host key's fingerprint in OpenSSH's
own form, `SHA256:<base64>`, as `host_key_fingerprint`.

### The relay's address

While the relay is on and configured, `tcp://<host>:<public-port>` is the
last member of `urls`, in every link and in every agent's and client's state,
whatever its state; an IPv6 host is written in brackets. A peer dials it like
any other address and pins the same key. Turning the relay on or off
and saving its settings run the converge step, which pushes every peer its
new `urls`.

A socket through the relay arrives at the agent port from `127.0.0.1`, so its
scope is `link` and its `reached_through` is `ssh_relay`
([protocol.md](../protocol.md), "The address a caller is given"). The relay's
`client_count` on the **Access** page is the number of online clients whose
`reached_through` is `ssh_relay`.

## SakuraFrp, OpenFrp and ChmlFrp

SakuraFrp (natfrp.com), OpenFrp (openfrp.net) and ChmlFrp (chmlfrp.net) run
frp nodes. A node listens on a public port, and frpc, the frp client on the
hub, holds a connection to the node and forwards each connection made to
that port to the hub. The person keeps an account at the vendor and creates
the tunnel there; the hub lists the account's tunnels, runs frpc for the one
the person picks, and adds the node's public address to `urls`. The
handshake and the session run end to end, so the node forwards ciphertext,
as the relay's VPS does. The person's own frp server is the fourth frp way
in, with no vendor ("The own frp server" below).

Every frp way in runs upstream frpc (fatedier/frp, Apache-2.0) at one pinned
version, `FRP_VERSION` in `modules/frp/constants.py`, with its sha256 for
each system and architecture. Every hub package of both editions holds it
([../general/files.md](../general/files.md), "/opt/neutrino: what the packages put here"),
and the hub fetches no program later. Neither OpenFrp's own client nor
ChmlFrp's is used. ChmlFrp's nodes run ChmlFrp's own build of frps 0.51.2;
upstream frpc 0.71.1 logs in to upstream frps 0.51.2 with `user` and
`auth.token` and opens a TCP proxy there, measured on 2026-12-22.

`config/overlay/sakurafrp.json`, `config/overlay/openfrp.json` and
`config/overlay/chmlfrp.json` hold one vendor each, with the same keys:

| Key | Holds |
| --- | --- |
| `is_enabled` | whether the way in is on; written by the **Access** page's switch together with the other ways in |
| `credential` | sealed under the vault's data key: SakuraFrp's access key as the person pasted it, OpenFrp's `Authorization` from the last login, or ChmlFrp's `{"refresh_token": ...}` from the last login; empty for none |
| `tunnel_id` | the vendor's id of the picked tunnel, empty for none |
| `node_name` | the picked tunnel's node name, as the apply read it |
| `local_port` | the picked tunnel's local port at the vendor, as the apply read it |
| `public_host`, `public_port` | the tunnel's public address, as the apply read it: SakuraFrp's node `host` and the tunnel's `remote`; OpenFrp's `connectAddress`, split at its last colon; ChmlFrp's `server_addr` of the node's config and the tunnel's `dorp` |

A way in is signed in when `credential` is set, and has a tunnel when
`tunnel_id` is set as well. Forgetting the credential clears every key but
`is_enabled`, stops frpc and takes the address out of `urls`.

### Signing in

| Vendor | What the person does | What the hub does and keeps |
| --- | --- | --- |
| SakuraFrp | pastes the account's access key into **Access key** and saves it | checks the key with `GET https://api.natfrp.com/v4/user/info` and stores it only when the vendor accepts it; sends it as `Authorization: Bearer <access-key>` |
| OpenFrp | presses **Log in**, and confirms in the browser tab the panel opens | makes an X25519 key pair, asks `POST https://access.openfrp.net/argoAccess/requestLogin` for an authorization URL with its public key, polls every `FRP_OPENFRP_LOGIN_POLL_S`, 5 seconds, for at most `FRP_OPENFRP_LOGIN_TIMEOUT_S`, 300 seconds, opens the answer with its private key (a NaCl box), and stores the `Authorization` it holds; sends it as the header `Authorization` with no scheme |
| ChmlFrp | presses **Log in**, and confirms in the browser tab the panel opens, at QZhua Account, ChmlFrp's account service | asks QZhua Account's device authorization endpoint for a device code with `FRP_CHMLFRP_CLIENT_ID` and the scopes `offline_access chmlfrp_api`, opens its `verification_uri_complete`, polls the token endpoint with the device grant at the answer's `interval`, 5 seconds when it names none and 5 more after each `slow_down`, for at most the code's `expires_in` or `FRP_CHMLFRP_LOGIN_TIMEOUT_S`, 300 seconds, whichever is shorter, and stores the refresh token of the answer; keeps the access token in memory and sends it as `Authorization: Bearer <access-token>` ("ChmlFrp's API" below) |

OpenFrp can return a new `Authorization` in the header of any response. The
hub reseals it in `openfrp.json` whenever it differs from the stored one. A
login lasts at most 30 days. Once OpenFrp answers 401 to the stored
`Authorization`, the login is expired: frpc keeps running from its file, and
listing or picking a tunnel is refused with `frp_not_signed_in` until the
next login.

ChmlFrp's access token lasts minutes. The hub renews it with the refresh
grant `FRP_CHMLFRP_TOKEN_MARGIN_S`, 60 seconds, before it expires, and once
more when ChmlFrp refuses it. It reads the refresh token from `chmlfrp.json`
at each renewal and reseals a new one when QZhua Account rotates it. A
renewal QZhua Account refuses, a renewed token ChmlFrp refuses too, or a
sign-in that came with no refresh token once its access token expires, is
expired as OpenFrp's is: frpc keeps running, and listing or picking is
refused with `frp_not_signed_in` until the next login. A credential that is
not that JSON object, the account token a 0.7.4 hub stored, reads as
expired the same way and is never sent. **Log out** forgets the refresh
token and the picked tunnel on the hub and calls nobody. The grant stays at
QZhua Account, listed under the account's authorized apps as
"ChmlFrpLauncher", until the person revokes it there.

| Rule | Reason |
| --- | --- |
| ChmlFrp signs in through QZhua Account, with the public client ID of ChmlFrp's own launcher (TechCat-Team/ChmlFrpLauncher). | ChmlFrp's API refuses the account's token, by header or by query, and takes only a QZhua Account access token, measured on 2026-12-23. The launcher's client is a public one with the device grant and the refresh grant. |
| The device authorization grant, not the authorization code grant. | The panel and the hub may sit on different machines, and the device grant needs no redirect back to the hub. |
| The access token stays in memory and only the refresh token is stored. | An access token lasts minutes, and a restarted hub renews one at its first call. |
| **Log out** revokes nothing at QZhua Account. | QZhua Account takes no revocation from a public client: `POST /oauth2/revoke` answered 302 to its login page and the refresh token still worked afterwards, measured on 2026-12-23, and its discovery document names no `none` method for revocation. |

### The tunnel list

The section lists the account's tunnels, one row per tunnel. The hub reads
them when the section opens and on **Refresh**, and never on the page's
cadence:

| Vendor | Read from | A tunnel is listed when |
| --- | --- | --- |
| SakuraFrp | `GET /v4/tunnels`, `GET /v4/nodes`, and `POST /v4/tunnel/config` for each tunnel that passes the other checks | its `type` is `tcp`, its `local_port` is the connection port, and its node's `flag` lacks bit `1<<8`, forced access authentication |
| OpenFrp | `POST /frp/api/getUserProxies`, `POST /frp/api/getNodeList` | its `proxyType` is `tcp`, its `localPort` is the connection port, and its `autoTls` is off |
| ChmlFrp | `GET /tunnel`, `GET /node`, and `GET /tunnel_config?node=<node>` once for each node a listed tunnel is on | its `type` is `tcp` and its `nport` is the connection port |

Each row shows the node's name, its region and the latency from the hub to
the node. OpenFrp's region is its node's `classify`: 1 mainland China, 2
Hong Kong, Macao and Taiwan, 3 elsewhere. SakuraFrp gives no region, so its
row reads mainland China when the node's `flag` holds bit `1<<3` and outside
mainland China when it does not. ChmlFrp's reads Hong Kong, Macao and Taiwan
when its node's `area` or `name` names one of them, mainland China for any
other node whose `china` is `yes`, and elsewhere otherwise. The latency is
the time a TCP connect from the hub takes: to SakuraFrp's node `host` at the
`serverPort` of the tunnel's config, to OpenFrp's node `hostname` at its
`port`, and to the `server_addr` and `server_port` of ChmlFrp's node config. Every node
is dialled at once, and a node with no connect within
`FRP_LATENCY_TIMEOUT_S`, 3 seconds, has an empty cell.

An empty list carries one sentence: create a TCP tunnel at the vendor whose
local port is the connection port, with auto TLS off at OpenFrp, and a link
to the vendor's console, `FRP_SAKURAFRP_CONSOLE_URL`,
`FRP_OPENFRP_CONSOLE_URL` or `FRP_CHMLFRP_CONSOLE_URL`.

| Rule | Reason |
| --- | --- |
| A tunnel whose local port is not the connection port is not listed. | The local port is how the person marks a tunnel as the hub's at the vendor. frpc dials the hub's own loopback port whatever the vendor's tunnel says. |
| An OpenFrp tunnel with auto TLS on is not listed. | The node then wraps the connection in TLS of its own, and a peer's knock never reaches the transport as written. |
| A SakuraFrp node with forced access authentication is not listed. | Its visitor first authenticates in a browser at the node, which a client's transport cannot do. |

### Picking a tunnel

Picking a row and pressing **Apply tunnel** runs these steps:

1. The hub fetches the tunnel's config: SakuraFrp's from `POST
   /v4/tunnel/config` with the tunnel's id and `frpc` set to
   `FRP_VERSION`; OpenFrp's from `POST /frp/api/getNodeConf` with the
   tunnel's node id, whose answer holds every tunnel of the account on that
   node; ChmlFrp's from `GET /tunnel_config` with the node's name and the
   tunnel's name in `tunnel_names`, frp's INI in the answer's `data`.
1. It writes `<state>/<vendor>/frpc.toml` from that config, with the one
   proxy whose `name` is the tunnel's.
1. It stores `tunnel_id`, `node_name`, `local_port`, `public_host` and
   `public_port`, and runs the converge step, which starts frpc and pushes
   every peer its new `urls`.

The file is written from named fields, never as the vendor's text:

| Part | Taken from the vendor's config | Set by the hub |
| --- | --- | --- |
| the top level | `serverAddr`, `serverPort`, `user`, and the `auth`, `metadatas` and `transport` tables | `loginFailExit = true`, `log.to = "console"` |
| the one proxy | `name`, `type`, `remotePort`, and its `metadatas` and `transport` tables | `localIP = "127.0.0.1"`, `localPort` the vendor's loopback port |

ChmlFrp's INI is read by the same rule under its INI names, and nothing else
of it is written:

| Part | Taken from ChmlFrp's INI | Written as |
| --- | --- | --- |
| `[common]` | `server_addr`, `server_port`, `user`, `token`, `protocol`, `tls_enable`, each `meta_<name>` | `serverAddr`, `serverPort`, `user`, `auth.token`, `transport.protocol`, `transport.tls.enable` (false when the INI names none, as ChmlFrp's own client sets it), `metadatas.<name>` |
| the tunnel's section | its name, `type`, `remote_port`, `use_encryption`, `use_compression`, each `meta_<name>` | `name`, `type`, `remotePort`, `transport.useEncryption`, `transport.useCompression`, `metadatas.<name>` |

| Rule | Reason |
| --- | --- |
| Every other key and table is left out: another tunnel's proxy, `visitors`, `plugin`, `webServer` and `includes` among them. | frpc runs as root with the file, and a plugin or an admin port in a vendor's text opens the hub's files or a port the person never chose. |
| `<state>/<vendor>/` is mode 0700 and `frpc.toml` 0600. | The file holds the account's token. |
| The converge step fetches the config again only when a tunnel is picked and the file is missing, as on a box restored from `config/`. Otherwise frpc starts from the file it has. | The vendor is called when the person acts, and a restart of the hub calls neither vendor. |

### frpc on the hub

| | Linux | macOS and Windows |
| --- | --- | --- |
| Runs as | the unit `neutrino_hub_<way>.service`, `<way>` being `frps`, `sakurafrp`, `openfrp` or `chmlfrp`, as root, the way the relay's `ssh` runs | a child of the supervising service named `<way>` |
| Start line | `/opt/neutrino/hub/bin/frpc -c <state>/<way>/frpc.toml`, written in the unit template, so no drop-in exists | the carried `frpc` beside `nhub`, with the same `-c` |
| Starts | while the way in is on, a tunnel is picked or a server named, and the file exists; the unit carries `ConditionPathExists=` on the file | the same |
| Restarts | `Restart=always`, `RestartSec=10` | the supervisor's backoff, `SYSTEM_CHILD_RESTART_MIN_S` 1 doubled up to `SYSTEM_CHILD_RESTART_MAX_S` 60 |
| Log | the unit's journal | `<way>.log` under the log root |

Turning the way in off and forgetting the credential stop frpc and delete
`frpc.toml`; picking another tunnel stops frpc, writes the new file and
starts it. Removing the package stops the four units and removes them with
the others. `nhub reset all` stops them before it replaces `config/`, as it
stops every unit the hub started, and the state root's clearing takes each
`<state>/<way>/`.

### The loopback listeners

The hub serves the channel on one more listener per frp way in, on IPv4
loopback alone: `127.0.0.1:18443` for SakuraFrp
(`FRP_SAKURAFRP_LOOPBACK_PORT`), `127.0.0.1:18444` for OpenFrp
(`FRP_OPENFRP_LOOPBACK_PORT`), `127.0.0.1:18445` for ChmlFrp
(`FRP_CHMLFRP_LOOPBACK_PORT`) and `127.0.0.1:18446` for the own frp server
(`FRP_SERVER_LOOPBACK_PORT`), and one for Cloudflare Tunnel,
`127.0.0.1:18447` (`CLOUDFLARE_LOOPBACK_PORT`); the table of the five is
`TRANSPORT_LOOPBACK_PORTS`. Each is a listener of the transport, open whether
its way in is on or off
([../transport.md](../transport.md), "Where the port is reached"), so turning
a way in on or off restarts nothing; only frpc or cloudflared on the hub
reaches it. None is in the firewall's table, since only the hub itself
reaches loopback. A connection port or a panel port set to one of the three,
or to cloudflared's metrics port 18448, is refused with
`port_already_in_use {value}`, open or not. A listener another
program's socket keeps from opening, which `neutrino_transport probe` of
`127.0.0.1:<port>` finds, gives its way in the state `loopback_port_taken`.

### The frp states

The hub checks a picked tunnel from outside, on the relay's timing: 5
seconds after frpc starts and every 60 seconds after that, it dials
`<public-host>:<public-port>` with `neutrino_transport probe` and its own
static public key, which completes a handshake within 10 seconds when the
node reaches this hub. The three constants are `FRP_CHECK_FIRST_S`,
`FRP_CHECK_INTERVAL_S` and `FRP_CHECK_TIMEOUT_S` in `modules/frp/constants.py`.

| `state` | When |
| --- | --- |
| `disabled` | `is_enabled` is false |
| `not_signed_in` | a vendor on, and `credential` is empty |
| `not_configured` | the own frp server on, and `host` is empty |
| `vault_locked` | on, and the vault cannot open `credential`, or the own frp server's `token` |
| `no_tunnel` | a vendor on and signed in, and no tunnel is picked: the card reads **Enabled, not connected** |
| `loopback_port_taken` | on, and the vendor's loopback listener could not open |
| `config_failed` | a vendor's tunnel is picked, the file is missing, and the vendor did not return the tunnel's config: the tunnel is gone, the credential is refused, or the vendor did not answer |
| `connecting` | frpc runs and no check has finished since it started |
| `connected` | frpc runs and the last check met the hub's own key |
| `proxy_refused` | frpc runs and the last line it wrote about the tunnel holds `start error`: the node refused the tunnel, as for a remote port in use, a tunnel turned off at the vendor, or a port the own frps's `allowPorts` leaves out |
| `port_closed` | frpc runs, the last check got no answer or another key, and no `start error` follows frpc's last start |
| `login_failed` | frpc exited after writing `login to the server failed`, and the line holds no connection error: the node refused the account's token, or the own frps refused the token or its absence |
| `unreachable` | frpc exited for any other reason, a login that failed on `dial tcp`, `i/o timeout` or `connection refused` among them |

An exit is judged by the last lines frpc wrote, read from the unit's journal
on Linux and from the way in's log on macOS and Windows. The state view
carries the last of those lines, or the failed check's reason, as
`last_error`.

A tunnel whose `local_port` is not the connection port keeps running, since
frpc dials the loopback listener. Its section shows the sentence
`ui.overlay.frp_port_mismatch` until the person changes the tunnel's local
port at the vendor and applies the tunnel again. A change of the connection
port on the **Network** page is how this comes about
([../protocol.md](../protocol.md), "Three ports, two audiences").

### The frp addresses

While a tunnel is picked, or the own frp server is named,
`tcp://<public-host>:<public-port>` is in `urls`, in every link and in every
agent's and client's state, whatever the state; an IPv6 host is written in
brackets. After DDNS's name come the own frp server's, then SakuraFrp's,
OpenFrp's and ChmlFrp's, and the relay's is the last `tcp://` member;
Cloudflare Tunnel's `cf://` address alone follows it. The client's state
names each frp address as `frps_url`, `sakurafrp_url`, `openfrp_url` and
`chmlfrp_url`.

| Rule | Reason |
| --- | --- |
| The frp addresses sit with the relay's, after every address of the hub's own. | Each is a path through another server, which a client ranks below the hub's own addresses. |
| The relay's address stays the last `tcp://` member of `urls`. | Clients already rank it last, and an agent that reached the hub only through the relay keeps the same order. |

A socket through a frp node or the own frp server arrives at that way in's
loopback listener from `127.0.0.1`. Its scope is `link`, and its
`reached_through` is `frps`, `sakurafrp`, `openfrp` or `chmlfrp`, by the
listener it came in on ([../protocol.md](../protocol.md), "The address a
caller is given"). A way in's `client_count` on the **Access** page is the
number of online clients whose `reached_through` is its key.

### OpenFrp's terms

| Rule | Reason |
| --- | --- |
| OpenFrp's section shows `ui.overlay.openfrp_openapi` and `ui.overlay.openfrp_notice` where the person reads them without opening anything. | OpenFrp's terms ask a third-party client to state that it uses the OpenFrp OPENAPI and that OpenFrp supports only its nodes. |
| Every request to a vendor carries `User-Agent: Neutrino/<version>`, `FRP_USER_AGENT`. | OpenFrp's terms ask a client to name itself, and the same header serves every vendor. |
| The hub calls a vendor only for the calls on this page: the key check or the login, the tunnel list, a tunnel's config at the apply and when its file is missing, and ChmlFrp's renewal before one of those. It makes no check-in and no call on a timer. | OpenFrp's terms forbid an automatic check-in, and a call nobody asked for is load on a free service. |

## ChmlFrp's API

ChmlFrp's API at `FRP_CHMLFRP_API`, `https://cf-v2.uapis.cn`, answers every
call with HTTP 200 and a JSON body `{code, state, msg, data}`; `code` 200 is
a success. A token it refuses answers `code` 401 and `msg` `无效的登录状态`,
and a call with no token `code` 400, both recorded on 2026-12-22. The hub
reads `code` 401 or HTTP 401 as a refused access token, renews it once and
asks again, and a second refusal is `frp_not_signed_in`; it reads 400 and 403
as `frp_credential_refused` and any other code as `frp_vendor_unreachable
{title, detail}`, the detail being the code and `msg`. The access token
travels in the `Authorization` header, as ChmlFrp's own launcher sends it, so
it is in no URL. ChmlFrp asks the account to pass its real-name check before
a tunnel can be made.

QZhua Account, at `https://account-api.qzhua.net`, is a standard OAuth
server. The hub calls two endpoints of its discovery document, each a form
`POST` with `client_id` and no secret: `FRP_CHMLFRP_DEVICE_URL`,
`/oauth2/device_authorization`; `FRP_CHMLFRP_TOKEN_URL`, `/oauth2/token`,
with the device grant while a login waits and the refresh grant after. A
device code answers with `verification_uri_complete`, the user code in it,
`expires_in` 300 and an `interval` of 5 or none, and a confirmed login with
a refresh token and an access token of `expires_in` 599, measured on
2026-12-23. The refresh grant rotates the refresh token. While the person
has not confirmed, the token endpoint answers 400 with `error`
`authorization_pending`; `expired_token` ends the login as `timed_out`, and
any other error ends it as `failed`. A refresh refused with 400 or 401 and an
`error` is `frp_not_signed_in`. The device authorization endpoint refuses the
`openid` scope, so the hub asks for `offline_access chmlfrp_api` alone.

## The own frp server

The own frp server is an frps the person runs on a server with a public
address. frpc on the hub logs in to it and asks it to open one TCP port, and
every connection to that port reaches the hub's loopback listener. The hub
calls no API: the person states the server and the hub renders frpc's file
from it.

`config/overlay/frps.json` holds it:

| Key | Holds |
| --- | --- |
| `is_enabled` | whether the way in is on; written by the **Access** page's switch together with the other ways in |
| `host` | the server's host name or IP address, empty for none |
| `server_port` | the port frps listens on for frpc, its `bindPort`, 7000 by default |
| `token` | the server's `auth.token`, sealed under the vault's data key; empty for none, and frpc then logs in without one |
| `public_port` | the port frpc asks frps to open, 8443 by default |
| `is_tls_enabled` | whether frpc reaches frps over TLS |

The way in is configured when `host` is set. A host that is neither an IP
address nor a host name of letters, digits, hyphens and dots is refused at
save with `frps_host_invalid {host}`, and a port outside 1 to 65535 with
`port_out_of_range {minimum, maximum, value}`.

frpc's file, `<state>/frps/frpc.toml`, mode 0600 under a 0700 directory as
a vendor's, is rendered from the file at every apply and written when it
differs:

```toml
serverAddr = "<host>"
serverPort = <server_port>
auth.token = "<token>"            # only while a token is stored
transport.tls.enable = <is_tls_enabled>
loginFailExit = true
log.to = "console"

[[proxies]]
name = "neutrino_hub_<public_port>"
type = "tcp"
remotePort = <public_port>
localIP = "127.0.0.1"
localPort = 18446
```

| Rule | Reason |
| --- | --- |
| The proxy's name carries the public port. | frps refuses a second proxy of one name, so two hubs on one server each keep their own port. |
| Saving the settings, and replacing or forgetting the token, writes the file and starts frpc again. Forgetting the token logs in with none, and a server that requires one ends frpc with `login_failed`. | The section's apply bar names the clients that reconnect, and the state then shows the server's own words. |
| The person's frps is the person's: the hub changes nothing there. Its `allowPorts` must hold the public port, and its firewall must pass the public port and `bindPort`. | A port frps does not allow ends in `proxy_refused` with frps's line, `port not allowed`. |

## Cloudflare Tunnel

Cloudflare Tunnel carries a client from Cloudflare's edge to the hub on the
person's own domain. cloudflared on the hub holds connections to the edge;
a client opens a WebSocket to the person's hostname, the edge hands it to
cloudflared, and cloudflared connects to the hub's loopback listener. The
person keeps a free Cloudflare account with a domain on it and pastes an API
token; the hub creates the tunnel, its ingress and the hostname's DNS record
itself, and adds `cf://<hostname>` to `urls` ([../transport.md](../transport.md),
"The address schemes"). The handshake runs end to end through the edge and
cloudflared, as through a frp node.

| Rule | Reason |
| --- | --- |
| The hostname carries no Cloudflare Access policy. | The hub admits a peer by its static key; an Access policy would ask a client for a browser login or a service token the transport does not carry. |
| The token needs Account / Cloudflare Tunnel / Edit, Zone / DNS / Edit and Zone / Zone / Read, and nothing else. The panel says so beside the field. | Those three are every call the hub makes. |
| The hub calls Cloudflare when the person applies or forgets the token, and lists the zones once after it starts. It makes no call on a timer. | Where the tunnel stands is read from cloudflared on the hub. |

Every hub package of both editions carries upstream cloudflared
(cloudflare/cloudflared, Apache-2.0) at one pinned version,
`CLOUDFLARED_VERSION` in `modules/cloudflare/constants.py`, with its sha256
for each system and architecture, as it carries frpc. A peer runs no
cloudflared.

`config/overlay/cloudflare.json` holds:

| Key | Holds |
| --- | --- |
| `is_enabled` | whether the way in is on; written by the **Access** page's switch together with the other ways in |
| `token` | the person's API token, sealed under the vault's data key; empty for none |
| `account_id` | the account the zone belongs to, which the tunnel is created in |
| `zone`, `zone_id` | the domain the hostname sits in, and Cloudflare's id of it |
| `subdomain` | the name before the zone, one or more DNS labels; the zone itself is not offered |
| `tunnel_id`, `tunnel_name` | the tunnel the hub created, `neutrino-<hub name>-<four hex digits>` |
| `tunnel_token` | the token cloudflared runs the tunnel with, sealed under the vault's data key |
| `record_id` | the id of the hostname's CNAME record the hub created |

The way in is set up when `tunnel_id`, `tunnel_token`, `record_id`, `zone`
and `subdomain` are all set.

### Setting the tunnel up

The section's apply sends the token, the zone and the subdomain together.
With a token, the hub lists its zones with `GET /zones`, and stores the
token only when Cloudflare answers; the zones fill the picker. With a zone
and a subdomain that name a hostname not set up yet, it then runs, each step
storing what it created:

1. `GET /zones/<zone>/dns_records?name=<hostname>`: a record of that name the
   hub did not create refuses the apply with `cloudflare_hostname_taken`.
1. `POST /accounts/<account>/cfd_tunnel` with `config_src: cloudflare`,
   unless the hub created a tunnel in that account before, and `GET
   .../cfd_tunnel/<id>/token`, kept sealed.
1. `PUT .../cfd_tunnel/<id>/configurations` with two ingress rules: the
   hostname to `tcp://127.0.0.1:18447`, and `http_status:404` for anything
   else.
1. `POST /zones/<zone>/dns_records`: a proxied CNAME of the hostname to
   `<id>.cfargotunnel.com`; the hub's record at an earlier hostname is
   deleted once the new one exists.

Then cloudflared starts again on the token and the converge step hands every
peer the new `urls`. Forgetting the token stops cloudflared, deletes the
record and the tunnel (after `DELETE .../cfd_tunnel/<id>/connections`), and
clears every key but `is_enabled`. A token Cloudflare refuses at that moment
deletes nothing there, and the hub forgets it all the same; Cloudflare not
answering keeps every setting, so the person forgets again later. Turning the
way in off stops cloudflared and keeps the tunnel and the record.
`nhub reset all` deletes the record and the tunnel the same way, after it
stops cloudflared and before it clears the token; a refusal or no answer is
printed, and the reset goes on.

| Rule | Reason |
| --- | --- |
| The tunnel's configuration is kept at Cloudflare (`config_src: cloudflare`), and cloudflared runs with the tunnel's token alone. | The hub writes no cloudflared configuration file, and a box restored from `config/` runs the tunnel with no call to Cloudflare. |
| A record of the hostname the hub did not create is never replaced. | It is the person's: a website or another service under the same name. |
| The refusals carry Cloudflare's own words as `detail`: `Cloudflare API <status>: <message> (<code>)`. | Cloudflare's message names the missing permission or the conflicting record better than a sentence of ours. |

### cloudflared on the hub

| | Linux | macOS and Windows |
| --- | --- | --- |
| Runs as | the unit `neutrino_hub_cloudflared.service`, as root, as frpc runs | a child of the supervising service, `cloudflared` |
| Start line | `/opt/neutrino/hub/bin/cloudflared tunnel --no-autoupdate --metrics 127.0.0.1:18448 run --token-file <state>/cloudflare/tunnel_token`, written in the unit template | the carried `cloudflared` beside `nhub`, with the same arguments |
| Starts | while the way in is on and set up; the unit carries `ConditionPathExists=` on the token file | the same |
| Restarts | `Restart=always`, `RestartSec=10` | the supervisor's backoff |
| Log | the unit's journal | `cloudflared.log` under the log root |

`<state>/cloudflare/` is mode 0700 and `tunnel_token` 0600; turning the way
in off and forgetting the token delete the file. An upgrade restarts the unit
when the carried cloudflared changed, as it does frpc's.

### The Cloudflare Tunnel states

The state is read from the settings, cloudflared's process and its metrics
at `127.0.0.1:18448/metrics`: `cloudflared_tunnel_ha_connections`, and
`cloudflared_tunnel_server_locations` for each connection's edge location.

| `state` | When |
| --- | --- |
| `disabled` | `is_enabled` is false |
| `token_refused` | Cloudflare refused the stored token at the last call; `last_error` holds its words |
| `hostname_taken` | the last apply met a record of the hostname the hub did not create |
| `not_configured` | on, with no token, or not set up |
| `vault_locked` | on, and the vault cannot open a token |
| `connecting` | cloudflared runs and holds no connection, or has not written a line yet |
| `connected` | cloudflared holds at least one connection; `connections` lists their edge locations |
| `failed` | cloudflared is not running and wrote a line; `last_error` is its last |

A successful apply or a forget clears `token_refused` and `hostname_taken`.

### The Cloudflare Tunnel address

While the way in is on and set up, `cf://<hostname>` is the last member of
`urls`, and only behind a `tcp://` member. A socket through the tunnel
arrives at its loopback listener from `127.0.0.1`; its scope is `link` and
its `reached_through` is `cloudflare`. Its `client_count` on the **Access**
page counts the online clients whose `reached_through` is `cloudflare`. The
panel's TLS certificate names the hub's own hosts and never the tunnel's
hostname, which Cloudflare's edge answers for with its own certificate.
A peer that reaches the hub only through the tunnel loses the `cf://`
address when the way in is turned off, and gets it back only through another
way in, since only the hub hands it `urls`.

## The agent port's limits

The agent port's limits, what counts as a failed admission and the pause on
`join` are in [transport.md](../transport.md), "What an unadmitted peer can
cost the hub". Each one counts the whole port, the loopback listeners included, and none is
keyed by a peer's address, because through the relay and the frp nodes every
peer arrives from loopback.

## The converge step

Everything derived from the set of overlays, the network and the proxy is
recomputed by one step, `PanelRuntime.converge_network`, and every writer
calls it: an overlay or the relay switched on or off, the EasyTier settings,
the relay's settings or its forgotten host key, a NetBird join, leave or setup
key, the Network page's writes, the Proxy page's apply,
and the address sampler when an overlay's device or the channel's address set
moved. It holds the router lock throughout, the lock the resident router unit
takes, and runs seven steps in this order:

| Step | What it does |
| --- | --- |
| 1 | The enabled engines start. An engine that was not running is given 20 seconds to hold an address before the step goes on. The relay's key file is written and the relay starts when it is on and configured. |
| 2 | EasyTier is restarted only when the text it would start with, its network file and its unit drop-in, differs from the text on disk, or when it is not running. The relay is restarted by the same test on its own drop-in, and when its key file changed. |
| 3 | `RouterStateController.reconcile_locked()`: the firewall, the policy route, the interfaces. |
| 4 | dnsmasq restarts only when its text changed. |
| 5 | xray restarts only when its text changed or it is not running. |
| 6 | Every online device is handed its state, whose share fence follows the new set. |
| 7 | Every client is handed its state, whose join material and addresses follow the new set. |

On macOS and Windows step 2 compares the start line the supervisor holds in
place of the drop-in, step 3 is the routing pass of "Outside Linux, the
system firewall", and step 4 does not exist.

The engines turned off stop after step 7, and so does the relay when it is
off or no longer configured. Each frp vendor's frpc and cloudflared then
start, start again or stop as their files say. A client reaching the hub through one of them is
handed the state that no longer names it while its socket still stands; the hub does not wait for it to answer. A step that fails
stops none of the steps after it, and the failures are raised together at
the end.

`nhub apply` runs the same steps from the command line without the two
pushes. A peer is handed its state when it next reports to a running panel.

## What dnsmasq gives a served network

dnsmasq's upstreams are the network's resolvers, the uplink's own
([proxy.md](proxy.md), "Where names resolve"): the ones a DHCP uplink's
lease names, or the rows a static uplink lists under its address, prefix and
gateway. The lease client still writes no `/etc/resolv.conf`; the hub reads
the resolvers out of the lease and renders them into dnsmasq. It reads the
lease file dhcpcd keeps, `/var/lib/dhcpcd/<interface>.lease`, a DHCP message
whose option 6 lists them, and asks `dhcpcd --dumplease` only where there is
no such file: Debian 12's dhcpcd 9.4.1, under its privilege separation,
answers the dump with nothing, and the box then fell back to the built-in
resolvers.

dnsmasq is the DHCP server and the resolver of every served network, and
nothing else on the box answers either. It gets one `dhcp-range` per LAN
whose DHCP is on, and every request is tagged with the interface it arrived
on, so the gateway and resolver options a device receives are that
interface's own address. It also answers `hub.neutrino.internal` with this
box's address on the network the query arrived from, one `interface-name`
per LAN under `localise-queries`, so a device on any served network reaches
the hub by that name whatever the address becomes.

The cache holds 5000 names. An answer, positive or negative, stays in it for
at least 300 seconds, whatever shorter TTL the upstream gave. Most names a
served network asks for resolve at the exit through xray, and a forwarded
query costs one exit round trip where a cached one costs under a millisecond.
The price of the floor is that a name whose address moves is followed up to
five minutes late.

A fixed address is one entry of `static_leases` at the top level of
`network.json`: a MAC, an address and an optional name, rendered as one
`dhcp-host` line after the pools. The address lies in a network that gives
out leases and is neither that network's own address, its broadcast address
nor the gateway's. It can sit inside the dynamic range, which dnsmasq then
keeps for that MAC, and a device holding a dynamic lease moves to its fixed
address at its next renewal. The name, when present, resolves on every
served network. The list is kept at the top level because `dhcp-host` is
global in dnsmasq and the address itself says which network it is in.

## What the proxy may divert

The proxy is one xray process, and the mode decides which traffic can reach
it. Three paths exist, each with its own mechanism, and none of them implies
another:

| Traffic | server | side_gateway | router | Diverted by |
| --- | --- | --- | --- | --- |
| Machines on a served network | no | yes | yes | the prerouting chain, into the TPROXY inbound |
| This box's own traffic | yes | yes | yes | the output chain on Linux, behind `is_local_proxy_enabled`, which returns xray's own packets, the hub's NetBird and EasyTier units' packets (matched by their cgroup), every packet another subsystem already marked and the UDP NetBird's WireGuard port sends, before anything is marked; the TUN on macOS and Windows, with the engines' endpoints routed past it ([proxy.md](proxy.md)) |
| The served networks' DNS | no | yes | yes | dnsmasq's only upstream, the xray DNS inbound |

`server` has no row for a served network because it serves none: no
interface holds a role, so there is no network to divert, and the panel does
not draw that switch in server mode on any system. What the panel reports
is a *scope*: off, unused, the served networks, this box, or both. On macOS
and Windows the box's own scope diverts through a TUN device rather than a
chain ([proxy.md](proxy.md), "The TUN on macOS and Windows"). No virtual
network's traffic is diverted: a client picks which hub serves its
requests, the hub is no overlay gateway, the talk between hubs is apart,
and an agent runs no TUN ([proxy.md](proxy.md), "How a client uses a
hub").

There is no master switch above these: each scope is its own switch, and
off is all of them off, the honest state for finding out whether the proxy
is what is broken. What every scope shares is the need for an exit: switched
on with no enabled node it renders as off, and the panel writes the switch
back rather than showing a proxy that is not there. The forwarded machines'
DNS follows the forwarded scope, because the queries belong to the traffic.

### The engines and the proxy are independent

The two overlay engines and xray share one box and never one path. NetBird
and EasyTier reach their servers, relays and peers from the uplink directly,
whatever the proxy's switches say, and the proxy's hub-itself scope diverts
only the box's other processes. On Linux the `output` chain holds that line,
row by row, in this order:

| Row | What it lets through untouched | Why it exists |
| --- | --- | --- |
| `meta skuid <xray> return` | xray's own connections to the exit nodes | xray reaching xray would loop |
| `meta mark 0xff return` | packets xray hands back | the same loop, closed from the other side |
| `ip daddr @reserved_v4 return` | anything for a private address, the overlays' subnets among them | an overlay peer or a served machine is never an exit's business |
| `socket cgroupv2 … neutrino_hub_netbird.service accept`, the same for EasyTier | what the two engine processes send: management, signal, relay, EasyTier's tunnel | the engines are the way in; routed through an exit they would arrive from the exit's address and the peer's NAT would drop them |
| `meta mark != 0 return` | every packet some other subsystem marked before ours, NetBird's kernel WireGuard with its fwmark among them | a kernel device sends from no socket, so no cgroup row names it |
| `udp sport <NetBird WireGuard port> return` | the kernel WireGuard's UDP on a box whose device carries no mark | the same packets, named a second way |
| `meta l4proto { tcp, udp } meta mark set 0x1` | the rest: the hub's downloads, CLIProxyAPI, the panel, any process a person runs | this is the scope |

Three things are measured when this is doubted, on the box itself: the
engines' sockets in `ss -tunp` bind the uplink address and not loopback;
`tcpdump -ni lo` over fifteen seconds shows no packet on the engines' ports
and none on the WireGuard port; and a plain `curl` from the box still answers
through the exit. NetBird's own candidate choice is kept honest the same
way, by the interface blacklist above: a candidate on a device the box made
would send replies the uplink's NAT drops.

## When no exit answers

A dead exit is a dead resolver: names resolve at the exit by design, so with
every enabled node unreachable the traffic sent to the proxy fails *and* so
does every name the forwarded machines ask for, including the ones the
direct list would have answered locally. Measured on Debian 12 with one
unreachable node, proxy on: `dig @<lan address> example.com` returns nothing
at all.

`is_direct_fallback_enabled` is the answer to that, and it is the person's to
give rather than a default, because the two ways of being wrong are not equal.
Failing costs connectivity. Falling back costs the thing the proxy was for:
traffic nobody meant to send in the clear leaves under this machine's own
address. A personal appliance whose main use is reaching past a censor must
not do the second quietly, so it is **off** unless somebody turns it on, and
the panel names the state either way: the strip reads `lan → no exit` when
there is nothing to go out through.

Turned on, two things change together:

| Half | Mechanism | Why not the obvious one |
| --- | --- | --- |
| Traffic | `fallbackTag: direct` on the balancer | xray's own; nothing to build |
| Names | dnsmasq gets `strict-order` and the direct resolvers as the upstreams behind xray | letting DNS fall back through the balancer would query the *remote* resolver in plaintext, which in the network this exists for is answered wrongly rather than not at all |

`strict-order` is what makes the second upstream a fallback rather than a
race: without it dnsmasq asks both and every query leaks to the direct
resolver in normal operation.

Measured on the same box, one unreachable node, before and after:

| | LAN DNS | Proxied traffic |
| --- | --- | --- |
| Fallback off | no answer | fails |
| Fallback on | answers | leaves through the WAN |

## More than one way out, and the proxy

xray's egress sockets use the main routing table like any local process, so
the proxy follows whatever the uplinks decide and needs no rules of its own.
Under failover its node connections leave by the active uplink and move when
that changes. Under balance the multipath default route spreads them per
connection, ports in the hash, exactly as it spreads the direct-list traffic
beside them. A `backup_only` uplink stays dark for the proxy for the same
reason it stays dark for everything: the metric bands, not a proxy rule.

An uplink that comes alive raises a link or address event, and the router
unit rebuilds the multipath route on it. Two limits are accepted rather than
solved. An uplink's health is carrier and an address, nothing more: a line
that is up but going nowhere keeps its share until its carrier drops, because
measuring throughput means probing, and a ranking that follows a probe flaps.
And a change that raises no link, address, route or rule event, such as
another tool rewriting nftables, stays until the next event or apply.

## The traffic history

The Dashboard's traffic history is the hub's own count, by one mechanism on
Linux, macOS and Windows. The hub reads the interface byte counters once a
second for the live chart, and adds each reading's difference to totals it
keeps in memory for every interface but loopback, by hour, by day and by
month. Every 5 minutes it writes the totals, the last counters it read and
the machine's boot time to `traffic_history.json` under the state root
([../general/files.md](../general/files.md)). `GET /api/hub/dashboard/history` serves the
totals of the interface the history card draws.

| Rule | Reason |
| --- | --- |
| Hourly totals are kept 8 days, daily totals 13 months and monthly totals 10 years; older ones are dropped at the write. | Every window the card offers fits inside them, and the file stays small. |
| An interface the counters have not shown for 8 days is dropped from the file with all its totals at the next write; the interface the card draws stays while the card draws it. | A container's veth pair and other short-lived interfaces would otherwise keep their months for 10 years. |
| A power loss costs at most the 5 minutes since the last write. | A write every second wears the disk for the sake of a chart. |
| A reboot is told by the boot time, `psutil.boot_time()`, differing from the saved one. After a hub restart without a reboot, the first reading adds its difference from the saved last counters. | The kernel kept counting while the hub was down, and those bytes are the person's traffic. |
| After a reboot the counters start again from zero, and the hub counts from their first reading. | The counters before the reboot are gone, and the totals hold everything up to the last write. |
| No other program counts for the hub, on any system. | One mechanism draws one chart everywhere. |

## What gets a role, and what does not

This is a developer's hub, not a router distribution. The machines it runs on
are laptops, Raspberry Pis and self-built NAS boxes, and the list of interface
kinds it drives is short on purpose. It is a whitelist: anything not on it is
left exactly as it was found, whoever put it there.

| Kind | Driven | What it may be |
| --- | --- | --- |
| A wired port | yes | uplink, served network, or a trunk carrying VLANs |
| A Wi-Fi radio | yes | joins a network as an uplink, or publishes one through hostapd |
| A 4G/5G card in MBIM or ECM mode | yes | uplink only |
| A VLAN on a trunk | yes | the gateway builds it, so it holds a role like a port |

The card is on the list because it costs nothing and somebody will have one:
a metered link kept dark until the wire fails is what `intent: backup_only`
already exists for. In MBIM or ECM mode it presents an ethernet interface and
takes a DHCP lease exactly like a wire, so `dhcpcd` drives it with no machinery
of its own. It is uplink-only because a carrier hands up one address with no
network behind it. **The hub does not bring the bearer up**: no APN, no PIN,
no AT commands. Something else establishes the connection, and the hub uses the
interface once it carries one.

Everything else is left alone, and each for its own reason:

| Not driven | Why |
| --- | --- |
| A modem in QMI raw-IP mode | its address comes out of the bearer over QMI rather than from a lease, so nothing here can put one on it |
| PPP and PPPoE dialling | `pppd`, a chat script and credentials, for a link almost nothing still uses |
| Bluetooth tethering | `bnep0` carries no device of its own, and a 1 Mbit link is not an uplink to build on |
| A bridge, a bond, a team | somebody made it; the hub does not take a port that is already owned |
| docker's, podman's and libvirt's interfaces | theirs |
| The overlay's `wt0` | the hub's, driven by the NetBird module rather than here. It carries no role and takes no address from the hub; what it does have is an exposure row, because that is a firewall question rather than a role |
| The proxy's TUN (`utun225`, `neutrino_tun`) | the proxy's, driven by the TUN module. It is no interface the hub exposes, counts among its LAN networks, or advertises to an overlay as a route; its /30 appears nowhere but in the TUN's own state |
| The desktop client's files adapter (`neutrino_files`) | the client's, made on Windows to mount shares, and named by the client's own constant. On every system it is left out where the proxy's TUN is: it is no row on the **Network** page and never exposed, in a link's `urls`, a wake target, in the firewall's rules or among Direct's enabled interfaces |
| CAN, IEEE 802.15.4, InfiniBand | buses, not ports. A CAN adapter offered as a way to the internet is worse than one not shown |

Adding a kind means being able to drive it end to end. Half-driving one is how
a page comes to offer a role that fails after an SSID, a passphrase and a save.

### The access point's country

A Wi-Fi radio that publishes a network carries `ap_country_code` beside its
SSID and band: two capital letters, an ISO 3166-1 country, or empty. On
apply the hub sets the system's regulatory domain to that country, and the
hostapd configuration it renders holds `country_code=<code>` and
`ieee80211d=1`.

| Rule | Reason |
| --- | --- |
| The 5 GHz band (`ap_band` `a`) is chosen only with a country code set. `POST /api/hub/network/interface/set` rejects 5 GHz with an empty country with `network_invalid {field: country_code, name}`, and the hostapd renderer emits no 5 GHz configuration without a country. | Which 5 GHz channels a radio uses, and at what power, is set by the country's law; a radio left in the world domain cannot use them, or breaks that law. |
| With no country code the access point runs on 2.4 GHz. | The world domain allows the 2.4 GHz channels the renderer uses on every card. |

## Handing a machine back

Two rules, and both have a way of being got wrong that leaves somebody locked
out of a box they are holding.

**Hand back before the configuration is replaced.** `nhub reset all` copies
every example over the real file, and the real file is the only thing that
says which radios and which uplinks the hub had units running on. Undo the
network first, while `config/` still names them; afterwards there is nothing
left to read and the units stay up on a box that has forgotten it started them.

**Lease clients are found in systemd, not in `config/`.** A VLAN that is
removed or disabled leaves no name behind, so its device's
`neutrino_hub_dhcpcd@<device>` is stopped and disabled before the device is
deleted. `nhub stop` and the hand-back then stop every instance of that unit
that systemd lists in any state, or that is enabled, and not only the ones
`config/` names or `is-active` reports: a lease client whose device is gone
sits in `activating (auto-restart)` and restarts forever.

**A reset takes no address off anything.** Nothing the hub configured is
un-configured: every interface keeps the address it has, and only the things
the hub *started* are stopped. An interface losing its address during a reset
is how the box drops the session that asked for the reset, and on a machine
somebody is holding in another room, that is the whole box gone.

Nothing has to be restored, because nothing was taken away: the managers that
were stood down are started again from a note of which ones they were, and no
file of theirs was ever read or written. The dhcpcd unit the hub's own
dependency enabled is the one stood-down unit left disabled ("The system's
dhcpcd unit").

The resolver file is the one file put back. Router mode replaces
`/etc/resolv.conf`, and the first write copies what was there to
`resolv.conf.original` under the state root, a symlink as the same symlink.
The file names the box's own dnsmasq: the first served network's address, or
`127.0.0.1` on a router that serves no network, where dnsmasq answers on
loopback alone.
Handing back links the file to the stub of `systemd-resolved` when that unit
is enabled. Otherwise it puts the copy back and deletes it, and with no copy
it writes the network's resolvers, so the
machine still has a resolver that answers. A box that entered router mode
under 0.3.1 has no copy: its reset writes the direct resolver, and the file it
had before is lost.

An uplink's address does change once that manager is running again, and it is
the manager that changes it: it asks for a lease under its own client identity
and is given back the one it had, which is the address the machine held before
the hub ever ran. Measured on Debian 12: the box arrives on `.60`, the hub's
own client takes `.61` (a different client identity is a different lease),
and `systemd-networkd` is on `.60` again a second after the reset. The rule is
about what the hub removes, and the hub removes nothing.

## Three engines, uniform everywhere

| Layer | Engine | Why it, and not a manager |
| --- | --- | --- |
| Address, route, VLAN | `ip` | the same command on every distribution |
| Joining a wireless network | `wpa_supplicant` | `ip` cannot do a WPA handshake (association is L2), and this is what NetworkManager drives anyway |
| A lease on an uplink | `dhcpcd` | ~22 kB, and Raspberry Pi OS ran it as the *only* manager for years, so standalone is its designed use |
| Serving a network | our dnsmasq and hostapd units | already ours, already driven this way |
| NAT, forwarding, policy routing | our nftables ruleset and `ip rule` | already ours |

The routing half and the addressing half work the same way. `routes.py`
calls `ip` for the default route, the `fwmark` rule and table 100, and
`RouterDefaultRouteApplier` installs its own multipath default route at a
metric that beats whatever else is there. Addressing goes through `links.py`
with `ip`, the Wi-Fi scan and join through `supplicant.py` with
`wpa_supplicant`, a published access point through `wifi.py` with hostapd, a
lease through `dhcp_client.py` with `dhcpcd`, and what the panel's Network
page reads through `link_status.py` with `ip`. No part of the layer calls
`nmcli`.

Each engine is driven the way dnsmasq already is: our configuration, our
state, nothing of theirs.

- `wpa_supplicant`: rendered config under `/var/lib/neutrino/hub/generated/`, one
  unit per radio, on the pattern `neutrino_hub_hostapd@.service` already sets.
- `dhcpcd`: `-f` our own config so `/etc/dhcpcd.conf` is never read (on a
  Raspberry Pi that file may hold somebody's static address), and its hooks
  turned off. Measured on Debian 12, it ships `20-resolv.conf`, `30-hostname`
  and four time-sync hooks; left on, it is not an engine that fetches a lease,
  it is a second manager with opinions. Its lease database stays where dhcpcd
  puts it: 9.4.1 has no runtime override, the directory being fixed when it is
  built, so `/var/lib/dhcpcd` holds the leases. That is regenerable state, and
  the machine's own client is stopped before ours starts.

  The package to depend on is `dhcpcd-base`, which is the binary with no unit,
  the same split `dnsmasq-base` is taken for. Ubuntu 22.04 has only
  `dhcpcd5`, which brings a unit the hub's package disables ("The system's
  dhcpcd unit").

Both are ordinary dependencies, because installing neither takes anything over
apart from that unit.
Measured on 2026-09-01: Fedora and Arch enable nothing at all, and Debian
enables one unit, `wpa_supplicant.service`, which runs

```text
/sbin/wpa_supplicant -u -s -O "DIR=/run/wpa_supplicant GROUP=netdev"
```

It takes no `-i` and no `-c`, so it holds no interface and no configuration and waits
on D-Bus for a manager to name one. There is no manager to: NetworkManager is
not a dependency. Its control sockets are in `/run/wpa_supplicant` and the
hub's are in `/run/neutrino/hub/wpa_supplicant`, so the two never meet.

What does hold a radio is `wpa_supplicant@<interface>.service`, the templated
unit systemd-networkd and ifupdown start per interface, and that is what
router mode stands down, one per radio it takes, rather than the machine-wide
one that owns nothing.

One thing NetworkManager gives away that this has to earn: **an address
survives a reboot because something reapplies it.** That is
`neutrino_hub_router.service`, a resident unit started after
`network-pre.target` and before anything the hub serves. It applies the
routing state from `config/` when it starts, and again on every link,
address, route or rule event that moves what it tracks. Each step stands
alone:

| Result | Meaning |
| --- | --- |
| `applied` | the step changed the kernel |
| `unchanged` | the kernel already matched |
| `pending` | a precondition is missing, such as a port that is down or a lease not yet held, and the event that supplies it runs the step again |
| `failed` | the kernel refused; the step is tried again on the next event or apply |

A failed step keeps the kernel state it had, and the steps after it still
run. The unit tells systemd it is ready once the firewall step has run,
before any step that starts a unit ordered after it. Stopping it tears
nothing down, so a restart leaves no gap in the firewall. Removing the
package and `nhub reset all` hand the firewall back, firewalld's entries
included.

### The system's dhcpcd unit

The hub's dependency `dhcpcd-base | dhcpcd5` installs `dhcpcd5` on Ubuntu
22.04, the one supported release without `dhcpcd-base`. The maintainer script
of `dhcpcd5` enables `dhcpcd.service` and starts nothing. From the next boot
that unit runs dhcpcd on every interface, beside the machine's own manager.

Measured on 2026-10-28 on Ubuntu 22.04 in `server` mode, with a static address
under systemd-networkd and no DHCP server on the wire. At boot dhcpcd put a
169.254 address on the port and replaced the default route with one over that
address. It also claimed the Podman bridge and each container's veth link.
The box lost the outside and its resolver.

| Rule | Reason |
| --- | --- |
| The `.deb`'s postinst, at every `configure`, disables `dhcpcd.service` when a package the hub names for dhcpcd (`dhcpcd-base`, `dhcpcd5`) ships the unit and apt marks that package automatically installed. | The automatic mark records that a dependency brought the package in. apt writes it before dpkg runs any postinst, and a hub first installed as 0.5.2 still has it at its upgrade. |
| A machine whose `dhcpcd.service` is its own manager keeps it. | On Debian 12, Ubuntu 24.04 and Raspberry Pi OS bookworm the unit belongs to `dhcpcd`, a package the hub does not name. A `dhcpcd5` installed by hand is marked manual. |
| The test reads apt's record of who installed the package, and no other manager's state. | A manager can be active and drive no ethernet: Ubuntu ships NetworkManager restricted to Wi-Fi and WWAN ("What was measured"). A test of what is active reads it as a second manager beside dhcpcd. |
| The unit is disabled and never stopped. A client already running keeps running until the next boot. | `dhcpcd5` never starts its unit at install, so on a first install it has not run. On a box where it runs, a stop with Ubuntu's `persistent` leaves every address and route dhcpcd set, which repairs nothing. A stop without `persistent` takes off every address dhcpcd set, and one of them can be the address the upgrading session uses. |
| The rule holds in every mode. | The dependency is installed in every mode. In `router` mode a takeover already masks a running client, and a disable of a masked unit changes nothing. |
| The hand-back unmasks this unit and disables it, and never starts it. | A takeover under 0.5.2 masked the running client with the machine's manager and recorded both. Started again, it runs beside the manager it was stood down with. |
| The `.rpm` and the Arch package have no such step. | The `dhcpcd` of EPEL and of Arch ships its unit disabled: the RHEL presets disable a unit they do not name, and pacman enables none. |

### Neither engine's configuration can be checked before it is applied

`nft -c` and `dnsmasq --test` validate a render before anything is restarted,
and there is no equivalent for these two. dhcpcd has `--test`, which is not
one: measured on 9.4.1, `dhcpcd --test <interface>` segfaults with no
configuration given at all, so it says nothing about ours. wpa_supplicant has
no dry run; a bad file is discovered when it will not start.

What stands in for it is that both files are rendered by pure code with tests
of their own, and that a unit which will not start is a unit whose journal says
why. Do not add a validation step built on `--test`.

## Why not render NetworkManager's files instead

Writing `.nmconnection`, `netplan` YAML and `.network` files is the more
conventional answer, and it has real advantages: the machine's own tooling
keeps working, the engines' behaviour (carrier, renewal, roaming, WPA3) is
inherited free, persistence across reboot is free, and it is one more renderer
in a codebase built out of renderers. It is also incremental, where this design
is a single larger step.

It was not chosen because of what varies. NetworkManager, netplan,
systemd-networkd and iwd are still moving, and so is the map from
distribution to manager: Ubuntu went ifupdown → netplan, Fedora ifcfg →
keyfile, Raspberry Pi OS dhcpcd → NetworkManager between two releases, Arch is
drifting to iwd. Building there is not one implementation per distribution; it
is one per manager, times a mapping that changes under us, and each change
fails silently: a netplan key that is no longer read is accepted and ignored.
`ip`, `wpa_supplicant` and DHCP on the wire have not moved in fifteen years.

Two further costs decided it. **Only NetworkManager can reapply without
dropping the link**, so the panel's Save would cut the operator off on three
backends out of four. And writing into directories another program owns is
where every bug in this area came from. The loops below are permanent for
anything living inside them, rather than something met once.

The same reasoning is why no serious Linux router builds on NetworkManager:
OpenWrt's netifd drives `ip`, `wpa_supplicant` and a DHCP client directly, and
VyOS renders its own configuration to `ip` and frr.

The amount of logic we write is the same either way: deciding what the
address, the route and the association should be. The difference is only
whether the floor under it is stable.

## What is never touched

**Their configuration is read, never written.** The hub does not edit, move or
delete a NetworkManager profile, a netplan file or a `.network`. In router
mode the manager is stopped, and a stopped manager's files are inert,
so nothing has to be backed up, emptied or put back, and `nhub reset all` is
stopping ours and starting theirs. The whole class of failure that comes from
restoring somebody's configuration tree (merge or replace, a directory copied
into itself, a mirror file regenerating what was removed) does not arise.

### Where a machine already keeps its Wi-Fi keys

| Store | Read from | What it holds |
| --- | --- | --- |
| NetworkManager | `/etc/`, `/run/` and `/usr/lib/NetworkManager/system-connections/*` | INI keyfiles; `psk-flags` says whether the passphrase is in the file or in the desktop's keyring |
| netplan | `/run/netplan/wpa-<interface>.conf` | what it renders from the passphrase in its own YAML, in supplicant format, so reading it needs no YAML parser |
| iwd | `/var/lib/iwd/<ssid>.psk` and `.open` | the network's name is the filename; the key is `PreSharedKey` or `Passphrase` |
| wpa_supplicant | `/etc/wpa_supplicant/*.conf` | already the format the hub renders; what Raspberry Pi OS wrote for years |

Two things in netplan's own output broke a parser that had only read files
people wrote, and both failed silently: it writes every SSID in
wpa_supplicant's printf form, `ssid=P"name"`, and it names three key managements
at once, `key_mgmt=WPA-PSK WPA-PSK-SHA256 SAE`. Read as a single value that
matches no scheme, so every network on an Ubuntu machine was dropped as
enterprise without a word. The fixture in `test_credentials.py` is that file,
captured rather than written from memory.

Not read: ConnMan, netctl, and NetworkManager's older ifcfg files. Each is a
format of its own for a manager these machines are unlikely to be running, and
a network that is not inherited costs one prompt rather than a failure.

**Credentials are inherited read-only.** NetworkManager keeps a wireless
password in `/etc/NetworkManager/system-connections/<name>.nmconnection`, mode
0600, and `psk-flags` says where it really is: `0` means the passphrase is in
the file in plaintext, which is what `nmcli` and netplan produce; `1` means it
is agent-owned and lives in the desktop's keyring, and the file has none. The
hub reads the first kind to render its own supplicant config, and asks once for
the second. `wpa_supplicant.conf` is already the format we want, and iwd keeps
its own under `/var/lib/iwd/`. A read that fails costs one prompt, and
association either succeeds or reports why. There is no silent half-import,
which is the only reason inheriting is safe here.

## What was measured

On pristine cloud images, 2026-09-01.

| Image | Configures interfaces | Resolves | Writes config |
| --- | --- | --- | --- |
| Ubuntu Server 24.04 | systemd-networkd | systemd-resolved | cloud-init → netplan |
| Debian 12 cloud | NetworkManager | systemd-resolved | cloud-init |
| Fedora 44 | NetworkManager | systemd-resolved | cloud-init → NM keyfiles |
| AlmaLinux 9 | NetworkManager | nothing | cloud-init |
| Arch | NetworkManager **and** systemd-networkd, both live on one link | systemd-resolved | cloud-init |
| Raspberry Pi OS ≤ Bullseye | dhcpcd | nothing | `/etc/dhcpcd.conf` |

Three traps, each found by a machine and not by reading:

**Ubuntu ships NetworkManager that will not touch ethernet.**
`/usr/lib/NetworkManager/conf.d/10-globally-managed-devices.conf` restricts it
to wifi and wwan, so every `nmcli connection up` fails with `No suitable device
found for this connection (device is strictly unmanaged)`.

**Disabling a manager does not keep it down.**
`systemd-networkd.service` is `TriggeredBy=systemd-networkd.socket`: stop the
service and the socket starts it again, leaving two managers after a takeover
that reported success. Stopping means masking. Unmasking therefore has to come
before enabling, since a masked unit can be neither enabled nor started.

**Ubuntu mirrors NetworkManager edits back into netplan.** `nmcli connection
modify` on a netplan-managed connection writes `/etc/netplan/90-NM-<uuid>.yaml`,
which regenerates that configuration into `/run` on every boot, including long
after whatever wrote it is gone.

**A dependency is a change to the machine.** Declaring `network-manager` was
enough to break the promise `server` and `side_gateway` make, with no line of the hub's own
code running: on a pristine Debian 12 managed by systemd-networkd, dpkg
configured it at 02:29:52 and four seconds later it had claimed the interface,
taken a second DHCP lease, installed a second default route and made itself
default for DNS, before the wizard asked its first question. Ubuntu passed the
same test only because it ships
`10-globally-managed-devices.conf`, which is luck rather than design. Nothing
in `SYSTEM_RUNTIME_PACKAGES` may manage a network, and on Debian even dnsmasq
is taken as `dnsmasq-base`, the same binary with no unit to start.

## The probe table

What the machine is running now, so router mode knows what to stop and the
other modes know to leave it alone. Each manager is probed by its units,
`systemctl is-active` on each, and never keyed off the distribution: a
Raspberry Pi trips `dhcpcd` on one release and nothing on the next, and that
is the same code path. The table is `STACK_MANAGERS` in
`modules/router/stack.py`.

| Manager | Probed by, any one active |
| --- | --- |
| `NetworkManager` | `NetworkManager.service` |
| `systemd-networkd` | `systemd-networkd.service` or `systemd-networkd.socket`, which starts the service again |
| `ifupdown` | `networking.service` |
| `dhcpcd` | `dhcpcd.service` |
| `connman`, `netctl` | `connman.service`, `netctl.service` |
| `iwd` | `iwd.service`, since it and `wpa_supplicant` cannot share a radio |
| `systemd-resolved` | `systemd-resolved.service`, which holds port 53, the one port the hub's dnsmasq has to have |

Adding a distribution means adding the rows it trips, if any. A release that
moves its default manager shows up as a row being wrong, not as a branch to
write.

## What exists today

All three modes drive the three engines above; `nmcli` is gone from the layer
and NetworkManager is not a dependency. `server` and `side_gateway` are
verified byte for byte on Ubuntu 24.04 and Debian 12 (four configuration
trees compared before and after an install), and the router round trip is
exercised end to end on Debian 12: take the machine over, drive it, hand it
back.
