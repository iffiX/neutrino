//go:build android

// Command netbird_engine runs NetBird for the Neutrino Android app as a
// program of its own beside it, on the control channel of
// github.com/iffiX/neutrino/client/android/engine. It is built inside the
// pinned NetBird tree, as a package of NetBird's module, so NetBird's own
// replace directives hold.
package main

import "github.com/iffiX/neutrino/client/android/engine"

func main() {
	engine.Main(func(channel *engine.ControlChannel, stateDir string, start engine.ControlMessage) (engine.Engine, error) {
		return StartNetbirdEngine(channel, stateDir, start)
	})
}
