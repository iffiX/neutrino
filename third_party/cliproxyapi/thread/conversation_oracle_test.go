package thread

import (
	"bytes"
	"encoding/json"
	"fmt"
	"math/rand/v2"
	"os"
	"slices"
	"strconv"
	"strings"
	"testing"
	"time"
)

// oracleSeed makes every run of the oracle the same one.
const oracleSeed = 20270101

// oracleVendor keeps whole conversations as the vendor does, so that what a
// continue request amounts to can be compared with what the tool sent.
type oracleVendor struct {
	threads map[string]map[string]any
	count   int
}

// oracleTalk is one conversation as the tool holds it.
type oracleTalk struct {
	fields   map[string]any
	messages []any
	isEdited bool
}

// oracleRandom makes contents and edits.
type oracleRandom struct{ *rand.Rand }

func plainMessage(t *testing.T, message []byte) string {
	t.Helper()
	decoder := json.NewDecoder(bytes.NewReader(message))
	decoder.UseNumber()
	var value map[string]any
	if err := decoder.Decode(&value); err != nil {
		t.Fatalf("%s: %v", message, err)
	}
	return plainText(value)
}

// plainText writes a message without marks and with its content as blocks.
func plainText(message any) string {
	value := withoutMarks(message, false).(map[string]any)
	if text, isText := value["content"].(string); isText {
		value["content"] = []any{map[string]any{"type": "text", "text": text}}
	}
	out, _ := json.Marshal(value)
	return string(out)
}

func withoutMarks(value any, isInput bool) any {
	switch value := value.(type) {
	case map[string]any:
		out := map[string]any{}
		for name, member := range value {
			_, isObject := member.(map[string]any)
			if name == "cache_control" && !isInput && (isObject || member == nil) {
				continue
			}
			out[name] = withoutMarks(member, isInput || name == "input")
		}
		return out
	case []any:
		out := make([]any, len(value))
		for i, element := range value {
			out[i] = withoutMarks(element, isInput)
		}
		return out
	}
	return value
}

func (r oracleRandom) text() string {
	parts := []string{"a", "é", "中", "😀", "\n", "\"", "\\", "<", "&", "\u2028", "{", "]", "cache_control", " ", "\x00", "input"}
	var out strings.Builder
	for range 1 + r.IntN(12) {
		out.WriteString(parts[r.IntN(len(parts))])
	}
	return out.String() + strconv.Itoa(r.IntN(1000))
}

func (r oracleRandom) data() string {
	const letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/" // scan: allow
	out := make([]byte, 4*(1+r.IntN(60)))
	for i := range out {
		out[i] = letters[r.IntN(len(letters))]
	}
	return string(out)
}

func (r oracleRandom) id(prefix string) string {
	return fmt.Sprintf("%s_%012x", prefix, r.Uint64()>>16)
}

// block returns one content block of a user's message. Any kind can be in a
// tool's result.
func (r oracleRandom) block(depth int) any {
	source := func(kind, media string) map[string]any {
		switch r.IntN(3) {
		case 0:
			return map[string]any{"type": "url", "url": "https://assets.lab.test/" + r.data()}
		case 1:
			return map[string]any{"type": "file", "file_id": r.id("file")}
		}
		return map[string]any{"type": kind, "media_type": media, "data": r.data()}
	}
	switch kind := r.IntN(9); {
	case kind == 0:
		return map[string]any{"type": "image", "source": source("base64", "image/png")}
	case kind == 1:
		return map[string]any{"type": "document", "title": r.text(), "source": source("base64", "application/pdf")}
	case kind == 2:
		return map[string]any{"type": "document", "citations": map[string]any{"enabled": true}, "source": source("text", "text/plain")}
	case kind == 3:
		return map[string]any{"type": "search_result", "source": "https://a.test", "title": r.text(), "content": []any{map[string]any{"type": "text", "text": r.text()}}}
	case kind == 4:
		return map[string]any{"type": "hologram", "layers": []any{r.Float64(), nil, true, map[string]any{"input": map[string]any{"cache_control": map[string]any{"type": r.text()}}, "data": r.data()}}}
	case kind < 7 && depth < 3:
		content := []any{}
		for range r.IntN(4) {
			content = append(content, r.block(depth+1))
		}
		return map[string]any{"type": "tool_result", "tool_use_id": r.id("toolu"), "is_error": r.IntN(4) == 0, "content": content}
	}
	return map[string]any{"type": "text", "text": r.text()}
}

