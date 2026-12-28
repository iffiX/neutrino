package handshake

import (
	"bytes"
	"encoding/hex"
	"errors"
	"testing"
)

// FuzzInitiatorOpen reads any bytes as the hub's message 2 on the connecting
// side and checks that every reply but the hub's own is ErrHubUntrusted.
func FuzzInitiatorOpen(f *testing.F) {
	v := cacophonyVector
	peerStatic, err := KeyFromPrivate(v.InitStatic)
	if err != nil {
		f.Fatal(err)
	}
	hubStatic, err := KeyFromPrivate(v.RespStatic)
	if err != nil {
		f.Fatal(err)
	}
	seed, _ := hex.DecodeString(v.InitEphemeral)
	psk, _ := hex.DecodeString(v.PresharedKey)
	answered, _ := hex.DecodeString(v.Msg1Ciphertext)
	f.Add(answered)
	f.Add(answered[:HandshakeKeyBytes])
	f.Fuzz(func(t *testing.T, message2 []byte) {
		initiator, err := newInitiator(peerStatic, seed, hubStatic.Public, psk, nil, nil)
		if err != nil {
			t.Fatal(err)
		}
		keys, _, err := initiator.Open(message2)
		if err != nil {
			if !errors.Is(err, ErrHubUntrusted) {
				t.Fatalf("error %v, want ErrHubUntrusted", err)
			}
			return
		}
		if !bytes.Equal(message2, answered) || keys == nil {
			t.Fatalf("message 2 %x the hub did not write opened", message2)
		}
	})
}
