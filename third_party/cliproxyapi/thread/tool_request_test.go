package thread

import (
	"errors"
	"fmt"
	"slices"
	"strings"
	"testing"
)

func testBody(members string) []byte {
	return []byte(`{"model":"claude-opus-5-6","messages":[{"role":"user","content":"a"}],"tools":[],` + members + `"stream":true}`)
}

func TestCheckThread(t *testing.T) {
	for body, isFit := range map[string]bool{
		string(testBody("")): true,
		string(testBody(`"thinking":{"type":"adaptive"},"output_config":{},`)): true,
		string(testBody(`"safeguards":[{"type":"dangerous_tool_use"}],`)):      true,
		string(testBody(`"new_field":1,`)):                                     false,
		string(testBody(`"safeguards":[],"safeguards_v2":[],`)):                false,
		string(testBody(`"thread":{"type":"create"},`)):                        false,
		`{"model":"m","messages":[],"tools":[],"stream":true}`:                 false,
		`{"model":"m","messages":[{}],"stream":true}`:                          false,
		`{"model":"m","messages":[{}],"tools":[],"stream":false}`:              false,
		`{"model":"m","messages":[{}],"tools":[]}`:                             false,
	} {
		request, err := ReadToolRequest([]byte(body))
		if err != nil {
			t.Fatalf("%s: %v", body, err)
		}
		if err = request.CheckThread(); (err == nil) != isFit || err != nil && !errors.Is(err, ErrBodyUnsupported) {
			t.Errorf("%s: %v", body, err)
		}
	}
	for _, body := range []string{``, `[]`, `{"model":"a","model":"b"}`, `{"mod\u0065l":"a"}`, `{"messages":1}`, `{} {}`} {
		if _, err := ReadToolRequest([]byte(body)); err == nil {
			t.Errorf("%s is read", body)
		}
	}
}

// TestFixedFieldsSeparate checks that a fixed field is part of what a
// conversation is compared by and a field of one turn is not, whether it is
// changed, new or gone.
func TestFixedFieldsSeparate(t *testing.T) {
	scope := func(body []byte, origin string) Digest {
		request, err := ReadToolRequest(body)
		if err != nil {
			t.Fatal(err)
		}
		conversation, err := request.Compare(NameDigest(origin))
		if err != nil {
			t.Fatal(err)
		}
		return conversation.Scope
	}
	bare := scope(testBody(""), "a")
	if scope(testBody(""), "b") == bare {
		t.Error("the caller does not separate")
	}
	var turnFields []string
	for name, isFixed := range threadFields {
		if !isFixed {
			turnFields = append(turnFields, name)
		}
		if name == "model" || name == "messages" || name == "tools" || name == "stream" {
			continue
		}
		first := scope(testBody(fmt.Sprintf(`%q:[{"a":1}],`, name)), "a")
		second := scope(testBody(fmt.Sprintf(`%q:[{"a":2}],`, name)), "a")
		if (first != bare) != isFixed || (first != second) != isFixed {
			t.Errorf("%s: separates when new %t, when changed %t", name, first != bare, first != second)
		}
	}
	slices.Sort(turnFields)
	if got := strings.Join(turnFields, " "); got != "max_tokens messages metadata safeguards service_tier stop_sequences" {
		t.Errorf("fields of one turn: %s", got)
	}
}

// TestContinueBodyCarriesTheNewestTurnFields checks that a continue request
// holds the fields of its own turn.
func TestContinueBodyCarriesTheNewestTurnFields(t *testing.T) {
	for _, members := range []string{``, `"safeguards":[{"classifier_context":{"live_cwd":"/b"}}],`, `"metadata":{"user_id":"2"},"safeguards":[],"stop_sequences":["x"],"service_tier":"auto",`} {
		request, err := ReadToolRequest([]byte(`{"model":"m","messages":[{"role":"user","content":"a"},{"role":"assistant","content":"b"},{"role":"user","content":"c"}],"tools":[],` + members + `"stream":true}`))
		if err != nil {
			t.Fatal(err)
		}
		conversation, err := request.Compare(Digest{})
		if err != nil {
			t.Fatal(err)
		}
		got, err := request.ContinueBody(conversation, KeptAnswer{MessageID: "msg_1"})
		want := `{"model":"m","messages":[{"role":"user","content":"c"}],` + members + `"thread":{"type":"continue","previous_message_id":"msg_1"},"stream":true}`
		if err != nil || string(got) != want {
			t.Errorf("got  %s\nwant %s", got, want)
		}
	}
}

