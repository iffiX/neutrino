package main

import (
	"fmt"
	"log"
	"net/netip"
	"slices"
	"sync"

	"github.com/iffiX/neutrino/client/android/engine"
	"github.com/tailscale/wireguard-go/tun"
	"tailscale.com/net/dns"
	"tailscale.com/wgengine/router"
)

// VpnFacade is the engine's router and DNS configurator: it keeps what the
// engine sets, and on each flush asks the app for a TUN device of that shape
// when the shape changed.
type VpnFacade struct {
	channel *engine.ControlChannel
	devices *TunSwitch

	mu      sync.Mutex
	hostDNS []netip.Addr
	routes  *router.Config
	dns     *dns.OSConfig
	applied *engine.ControlMessage
}

// NewVpnFacade returns a facade that builds devices through channel into
// devices; hostDNS are the phone's own resolvers, which answer names outside
// the tailnet.
func NewVpnFacade(channel *engine.ControlChannel, devices *TunSwitch, hostDNS []string) *VpnFacade {
	facade := &VpnFacade{channel: channel, devices: devices}
	facade.SetHostDNS(hostDNS)
	return facade
}

// SetHostDNS replaces the phone's own resolvers.
func (f *VpnFacade) SetHostDNS(servers []string) {
	var addresses []netip.Addr
	for _, server := range servers {
		if address, err := netip.ParseAddr(server); err == nil {
			addresses = append(addresses, address)
		}
	}
	f.mu.Lock()
	defer f.mu.Unlock()
	f.hostDNS = addresses
}

// Up does nothing; the device comes with the first flush.
func (f *VpnFacade) Up() error { return nil }

// Set keeps the routes and addresses for the next flush.
func (f *VpnFacade) Set(config *router.Config) error {
	f.mu.Lock()
	defer f.mu.Unlock()
	f.routes = config
	return nil
}

// SetDNS keeps the resolvers for the next flush.
func (f *VpnFacade) SetDNS(config dns.OSConfig) error {
	f.mu.Lock()
	defer f.mu.Unlock()
	f.dns = &config
	return nil
}

// SupportsSplitDNS is false: Android takes one set of resolvers per VPN.
func (f *VpnFacade) SupportsSplitDNS() bool { return false }

// GetBaseConfig returns the phone's own resolvers.
func (f *VpnFacade) GetBaseConfig() (dns.OSConfig, error) {
	f.mu.Lock()
	defer f.mu.Unlock()
	if len(f.hostDNS) == 0 {
		return dns.OSConfig{}, dns.ErrGetBaseConfigNotSupported
	}
	return dns.OSConfig{Nameservers: slices.Clone(f.hostDNS)}, nil
}

// Close drops the device.
func (f *VpnFacade) Close() error {
	f.devices.Shutdown()
	return nil
}

// Renew asks the app for a device of the kept shape again, whether or not
// it changed.
func (f *VpnFacade) Renew() error {
	f.mu.Lock()
	f.applied = nil
	f.mu.Unlock()
	return f.Flush()
}

// Flush asks the app for a device of the kept shape when it changed.
func (f *VpnFacade) Flush() error {
	f.mu.Lock()
	defer f.mu.Unlock()
	if f.routes == nil {
		return nil
	}
	shape := shapeOf(f.routes, f.dns)
	if f.applied != nil && sameShape(*f.applied, shape) {
		return nil
	}
	if len(shape.Addresses) == 0 {
		f.devices.Shutdown()
		f.applied = &shape
		return nil
	}
	fd, err := f.channel.RequestTun(shape)
	if err != nil {
		return fmt.Errorf("build the TUN device: %w", err)
	}
	device, _, err := tun.CreateUnmonitoredTUNFromFD(fd)
	if err != nil {
		return fmt.Errorf("open the TUN device: %w", err)
	}
	f.devices.Swap(device)
	f.applied = &shape
	log.Printf("vpn: device of %v routing %v", shape.Addresses, shape.Routes)
	return nil
}

func shapeOf(routes *router.Config, resolvers *dns.OSConfig) engine.ControlMessage {
	shape := engine.ControlMessage{MTU: TunMTU}
	for _, address := range routes.LocalAddrs {
		shape.Addresses = append(shape.Addresses, address.String())
	}
	for _, route := range routes.Routes {
		shape.Routes = append(shape.Routes, route.Masked().String())
	}
	if resolvers != nil {
		for _, server := range resolvers.Nameservers {
			shape.DNSServers = append(shape.DNSServers, server.String())
		}
		for _, domain := range resolvers.SearchDomains {
			shape.SearchDomains = append(shape.SearchDomains, domain.WithoutTrailingDot())
		}
	}
	return shape
}

func sameShape(a, b engine.ControlMessage) bool {
	return slices.Equal(a.Addresses, b.Addresses) &&
		slices.Equal(a.Routes, b.Routes) &&
		slices.Equal(a.DNSServers, b.DNSServers) &&
		slices.Equal(a.SearchDomains, b.SearchDomains) &&
		a.MTU == b.MTU
}
