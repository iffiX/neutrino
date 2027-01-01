package guard

import "errors"

var (
	// ErrRuleNoModel reports a rule that names no model.
	ErrRuleNoModel = errors.New("a rule names its models")
	// ErrRuleNoLimit reports a rule that limits nothing.
	ErrRuleNoLimit = errors.New("a rule has pattern_depth_max or pattern_length_max above 0")
)

// refusedError ends a walk. It carries the reason the tool reads.
type refusedError struct{ reason string }

func (e *refusedError) Error() string { return e.reason }
