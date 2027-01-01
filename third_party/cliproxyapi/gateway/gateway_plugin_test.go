package gateway

import (
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"strings"
	"sync"
	"testing"

	"github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginabi"         // scan: allow
	wire "github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginabi/v2" // scan: allow
	"github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginapi"         // scan: allow
)

const testModel = "claude-opus-5-6"

// testReview is the form of the vendor's answer to auto mode's safeguards.
const testReview = `[{"type":"dangerous_tool_use","status":{"type":"available","tool_uses":{"toolu_1":{"type":"evaluated","outcome":"not_flagged"}}}}]`

// testHost plays the gateway: it answers the plugin's calls and keeps what
// the plugin sent to the vendor and to the tool.
type testHost struct {
	plugin   *GatewayPlugin
	accounts []pluginapi.HostAuthFileEntry
	models   []pluginapi.HostAuthModels
	// fault returns the error of the nth request to the vendor, or nil.
	fault func(n int, body string) error
	// breaks ends each answer with an error.
	breaks string

	// headers are the tool's, and safeguards the field its next turn carries.
	headers    http.Header
	safeguards string
	// trace is the gateway's id of the next turn.
	trace string

	mu     sync.Mutex // guards what follows
	sent   []string
	betas  []string
	events map[string][]string
	tool   strings.Builder
	closed chan string
}

func newTestHost(t *testing.T, config string) *testHost {
	t.Helper()
	host := &testHost{
		plugin:   NewGatewayPlugin(),
		accounts: []pluginapi.HostAuthFileEntry{{AuthIndex: "1", Provider: "claude"}, {AuthIndex: "2", Provider: "codex"}},
		models:   []pluginapi.HostAuthModels{{AuthIndex: "1", Models: []string{testModel}}, {AuthIndex: "2", Models: []string{"gpt"}}},
		headers:  testHeaders,
		events:   map[string][]string{},
		closed:   make(chan string, 1),
	}
	var answer pluginRegistration
	if err := host.call(pluginabi.MethodPluginRegister, lifecycleCall{ConfigYAML: []byte(config)}, &answer); err != nil {
		t.Fatal(err)
	}
	return host
}

func (h *testHost) call(method string, in, out any) error {
	key, _ := wire.Lookup(wire.Plugin, method)
	frame, err := wire.Encode(key, wire.Request, in)
	if err != nil {
		return err
	}
	reply, err := wire.Handle(frame, h.invoke, h.plugin.Handle)
	if err != nil {
		return err
	}
	return wire.Decode(reply, out)
}

func (h *testHost) invoke(frame *wire.Frame, take func(*wire.Frame) error) error {
	out, err := h.answer(frame)
	kind, data := wire.Success, out
	if err != nil {
		kind, data = wire.Failure, err
	}
	reply, errEncode := wire.Encode(frame.Key, kind, data)
	if errEncode != nil {
		return errEncode
	}
	return take(reply)
}

