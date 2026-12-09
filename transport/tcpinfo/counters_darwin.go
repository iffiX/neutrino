//go:build darwin

package tcpinfo

import (
	"fmt"

	"golang.org/x/sys/unix"
)

// readSocket reads TCP_CONNECTION_INFO: tcpi_txpackets and
// tcpi_txretransmitpackets.
func readSocket(fd uintptr) (Counters, error) {
	info, err := unix.GetsockoptTCPConnectionInfo(int(fd), unix.IPPROTO_TCP, unix.TCP_CONNECTION_INFO)
	if err != nil {
		return Counters{}, fmt.Errorf("TCP_CONNECTION_INFO: %w", err)
	}
	return Counters{Sent: info.Txpackets, Retransmitted: info.Txretransmitpackets}, nil
}
