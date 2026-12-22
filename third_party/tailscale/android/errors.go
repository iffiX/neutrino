package main

import "errors"

var (
	// ErrPeerNotApp is a connection to the socket from another user id than the engine's.
	ErrPeerNotApp = errors.New("the connecting process is not the app")
	// ErrChannelClosed is the app's end of the control channel gone.
	ErrChannelClosed = errors.New("the control channel closed")
	// ErrProtectRefused is the app's refusal to keep a socket off the TUN device.
	ErrProtectRefused = errors.New("the app did not protect the socket")
	// ErrTunRefused is the app's refusal to build the TUN device.
	ErrTunRefused = errors.New("the app did not build the TUN device")
	// ErrTimeout is an answer from the app that did not come in time.
	ErrTimeout = errors.New("the app did not answer in time")
	// ErrNoDescriptor is a tun message that carried no descriptor.
	ErrNoDescriptor = errors.New("the tun message carried no descriptor")
)
