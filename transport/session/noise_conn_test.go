package session

import (
	"bufio"
	"bytes"
	"io"
	"net"
	"testing"

	"github.com/iffiX/neutrino/transport/handshake"
)

// bufferConn is a connection whose writes go to a buffer.
type bufferConn struct {
	net.Conn
	written bytes.Buffer
}

func (c *bufferConn) Write(p []byte) (int, error) { return c.written.Write(p) }

// noiseKeys runs one handshake and returns the peer's keys and the hub's.
func noiseKeys(t *testing.T) (*handshake.Keys, *handshake.Keys) {
	t.Helper()
	hub, _ := handshake.GenerateKey()
	peer, _ := handshake.GenerateKey()
	initiator, err := handshake.NewInitiator(peer, hub.Public, handshake.ZeroPsk, nil)
	if err != nil {
		t.Fatal(err)
	}
	responder, _ := handshake.NewResponder(hub)
	if err := responder.Read(initiator.Message1); err != nil {
		t.Fatal(err)
	}
	message2, hubKeys, err := responder.Answer(handshake.ZeroPsk, nil)
	if err != nil {
		t.Fatal(err)
	}
	peerKeys, _, err := initiator.Open(message2)
	if err != nil {
		t.Fatal(err)
	}
	return peerKeys, hubKeys
}

// FuzzNoiseConnRead sends one sealed message and then any bytes to the hub's
// side of a session, and checks that the message reads back and that the
// bytes after it give no plaintext and end in an error.
func FuzzNoiseConnRead(f *testing.F) {
	f.Add([]byte{})
	f.Add([]byte{0, 16, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16})
	f.Add([]byte{0xff, 0xff, 0})
	f.Fuzz(func(t *testing.T, after []byte) {
		peerKeys, hubKeys := noiseKeys(t)
		sender := &bufferConn{}
		if _, err := NewNoiseConn(sender, nil, peerKeys).Write([]byte("hello")); err != nil {
			t.Fatal(err)
		}
		wire := append(sender.written.Bytes(), after...)
		reader := NewNoiseConn(nil, bufio.NewReader(bytes.NewReader(wire)), hubKeys)
		first := make([]byte, 5)
		if _, err := io.ReadFull(reader, first); err != nil || string(first) != "hello" {
			t.Fatalf("the sealed message read as %q, %v", first, err)
		}
		buffer := make([]byte, NoiseMessageMax)
		for {
			n, err := reader.Read(buffer)
			if n > 0 {
				t.Fatalf("%d bytes read from bytes nobody sealed", n)
			}
			if err != nil {
				return
			}
		}
	})
}

// FuzzReadLengthPrefixed reads any bytes as the handshake's framed messages
// and checks each against the frame's limit and its length prefix.
func FuzzReadLengthPrefixed(f *testing.F) {
	f.Add([]byte{0, 3, 'a', 'b', 'c', 0, 0})
	f.Add([]byte{0xff, 0xff, 1})
	f.Fuzz(func(t *testing.T, data []byte) {
		reader := bytes.NewReader(data)
		for {
			before := reader.Len()
			message, err := ReadLengthPrefixed(reader)
			if err != nil {
				return
			}
			if len(message) > NoiseMessageMax || before-reader.Len() != NoiseLengthBytes+len(message) {
				t.Fatalf("a message of %d bytes from %d bytes read", len(message), before-reader.Len())
			}
		}
	})
}
