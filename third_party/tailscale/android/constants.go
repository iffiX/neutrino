package main

import "time"

// How often the engine reports its status beside the changes it reports at once.
const StatusInterval = 10 * time.Second

// The TUN device's MTU, Tailscale's minimum.
const TunMTU = 1280

// The state file under the state directory.
const StateFileName = "tailscaled.state"

// What the node reports as its package to the coordination server.
const HostinfoPackage = "neutrino"

// The words of Tailscale's that say it refused a key, spent or expired, as
// the desktop client reads them.
var KeyRefusedMarks = []string{"invalid key", "key expired", "authkey", "auth key"}
