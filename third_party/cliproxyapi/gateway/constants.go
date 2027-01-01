package gateway

const (
	// PluginName is the plugin's id and the name of its provider.
	PluginName = "neutrino-gateway"

	// schemaVersion is the plugin contract the calls below follow.
	schemaVersion = 16

	formatClaude = "claude"

	claudeProvider      = "claude"
	claudeOrigin        = "https://api.anthropic.com"
	claudeCodeAgent     = "claude-cli/"
	claudeCodeBeta      = "claude-code-20250219"
	headerBeta          = "Anthropic-Beta"
	headerVersion       = "Anthropic-Version"
	headerAgent         = "User-Agent"
	headerClaudeSession = "X-Claude-Code-Session-Id"
)

// Version is the plugin's version, set by the build.
var Version = "0.0.0"
