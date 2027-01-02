package schemaguard

import (
	"errors"
	"testing"

	"github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginabi"         // scan: allow
	wire "github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginabi/v2" // scan: allow
	"github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginapi"         // scan: allow

	"github.com/iffiX/neutrino/third_party/cliproxyapi/registration"
)

func callPlugin(plugin *SchemaGuardPlugin, method string, in, out any) error {
	key, _ := wire.Lookup(wire.Plugin, method)
	frame, err := wire.Encode(key, wire.Request, in)
	if err != nil {
		return err
	}
	reply, err := wire.Handle(frame, nil, plugin.Handle)
	if err != nil {
		return err
	}
	return wire.Decode(reply, out)
}

func register(plugin *SchemaGuardPlugin, config string) (registration.Answer, error) {
	var answer registration.Answer
	err := callPlugin(plugin, pluginabi.MethodPluginRegister, registration.Call{ConfigYAML: []byte(config)}, &answer)
	return answer, err
}

func TestInterceptRefuses(t *testing.T) {
	plugin := NewSchemaGuardPlugin()
	answer, err := register(plugin, `{enabled: true, priority: 1, rules: [{models: [qwen], pattern_depth_max: 1}]}`)
	if err != nil || answer.Metadata.Name != PluginName || !answer.Capabilities.RequestInterceptor || answer.Capabilities.ModelRouter {
		t.Fatalf("%+v, %v", answer, err)
	}
	for model, isRefused := range map[string]bool{"qwen": true, "llama": false} {
		var refusal pluginapi.RequestInterceptResponse
		request := pluginapi.RequestInterceptRequest{SourceFormat: "openai", RequestedModel: model, Body: []byte(`{"tools":[{"parameters":{"pattern":"((a))"}}]}`)}
		if err := callPlugin(plugin, pluginabi.MethodRequestInterceptBefore, request, &refusal); err != nil || refusal.Terminate != isRefused {
			t.Errorf("%s: %+v, %v", model, refusal, err)
		}
	}
}

func TestConfigRefused(t *testing.T) {
	for _, config := range []string{"rules: 1", "rules: [{models: [a]}]", "rules: [{pattern_depth_max: 3}]"} {
		if _, err := readPluginConfig([]byte(config)); !errors.Is(err, ErrConfigInvalid) {
			t.Errorf("%s: %v", config, err)
		}
		if _, err := register(NewSchemaGuardPlugin(), config); err == nil {
			t.Errorf("%s is registered", config)
		}
	}
}