func (h *testHost) answer(frame *wire.Frame) (any, error) {
	h.mu.Lock()
	defer h.mu.Unlock()
	switch frame.Key.Name() {
	case pluginabi.MethodHostAuthList:
		return authListAnswer{Files: h.accounts}, nil
	case pluginabi.MethodHostAuthModels:
		return pluginapi.HostAuthModelsResponse{Credentials: h.models}, nil
	case pluginabi.MethodHostModelExecuteStream:
		var call modelCall
		if err := wire.Decode(frame, &call); err != nil {
			return nil, err
		}
		h.sent = append(h.sent, string(call.Body))
		h.betas = append(h.betas, call.Headers.Get(headerBeta))
		n := len(h.sent)
		if h.fault != nil {
			if err := h.fault(n, string(call.Body)); err != nil {
				return nil, err
			}
		}
		id := fmt.Sprintf("stream-%d", n)
		event := func(kind, rest string) string {
			return fmt.Sprintf("event: %s\ndata: {\"type\":%q%s}\n\n", kind, kind, rest)
		}
		h.events[id] = []string{
			event("message_start", fmt.Sprintf(`,"message":{"id":"msg_%d","content":[]}`, n)),
			event("content_block_start", `,"index":0,"content_block":{"type":"text","text":""}`),
			event("content_block_delta", fmt.Sprintf(`,"index":0,"delta":{"type":"text_delta","text":"answer %d"}`, n)),
			event("content_block_stop", `,"index":0`),
			event("message_delta", `,"delta":{"stop_reason":"end_turn","safeguard_results":`+testReview+`}`) + event("message_stop", ""),
		}
		return pluginapi.HostModelStreamResponse{StatusCode: 200, StreamID: id}, nil
	case pluginabi.MethodHostModelStreamRead:
		var call pluginapi.HostModelStreamReadRequest
		if err := wire.Decode(frame, &call); err != nil {
			return nil, err
		}
		left := h.events[call.StreamID]
		if h.breaks != "" && len(left) < 3 {
			return pluginapi.HostModelStreamReadResponse{Error: h.breaks}, nil
		}
		if len(left) == 0 {
			return pluginapi.HostModelStreamReadResponse{Done: true}, nil
		}
		h.events[call.StreamID] = left[1:]
		return pluginapi.HostModelStreamReadResponse{Payload: []byte(left[0])}, nil
	case pluginabi.MethodHostStreamEmit:
		var call streamEmitCall
		if err := wire.Decode(frame, &call); err != nil {
			return nil, err
		}
		h.tool.Write(call.Payload)
	case pluginabi.MethodHostStreamClose:
		var call streamCloseCall
		if err := wire.Decode(frame, &call); err != nil {
			return nil, err
		}
		h.closed <- call.Error
	}
	return nil, nil
}

var testHeaders = http.Header{"User-Agent": {"claude-cli/2.1.358"}, "Anthropic-Beta": {"claude-code-20250219,other"}}

// turn sends a conversation of user texts with the answers between them, and
// returns what the tool got and the end of its stream.
func (h *testHost) turn(t *testing.T, messages ...string) (string, error) {
	t.Helper()
	parts := make([]string, len(messages))
	for i, text := range messages {
		parts[i] = fmt.Sprintf(`{"role":%q,"content":[{"type":"text","text":%q}]}`, []string{"user", "assistant"}[i%2], text)
	}
	body := fmt.Sprintf(`{"model":%q,"max_tokens":9,"messages":[%s],"tools":[],"system":[{"type":"text","text":"s"}],%s"stream":true}`, testModel, strings.Join(parts, ","), h.safeguards)
	var route pluginapi.ModelRouteResponse
	if err := h.call(pluginabi.MethodModelRoute, routeCall{SourceFormat: "claude", RequestedModel: testModel, Stream: true, Headers: h.headers, Body: []byte(body)}, &route); err != nil {
		t.Fatal(err)
	}
	if !route.Handled {
		return "", errors.ErrUnsupported
	}
	h.tool.Reset()
	var answer streamAnswer
	err := h.call(pluginabi.MethodExecutorExecuteStream, executorCall{
		ExecutorRequest: pluginapi.ExecutorRequest{
			Model: testModel, Headers: h.headers, OriginalRequest: []byte(body),
			Metadata: map[string]any{"trace_id": h.trace},
		},
		StreamID: "tool",
	}, &answer)
	if err != nil {
		return "", err
	}
	if failure := <-h.closed; failure != "" {
		return h.tool.String(), errors.New(failure)
	}
	return h.tool.String(), nil
}

// continued reads the plugin's management route as the gateway serves it.
func (h *testHost) continued(t *testing.T) string {
	t.Helper()
	var routes managementAnswer
	if err := h.call(pluginabi.MethodManagementRegister, pluginapi.ManagementRegistrationRequest{}, &routes); err != nil {
		t.Fatal(err)
	}
	// A route with a menu is served with no management key.
	if len(routes.Routes) != 1 || routes.Routes[0].Path != continuedRequestsPath || routes.Routes[0].Menu != "" {
		t.Fatalf("routes %+v", routes.Routes)
	}
	var answer pluginapi.ManagementResponse
	if err := h.call(pluginabi.MethodManagementHandle, pluginapi.ManagementRequest{Method: http.MethodGet, Path: continuedRequestsPath}, &answer); err != nil {
		t.Fatal(err)
	}
	return string(answer.Body)
}

