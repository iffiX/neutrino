package incremental

import (
	"context"
	"fmt"
	"net/http"
	"slices"
	"strings"

	"github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginabi"         // scan: allow
	wire "github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginabi/v2" // scan: allow
	"github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginabi/v2/pb"   // scan: allow
	"github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginapi"         // scan: allow

	"github.com/iffiX/neutrino/third_party/cliproxyapi/incremental/thread"
)

// threadExecution is one turn of the tool on its way to the vendor.
type threadExecution struct {
	plugin *IncrementalPlugin
	host   wire.HostClient
	call   executorCall
	model  string

	// answer is what the vendor's answer is kept as. It is nil for a turn
	// sent without a thread.
	answer       *thread.KeptAnswer
	conversation *thread.Conversation
}

// executeStream sends one turn and returns once its answer has begun. A failed
// continuation is sent whole, and a refused thread without one, each one time.
// When no attempt succeeds the tool gets the first error that is not about
// threads.
func (p *IncrementalPlugin) executeStream(call *wire.Call) (*wire.Result, error) {
	execution := &threadExecution{plugin: p, host: call.HostClient()}
	if err := call.Borrow(&execution.call); err != nil {
		return nil, fmt.Errorf("decode execution: %w", err)
	}
	opened, err := execution.open()
	if err != nil {
		return nil, err
	}
	// The call's bytes expire when this call returns.
	execution.model = strings.Clone(execution.call.Model)
	execution.call = executorCall{StreamID: strings.Clone(execution.call.StreamID)}
	go execution.forward(opened.StreamID)
	return &wire.Result{Data: streamAnswer{Headers: opened.Headers}, Mode: pb.StreamMode_ASYNC}, nil
}

func (e *threadExecution) open() (pluginapi.HostModelStreamResponse, error) {
	body := e.call.OriginalRequest
	request, err := thread.ReadToolRequest(body)
	if err != nil {
		return e.send(body, false)
	}
	conversation, err := request.Compare(e.originDigest())
	if err != nil || request.CheckThread() != nil || e.plugin.pauses.IsPaused(conversation.Scope) {
		e.log("sent=plain bytes=%d", len(body))
		return e.send(body, false)
	}
	e.conversation = conversation
	var fault error
	isResent := false
	if conversation.HasNewTurn() {
		if answer, isKept := e.plugin.answers.Take(conversation.Answered); isKept {
			opened, errContinue := e.sendContinue(request, answer)
			if errContinue == nil {
				return opened, nil
			}
			e.log("refused=continue error=%q", errContinue)
			isResent = true
			if !isAboutThreads(errContinue) {
				fault = errContinue
			}
			if answer.IsResent && isThreadRefusal(errContinue) {
				e.plugin.pauses.Pause(conversation.Scope, thread.RefusalPauseAge)
			}
		}
	}
	opened, err := e.send(request.WholeBody(), true)
	if err == nil {
		e.answer = &thread.KeptAnswer{IsThinkingBound: conversation.IsThinkingBound(), IsResent: isResent}
		e.log("sent=create bytes=%d resent=%t", len(body), isResent)
		return opened, nil
	}
	if fault == nil && !isAboutThreads(err) {
		fault = err
	}
	if isThreadRefusal(err) {
		e.log("refused=create error=%q", err)
		if opened, err = e.send(body, false); err == nil {
			e.plugin.pauses.Pause(modelDigest(e.call.Model), thread.RefusalPauseAge)
			e.log("sent=plain bytes=%d", len(body))
			return opened, nil
		}
	}
	e.plugin.pauses.Pause(modelDigest(e.call.Model), thread.FaultPauseAge)
	if fault != nil {
		err = fault
	}
	return opened, err
}

func (e *threadExecution) sendContinue(request *thread.ToolRequest, answer thread.KeptAnswer) (pluginapi.HostModelStreamResponse, error) {
	body, err := request.ContinueBody(e.conversation, answer)
	if err != nil {
		return pluginapi.HostModelStreamResponse{}, err
	}
	// The id is listed before the request goes, because a short answer can have
	// its usage record before send returns.
	id := strings.Clone(e.traceID())
	e.plugin.continued.Add(id)
	opened, err := e.send(body, true)
	if err != nil {
		e.plugin.continued.Drop(id)
		return opened, err
	}
	e.answer = &thread.KeptAnswer{IsThinkingBound: answer.IsThinkingBound}
	e.log("sent=continue bytes=%d of=%d", len(body), len(e.call.OriginalRequest))
	return opened, nil
}

