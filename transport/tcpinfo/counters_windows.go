//go:build windows

package tcpinfo

import (
	"fmt"
	"unsafe"

	"golang.org/x/sys/windows"
)

// sioTcpInfo is SIO_TCP_INFO, _WSAIORW(IOC_VENDOR, 39).
const sioTcpInfo = 0xD8000027

// tcpInfoV0 is TCP_INFO_v0 as Windows 10 1703 and later fill it.
type tcpInfoV0 struct {
	State             uint32
	Mss               uint32
	ConnectionTimeMs  uint64
	TimestampsEnabled uint8
	RttUs             uint32
	MinRttUs          uint32
	BytesInFlight     uint32
	Cwnd              uint32
	SndWnd            uint32
	RcvWnd            uint32
	RcvBuf            uint32
	BytesOut          uint64
	BytesIn           uint64
	BytesReordered    uint32
	BytesRetrans      uint32
	FastRetrans       uint32
	DupAcksIn         uint32
	TimeoutEpisodes   uint32
	SynRetrans        uint8
}

// readSocket asks SIO_TCP_INFO, version 0: BytesOut and BytesRetrans.
func readSocket(fd uintptr) (Counters, error) {
	var version uint32
	var info tcpInfoV0
	var returned uint32
	err := windows.WSAIoctl(windows.Handle(fd), sioTcpInfo,
		(*byte)(unsafe.Pointer(&version)), uint32(unsafe.Sizeof(version)),
		(*byte)(unsafe.Pointer(&info)), uint32(unsafe.Sizeof(info)),
		&returned, nil, 0)
	if err != nil {
		return Counters{}, fmt.Errorf("SIO_TCP_INFO: %w", err)
	}
	return Counters{Sent: info.BytesOut, Retransmitted: uint64(info.BytesRetrans)}, nil
}