func TestContinueBodyCarriesTheBinding(t *testing.T) {
	body := `{"model":"claude-opus-5-6","system":[{"type":"text","text":"x-anthropic-billing-header: cc_version=1;"},{"type":"text","text":"long"}],"thinking":{"type":"adaptive" },"tools":[],"messages":[{"role":"user","content":"a"},{"role":"assistant","content":[{"type":"thinking","thinking":"","signature":"s"}]},{"role":"user","content":"b"}],"stream":true}`
	request, err := ReadToolRequest([]byte(body))
	if err != nil {
		t.Fatal(err)
	}
	conversation, err := request.Compare(Digest{})
	if err != nil || !conversation.IsThinkingBound() {
		t.Fatalf("bound %t, %v", conversation.IsThinkingBound(), err)
	}
	for isBound, thinking := range map[bool]string{true: `{"type":"adaptive","block_binding":{"prefix_mismatch_behavior":"drop_block"}}`, false: `{"type":"adaptive" }`} {
		got, err := request.ContinueBody(conversation, KeptAnswer{MessageID: "msg_1", IsThinkingBound: isBound})
		want := `{"model":"claude-opus-5-6","system":[{"type":"text","text":"x-anthropic-billing-header: cc_version=1;"}],"thinking":` + thinking + `,"messages":[{"role":"user","content":"b"}],"thread":{"type":"continue","previous_message_id":"msg_1"},"stream":true}`
		if err != nil || string(got) != want {
			t.Errorf("got  %s\nwant %s", got, want)
		}
	}
}

func TestAnswerReaderKeepsOnlyWhatItFollows(t *testing.T) {
	open := "data: {\"type\":\"message_start\",\"message\":{\"id\":\"m\",\"content\":[]}}\n" +
		"data: {\"type\":\"content_block_start\",\"index\":0,\"content_block\":{\"type\":\"text\",\"text\":\"\"}}\n"
	end := "data: {\"type\":\"message_delta\",\"delta\":{\"stop_reason\":\"end_turn\"}}\ndata: {\"type\":\"message_stop\"}\n"
	for name, test := range map[string]struct {
		stream string
		isKept bool
	}{
		"whole":                 {open + end, true},
		"with a ping":           {open + "data: {\"type\":\"ping\"}\n" + end, true},
		"with a review":         {open + strings.Replace(end, `"}}`, `"},"safeguard_results":[{"type":"dangerous_tool_use"}]}`, 1), true},
		"no end":                {open, false},
		"an unknown event":      {open + "data: {\"type\":\"news\"}\n" + end, false},
		"an unknown delta":      {open + "data: {\"type\":\"content_block_delta\",\"index\":0,\"delta\":{\"type\":\"hologram_delta\"}}\n" + end, false},
		"a delta out of order":  {open + "data: {\"type\":\"content_block_delta\",\"index\":1,\"delta\":{\"type\":\"text_delta\",\"text\":\"a\"}}\n" + end, false},
		"an error":              {open + "data: {\"type\":\"error\"}\n" + end, false},
		"refused":               {open + strings.Replace(end, "end_turn", "refusal", 1), false},
		"another model":         {open + strings.Replace(end, `"}}`, `"},"usage":{"iterations":[{"type":"fallback_message"}]}}`, 1), false},
		"a delta with no place": {open + "data: {\"type\":\"content_block_delta\",\"index\":0,\"delta\":{\"type\":\"thinking_delta\",\"thinking\":\"a\"}}\n" + end, false},
	} {
		var reader AnswerReader
		reader.Read([]byte(test.stream))
		if _, _, isKept := reader.Finish(); isKept != test.isKept {
			t.Errorf("%s: kept %t", name, isKept)
		}
	}
}
