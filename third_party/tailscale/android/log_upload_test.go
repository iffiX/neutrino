package main

import (
	"testing"

	"tailscale.com/envknob"
)

func TestTheEngineSetsTheNoLogsSwitch(t *testing.T) {
	t.Setenv("TS_NO_LOGS_NO_SUPPORT", "")
	envknob.Setenv("TS_NO_LOGS_NO_SUPPORT", "")

	uploadNoLogs()

	if !envknob.NoLogsNoSupport() {
		t.Fatal("the no-logs switch is off")
	}
}
