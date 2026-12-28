package control

import (
	"bytes"
	"errors"
	"net"
	"testing"
	"time"
)

// bytesConn is a connection that reads from bytes and takes no deadline.
type bytesConn struct {
	net.Conn
	reader *bytes.Reader
}

func (c *bytesConn) Read(p []byte) (int, error)      { return c.reader.Read(p) }
func (c *bytesConn) SetReadDeadline(time.Time) error { return nil }

// fuzzSecret is the local channel's secret every fuzz input is read under.
const fuzzSecret = "0123456789abcdef" // scan: allow

// FuzzLineConnection reads any bytes as the local channel's lines and checks
// that the first line passes only with the secret and one of the three ops,
// and that every line stays under ControlLineLimit.
func FuzzLineConnection(f *testing.F) {
	f.Add([]byte(`{"secret":"` + fuzzSecret + `","op":"control"}` + "\n" + `{"id":"1","question":"peer"}` + "\n"))
	f.Add([]byte(`{"secret":"wrong","op":"control"}` + "\n"))
	f.Add([]byte(`{"secret":"` + fuzzSecret + `","op":"other"}`))
	f.Fuzz(func(t *testing.T, data []byte) {
		line := NewLineConnection(&bytesConn{reader: bytes.NewReader(data)})
		first, err := line.ReadFirstLine(fuzzSecret)
		if err == nil && (first.Secret != fuzzSecret || (first.Op != OpControl && first.Op != OpAttach && first.Op != OpOpen)) {
			t.Fatalf("a first line with secret %q and op %q passed", first.Secret, first.Op)
		}
		if errors.Is(err, ErrLineTooLong) {
			return
		}
		for {
			read, err := line.ReadLine()
			if err != nil {
				return
			}
			if len(read) > ControlLineLimit {
				t.Fatalf("a line of %d bytes", len(read))
			}
		}
	})
}
