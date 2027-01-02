// Package incremental is the plugin neutrino-incremental of CLIProxyAPI. It
// takes the requests of Claude Code that go to a Claude account at Anthropic
// and sends each as a message thread through the gateway's own model
// execution, so a turn carries its new messages alone.
package incremental
