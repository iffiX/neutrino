package control

import "testing"

// TestTailscaleRanksWithTheOtherVirtualNetworks pins the tailscale path
// beside netbird and easytier: after the LAN and Direct, before the paths
// through a server.
func TestTailscaleRanksWithTheOtherVirtualNetworks(t *testing.T) {
	if pathRank(PathTailscale) != pathRank(PathNetbird) {
		t.Fatalf("tailscale ranks %d, netbird %d", pathRank(PathTailscale), pathRank(PathNetbird))
	}
	if pathRank(PathTailscale) <= pathRank(PathDirect) {
		t.Fatalf("tailscale ranks %d, not after direct", pathRank(PathTailscale))
	}
	if pathRank(PathTailscale) >= pathRank(PathSshRelay) {
		t.Fatalf("tailscale ranks %d, not before the relay", pathRank(PathTailscale))
	}
}
