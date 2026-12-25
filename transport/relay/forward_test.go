package relay

import (
	"context"
	"encoding/json"
	"io"
	"net"
	"testing"
	"time"

	"github.com/iffiX/neutrino/transport/session"
)

// firstBytesOpener answers each open with the accept record and the far
// server's first bytes in one write, as an SSH server's version line
// follows the accept.
type firstBytesOpener struct {
	ready chan struct{}
	first []byte
}

func (o *firstBytesOpener) Ready() <-chan struct{} { return o.ready }

func (o *firstBytesOpener) OpenStream(ctx context.Context, open json.RawMessage) (*RecordStream, *session.Refusal, error) {
	near, far := net.Pipe()
	go func() {
		_, _ = far.Write(append(session.AcceptRecord(), o.first...))
		_, _ = io.Copy(io.Discard, far)
	}()
	record := NewRecordStream(near)
	refusal, err := ReadRecordAnswer(record)
	return record, refusal, err
}

func TestForwardPassesServerBytesReadWithTheAccept(t *testing.T) {
	opener := &firstBytesOpener{ready: make(chan struct{}), first: []byte("SSH-2.0-Go\r\n")}
	close(opener.ready)
	forward, refusal, err := StartForward(context.Background(), "127.0.0.1:0", "tcp",
		json.RawMessage(`{"kind":"connect","id":"ssh"}`), opener, nil)
	if err != nil || refusal != nil {
		t.Fatalf("start: %v %v", err, refusal)
	}
	defer forward.Stop()
	conn, err := net.Dial("tcp", forward.Listen)
	if err != nil {
		t.Fatal(err)
	}
	defer conn.Close()
	_ = conn.SetReadDeadline(time.Now().Add(2 * time.Second))
	got := make([]byte, len(opener.first))
	if _, err := io.ReadFull(conn, got); err != nil {
		t.Fatalf("read the server's first bytes: %v", err)
	}
	if string(got) != string(opener.first) {
		t.Fatalf("got %q, want %q", got, opener.first)
	}
}
