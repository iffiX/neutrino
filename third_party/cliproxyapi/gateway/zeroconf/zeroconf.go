// Package zeroconf stands in for github.com/libp2p/zeroconf/v2 in the
// gateway's build. The gateway uses that package's types alone, in the search
// of the LAN for other gateways.
package zeroconf

import "net"

// ServerOption is a setting of an announcement.
type ServerOption func()

// ServiceRecord names a service.
type ServiceRecord struct {
	Instance string
	Service  string
	Domain   string
}

// ServiceEntry is a service that was found.
type ServiceEntry struct {
	ServiceRecord
	HostName string
	Port     int
	Text     []string
	AddrIPv4 []net.IP
	AddrIPv6 []net.IP
}
