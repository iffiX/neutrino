package thread

import (
	"bytes"
	"encoding/json"
	"fmt"
	"slices"
	"strings"

	"github.com/iffiX/neutrino/third_party/cliproxyapi/jsonscan"
)

// requestField is one top-level member of a request body.
type requestField struct {
	name   string
	member jsonscan.Span
	value  jsonscan.Span
}

// ToolRequest is one Messages request as the tool sent it. It references the
// body and copies none of it.
type ToolRequest struct {
	body     []byte
	fields   []requestField
	messages []jsonscan.Span
}

// ReadToolRequest reads the shape of a body. It returns jsonscan.ErrInvalid for a
// body that is no JSON object, or that names one field twice.
func ReadToolRequest(body []byte) (*ToolRequest, error) {
	request := &ToolRequest{body: body}
	scanner := jsonscan.Scanner{Text: body}
	err := scanner.Members(func(name jsonscan.Span, isEscaped bool) error {
		field := requestField{name: string(name.Of(body))}
		if _, isKnown := request.field(field.name); isKnown || isEscaped {
			return jsonscan.ErrInvalid
		}
		var errValue error
		if field.name == "messages" {
			field.value, errValue = request.readMessages(&scanner)
		} else {
			field.value, errValue = scanner.Skip()
		}
		field.member = jsonscan.Span{Start: name.Start - 1, End: field.value.End}
		request.fields = append(request.fields, field)
		return errValue
	})
	if err == nil && scanner.SkipSpace() != 0 {
		err = jsonscan.ErrInvalid
	}
	if err != nil {
		return nil, err
	}
	return request, nil
}

// CheckThread returns ErrBodyUnsupported with the reason when a thread cannot
// carry the request.
func (r *ToolRequest) CheckThread() error {
	for _, field := range r.fields {
		if !threadFields[field.name] {
			return fmt.Errorf("%w: field %s", ErrBodyUnsupported, field.name)
		}
	}
	for _, name := range []string{"model", "tools", "messages"} {
		if _, isPresent := r.field(name); !isPresent {
			return fmt.Errorf("%w: no %s", ErrBodyUnsupported, name)
		}
	}
	if stream, _ := r.field("stream"); string(stream.value.Of(r.body)) != "true" {
		return fmt.Errorf("%w: no stream", ErrBodyUnsupported)
	}
	if len(r.messages) == 0 {
		return fmt.Errorf("%w: no messages", ErrBodyUnsupported)
	}
	return nil
}

// Model returns the model the request names.
func (r *ToolRequest) Model() string {
	field, _ := r.field("model")
	var model string
	if json.Unmarshal(field.value.Of(r.body), &model) != nil {
		return ""
	}
	return model
}

// Compare computes the digests of the request. origin separates callers,
// sessions and header values that a thread keeps the same.
func (r *ToolRequest) Compare(origin Digest) (*Conversation, error) {
	scope := origin
	fixed := slices.Clone(r.fields)
	slices.SortFunc(fixed, func(a, b requestField) int { return strings.Compare(a.name, b.name) })
	for _, field := range fixed {
		// The limit of one answer is no part of what came before it.
		if field.name == "messages" || field.name == "max_tokens" {
			continue
		}
		digester := newContentDigester(r.body, false)
		digester.At = field.value.Start
		if err := digester.value(); err != nil {
			return nil, err
		}
		scope = joinDigests(joinDigests(scope, NameDigest(field.name)), digester.finish())
	}
	conversation := &Conversation{Scope: scope, whole: scope}
	digester := newContentDigester(nil, true)
	for i, message := range r.messages {
		part, role, err := digester.message(message.Of(r.body))
		if err != nil {
			return nil, err
		}
		conversation.whole = joinDigests(conversation.whole, part)
		switch role {
		case "assistant":
			conversation.Answered = conversation.whole
			conversation.newFrom = i + 1
			conversation.hasNew = false
		case "user":
			conversation.hasNew = true
		case "system":
			// An instruction alone is no turn of its own.
		default:
			return nil, fmt.Errorf("%w: role %s", ErrBodyUnsupported, role)
		}
	}
	conversation.isThinkingBound = r.isThinkingBound()
	return conversation, nil
}

// WholeBody returns the body with the thread's create in it, before stream,
// where Claude Code itself writes it.
func (r *ToolRequest) WholeBody() []byte {
	stream, _ := r.field("stream")
	out := make([]byte, 0, len(r.body)+32)
	out = append(out, r.body[:stream.member.Start]...)
	out = append(out, `"thread":{"type":"create"},`...)
	return append(out, r.body[stream.member.Start:]...)
}

