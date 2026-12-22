package session

import (
	"bytes"
	"context"
	"crypto/rand"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/gorilla/websocket"

	"github.com/iffiX/neutrino/transport/handshake"
	"github.com/iffiX/neutrino/transport/knock"
)

// newEdge serves WebSockets over TLS and carries each one's binary messages
// to a TCP connection to origin, as Cloudflare's edge and cloudflared do.
func newEdge(t *testing.T, origin string) string {
	t.Helper()
	upgrader := websocket.Upgrader{}
	server := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		socket, err := upgrader.Upgrade(w, r, nil)
		if err != nil {
			return
		}
		defer socket.Close()
		tcp, err := net.Dial("tcp", origin)
		if err != nil {
			return
		}
		defer tcp.Close()
		go func() {
			buffer := make([]byte, 32*1024)
			for {
				n, err := tcp.Read(buffer)
				if n > 0 && socket.WriteMessage(websocket.BinaryMessage, buffer[:n]) != nil {
					return
				}
				if err != nil {
					_ = socket.WriteMessage(websocket.CloseMessage, websocket.FormatCloseMessage(websocket.CloseNormalClosure, ""))
					return
				}
			}
		}()
		for {
			_, message, err := socket.ReadMessage()
			if err != nil {
				return
			}
			if _, err := tcp.Write(message); err != nil {
				return
			}
		}
	}))
	t.Cleanup(server.Close)
	previous := cloudflareTLSConfig
	cloudflareTLSConfig = server.Client().Transport.(*http.Transport).TLSClientConfig
	t.Cleanup(func() { cloudflareTLSConfig = previous })
	return strings.TrimPrefix(server.URL, "https://")
}

func TestDialCloudflareCarriesTheSession(t *testing.T) {
	hub := newFakeHub(t)
	host := newEdge(t, hub.listener.Addr().String())
	peer, _ := handshake.GenerateKey()
	options := DialOptions{Static: peer, HubPublic: hub.key.Public, Psk: handshake.ZeroPsk, Protocol: knock.PROTOCOL, Role: knock.KnockRoleAgent, IsJoin: true}
	result, err := Dial(context.Background(), CloudflareScheme+host, options)
	if err != nil {
		t.Fatal(err)
	}
	defer result.Conn.Close()
	<-hub.knocks
	sent := make([]byte, 1<<20)
	_, _ = rand.Read(sent)
	go func() { _, _ = result.Conn.Write(sent) }()
	echoed := make([]byte, len(sent))
	if _, err := io.ReadFull(result.Conn, echoed); err != nil {
		t.Fatal(err)
	}
	if !bytes.Equal(sent, echoed) {
		t.Fatal("the echo differs")
	}
}

func TestParseAddressSchemes(t *testing.T) {
	cases := map[string]string{
		"tcp://192.0.2.1:8443": "192.0.2.1:8443",
		"cf://hub.example.com": "hub.example.com",
		"192.0.2.1:8443":       "192.0.2.1:8443",
	}
	for address, want := range cases {
		if got, err := ParseAddress(address); err != nil || got != want {
			t.Fatalf("%s: %q %v", address, got, err)
		}
	}
	for _, address := range []string{"cf://", "cf://hub.example.com/path", "quic://192.0.2.1:1"} {
		if _, err := ParseAddress(address); err == nil {
			t.Fatalf("%s parsed", address)
		}
	}
}

func TestDialCloudflareEndsAtTheEdgesClose(t *testing.T) {
	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { listener.Close() })
	go func() {
		conn, err := listener.Accept()
		if err == nil {
			conn.Close()
		}
	}()
	host := newEdge(t, listener.Addr().String())
	conn, err := dialCloudflare(context.Background(), host)
	if err != nil {
		t.Fatal(err)
	}
	defer conn.Close()
	if _, err := conn.Read(make([]byte, 1)); err != io.EOF {
		t.Fatalf("err %v, want EOF", err)
	}
}
