// Package guard refuses requests that would crash the engine behind a model.
// A rule names its models and a limit, and a request is read only when a rule
// names its model.
package guard
