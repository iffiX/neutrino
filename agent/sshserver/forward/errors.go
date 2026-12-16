package forward

import "errors"

// ErrDestinationRefused is returned for a forward whose request cannot be
// read, or whose destination has no host or no valid port.
var ErrDestinationRefused = errors.New("destination refused")
