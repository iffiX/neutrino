//go:build android

// Command tailscale_engine runs Tailscale for the Neutrino Android app as a
// program of its own beside it, on the control channel of
// github.com/iffiX/neutrino/client/android/engine: it joins the hub's
// tailnet with the node its state holds, or with the start message's key,
// on the TUN device the app builds for it.
package main

import "github.com/iffiX/neutrino/client/android/engine"

func main() {
	engine.Main(func(channel *engine.ControlChannel, stateDir string, start engine.ControlMessage) (engine.Engine, error) {
		return StartTailscaleEngine(channel, stateDir, start)
	})
}
