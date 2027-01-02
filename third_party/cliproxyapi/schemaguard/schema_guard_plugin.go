package schemaguard

import (
	"fmt"
	"sync/atomic"

	"github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginabi"         // scan: allow
	wire "github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginabi/v2" // scan: allow
	"github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginapi"         // scan: allow
	"gopkg.in/yaml.v3"

	"github.com/iffiX/neutrino/third_party/cliproxyapi/registration"
)

// pluginConfig is the plugin's part of the gateway's configuration.
type pluginConfig struct {
	Rules []Rule `yaml:"rules"`
}

// SchemaGuardPlugin answers every call the gateway makes to the plugin.
type SchemaGuardPlugin struct {
	config atomic.Pointer[pluginConfig]
}

// NewSchemaGuardPlugin returns a plugin with no rule.
func NewSchemaGuardPlugin() *SchemaGuardPlugin {
	plugin := &SchemaGuardPlugin{}
	plugin.config.Store(&pluginConfig{})
	return plugin
}

// Handle answers one call. It returns the plugin interface's own error for a
// method the plugin does not register.
func (p *SchemaGuardPlugin) Handle(call *wire.Call) (*wire.Result, error) {
	switch call.Method() {
	case pluginabi.MethodPluginRegister, pluginabi.MethodPluginReconfigure:
		return p.register(call)
	case pluginabi.MethodPluginQuiesce:
		return nil, nil
	case pluginabi.MethodRequestInterceptBefore:
		return p.intercept(call)
	case pluginabi.MethodRequestInterceptAfter:
		return &wire.Result{Data: pluginapi.RequestInterceptResponse{}}, nil
	}
	return nil, registration.UnknownMethod(call)
}

func (p *SchemaGuardPlugin) register(call *wire.Call) (*wire.Result, error) {
	raw, err := registration.ConfigYAML(call)
	if err != nil {
		return nil, err
	}
	config, err := readPluginConfig(raw)
	if err != nil {
		return nil, err
	}
	p.config.Store(&config)
	return registration.NewAnswer(PluginName, registration.Capabilities{
		RequestInterceptor:              true,
		RequestInterceptorOmitBodyAfter: true,
	}), nil
}

// intercept refuses a request that breaks a rule of its model.
func (p *SchemaGuardPlugin) intercept(call *wire.Call) (*wire.Result, error) {
	var request pluginapi.RequestInterceptRequest
	if err := call.Borrow(&request); err != nil {
		return nil, fmt.Errorf("decode request: %w", err)
	}
	model := request.RequestedModel
	if model == "" {
		model = request.Model
	}
	refusal := Inspect(p.config.Load().Rules, model, request.Body)
	if refusal == nil {
		return &wire.Result{Data: pluginapi.RequestInterceptResponse{}}, nil
	}
	return &wire.Result{Data: pluginapi.RequestInterceptResponse{
		Terminate:       true,
		StatusCode:      refusal.Status(),
		ResponseHeaders: map[string][]string{"Content-Type": {"application/json"}},
		ResponseBody:    refusal.Body(request.SourceFormat),
	}}, nil
}

func readPluginConfig(raw []byte) (pluginConfig, error) {
	var config pluginConfig
	if err := yaml.Unmarshal(raw, &config); err != nil {
		return pluginConfig{}, fmt.Errorf("%w: %w", ErrConfigInvalid, err)
	}
	for i, rule := range config.Rules {
		if err := rule.Check(); err != nil {
			return pluginConfig{}, fmt.Errorf("%w: rule %d: %w", ErrConfigInvalid, i, err)
		}
	}
	return config, nil
}