// answer returns the blocks of one answer.
func (r oracleRandom) answer() []any {
	var out []any
	for range 1 + r.IntN(4) {
		switch r.IntN(6) {
		case 0:
			out = append(out, map[string]any{"type": "thinking", "thinking": r.text(), "signature": r.data()})
		case 1:
			out = append(out, map[string]any{"type": "redacted_thinking", "data": r.data()})
		case 2:
			out = append(out, map[string]any{"type": "server_tool_use", "id": r.id("srvtoolu"), "name": "web_search", "input": map[string]any{"query": r.text()}})
			out = append(out, map[string]any{"type": "web_search_tool_result", "tool_use_id": r.id("srvtoolu"), "content": []any{map[string]any{"type": "web_search_result", "encrypted_content": r.data()}}})
		case 3:
			out = append(out, map[string]any{"type": "hologram_call", "cells": []any{1, r.text()}})
		case 4:
			out = append(out, map[string]any{"type": "text", "text": r.text(), "citations": []any{map[string]any{"cited_text": r.text()}}})
		default:
			out = append(out, map[string]any{"type": "tool_use", "id": r.id("toolu"), "name": "Bash", "input": map[string]any{"command": r.text(), "cache_control": nil, "n": r.IntN(99)}})
		}
	}
	return append(out, map[string]any{"type": "text", "text": r.text()})
}

// stream writes an answer as the vendor streams it.
func (r oracleRandom) stream(id string, blocks []any, stop string) []byte {
	var out bytes.Buffer
	event := func(kind string, members map[string]any) {
		members["type"] = kind
		data, _ := json.Marshal(members)
		fmt.Fprintf(&out, "event: %s\ndata: %s\n\n", kind, data)
	}
	event("message_start", map[string]any{"message": map[string]any{"id": id, "content": []any{}}})
	for i, block := range blocks {
		start := map[string]any{}
		for name, member := range block.(map[string]any) {
			start[name] = member
		}
		var deltas []map[string]any
		split := func(kind, member, text string) {
			runes := []rune(text)
			for len(runes) > 0 {
				n := min(len(runes), 1+r.IntN(5))
				deltas = append(deltas, map[string]any{"type": kind, member: string(runes[:n])})
				runes = runes[n:]
			}
		}
		switch start["type"] {
		case "text":
			split("text_delta", "text", start["text"].(string))
			start["text"] = ""
			if cited, isCited := start["citations"]; isCited {
				deltas = append(deltas, map[string]any{"type": "citations_delta", "citation": cited.([]any)[0]})
				start["citations"] = []any{}
			}
		case "thinking":
			split("thinking_delta", "thinking", start["thinking"].(string))
			deltas = append(deltas, map[string]any{"type": "signature_delta", "signature": start["signature"]})
			start["thinking"], start["signature"] = "", ""
		case "tool_use", "server_tool_use":
			input, _ := json.Marshal(start["input"])
			split("input_json_delta", "partial_json", string(input))
			start["input"] = map[string]any{}
		}
		event("content_block_start", map[string]any{"index": i, "content_block": start})
		for _, delta := range deltas {
			event("content_block_delta", map[string]any{"index": i, "delta": delta})
		}
		event("content_block_stop", map[string]any{"index": i})
	}
	event("message_delta", map[string]any{"delta": map[string]any{"stop_reason": stop}})
	event("message_stop", map[string]any{})
	return out.Bytes()
}

