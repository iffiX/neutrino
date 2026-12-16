//go:build !windows

package session

import (
	"errors"
	"syscall"
)

// isClosedByPeer reports whether a read or a write met a connection the far
// end reset or closed.
func isClosedByPeer(err error) bool {
	return errors.Is(err, syscall.ECONNRESET) || errors.Is(err, syscall.EPIPE) || errors.Is(err, syscall.ECONNABORTED)
}
