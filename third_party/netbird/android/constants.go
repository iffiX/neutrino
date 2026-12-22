//go:build android

package main

import "time"

// NetBird's own management plane, for a hub that names none.
const DefaultManagementURL = "https://api.netbird.io:443"

// The files under the state directory: NetBird's configuration and state,
// its cache, and the digest of the setup key the configuration was
// registered with.
const (
	ConfigFileName   = "config.json"
	StateFileName    = "state.json"
	CacheDirName     = "cache"
	KeyDigestName    = "setup_key.sha256"
	StateDirFileMode = 0o600
)

// How long a stop waits for NetBird's run to return.
const StopTimeout = 10 * time.Second