// body writes the talk as a request. Marks, white space, escapes and the form
// of a text that stands alone differ from one request to the next.
func (r oracleRandom) body(talk *oracleTalk) []byte {
	messages := make([]json.RawMessage, len(talk.messages))
	for i, message := range talk.messages {
		message = withMarks(message, func() bool { return r.IntN(40) == 0 })
		// A text that stands alone is a string, or a block as Claude Code
		// writes it.
		if role, content := message.(map[string]any)["role"], message.(map[string]any)["content"].([]any); role == "user" && len(content) == 1 {
			block, _ := withoutMarks(content[0], false).(map[string]any)
			if text, isText := block["text"].(string); isText && block["type"] == "text" && len(block) == 2 {
				message.(map[string]any)["content"] = text
				if r.IntN(2) == 0 {
					quoted, _ := json.Marshal(text)
					message.(map[string]any)["content"] = json.RawMessage(`[{"type":"text","text":` + string(quoted) + `,"cache_control":{"type":"ephemeral"}}]`)
				}
			}
		}
		raw := &bytes.Buffer{}
		encoder := json.NewEncoder(raw)
		encoder.SetEscapeHTML(r.IntN(2) == 0)
		if r.IntN(10) == 0 {
			encoder.SetIndent("", " ")
		}
		if encoder.Encode(message) != nil {
			panic("encode")
		}
		messages[i] = bytes.TrimSpace(raw.Bytes())
	}
	fields := map[string]any{"messages": messages, "stream": true}
	for name, value := range talk.fields {
		fields[name] = value
	}
	out, _ := json.Marshal(fields)
	return out
}

// withMarks copies a value and puts cache marks on objects outside an input.
func withMarks(value any, isMarked func() bool) any {
	switch value := value.(type) {
	case map[string]any:
		out := map[string]any{}
		for name, member := range value {
			if out[name] = member; name != "input" {
				out[name] = withMarks(member, isMarked)
			}
		}
		if _, hasMark := out["cache_control"]; !hasMark && isMarked() {
			out["cache_control"] = map[string]any{"type": "ephemeral"}
		}
		return out
	case []any:
		out := make([]any, len(value))
		for i, element := range value {
			out[i] = withMarks(element, isMarked)
		}
		return out
	}
	return value
}

// edited returns a copy of a value with one change at a random place.
func (r oracleRandom) edited(value any) any {
	switch value := value.(type) {
	case map[string]any:
		out := map[string]any{}
		names := []string{}
		for name, member := range value {
			out[name] = member
			names = append(names, name)
		}
		slices.Sort(names)
		if len(names) == 0 {
			return map[string]any{"more": 1}
		}
		name := names[r.IntN(len(names))]
		if r.IntN(8) == 0 {
			delete(out, name)
		} else {
			out[name] = r.edited(out[name])
		}
		return out
	case []any:
		out := slices.Clone(value)
		i := r.IntN(len(out) + 1)
		switch {
		case i == len(out):
			return append(out, "more")
		case r.IntN(4) == 0:
			return slices.Delete(out, i, i+1)
		case r.IntN(3) == 0:
			j := r.IntN(len(out))
			out[i], out[j] = out[j], out[i]
			return out
		}
		out[i] = r.edited(out[i])
		return out
	case string:
		if value == "" {
			return "x"
		}
		runes := []rune(value)
		i := r.IntN(len(runes))
		runes[i] = runes[i] ^ 1
		return string(runes)
	case bool:
		return !value
	case nil:
		return false
	}
	return r.Int()
}

// edit changes the talk's history or its fields.
func (r oracleRandom) edit(talk *oracleTalk) string {
	talk.messages = slices.Clone(talk.messages)
	i := r.IntN(len(talk.messages))
	switch r.IntN(9) {
	case 0, 1, 2:
		content := talk.messages[i].(map[string]any)
		talk.messages[i] = map[string]any{"role": content["role"], "content": r.edited(content["content"])}
		return "changed"
	case 3:
		talk.messages = slices.Delete(talk.messages, i, i+1)
		return "removed"
	case 4:
		j := r.IntN(len(talk.messages))
		talk.messages[i], talk.messages[j] = talk.messages[j], talk.messages[i]
		return "moved"
	case 5:
		talk.messages = talk.messages[:i]
		return "rewound"
	case 6:
		talk.messages = []any{map[string]any{"role": "user", "content": []any{map[string]any{"type": "text", "text": "summary " + r.text()}}}}
		return "compacted"
	}
	names := []string{"model", "tools", "system", "thinking", "output_config", "tool_choice", "temperature"}
	name := names[r.IntN(len(names))]
	fields := map[string]any{}
	for other, value := range talk.fields {
		fields[other] = value
	}
	fields[name] = r.edited(fields[name])
	talk.fields = fields
	return name
}

