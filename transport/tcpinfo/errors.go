package tcpinfo

import "errors"

// ErrCountersUnavailable is a connection whose system or kind gives no TCP
// counters.
var ErrCountersUnavailable = errors.New("tcp counters unavailable")
