package main

import "errors"

var (
	// ErrNoOutboundRoute is a phone with no route to the internet on either family.
	ErrNoOutboundRoute = errors.New("no outbound route")
)
