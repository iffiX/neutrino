package main

import "time"

// The control channel's message kinds, the app's first.
const (
	KindStart     = "start"
	KindTun       = "tun"
	KindProtected = "protected"
	KindStop      = "stop"
)

// The control channel's message kinds the engine sends.
const (
	KindTunRequest = "tun_request"
	KindProtect    = "protect"
	KindStatus     = "status"
	KindFailed     = "failed"
)

// The line the engine prints on its standard output once its socket listens.
const EngineReadyLine = "ready"

// The longest control line either side sends.
const ControlLineLimit = 64 * 1024

// The descriptors one control read takes at most.
const ControlDescriptorLimit = 4

// How long the engine waits for the app to protect one socket.
const ProtectTimeout = 5 * time.Second

// How long the engine waits for the app to build the TUN device.
const TunTimeout = 15 * time.Second

// How long the engine waits for the app's start message.
const StartTimeout = 30 * time.Second

// How often the engine reports its status beside the changes it reports at once.
const StatusInterval = 10 * time.Second

// The TUN device's MTU, Tailscale's minimum.
const TunMTU = 1280

// The state file under the state directory.
const StateFileName = "tailscaled.state"

// What the node reports as its package to the coordination server.
const HostinfoPackage = "neutrino"
