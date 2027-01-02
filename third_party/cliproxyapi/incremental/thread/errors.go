package thread

import "errors"

// ErrBodyUnsupported reports a request a thread cannot carry.
var ErrBodyUnsupported = errors.New("request does not fit a message thread")
