package tests

import (
	"io"
	"net"
	"sync/atomic"
	"testing"
	"time"

	"github.com/iffiX/neutrino/transport/session"
)

// countedListener accepts on loopback, counts every connection, and
// answers each with serve.
func countedListener(t *testing.T, serve func(net.Conn)) (string, *atomic.Int32) {
	t.Helper()
	count := &atomic.Int32{}
	address := heldListener(t, func(conn net.Conn) {
		count.Add(1)
		serve(conn)
	})
	return address, count
}

func TestAnAddressClosedBeforeAnyAnswerIsDialledAgainUntilItAnswers(t *testing.T) {
	dir := shortTempDir(t)
	hub := startHub(t, dir, freePort(t))
	var seen atomic.Int32
	address := heldListener(t, func(conn net.Conn) {
		if seen.Add(1) <= 2 {
			conn.Close()
			return
		}
		far, err := net.Dial("tcp", net.JoinHostPort("127.0.0.1", itoa(hub.port)))
		if err != nil {
			conn.Close()
			return
		}
		go func() { _, _ = io.Copy(far, conn); far.Close() }()
		_, _ = io.Copy(conn, far)
		conn.Close()
	})
	started := time.Now()
	client, _, _ := joinedClient(t, dir, hub, "t30", []map[string]any{{"address": address, "path": "ssh_relay"}})
	opened := client.python.waitEvent("session_open")
	if opened["address"] != address {
		t.Fatalf("session_open %v", opened)
	}
	if waited := time.Since(started); waited > 2*session.RedialInterval+2*time.Second {
		t.Fatalf("opened after %v, past the round's redials", waited)
	}
	if count := seen.Load(); count < 3 {
		t.Fatalf("%d connections, want the two closed and one more", count)
	}
}

func TestAnAddressClosedBeforeAnyAnswerIsDialledAgainUntilTheRoundEndsAndASilentOneIsNot(t *testing.T) {
	dir := shortTempDir(t)
	hub := startHub(t, dir, freePort(t))
	closing, closed := countedListener(t, func(conn net.Conn) { conn.Close() })
	silent, held := countedListener(t, func(net.Conn) {})
	started := time.Now()
	client, _, _ := joinedClient(t, dir, hub, "t31", []map[string]any{
		{"address": closing, "path": "ssh_relay"},
		{"address": silent, "path": "sakurafrp"},
	})
	ended := client.python.waitEvent("round_end")
	if ended["code"] != session.CodeHubUnreachable {
		t.Fatalf("round_end %v", ended)
	}
	if waited := time.Since(started); waited < session.DialTimeout-session.RedialInterval {
		t.Fatalf("the round ended after %v, before its connect time", waited)
	}
	if count := closed.Load(); count < int32(session.DialTimeout/session.RedialInterval)/2 {
		t.Fatalf("the address closed at once was dialled %d times", count)
	}
	if count := held.Load(); count != 1 {
		t.Fatalf("the silent address was dialled %d times", count)
	}
}
