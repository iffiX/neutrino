package main

import "errors"

var (
	// ErrLoginFailed is a setup key login NetBird ended with no error of its own.
	ErrLoginFailed = errors.New("login failed")
)
