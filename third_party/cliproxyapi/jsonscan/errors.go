package jsonscan

import "errors"

// ErrInvalid reports a text that is no JSON, or one nested too deep.
var ErrInvalid = errors.New("text is not JSON or nests too deep")
