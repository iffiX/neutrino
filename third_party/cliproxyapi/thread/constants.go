package thread

import "time"

const (
	// Beta is the anthropic-beta value every request of a thread carries.
	Beta = "message-threads-2026-08-12"
	// BillingPrefix opens the system block Claude Code describes itself in.
	BillingPrefix = "x-anthropic-billing-header:"

	// AnswerAgeMax is the longest time a kept answer is continued from. The
	// vendor promises a thread for 5 minutes after its last answer.
	AnswerAgeMax = 5 * time.Minute
	// AnswerCountMax is the most answers kept at one time.
	AnswerCountMax = 4096
	// RefusalPauseAge is how long a refused conversation or model goes without
	// threads.
	RefusalPauseAge = 30 * time.Minute
	// FaultPauseAge is how long a model goes without threads after a fault that
	// is no refusal. It equals the gateway's own pause of an account after a
	// server error.
	FaultPauseAge = time.Minute
	// PauseCountMax is the most pauses kept at one time.
	PauseCountMax = 1024

	// AnswerBytesMax is the largest answer whose digest is computed.
	AnswerBytesMax = 32 << 20
)

// Top-level request fields a thread is known to take. A request with any
// other field goes whole. A true field is the same on every turn of a thread,
// and a false one belongs to one turn.
var threadFields = map[string]bool{
	"cache_control":      true,
	"context_management": true,
	"fallbacks":          true,
	"max_tokens":         false,
	"messages":           false,
	"metadata":           false,
	"model":              true,
	"output_config":      true,
	"safeguards":         false,
	"service_tier":       false,
	"speed":              true,
	"stop_sequences":     false,
	"stream":             true,
	"system":             true,
	"temperature":        true,
	"thinking":           true,
	"tool_choice":        true,
	"tools":              true,
	"top_k":              true,
	"top_p":              true,
}

// Model name prefixes whose history with thinking makes the gateway add
// thinking.block_binding. Checked against claude_executor_request.go,
// isClaudePreservedThinkingModel, at each new gateway version.
var boundThinkingModels = []string{
	"claude-opus-5-5", "claude-opus-5-6",
	"claude-sonnet-5-5", "claude-sonnet-5-6",
	"claude-haiku-5-5",
	"claude-fable-5-1", "claude-fable-5-2",
}
