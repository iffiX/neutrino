//go:build windows

package session

import (
	"errors"
	"syscall"
)

// What Winsock answers for a connection the far end reset, and for one this
// machine aborted after the far end went.
const (
	wsaConnReset   = syscall.Errno(10054)
	wsaConnAborted = syscall.Errno(10053)
)

// isClosedByPeer reports whether a read or a write met a connection the far
// end reset or closed.
func isClosedByPeer(err error) bool {
	return errors.Is(err, wsaConnReset) || errors.Is(err, wsaConnAborted) ||
		errors.Is(err, syscall.ECONNRESET) || errors.Is(err, syscall.EPIPE) || errors.Is(err, syscall.ECONNABORTED)
}
