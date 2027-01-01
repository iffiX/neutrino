package gateway

import (
	"fmt"

	"gopkg.in/yaml.v3"

	"github.com/iffiX/neutrino/third_party/cliproxyapi/guard"
)

// pluginConfig is the plugin's part of the gateway's configuration.
type pluginConfig struct {
	Thread struct {
		IsEnabled bool `yaml:"is_enabled"`
	} `yaml:"thread"`
	Guard struct {
		Rules []guard.Rule `yaml:"rules"`
	} `yaml:"guard"`
}

func readPluginConfig(raw []byte) (pluginConfig, error) {
	var config pluginConfig
	if err := yaml.Unmarshal(raw, &config); err != nil {
		return pluginConfig{}, fmt.Errorf("%w: %w", ErrConfigInvalid, err)
	}
	for i, rule := range config.Guard.Rules {
		if err := rule.Check(); err != nil {
			return pluginConfig{}, fmt.Errorf("%w: guard rule %d: %w", ErrConfigInvalid, i, err)
		}
	}
	return config, nil
}
