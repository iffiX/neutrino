package engine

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
	// ErrLineTooLong is a control line over ControlLineLimit.
	ErrLineTooLong = errors.New("a control line is too long")
)

// Refusal is a code of the app's refusal table, with the engine's own words,
// that an engine stops on.
type Refusal struct {
	Code   string
	Detail string
}

func (r *Refusal) Error() string { return r.Code + ": " + r.Detail }