// send runs one attempt through the gateway's own execution.
func (e *threadExecution) send(body []byte, hasThread bool) (pluginapi.HostModelStreamResponse, error) {
	headers := e.call.Headers.Clone()
	if headers == nil {
		headers = http.Header{}
	}
	if hasThread {
		headers.Set(headerBeta, strings.Join(append(headerNames(headers.Values(headerBeta)), thread.Beta), ","))
	}
	var opened pluginapi.HostModelStreamResponse
	err := e.host.Do(pluginabi.MethodHostModelExecuteStream, modelCall{
		HostModelExecutionRequest: pluginapi.HostModelExecutionRequest{
			EntryProtocol: formatClaude,
			ExitProtocol:  formatClaude,
			Model:         e.call.Model,
			Stream:        true,
			Body:          body,
			Headers:       headers,
			Query:         e.call.Query,
			Alt:           e.call.Alt,
			CallerScope:   e.callerScope(),
		},
		HostCallbackID: e.call.HostCallbackID,
	}, &opened, false)
	return opened, err
}

// forward passes the answer to the tool as it comes. An answer is kept before
// its last event reaches the tool, because the next turn can follow at once.
func (e *threadExecution) forward(modelStreamID string) {
	var failure string
	defer func() {
		if failure != "" && !strings.Contains(failure, context.Canceled.Error()) {
			e.log("fault=stream error=%q", failure)
			e.plugin.pauses.Pause(modelDigest(e.model), thread.FaultPauseAge)
		}
		_ = e.host.Do(pluginabi.MethodHostModelStreamClose, pluginapi.HostModelStreamCloseRequest{StreamID: modelStreamID}, nil, false)
		_ = e.host.Do(pluginabi.MethodHostStreamClose, streamCloseCall{StreamID: e.call.StreamID, Error: failure}, nil, true)
	}()
	var reader thread.AnswerReader
	for {
		var chunk pluginapi.HostModelStreamReadResponse
		if err := e.host.Do(pluginabi.MethodHostModelStreamRead, pluginapi.HostModelStreamReadRequest{StreamID: modelStreamID}, &chunk, false); err != nil {
			failure = err.Error()
			return
		}
		if chunk.Error != "" {
			failure = chunk.Error
			return
		}
		if len(chunk.Payload) > 0 {
			if e.answer != nil {
				reader.Read(chunk.Payload)
				if reader.IsDone() {
					e.keep(&reader)
				}
			}
			if err := e.host.Do(pluginabi.MethodHostStreamEmit, streamEmitCall{StreamID: e.call.StreamID, Payload: chunk.Payload}, nil, true); err != nil {
				return
			}
		}
		if chunk.Done {
			return
		}
	}
}

func (e *threadExecution) keep(reader *thread.AnswerReader) {
	answer := *e.answer
	e.answer = nil
	id, digest, isKept := reader.Finish()
	if !isKept {
		e.log("kept=false")
		return
	}
	answer.MessageID = id
	e.plugin.answers.Keep(e.conversation.WithAnswer(digest), answer)
}

// originDigest separates callers, sessions and the headers a thread keeps the
// same.
func (e *threadExecution) originDigest() thread.Digest {
	betas := headerNames(e.call.Headers.Values(headerBeta))
	slices.Sort(betas)
	return thread.NameDigest(
		e.callerScope(),
		e.call.Model,
		e.call.Headers.Get(headerClaudeSession),
		e.call.Headers.Get(headerVersion),
		e.call.Headers.Get(headerAgent),
		strings.Join(betas, ","),
	)
}

func modelDigest(model string) thread.Digest { return thread.NameDigest("model", model) }

// traceID returns the gateway's id of the tool's request. Every usage record
// of the request has it as request_id.
func (e *threadExecution) traceID() string {
	id, _ := e.call.Metadata[traceIDMetadataKey].(string)
	return id
}

func (e *threadExecution) callerScope() string {
	scope, _ := e.call.Metadata[pluginapi.CallerScopeMetadataKey].(string)
	return scope
}

// log writes one debug line. It names sizes and reasons and no content.
func (e *threadExecution) log(format string, values ...any) {
	_ = e.host.Do(pluginabi.MethodHostLog, logCall{Level: "debug", Message: PluginName + " " + fmt.Sprintf(format, values...)}, nil, false)
}