// turnFields changes, adds and drops the fields that belong to one turn.
func (r oracleRandom) turnFields(talk *oracleTalk) {
	fields := map[string]any{}
	for name, value := range talk.fields {
		fields[name] = value
	}
	fields["max_tokens"] = 1000 + r.IntN(1000)
	for name, value := range map[string]any{
		"metadata":       map[string]any{"user_id": r.text()},
		"safeguards":     []any{map[string]any{"type": "dangerous_tool_use", "classifier_context": map[string]any{"live_cwd": r.text(), "refused_calls": []any{r.block(0)}}}},
		"service_tier":   r.text(),
		"stop_sequences": []any{r.text()},
	} {
		switch r.IntN(4) {
		case 0:
			delete(fields, name)
		case 1:
			fields[name] = value
		}
	}
	talk.fields = fields
}

// admit returns the whole conversation a request amounts to.
func (v *oracleVendor) admit(t *testing.T, body []byte) map[string]any {
	t.Helper()
	decoder := json.NewDecoder(bytes.NewReader(body))
	decoder.UseNumber()
	var request map[string]any
	if err := decoder.Decode(&request); err != nil {
		t.Fatalf("the vendor got %s: %v", body, err)
	}
	link, _ := request["thread"].(map[string]any)
	delete(request, "thread")
	if link["type"] != "continue" {
		return request
	}
	id := link["previous_message_id"].(string)
	kept := v.threads[id]
	if kept == nil {
		t.Fatalf("%s is unknown or continued twice", id)
	}
	delete(v.threads, id)
	if request["tools"] != nil || request["system"] != nil {
		t.Fatal("a continue request holds tools or system")
	}
	request["tools"], request["system"] = kept["tools"], kept["system"]
	request["messages"] = append(slices.Clone(kept["messages"].([]any)), request["messages"].([]any)...)
	return request
}

func sameConversation(sent, seen map[string]any) error {
	a, b := sent["messages"].([]any), seen["messages"].([]any)
	if len(a) != len(b) {
		return fmt.Errorf("%d messages sent, %d seen", len(a), len(b))
	}
	for i := range a {
		if x, y := plainText(a[i]), plainText(b[i]); x != y {
			return fmt.Errorf("message %d: sent %s, seen %s", i, x, y)
		}
	}
	for name := range sent {
		x, _ := json.Marshal(sent[name])
		y, _ := json.Marshal(seen[name])
		if name != "messages" && !bytes.Equal(x, y) {
			return fmt.Errorf("%s: sent %s, seen %s", name, x, y)
		}
	}
	return nil
}

