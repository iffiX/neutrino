// Package gateway is Neutrino's plugin of CLIProxyAPI. It answers the calls
// of the plugin interface: it takes the requests of Claude Code that go to a
// Claude account at Anthropic, sends each as a message thread through the
// gateway's own model execution, and refuses requests a guard rule names.
package gateway
