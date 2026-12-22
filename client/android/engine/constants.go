package engine

import "time"

// The kinds the app sends; a `renew` asks the engine to ask for its TUN
// device again, with the shape it holds.
const (
	KindStart      = "start"
	KindTun        = "tun"
	KindProtected  = "protected"
	KindInterfaces = "interfaces"
	KindHostDNS    = "host_dns"
	KindRenew      = "renew"
	KindStop       = "stop"
)

// The kinds the engine sends; an `interfaces` from the engine asks for the
// phone's interfaces, and the app answers with the same kind.
const (
	KindTunRequest = "tun_request"
	KindProtect    = "protect"
	KindStatus     = "status"
	KindFailed     = "failed"
)

// The phases a status names.
const (
	PhaseJoining = "joining"
	PhaseWaiting = "waiting"
	PhaseOn      = "on"
)

// The line the engine prints on its standard output once its socket listens.
const EngineReadyLine = "ready"

// The longest control line either side sends.
const ControlLineLimit = 64 * 1024

// The descriptors one control read takes at most.
const ControlDescriptorLimit = 4

// How long the engine waits for the app to protect one socket or to name
// its interfaces.
const ControlAnswerTimeout = 5 * time.Second

// How long the engine waits for the app to build the TUN device.
const TunTimeout = 15 * time.Second

// How long the engine waits for the app's start message.
const StartTimeout = 30 * time.Second

// The codes an engine stops on, as the app's word catalogs name them.
const (
	CodeJoinFailed     = "overlay_join_failed"
	CodeKeyNeeded      = "overlay_key_needed"
	CodeKeyRefused     = "overlay_key_refused"
	CodeConsoleInvalid = "overlay_console_invalid"
)
