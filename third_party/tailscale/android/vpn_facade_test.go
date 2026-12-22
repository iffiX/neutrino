package main

import (
	"net/netip"
	"slices"
	"testing"

	"tailscale.com/net/dns"
	"tailscale.com/util/dnsname"
	"tailscale.com/wgengine/router"
)

func TestShapeCarriesAddressesRoutesAndResolvers(t *testing.T) {
	routes := &router.Config{
		LocalAddrs: []netip.Prefix{netip.MustParsePrefix("100.99.0.7/32")},
		Routes: []netip.Prefix{
			netip.MustParsePrefix("100.64.0.0/10"),
			netip.MustParsePrefix("192.168.122.9/24"),
		},
	}
	resolvers := &dns.OSConfig{
		Nameservers:   []netip.Addr{netip.MustParseAddr("100.100.100.100")},
		SearchDomains: []dnsname.FQDN{"tail1234.ts.net."},
	}
	shape := shapeOf(routes, resolvers)
	if !slices.Equal(shape.Addresses, []string{"100.99.0.7/32"}) ||
		!slices.Equal(shape.Routes, []string{"100.64.0.0/10", "192.168.122.0/24"}) ||
		!slices.Equal(shape.DNSServers, []string{"100.100.100.100"}) ||
		!slices.Equal(shape.SearchDomains, []string{"tail1234.ts.net"}) ||
		shape.MTU != TunMTU {
		t.Fatalf("shape %+v", shape)
	}
	if !sameShape(shape, shapeOf(routes, resolvers)) {
		t.Fatal("the same config gave another shape")
	}
	if sameShape(shape, shapeOf(routes, nil)) {
		t.Fatal("dropped resolvers gave the same shape")
	}
}

func TestBaseConfigIsThePhonesResolvers(t *testing.T) {
	facade := NewVpnFacade(nil, NewTunSwitch(), nil)
	if _, err := facade.GetBaseConfig(); err != dns.ErrGetBaseConfigNotSupported {
		t.Fatalf("err %v", err)
	}
	facade.SetHostDNS([]string{"10.0.2.3", "not an address"})
	base, err := facade.GetBaseConfig()
	if err != nil || len(base.Nameservers) != 1 || base.Nameservers[0].String() != "10.0.2.3" {
		t.Fatalf("base %+v err %v", base, err)
	}
}

func TestFlushWithNoAddressAsksForNoDevice(t *testing.T) {
	facade := NewVpnFacade(nil, NewTunSwitch(), nil)
	if err := facade.Flush(); err != nil {
		t.Fatal(err)
	}
	facade.Set(&router.Config{})
	if err := facade.Flush(); err != nil {
		t.Fatal(err)
	}
}
