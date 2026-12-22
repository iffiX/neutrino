//go:build android && cgo

package main

import (
	"errors"
	"net"
	"net/netip"
	"time"

	"tailscale.com/net/netmon"
)

// Android refuses an app's process the netlink calls net.Interfaces makes.
// Tailscale's own fallback for that registers only in builds without cgo, so
// this build registers the same kind: one interface carrying the source
// addresses the kernel picks for an outbound socket, which sends nothing.
func init() {
	netmon.HookInterfacesFallback.Set(outboundInterfaces)
}

func outboundInterfaces() ([]netmon.Interface, error) {
	var addresses []net.Addr
	if address, ok := outboundAddress("udp4", "8.8.8.8:53"); ok {
		addresses = append(addresses, &net.IPNet{IP: address.AsSlice(), Mask: net.CIDRMask(32, 32)})
	}
	if address, ok := outboundAddress("udp6", "[2001:4860:4860::8888]:53"); ok {
		addresses = append(addresses, &net.IPNet{IP: address.AsSlice(), Mask: net.CIDRMask(128, 128)})
	}
	if len(addresses) == 0 {
		return nil, errors.New("no outbound route")
	}
	return []netmon.Interface{{
		Interface: &net.Interface{MTU: 1500, Name: "android", Flags: net.FlagUp | net.FlagRunning},
		AltAddrs:  addresses,
	}}, nil
}

func outboundAddress(network, target string) (netip.Addr, bool) {
	dialer := net.Dialer{Timeout: 2 * time.Second}
	conn, err := dialer.Dial(network, target)
	if err != nil {
		return netip.Addr{}, false
	}
	defer conn.Close()
	local, ok := conn.LocalAddr().(*net.UDPAddr)
	if !ok {
		return netip.Addr{}, false
	}
	address, ok := netip.AddrFromSlice(local.IP)
	if !ok {
		return netip.Addr{}, false
	}
	address = address.Unmap()
	if address.IsLoopback() || address.IsUnspecified() {
		return netip.Addr{}, false
	}
	return address, true
}