// kinds names the thread of each request the vendor got.
func (h *testHost) kinds() string {
	var out []string
	for _, body := range h.sent {
		var request struct{ Thread struct{ Type string } }
		_ = json.Unmarshal([]byte(body), &request)
		if request.Thread.Type == "" {
			request.Thread.Type = "plain"
		}
		out = append(out, request.Thread.Type)
	}
	h.sent = nil
	return strings.Join(out, " ")
}

const threadConfig = "thread: {is_enabled: true}"

func TestNextTurnContinues(t *testing.T) {
	host := newTestHost(t, threadConfig)
	if _, err := host.turn(t, "a"); err != nil {
		t.Fatal(err)
	}
	got, err := host.turn(t, "a", "answer 1", "b")
	if err != nil || !strings.Contains(got, "answer 2") || !strings.HasSuffix(got, "{\"type\":\"message_stop\"}\n\n") {
		t.Fatalf("the tool got %q, %v", got, err)
	}
	want := `{"model":"claude-opus-5-6","max_tokens":9,"messages":[{"role":"user","content":[{"type":"text","text":"b"}]}],"thread":{"type":"continue","previous_message_id":"msg_1"},"stream":true}`
	if host.sent[1] != want {
		t.Fatalf("sent %s", host.sent[1])
	}
	if host.betas[1] != "claude-code-20250219,other,message-threads-2026-08-12" {
		t.Fatalf("betas %s", host.betas[1])
	}
}

func TestAutoModeContinues(t *testing.T) {
	host := newTestHost(t, threadConfig)
	manual, auto := host.headers, host.headers.Clone()
	auto.Set("Anthropic-Beta", "claude-code-20250219,other,dangerous-tool-use-2026-09-03")
	host.headers, host.safeguards = auto, `"safeguards":[{"classifier_context":{"live_cwd":"/a"}}],`
	got, err := host.turn(t, "a")
	if err != nil || !strings.Contains(got, `"safeguard_results":`+testReview) {
		t.Fatalf("the tool got %q, %v", got, err)
	}
	host.safeguards = `"safeguards":[{"classifier_context":{"live_cwd":"/b"}}],`
	if _, err = host.turn(t, "a", "answer 1", "b"); err != nil || !strings.Contains(host.sent[1], host.safeguards) || strings.Contains(host.sent[1], `"/a"`) {
		t.Fatalf("sent %s, %v", host.sent[1], err)
	}
	// Manual mode names another set of anthropic-beta values.
	host.headers, host.safeguards = manual, ""
	if _, err = host.turn(t, "a", "answer 1", "b", "answer 2", "c"); err != nil || host.kinds() != "create continue create" {
		t.Fatal(err)
	}
}

func TestTurnThatIsNotTheKeptOne(t *testing.T) {
	for name, messages := range map[string][]string{
		"another answer": {"a", "answer 2", "b"}, "another question": {"A", "answer 1", "b"}, "the same again": {"a"}, "a summary": {"s"},
	} {
		host := newTestHost(t, threadConfig)
		_, _ = host.turn(t, "a")
		if _, err := host.turn(t, messages...); err != nil || host.kinds() != "create create" {
			t.Errorf("%s: continued, %v", name, err)
		}
	}
}

func TestContinuedRequestsAreListed(t *testing.T) {
	host := newTestHost(t, threadConfig)
	if body := host.continued(t); body != `{"requests":[]}` {
		t.Fatal(body)
	}
	host.trace = "one"
	_, _ = host.turn(t, "a")
	host.trace = "two"
	_, _ = host.turn(t, "a", "answer 1", "b")
	if body := host.continued(t); body != `{"requests":["two"]}` {
		t.Fatal(body)
	}
	// A refused continuation that goes again whole is no continued request.
	host.fault = func(n int, body string) error {
		if strings.Contains(body, `"continue"`) {
			return pluginabi.NewError("x", "No thread state was found", 404)
		}
		return nil
	}
	host.kinds()
	host.trace = "three"
	if _, err := host.turn(t, "a", "answer 1", "b", "answer 2", "c"); err != nil || host.kinds() != "continue create" {
		t.Fatal(err)
	}
	if body := host.continued(t); body != `{"requests":["two"]}` {
		t.Fatal(body)
	}
}

