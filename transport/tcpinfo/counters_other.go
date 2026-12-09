//go:build !linux && !darwin && !windows

package tcpinfo

// readSocket has no counters to read on this system.
func readSocket(uintptr) (Counters, error) {
	return Counters{}, ErrCountersUnavailable
}
