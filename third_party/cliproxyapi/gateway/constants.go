package gateway

const (
	// PluginName is the plugin's id and the name of its provider.
	PluginName = "neutrino-gateway"

	// schemaVersion is the plugin contract the calls below follow.
	schemaVersion = 16

	// continuedRequestsPath is the plugin's route of the gateway's management
	// API.
	continuedRequestsPath = "/v0/management/plugins/" + PluginName + "/continued-requests"
	// continuedRequestsMax is the most ids the route lists. An id is listed
	// while its answer comes and until the hub has read its usage record.
	continuedRequestsMax = 4096

	// traceIDMetadataKey is the gateway's sdk/cliproxy/executor.TraceIDMetadataKey.
	traceIDMetadataKey = "trace_id"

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
