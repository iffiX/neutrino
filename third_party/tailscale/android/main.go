// Command tailscale_engine runs Tailscale's engine for the Neutrino Android
// app as a program of its own: the app starts it from its native library
// directory, connects to its socket, sends the start message, and hands it
// the TUN device it builds; the engine reports its state on the same socket
// and stops when the app asks or the socket closes.
package main

import (
	"flag"
	"log"
	"os"
	"path/filepath"
)

func main() {
	socketPath := flag.String("socket", "", "the unix socket the app connects to")
	stateDir := flag.String("state", "", "where the node keeps its state")
	flag.Parse()
	log.SetFlags(log.Lmicroseconds)
	if *socketPath == "" || *stateDir == "" {
		log.Fatal("--socket and --state are required")
	}
	if err := run(*socketPath, *stateDir); err != nil {
		log.Fatalf("engine: %v", err)
	}
}

func run(socketPath, stateDir string) error {
	if err := os.MkdirAll(stateDir, 0o700); err != nil {
		return err
	}
	for _, name := range []string{"HOME", "XDG_CACHE_HOME", "XDG_CONFIG_HOME"} {
		if os.Getenv(name) == "" {
			os.Setenv(name, filepath.Join(stateDir, "home"))
		}
	}
	channel, err := AcceptApp(socketPath)
	if err != nil {
		return err
	}
	defer channel.Close()
	start, err := channel.AwaitStart()
	if err != nil {
		return err
	}
	engine, err := StartTailscaleEngine(channel, stateDir, start)
	if err != nil {
		channel.Send(ControlMessage{Kind: KindFailed, Detail: err.Error()}, -1)
		return err
	}
	select {
	case <-channel.Stopped():
		log.Printf("engine: stop asked")
	case <-channel.Done():
		log.Printf("engine: the app's socket closed")
	}
	engine.Close()
	return nil
}
