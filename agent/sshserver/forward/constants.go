package forward

import "time"

const (
	// ForwardDialTimeout bounds one dial of a forwarded port.
	ForwardDialTimeout = 10 * time.Second

	// ForwardLookupGrace is how long after a dial's first attempt macOS's
	// "no route to host" is dialed again.
	ForwardLookupGrace = 2 * time.Second

	// ForwardLookupRetryPause is the pause before each dial again.
	ForwardLookupRetryPause = 100 * time.Millisecond

	// ForwardCopyBufferBytes is the size of one copy buffer.
	ForwardCopyBufferBytes = 32 * 1024
)
