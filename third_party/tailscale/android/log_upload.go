package main

import "tailscale.com/envknob"

// uploadNoLogs sets Tailscale's no-logs switch, the one tailscaled's
// --no-logs-no-support sets: no network flow log is uploaded, and the node
// tells the control server it keeps no logs.
func uploadNoLogs() {
	envknob.SetNoLogsNoSupport()
}
