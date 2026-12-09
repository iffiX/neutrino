package tcpinfo

import (
	"errors"
	"io"
	"net"
	"runtime"
	"testing"
)

// wrapped is a connection that wraps another, as a Noise connection does.
type wrapped struct {
	net.Conn
}

func (w wrapped) NetConn() net.Conn { return w.Conn }

func loopbackPair(t *testing.T) (net.Conn, net.Conn) {
	t.Helper()
	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	defer listener.Close()
	accepted := make(chan net.Conn, 1)
	go func() {
		conn, _ := listener.Accept()
		accepted <- conn
	}()
	dialed, err := net.Dial("tcp", listener.Addr().String())
	if err != nil {
		t.Fatal(err)
	}
	far := <-accepted
	t.Cleanup(func() {
		dialed.Close()
		far.Close()
	})
	return dialed, far
}

func TestTheCountersOfASenderGrowWithWhatItSends(t *testing.T) {
	if runtime.GOOS != "linux" && runtime.GOOS != "darwin" && runtime.GOOS != "windows" {
		t.Skip("no counters on this system")
	}
	near, far := loopbackPair(t)
	go func() { _, _ = io.Copy(io.Discard, far) }()
	before, err := Read(wrapped{near})
	if err != nil {
		t.Fatal(err)
	}
	if _, err := near.Write(make([]byte, 256*1024)); err != nil {
		t.Fatal(err)
	}
	after, err := Read(wrapped{near})
	if err != nil {
		t.Fatal(err)
	}
	grown := Grown(before, after)
	if grown.Sent == 0 {
		t.Fatalf("sent did not grow: %+v then %+v", before, after)
	}
	if grown.Retransmitted > grown.Sent {
		t.Fatalf("more retransmitted than sent: %+v", grown)
	}
}

func TestAConnectionThatIsNoSocketHasNoCounters(t *testing.T) {
	near, _ := net.Pipe()
	defer near.Close()
	if _, err := Read(near); !errors.Is(err, ErrCountersUnavailable) {
		t.Fatalf("got %v", err)
	}
}

func TestACounterThatWentBackGrewByNothing(t *testing.T) {
	grown := Grown(Counters{Sent: 10, Retransmitted: 3}, Counters{Sent: 4, Retransmitted: 5})
	if grown != (Counters{Sent: 0, Retransmitted: 2}) {
		t.Fatalf("got %+v", grown)
	}
}
