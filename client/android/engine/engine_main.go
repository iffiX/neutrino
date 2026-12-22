package engine

import (
	"errors"
	"flag"
	"log"
	"os"
	"path/filepath"
)

// Engine is one running network.
type Engine interface {
	// Close leaves the network.
	Close()
}

// StartFunc starts an engine from the app's start message; its state lives
// in stateDir.
type StartFunc func(channel *ControlChannel, stateDir string, start ControlMessage) (Engine, error)

// Main runs one engine program: `--socket` and `--state`, the socket, the
// start message, then the engine until the app stops it, the engine ends on
// a refusal, or the app's end goes. It exits 0 on a stop and 1 otherwise.
func Main(start StartFunc) {
	socketPath := flag.String("socket", "", "the unix socket the app connects to")
	stateDir := flag.String("state", "", "where the engine keeps its state")
	flag.Parse()
	log.SetFlags(log.Lmicroseconds)
	if *socketPath == "" || *stateDir == "" {
		log.Fatal("--socket and --state are required")
	}
	if err := Run(*socketPath, *stateDir, start); err != nil {
		log.Fatalf("engine: %v", err)
	}
}

// Run is Main without the flags.
func Run(socketPath, stateDir string, start StartFunc) error {
	if err := os.MkdirAll(stateDir, 0o700); err != nil {
		return err
	}
	for _, name := range []string{"HOME", "XDG_CACHE_HOME", "XDG_CONFIG_HOME"} {
		if os.Getenv(name) == "" {
			os.Setenv(name, filepath.Join(stateDir, "home"))
		}
	}
	channel, err := AcceptApp(socketPath, os.Stdout)
	if err != nil {
		return err
	}
	defer channel.Close()
	message, err := channel.AwaitStart()
	if err != nil {
		return err
	}
	running, err := start(channel, stateDir, message)
	if err != nil {
		var refusal *Refusal
		if errors.As(err, &refusal) {
			channel.End(refusal.Code, refusal.Detail)
		} else {
			channel.End(CodeJoinFailed, err.Error())
		}
		return err
	}
	defer running.Close()
	select {
	case <-channel.Stopped():
		log.Printf("engine: stop asked")
		return nil
	case <-channel.Ended():
		return errors.New("the engine stopped on a refusal")
	case <-channel.Done():
		return ErrChannelClosed
	}
}
