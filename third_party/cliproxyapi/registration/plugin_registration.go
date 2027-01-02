package registration

import (
	"fmt"

	"github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginabi"         // scan: allow
	wire "github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginabi/v2" // scan: allow
	"github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginapi"         // scan: allow
)

// schemaVersion is the plugin contract every plugin follows.
const schemaVersion = 16

// Version is the version of every plugin, set by the build.
var Version = "0.0.0"

// Call is the gateway's call that registers a plugin or hands it another
// configuration.
type Call struct {
	ConfigYAML []byte `json:"config_yaml"`
}

// Answer is a plugin's entry in the gateway's plugin list.
type Answer struct {
	SchemaVersion uint32             `json:"schema_version"`
	Metadata      pluginapi.Metadata `json:"metadata"`
	Capabilities  Capabilities       `json:"capabilities"`
}

// Capabilities names the calls the gateway makes to a plugin.
type Capabilities struct {
	ModelRouter                     bool     `json:"model_router"`
	Executor                        bool     `json:"executor"`
	ExecutorModelScope              string   `json:"executor_model_scope,omitempty"`
	ExecutorInputFormats            []string `json:"executor_input_formats,omitempty"`
	ExecutorOutputFormats           []string `json:"executor_output_formats,omitempty"`
	RequestInterceptor              bool     `json:"request_interceptor"`
	RequestInterceptorOmitBodyAfter bool     `json:"request_interceptor_omit_body_after"`
	ManagementAPI                   bool     `json:"management_api"`
}

// ConfigYAML returns the configuration a register or a reconfigure call
// carries.
func ConfigYAML(call *wire.Call) ([]byte, error) {
	var request Call
	if err := call.Decode(&request); err != nil {
		return nil, fmt.Errorf("decode registration: %w", err)
	}
	return request.ConfigYAML, nil
}

// NewAnswer returns the answer to a register or a reconfigure call.
func NewAnswer(name string, capabilities Capabilities) *wire.Result {
	return &wire.Result{Data: Answer{
		SchemaVersion: schemaVersion,
		Metadata: pluginapi.Metadata{
			Name:             name,
			Version:          Version,
			Author:           "Neutrino",
			GitHubRepository: "https://github.com/iffiX/neutrino",
		},
		Capabilities: capabilities,
	}}
}

// UnknownMethod returns the plugin interface's own error for a method a
// plugin does not register.
func UnknownMethod(call *wire.Call) error {
	return pluginabi.NewError("unknown_method", "unknown method: "+call.Method())
}
