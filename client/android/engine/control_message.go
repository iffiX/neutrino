// Package engine is the engine programs' end of the control channel the
// Neutrino Android app opens to each of them: newline-separated JSON over a
// unix socket, with a descriptor passed beside a line.
package engine

import "encoding/json"

// ControlMessage is one line of the control channel, in either direction.
// A field holds a value only for the kinds that name it.
type ControlMessage struct {
	Kind string `json:"kind"`

	// start: the hub's overlay object as it came, the name the phone
	// registers under, the app's version, Android's API level, the phone's
	// own resolvers, and the engine's own configuration where the app
	// renders one.
	Overlay  json.RawMessage `json:"overlay,omitempty"`
	Hostname string          `json:"hostname,omitempty"`
	Version  string          `json:"version,omitempty"`
	SDKInt   int             `json:"sdk_int,omitempty"`
	HostDNS  []string        `json:"host_dns,omitempty"`
	Config   string          `json:"config,omitempty"`

	// tun and protected: whether the app did it. interfaces from the app:
	// the phone's interfaces, one per line.
	IsOK bool   `json:"is_ok,omitempty"`
	Text string `json:"text,omitempty"`

	// tun_request: the device's shape.
	Addresses     []string `json:"addresses,omitempty"`
	Routes        []string `json:"routes,omitempty"`
	DNSServers    []string `json:"dns_servers,omitempty"`
	SearchDomains []string `json:"search_domains,omitempty"`
	MTU           int      `json:"mtu,omitempty"`

	// status: the phase, this phone's address with its prefix length, and
	// the other members, one string each.
	Phase   string   `json:"phase,omitempty"`
	Address string   `json:"address,omitempty"`
	Peers   []string `json:"peers,omitempty"`

	// failed: the refusal's code and Tailscale's, NetBird's or EasyTier's words.
	Code   string `json:"code,omitempty"`
	Detail string `json:"detail,omitempty"`
}
