package dns

import "errors"

// ErrNotAvailable is what packing and unpacking a message return.
var ErrNotAvailable = errors.New("dns: not available in this build")
