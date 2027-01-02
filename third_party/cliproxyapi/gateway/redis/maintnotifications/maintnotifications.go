// Package maintnotifications stands in for the package of that name in
// github.com/redis/go-redis/v9.
package maintnotifications

// Mode is a setting of a server's maintenance notices.
type Mode string

// ModeDisabled turns the notices off.
const ModeDisabled Mode = "disabled"

// Config holds the setting.
type Config struct {
	Mode Mode
}
