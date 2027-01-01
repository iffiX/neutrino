package gateway

import (
	"net/http"

	"github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginapi" // scan: allow
)

// The records below are the parts of the plugin interface's requests and
// answers this plugin reads and writes.

type lifecycleCall struct {
	ConfigYAML []byte `json:"config_yaml"`
}

type pluginRegistration struct {
	SchemaVersion uint32             `json:"schema_version"`
	Metadata      pluginapi.Metadata `json:"metadata"`
	Capabilities  pluginCapabilities `json:"capabilities"`
}

type pluginCapabilities struct {
	ModelRouter                     bool     `json:"model_router"`
	Executor                        bool     `json:"executor"`
	ExecutorModelScope              string   `json:"executor_model_scope"`
	ExecutorInputFormats            []string `json:"executor_input_formats"`
	ExecutorOutputFormats           []string `json:"executor_output_formats"`
	RequestInterceptor              bool     `json:"request_interceptor"`
	RequestInterceptorOmitBodyAfter bool     `json:"request_interceptor_omit_body_after"`
	ManagementAPI                   bool     `json:"management_api"`
}

type managementAnswer struct {
	Routes []pluginapi.ManagementRoute `json:"routes"`
}

// continuedRequestsBody is the body the plugin's management route returns.
type continuedRequestsBody struct {
	Requests []string `json:"requests"`
}

type routeCall struct {
	SourceFormat   string
	RequestedModel string
	Stream         bool
	Headers        http.Header
	Body           []byte
}

type executorCall struct {
	pluginapi.ExecutorRequest
	StreamID       string `json:"stream_id"`
	HostCallbackID string `json:"host_callback_id"`
}

type modelCall struct {
	pluginapi.HostModelExecutionRequest
	HostCallbackID string `json:"host_callback_id"`
}

type authListAnswer struct {
	Files []pluginapi.HostAuthFileEntry `json:"files"`
}

type streamEmitCall struct {
	StreamID string `json:"stream_id"`
	Payload  []byte `json:"payload"`
}

type streamCloseCall struct {
	StreamID string `json:"stream_id"`
	Error    string `json:"error"`
}

type logCall struct {
	Level   string `json:"level"`
	Message string `json:"message"`
}

type identifierAnswer struct {
	Identifier string `json:"identifier"`
}

type streamAnswer struct {
	Headers http.Header `json:"headers"`
}
