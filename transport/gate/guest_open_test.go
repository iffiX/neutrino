package gate

import (
	"testing"

	"github.com/iffiX/neutrino/transport/session"
)

// FuzzParseGuestOpen reads any bytes as a guest's first message and checks
// that an open read names a ticket and encodes back to itself.
func FuzzParseGuestOpen(f *testing.F) {
	first, err := GuestOpenRecord(GuestOpen{Protocol: 5, Ticket: "share-ticket-1"})
	if err != nil {
		f.Fatal(err)
	}
	f.Add(first)
	f.Add(session.EncodeRecord(session.RecordOpen, []byte(`{"ticket":""}`)))
	f.Fuzz(func(t *testing.T, message []byte) {
		open, err := ParseGuestOpen(message)
		if err != nil {
			return
		}
		if open.Ticket == "" {
			t.Fatal("an open with no ticket read")
		}
		encoded, err := GuestOpenRecord(open)
		if err != nil {
			t.Fatal(err)
		}
		if again, err := ParseGuestOpen(encoded); err != nil || again != open {
			t.Fatalf("%+v read back as %+v, %v", open, again, err)
		}
	})
}

// FuzzParseGuestAnswer reads any bytes as the hub's answer to a guest and
// checks that an accept names a share and a refusal has params.
func FuzzParseGuestAnswer(f *testing.F) {
	accepted, err := GuestAcceptRecord("share-1")
	if err != nil {
		f.Fatal(err)
	}
	refused, err := GuestRefuseRecord(session.NewRefusal("share_unknown", nil))
	if err != nil {
		f.Fatal(err)
	}
	f.Add(accepted)
	f.Add(refused)
	f.Fuzz(func(t *testing.T, message []byte) {
		id, refusal, err := ParseGuestAnswer(message)
		if err != nil {
			return
		}
		if (id == "") == (refusal == nil) || (refusal != nil && refusal.Params == nil) {
			t.Fatalf("answer %q, %+v", id, refusal)
		}
	})
}