func TestManagementRouteFollowsThreads(t *testing.T) {
	for config, isOffered := range map[string]bool{threadConfig: true, "{}": false} {
		var answer pluginRegistration
		if err := newTestHost(t, config).call(pluginabi.MethodPluginRegister, lifecycleCall{ConfigYAML: []byte(config)}, &answer); err != nil || answer.Capabilities.ManagementAPI != isOffered {
			t.Errorf("%s: offered %t, %v", config, answer.Capabilities.ManagementAPI, err)
		}
	}
}

func TestAnswerIsContinuedOnce(t *testing.T) {
	host := newTestHost(t, threadConfig)
	_, _ = host.turn(t, "a")
	_, _ = host.turn(t, "a", "answer 1", "b")
	_, _ = host.turn(t, "a", "answer 1", "b")
	if kinds := host.kinds(); kinds != "create continue create" {
		t.Fatal(kinds)
	}
}

func TestRefusedContinuation(t *testing.T) {
	refusal := func(n int, body string) error {
		if strings.Contains(body, `"continue"`) {
			return pluginabi.NewError("x", "No thread state was found", 404)
		}
		return nil
	}
	host := newTestHost(t, threadConfig)
	host.fault = refusal
	_, _ = host.turn(t, "a")
	if _, err := host.turn(t, "a", "answer 1", "b"); err != nil || host.kinds() != "create continue create" {
		t.Fatalf("%v", err)
	}
	// A conversation refused twice in a row goes without threads.
	_, _ = host.turn(t, "a", "answer 1", "b", "answer 3", "c")
	host.kinds()
	if _, err := host.turn(t, "a", "answer 1", "b", "answer 3", "c", "answer 2", "d"); err != nil || host.kinds() != "plain" {
		t.Fatalf("%v", err)
	}
}

func TestRefusedThread(t *testing.T) {
	host := newTestHost(t, threadConfig)
	host.fault = func(n int, body string) error {
		if strings.Contains(body, `"thread"`) {
			return pluginabi.NewError("x", "thread_unsupported_request", 400)
		}
		return nil
	}
	if _, err := host.turn(t, "a"); err != nil || host.kinds() != "create plain" {
		t.Fatal(err)
	}
	if _, err := host.turn(t, "b"); !errors.Is(err, errors.ErrUnsupported) {
		t.Fatal("the plugin takes the model again at once")
	}
}

func TestFaultReachesTheTool(t *testing.T) {
	for name, test := range map[string]struct {
		faults []error
		want   string
		kinds  string
	}{
		"overloaded":         {[]error{pluginabi.NewError("x", "Overloaded", 529), pluginabi.NewError("x", "no auth available", 503)}, "Overloaded", "continue create"},
		"bad request":        {[]error{pluginabi.NewError("x", "bad", 400), pluginabi.NewError("x", "bad", 400), pluginabi.NewError("x", "bad", 400)}, "bad", "continue create plain"},
		"lost, then limited": {[]error{pluginabi.NewError("x", "No thread state", 404), pluginabi.NewError("x", "limit", 429)}, "limit", "continue create"},
	} {
		host := newTestHost(t, threadConfig)
		_, _ = host.turn(t, "a")
		host.kinds()
		host.fault = func(n int, _ string) error { return test.faults[n-1] }
		if _, err := host.turn(t, "a", "answer 1", "b"); err == nil || err.Error() != test.want || host.kinds() != test.kinds {
			t.Errorf("%s: the tool got %v", name, err)
		}
		host.fault = nil
		if _, err := host.turn(t, "c"); !errors.Is(err, errors.ErrUnsupported) {
			t.Errorf("%s: the plugin takes the model again at once", name)
		}
	}
}

func TestBrokenAnswerIsNotKept(t *testing.T) {
	for failure, isPaused := range map[string]bool{"connection lost": true, "context canceled": false} {
		host := newTestHost(t, threadConfig)
		host.breaks = failure
		if _, err := host.turn(t, "a"); err == nil || err.Error() != failure {
			t.Fatalf("the tool got %v", err)
		}
		if host.plugin.answers.Len() != 0 {
			t.Error("a broken answer is kept")
		}
		if _, err := host.turn(t, "a"); errors.Is(err, errors.ErrUnsupported) != isPaused {
			t.Errorf("%s: %v", failure, err)
		}
	}
}

