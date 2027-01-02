package incremental

import (
	"encoding/json"
	"fmt"
	"net/http"
	"slices"
	"strings"

	"github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginabi"         // scan: allow
	wire "github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginabi/v2" // scan: allow
	"github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginapi"         // scan: allow

	"github.com/iffiX/neutrino/third_party/cliproxyapi/incremental/thread"
	"github.com/iffiX/neutrino/third_party/cliproxyapi/registration"
)

// IncrementalPlugin answers every call the gateway makes to the plugin.
type IncrementalPlugin struct {
	answers   *thread.AnswerStore
	pauses    *thread.PauseStore
	continued *ContinuedRequests
}

// NewIncrementalPlugin returns a plugin with nothing kept.
func NewIncrementalPlugin() *IncrementalPlugin {
	return &IncrementalPlugin{
		answers:   thread.NewAnswerStore(thread.AnswerAgeMax, thread.AnswerCountMax),
		pauses:    thread.NewPauseStore(thread.PauseCountMax),
		continued: NewContinuedRequests(continuedRequestsMax),
	}
}

// Handle answers one call. It returns the plugin interface's own error for a
// method the plugin does not register.
func (p *IncrementalPlugin) Handle(call *wire.Call) (*wire.Result, error) {
	switch call.Method() {
	case pluginabi.MethodPluginRegister, pluginabi.MethodPluginReconfigure:
		return registration.NewAnswer(PluginName, registration.Capabilities{
			ModelRouter:           true,
			Executor:              true,
			ExecutorModelScope:    "static",
			ExecutorInputFormats:  []string{formatClaude},
			ExecutorOutputFormats: []string{formatClaude},
			ManagementAPI:         true,
		}), nil
	case pluginabi.MethodPluginQuiesce:
		return nil, nil
	case pluginabi.MethodExecutorIdentifier:
		return &wire.Result{Data: identifierAnswer{Identifier: PluginName}}, nil
	case pluginabi.MethodModelRoute:
		return p.route(call)
	case pluginabi.MethodExecutorExecuteStream:
		return p.executeStream(call)
	case pluginabi.MethodManagementRegister:
		return &wire.Result{Data: managementAnswer{Routes: []pluginapi.ManagementRoute{
			{Method: http.MethodGet, Path: continuedRequestsPath},
		}}}, nil
	case pluginabi.MethodManagementHandle:
		return p.listContinued()
	}
	return nil, registration.UnknownMethod(call)
}

// listContinued answers the plugin's one management route.
func (p *IncrementalPlugin) listContinued() (*wire.Result, error) {
	body, err := json.Marshal(continuedRequestsBody{Requests: p.continued.List()})
	if err != nil {
		return nil, fmt.Errorf("encode continued requests: %w", err)
	}
	return &wire.Result{Data: pluginapi.ManagementResponse{
		StatusCode: http.StatusOK,
		Headers:    http.Header{"Content-Type": {"application/json"}},
		Body:       body,
	}}, nil
}

// route takes a turn of Claude Code when a thread can carry it, no pause of
// its model runs, and every account that serves the model is one at Anthropic.
// The gateway answers every other request as it does without the plugin.
func (p *IncrementalPlugin) route(call *wire.Call) (*wire.Result, error) {
	unhandled := &wire.Result{Data: pluginapi.ModelRouteResponse{}}
	var request routeCall
	if err := call.Borrow(&request); err != nil {
		return nil, fmt.Errorf("decode route: %w", err)
	}
	if request.SourceFormat != formatClaude || !request.Stream ||
		!strings.HasPrefix(request.Headers.Get(headerAgent), claudeCodeAgent) ||
		!slices.Contains(headerNames(request.Headers.Values(headerBeta)), claudeCodeBeta) ||
		p.pauses.IsPaused(modelDigest(request.RequestedModel)) {
		return unhandled, nil
	}
	parsed, err := thread.ReadToolRequest(request.Body)
	if err != nil || parsed.CheckThread() != nil {
		return unhandled, nil
	}
	isAnthropic, err := isServedByAnthropic(call.HostClient(), request.RequestedModel)
	if err != nil || !isAnthropic {
		return unhandled, nil
	}
	return &wire.Result{Data: pluginapi.ModelRouteResponse{Handled: true, TargetKind: pluginapi.ModelRouteTargetSelf}}, nil
}

// isServedByAnthropic reports whether the model is served by Claude accounts
// at Anthropic's own address and by nothing else.
func isServedByAnthropic(host wire.HostClient, model string) (bool, error) {
	var served pluginapi.HostAuthModelsResponse
	if err := host.Do(pluginabi.MethodHostAuthModels, pluginapi.HostAuthModelsRequest{}, &served, false); err != nil {
		return false, fmt.Errorf("list served models: %w", err)
	}
	var accounts authListAnswer
	if err := host.Do(pluginabi.MethodHostAuthList, struct{}{}, &accounts, false); err != nil {
		return false, fmt.Errorf("list accounts: %w", err)
	}
	origins := make(map[string]bool, len(accounts.Files))
	for _, account := range accounts.Files {
		origin := strings.TrimRight(strings.TrimSpace(account.BaseURL), "/")
		origins[account.AuthIndex] = account.Provider == claudeProvider && (origin == "" || strings.EqualFold(origin, claudeOrigin))
	}
	isServed := false
	for _, credential := range served.Credentials {
		if !slices.Contains(credential.Models, model) {
			continue
		}
		if !origins[credential.AuthIndex] {
			return false, nil
		}
		isServed = true
	}
	return isServed, nil
}

// headerNames splits the comma-separated values of a header.
func headerNames(values []string) []string {
	var names []string
	for _, name := range strings.Split(strings.Join(values, ","), ",") {
		if name = strings.TrimSpace(name); name != "" {
			names = append(names, name)
		}
	}
	return names
}
