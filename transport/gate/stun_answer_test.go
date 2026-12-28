package gate

import (
	"net"
	"testing"

	"github.com/pion/stun/v3"
)

// FuzzStunAnswer hands any frame to a connection's answerer and checks that
// it answers only a Binding Request that names the connection's share and
// verifies under its password.
func FuzzStunAnswer(f *testing.F) {
	f.Add(stunFrame(f, stun.BindingRequest, stun.NewUsername(testUfrag+":browser"), stun.NewShortTermIntegrity(testPassword), stun.Fingerprint)[GateFrameLengthBytes:])
	f.Add(stunFrame(f, stun.BindingRequest, stun.NewUsername(testUfrag+":browser"), stun.NewShortTermIntegrity("x"), stun.Fingerprint)[GateFrameLengthBytes:])
	f.Fuzz(func(t *testing.T, frame []byte) {
		answered := 0
		answerer := &stunAnswerer{ufrag: testUfrag, password: testPassword, peer: &net.TCPAddr{IP: net.IPv4(203, 0, 113, 9), Port: 4242}, write: func([]byte) error {
			answered++
			return nil
		}}
		answerer.handle(append([]byte(nil), frame...))
		ufrag, end, isFound := usernameOf(frame)
		if isFound && (ufrag == "" || end > len(frame)) {
			t.Fatalf("username %q ending at %d of %d bytes", ufrag, end, len(frame))
		}
		if answered == 0 {
			return
		}
		message := &stun.Message{Raw: append([]byte(nil), frame...)}
		if message.Decode() != nil || message.Type != stun.BindingRequest || ufrag != testUfrag || verifyCheck(message, testPassword) != nil {
			t.Fatal("a frame that does not verify under the share was answered")
		}
	})
}