// TestContinuedConversationIsTheToolsOwn plays random conversations with
// random edits. NEUTRINO_ORACLE_TURNS sets how many turns run.
func TestContinuedConversationIsTheToolsOwn(t *testing.T) {
	turns := 600
	if text := os.Getenv("NEUTRINO_ORACLE_TURNS"); text != "" {
		turns, _ = strconv.Atoi(text)
	}
	r := oracleRandom{rand.New(rand.NewPCG(oracleSeed, 1))}
	vendor := &oracleVendor{threads: map[string]map[string]any{}}
	store := NewAnswerStore(time.Hour, 64)
	count := map[string]int{}
	var talks []*oracleTalk
	for turn := range turns {
		if len(talks) < 4 || r.IntN(60) == 0 {
			talks = append(talks, &oracleTalk{isEdited: true, fields: map[string]any{
				"model": "claude-opus-5-6", "max_tokens": 32000, "system": []any{map[string]any{"type": "text", "text": r.text()}},
				"tools": []any{map[string]any{"name": "Bash", "input_schema": map[string]any{"type": "object"}}}, "thinking": map[string]any{"type": "adaptive", "display": "omitted"},
				"output_config": map[string]any{"effort": "high"}, "metadata": map[string]any{"user_id": r.text()}, "tool_choice": map[string]any{"type": "auto"}, "temperature": 1,
			}})
		}
		at := r.IntN(len(talks))
		if len(talks) > 8 {
			talks = slices.Delete(talks, at, at+1)
			continue
		}
		talk := talks[at]
		why := "none"
		if len(talk.messages) > 0 && r.IntN(4) == 0 {
			before, _ := json.Marshal([]any{talk.fields, talk.messages})
			name := r.edit(talk)
			if after, _ := json.Marshal([]any{talk.fields, talk.messages}); !bytes.Equal(before, after) {
				why, talk.isEdited = name, true
			}
		}
		if last := len(talk.messages) - 1; last > 0 && why == "none" && r.IntN(12) == 0 && talk.messages[last].(map[string]any)["role"] == "assistant" {
			talk.messages = talk.messages[:last]
			why, talk.isEdited = "repeated", true
		} else {
			for range 1 + r.IntN(2) {
				content := []any{}
				for range 1 + r.IntN(4) {
					content = append(content, r.block(0))
				}
				talk.messages = append(talk.messages, map[string]any{"role": "user", "content": content})
			}
		}
		r.turnFields(talk)
		body := r.body(talk)
		request, err := ReadToolRequest(body)
		if err != nil {
			t.Fatalf("turn %d: %v in %s", turn, err, body)
		}
		if why == "model" || why == "tools" || why == "system" {
			// An edit can take a field away.
			if request.CheckThread() != nil {
				count["cannot be a thread"]++
				continue
			}
		}
		conversation, err := request.Compare(NameDigest("caller"))
		if err != nil {
			count["cannot be compared"]++
			continue
		}
		sent := request.WholeBody()
		isContinued := false
		if conversation.HasNewTurn() {
			if answer, isKept := store.Take(conversation.Answered); isKept {
				if sent, err = request.ContinueBody(conversation, answer); err != nil {
					t.Fatal(err)
				}
				isContinued = true
			}
		}
		seen := vendor.admit(t, sent)
		if err = sameConversation(vendor.admit(t, body), seen); err != nil {
			t.Fatalf("turn %d, edit %s, continued %t: %v", turn, why, isContinued, err)
		}
		switch {
		case isContinued && talk.isEdited:
			t.Fatalf("turn %d: continued after the edit %s", turn, why)
		case isContinued:
			count["continued"]++
		case !talk.isEdited:
			t.Fatalf("turn %d: an unchanged conversation went whole", turn)
		default:
			count["whole: "+why]++
		}
		vendor.count++
		id := fmt.Sprintf("msg_%d", vendor.count)
		answer := r.answer()
		stop := []string{"end_turn", "tool_use", "tool_use", "tool_use", "max_tokens", "refusal"}[r.IntN(6)]
		stream := r.stream(id, answer, stop)
		isCut := r.IntN(10) == 0
		if isCut {
			stream = stream[:r.IntN(len(stream)-2)]
		}
		var reader AnswerReader
		for len(stream) > 0 {
			n := min(len(stream), 1+r.IntN(400))
			reader.Read(stream[:n])
			stream = stream[n:]
		}
		messageID, digest, isKept := reader.Finish()
		if wanted := !isCut && stop != "max_tokens" && stop != "refusal"; isKept != wanted {
			t.Fatalf("turn %d: answer kept %t, cut %t, stop %s", turn, isKept, isCut, stop)
		}
		if isKept {
			decoded, _ := json.Marshal(answer)
			decoder := json.NewDecoder(bytes.NewReader(decoded))
			decoder.UseNumber()
			var blocks any
			_ = decoder.Decode(&blocks)
			kept := map[string]any{"tools": seen["tools"], "system": seen["system"]}
			kept["messages"] = append(slices.Clone(seen["messages"].([]any)), map[string]any{"role": "assistant", "content": blocks})
			vendor.threads[messageID] = kept
			store.Keep(conversation.WithAnswer(digest), KeptAnswer{MessageID: messageID})
		}
		talk.messages = append(talk.messages, map[string]any{"role": "assistant", "content": answer})
		talk.isEdited = !isKept
	}
	t.Logf("seed %d, %d turns: %v, differences 0", oracleSeed, turns, count)
}