// ContinueBody returns the body of a continue request. It holds the messages
// after the kept answer and every field the vendor does not store itself.
func (r *ToolRequest) ContinueBody(conversation *Conversation, answer KeptAnswer) ([]byte, error) {
	messages := r.messages[conversation.newFrom:]
	size := 256
	for _, field := range r.fields {
		if field.name != "messages" && field.name != "tools" && field.name != "system" {
			size += len(field.member.Of(r.body)) + 1
		}
	}
	size += messages[len(messages)-1].End - messages[0].Start
	out := bytes.NewBuffer(make([]byte, 0, size))
	link, err := json.Marshal(answer.MessageID)
	if err != nil {
		return nil, fmt.Errorf("encode message id: %w", err)
	}
	for _, field := range r.fields {
		switch field.name {
		case "tools":
			continue
		case "stream":
			out.WriteString(`,"thread":{"type":"continue","previous_message_id":`)
			out.Write(link)
			out.WriteString(`},`)
			out.Write(field.member.Of(r.body))
		case "system":
			billing := r.billingBlock(field.value)
			if billing == nil {
				continue
			}
			out.WriteString(`,"system":[`)
			out.Write(billing)
			out.WriteByte(']')
		case "messages":
			out.WriteString(`,"messages":[`)
			out.Write(r.body[messages[0].Start:messages[len(messages)-1].End])
			out.WriteByte(']')
		case "thinking":
			thinking := field.value.Of(r.body)
			if answer.IsThinkingBound && !bytes.Contains(thinking, []byte(`"block_binding"`)) {
				out.WriteString(`,"thinking":`)
				out.Write(bytes.TrimRight(thinking[:len(thinking)-1], " \n\r\t"))
				out.WriteString(`,"block_binding":{"prefix_mismatch_behavior":"drop_block"}}`)
				continue
			}
			fallthrough
		default:
			out.WriteByte(',')
			out.Write(field.member.Of(r.body))
		}
	}
	out.WriteByte('}')
	body := out.Bytes()
	body[0] = '{'
	return body, nil
}

func (r *ToolRequest) field(name string) (requestField, bool) {
	for _, field := range r.fields {
		if field.name == name {
			return field, true
		}
	}
	return requestField{}, false
}

func (r *ToolRequest) readMessages(scanner *jsonscan.Scanner) (jsonscan.Span, error) {
	scanner.SkipSpace()
	start := scanner.At
	err := scanner.Elements(func() error {
		message, errSkip := scanner.Skip()
		r.messages = append(r.messages, message)
		return errSkip
	})
	return jsonscan.Span{Start: start, End: scanner.At}, err
}

// billingBlock returns the first system block when Claude Code describes
// itself in it. The gateway completes that block on every request.
func (r *ToolRequest) billingBlock(system jsonscan.Span) []byte {
	if r.body[system.Start] != '[' {
		return nil
	}
	scanner := jsonscan.Scanner{Text: r.body, At: system.Start + 1}
	block, err := scanner.Skip()
	if err != nil {
		return nil
	}
	var parsed struct{ Type, Text string }
	if json.Unmarshal(block.Of(r.body), &parsed) != nil || parsed.Type != "text" || !strings.HasPrefix(parsed.Text, BillingPrefix) {
		return nil
	}
	return block.Of(r.body)
}

// isThinkingBound reports whether the gateway adds thinking.block_binding to
// this request when it goes whole. A continue request must then carry the
// same value, because a thread's thinking field never changes.
func (r *ToolRequest) isThinkingBound() bool {
	field, isPresent := r.field("thinking")
	if !isPresent {
		return false
	}
	var thinking struct{ Type string }
	if json.Unmarshal(field.value.Of(r.body), &thinking) != nil || thinking.Type != "adaptive" {
		return false
	}
	model := strings.ToLower(r.Model())
	if !slices.ContainsFunc(boundThinkingModels, func(prefix string) bool { return strings.HasPrefix(model, prefix) }) {
		return false
	}
	return slices.ContainsFunc(r.messages, func(message jsonscan.Span) bool { return hasSignedThinking(message.Of(r.body)) })
}

func hasSignedThinking(message []byte) bool {
	if !bytes.Contains(message, []byte(`thinking"`)) {
		return false
	}
	var parsed struct {
		Role    string
		Content json.RawMessage
	}
	if json.Unmarshal(message, &parsed) != nil || parsed.Role != "assistant" {
		return false
	}
	var blocks []struct{ Type, Signature, Data string }
	if json.Unmarshal(parsed.Content, &blocks) != nil {
		return false
	}
	for _, block := range blocks {
		if block.Type == "thinking" && block.Signature != "" || block.Type == "redacted_thinking" && block.Data != "" {
			return true
		}
	}
	return false
}
