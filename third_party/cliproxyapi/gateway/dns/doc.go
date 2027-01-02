// Package dns stands in for github.com/miekg/dns in the gateway's build. The
// gateway uses that package to search the LAN for other gateways, which the
// hub asks for nowhere. Packing and unpacking a message fail with
// ErrNotAvailable, so a search finds nothing.
package dns
