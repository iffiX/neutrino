//go:build linux

package tcpinfo

import (
	"fmt"

	"golang.org/x/sys/unix"
)

// readSocket reads TCP_INFO: tcpi_segs_out and tcpi_total_retrans.
func readSocket(fd uintptr) (Counters, error) {
	info, err := unix.GetsockoptTCPInfo(int(fd), unix.IPPROTO_TCP, unix.TCP_INFO)
	if err != nil {
		return Counters{}, fmt.Errorf("TCP_INFO: %w", err)
	}
	return Counters{Sent: uint64(info.Segs_out), Retransmitted: uint64(info.Total_retrans)}, nil
}
