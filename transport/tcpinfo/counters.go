// Package tcpinfo reads the sending counters the system keeps for one TCP
// connection, from which the performance test takes a direction's loss.
package tcpinfo

import (
	"fmt"
	"net"
	"syscall"
)

// Counters are a TCP connection's sending counters, in the system's own
// unit: segments on Linux and Android, packets on macOS and iOS, bytes on
// Windows.
type Counters struct {
	// Sent is everything the connection sent, retransmissions included.
	Sent uint64
	// Retransmitted is what the connection sent again.
	Retransmitted uint64
}

// netConner is a connection wrapping another, such as a Noise connection.
type netConner interface {
	NetConn() net.Conn
}

// Read returns the counters of conn's TCP socket, unwrapping connections
// that wrap one. It returns ErrCountersUnavailable for a connection that is
// no TCP socket or a system that gives none, and the system's error
// otherwise.
func Read(conn net.Conn) (Counters, error) {
	for {
		wrapper, ok := conn.(netConner)
		if !ok {
			break
		}
		conn = wrapper.NetConn()
	}
	raw, ok := conn.(syscall.Conn)
	if !ok {
		return Counters{}, ErrCountersUnavailable
	}
	rawConn, err := raw.SyscallConn()
	if err != nil {
		return Counters{}, fmt.Errorf("tcp counters: %w", err)
	}
	var counters Counters
	var readErr error
	if err := rawConn.Control(func(fd uintptr) {
		counters, readErr = readSocket(fd)
	}); err != nil {
		return Counters{}, fmt.Errorf("tcp counters: %w", err)
	}
	if readErr != nil {
		return Counters{}, readErr
	}
	return counters, nil
}

// Grown is how much the counters grew from before to after; a counter that
// went back counts as no growth.
func Grown(before, after Counters) Counters {
	grown := Counters{}
	if after.Sent > before.Sent {
		grown.Sent = after.Sent - before.Sent
	}
	if after.Retransmitted > before.Retransmitted {
		grown.Retransmitted = after.Retransmitted - before.Retransmitted
	}
	return grown
}