func TestRouteLeavesOthersAlone(t *testing.T) {
	fine := `{"model":"claude-opus-5-6","messages":[{}],"tools":[],"stream":true}`
	other := http.Header{"User-Agent": {"curl/8"}, "Anthropic-Beta": testHeaders["Anthropic-Beta"]}
	tests := map[string]struct {
		call      routeCall
		change    func(*testHost)
		isHandled bool
	}{
		"Claude Code":      {routeCall{SourceFormat: "claude", RequestedModel: testModel, Stream: true, Headers: testHeaders, Body: []byte(fine)}, nil, true},
		"another program":  {routeCall{SourceFormat: "claude", RequestedModel: testModel, Stream: true, Headers: other, Body: []byte(fine)}, nil, false},
		"another format":   {routeCall{SourceFormat: "openai", RequestedModel: testModel, Stream: true, Headers: testHeaders, Body: []byte(fine)}, nil, false},
		"no stream":        {routeCall{SourceFormat: "claude", RequestedModel: testModel, Headers: testHeaders, Body: []byte(fine)}, nil, false},
		"a field unknown":  {routeCall{SourceFormat: "claude", RequestedModel: testModel, Stream: true, Headers: testHeaders, Body: []byte(strings.Replace(fine, `"tools"`, `"container":{},"tools"`, 1))}, nil, false},
		"another vendor":   {routeCall{SourceFormat: "claude", RequestedModel: "gpt", Stream: true, Headers: testHeaders, Body: []byte(fine)}, nil, false},
		"no account":       {routeCall{SourceFormat: "claude", RequestedModel: "none", Stream: true, Headers: testHeaders, Body: []byte(fine)}, nil, false},
		"two vendors":      {routeCall{SourceFormat: "claude", RequestedModel: testModel, Stream: true, Headers: testHeaders, Body: []byte(fine)}, func(h *testHost) { h.models[1].Models = []string{testModel} }, false},
		"another address":  {routeCall{SourceFormat: "claude", RequestedModel: testModel, Stream: true, Headers: testHeaders, Body: []byte(fine)}, func(h *testHost) { h.accounts[0].BaseURL = "https://relay.test" }, false},
		"its own address":  {routeCall{SourceFormat: "claude", RequestedModel: testModel, Stream: true, Headers: testHeaders, Body: []byte(fine)}, func(h *testHost) { h.accounts[0].BaseURL = "https://api.anthropic.com/" }, true},
		"a body not whole": {routeCall{SourceFormat: "claude", RequestedModel: testModel, Stream: true, Headers: testHeaders, Body: []byte(fine[:30])}, nil, false},
	}
	for name, test := range tests {
		host := newTestHost(t, threadConfig)
		if test.change != nil {
			test.change(host)
		}
		var route pluginapi.ModelRouteResponse
		if err := host.call(pluginabi.MethodModelRoute, test.call, &route); err != nil || route.Handled != test.isHandled {
			t.Errorf("%s: handled %t, %v", name, route.Handled, err)
		}
	}
}

func TestInterceptRefuses(t *testing.T) {
	host := newTestHost(t, `guard: {rules: [{models: [qwen], pattern_depth_max: 1}]}`)
	for model, isRefused := range map[string]bool{"qwen": true, "llama": false} {
		var answer pluginapi.RequestInterceptResponse
		request := pluginapi.RequestInterceptRequest{SourceFormat: "openai", RequestedModel: model, Body: []byte(`{"tools":[{"parameters":{"pattern":"((a))"}}]}`)}
		if err := host.call(pluginabi.MethodRequestInterceptBefore, request, &answer); err != nil || answer.Terminate != isRefused {
			t.Errorf("%s: %+v, %v", model, answer, err)
		}
	}
}

func TestConfigRefused(t *testing.T) {
	for _, config := range []string{"thread: 1", "guard: {rules: [{models: [a]}]}", "guard: {rules: [{pattern_depth_max: 3}]}"} {
		var answer pluginRegistration
		if err := (&testHost{plugin: NewGatewayPlugin()}).call(pluginabi.MethodPluginRegister, lifecycleCall{ConfigYAML: []byte(config)}, &answer); err == nil || !strings.Contains(err.Error(), ErrConfigInvalid.Error()) {
			t.Errorf("%s: %v", config, err)
		}
	}
}
