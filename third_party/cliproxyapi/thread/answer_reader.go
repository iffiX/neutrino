package thread

import (
	"bytes"
	"encoding/json"
	"strings"

	"github.com/iffiX/neutrino/third_party/cliproxyapi/jsonscan"
)

// Stop reasons after which the vendor keeps a thread for certain.
var keptStops = map[string]bool{"end_turn": true, "stop_sequence": true, "tool_use": true}

// AnswerReader follows an answer's event stream and computes the digest the
// answer has as a message of the next request. A stream it does not fully
// follow yields no digest.
type AnswerReader struct {
	pending   []byte
	size      int
	messageID string
	blocks    []*answerBlock
	stop      string
	isBroken  bool
	isDone    bool
}

// answerBlock is one content block of an answer in the making. start is the
// block as the stream opened it, and the strings are what followed.
type answerBlock struct {
	start     json.RawMessage
	appended  map[string]*strings.Builder
	input     strings.Builder
	citations []json.RawMessage
}

type answerEvent struct {
	Type    string
	Index   int
	Message struct {
		ID      string
		Content []json.RawMessage
	}
	ContentBlock json.RawMessage `json:"content_block"`
	Delta        json.RawMessage
	Usage        struct{ Iterations []struct{ Type string } }
}

// Read takes the next bytes of the stream.
func (a *AnswerReader) Read(data []byte) {
	if a.size += len(data); a.size > AnswerBytesMax {
		a.isBroken = true
	}
	if a.isBroken || a.isDone {
		return
	}
	a.pending = append(a.pending, data...)
	for {
		end := bytes.IndexByte(a.pending, '\n')
		if end < 0 {
			return
		}
		line := bytes.TrimSpace(a.pending[:end])
		if payload, isData := bytes.CutPrefix(line, []byte("data:")); isData {
			var event answerEvent
			if json.Unmarshal(payload, &event) != nil || !a.follow(&event) {
				a.isBroken = true
				return
			}
		}
		a.pending = a.pending[end+1:]
	}
}

// Finish returns the answer's message id and digest once message_stop has
// passed. ok is false for an answer that is not continued from.
func (a *AnswerReader) Finish() (id string, digest Digest, ok bool) {
	if a.isBroken || !a.isDone || a.messageID == "" || !keptStops[a.stop] || len(a.blocks) == 0 {
		return "", Digest{}, false
	}
	blocks := make([]json.RawMessage, len(a.blocks))
	for i, block := range a.blocks {
		if blocks[i], ok = block.finish(); !ok {
			return "", Digest{}, false
		}
	}
	content := append([]byte("["), bytes.Join(rawParts(blocks), []byte(","))...)
	digest, err := answerDigest(append(content, ']'))
	return a.messageID, digest, err == nil
}

// IsDone reports whether message_stop has passed.
func (a *AnswerReader) IsDone() bool { return a.isDone }

// follow applies one event. It returns false for one it does not know.
func (a *AnswerReader) follow(event *answerEvent) bool {
	switch event.Type {
	case "ping":
		return true
	case "message_start":
		a.messageID = event.Message.ID
		return len(event.Message.Content) == 0
	case "content_block_start":
		a.blocks = append(a.blocks, &answerBlock{start: event.ContentBlock, appended: map[string]*strings.Builder{}})
		return event.Index == len(a.blocks)-1
	case "content_block_delta":
		return event.Index == len(a.blocks)-1 && a.blocks[event.Index].follow(event.Delta)
	case "content_block_stop":
		return event.Index == len(a.blocks)-1
	case "message_delta":
		var delta struct {
			StopReason string `json:"stop_reason"`
		}
		if json.Unmarshal(event.Delta, &delta) != nil {
			return false
		}
		a.stop = delta.StopReason
		// An answer of several models is not stored by the vendor.
		for _, iteration := range event.Usage.Iterations {
			if iteration.Type != "message" {
				return false
			}
		}
		return true
	case "message_stop":
		a.isDone = true
		return true
	}
	return false
}

func (b *answerBlock) follow(raw json.RawMessage) bool {
	var delta struct {
		Type, Text, Thinking, Signature string
		PartialJSON                     string `json:"partial_json"`
		Citation                        json.RawMessage
	}
	if json.Unmarshal(raw, &delta) != nil {
		return false
	}
	switch delta.Type {
	case "text_delta":
		b.extend("text", delta.Text)
	case "thinking_delta":
		b.extend("thinking", delta.Thinking)
	case "signature_delta":
		if _, isRepeated := b.appended["signature"]; isRepeated {
			return false
		}
		b.extend("signature", delta.Signature)
	case "input_json_delta":
		b.input.WriteString(delta.PartialJSON)
	case "citations_delta":
		b.citations = append(b.citations, delta.Citation)
	default:
		return false
	}
	return true
}

func (b *answerBlock) extend(name, text string) {
	if b.appended[name] == nil {
		b.appended[name] = &strings.Builder{}
	}
	b.appended[name].WriteString(text)
}

// finish returns the block with everything that followed put in its place.
func (b *answerBlock) finish() (json.RawMessage, bool) {
	out := bytes.NewBufferString("{")
	scanner := jsonscan.Scanner{Text: b.start}
	found := 0
	err := scanner.Members(func(name jsonscan.Span, _ bool) error {
		value, err := scanner.Skip()
		if err != nil {
			return err
		}
		if out.Len() > 1 {
			out.WriteByte(',')
		}
		out.Write(b.start[name.Start-1 : name.End+1])
		out.WriteByte(':')
		key := string(name.Of(b.start))
		switch text := b.appended[key]; {
		case text != nil:
			var opening string
			if err = json.Unmarshal(value.Of(b.start), &opening); err != nil {
				return err
			}
			joined, errJoin := json.Marshal(opening + text.String())
			if errJoin != nil {
				return errJoin
			}
			out.Write(joined)
			found++
		case key == inputName && b.input.Len() > 0:
			out.WriteString(b.input.String())
			found++
		case key == "citations" && len(b.citations) > 0:
			out.WriteString("[" + string(bytes.Join(rawParts(b.citations), []byte(","))) + "]")
			found++
		default:
			out.Write(value.Of(b.start))
		}
		return nil
	})
	expected := len(b.appended)
	if b.input.Len() > 0 {
		expected++
	}
	if len(b.citations) > 0 {
		expected++
	}
	out.WriteByte('}')
	return out.Bytes(), err == nil && found == expected && json.Valid(out.Bytes())
}

func rawParts(values []json.RawMessage) [][]byte {
	parts := make([][]byte, len(values))
	for i, value := range values {
		parts[i] = value
	}
	return parts
}
