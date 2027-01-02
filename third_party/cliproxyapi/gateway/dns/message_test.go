package dns

import (
	"errors"
	"testing"
)

// TestNoMessageIsPackedOrUnpacked holds that nothing of this package reaches
// the network or reads from it.
func TestNoMessageIsPackedOrUnpacked(t *testing.T) {
	message := &Msg{Question: []Question{{Name: Fqdn("lab.local"), Qtype: TypePTR}}}
	if _, err := message.Pack(); !errors.Is(err, ErrNotAvailable) {
		t.Errorf("Pack: %v", err)
	}
	if err := message.Unpack([]byte{0}); !errors.Is(err, ErrNotAvailable) {
		t.Errorf("Unpack: %v", err)
	}
}
