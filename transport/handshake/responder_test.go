package handshake

import (
	"bytes"
	"encoding/hex"
	"testing"
)

// FuzzResponderRead reads any bytes as message 1 under the hub's key and
// checks that only the message an initiator made opens, and that it is
// answered.
func FuzzResponderRead(f *testing.F) {
	v := cacophonyVector
	hubStatic, err := KeyFromPrivate(v.RespStatic)
	if err != nil {
		f.Fatal(err)
	}
	made, _ := hex.DecodeString(v.Msg0Ciphertext)
	f.Add(made)
	f.Add(made[:HandshakeKeyBytes])
	f.Fuzz(func(t *testing.T, message1 []byte) {
		responder, err := newResponder(hubStatic, bytes.NewReader(make([]byte, HandshakeKeyBytes)), nil)
		if err != nil {
			t.Fatal(err)
		}
		if err := responder.Read(message1); err != nil {
			return
		}
		if !bytes.Equal(message1, made) {
			t.Fatalf("message 1 %x no initiator made opened", message1)
		}
		if _, _, err := responder.Answer(ZeroPsk, nil); err != nil {
			t.Fatal(err)
		}
	})
}
