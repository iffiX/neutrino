package schemaguard

import (
	"encoding/json"
	"fmt"
	"strings"
	"testing"
	"time"
)

var testRules = []Rule{{Models: []string{"qwen3-8b", "lab-*"}, PatternDepthMax: 2, PatternLengthMax: 40}}

func TestInspect(t *testing.T) {
	deep, long, fine := `((((a))))`, strings.Repeat("a", 41), `^(a|(b))+$`
	quoted := func(text string) string { out, _ := json.Marshal(text); return string(out) }
	schema := func(pattern string) string {
		return `{"type":"object","properties":{"a":{"type":"array","items":{"type":"string","pattern":` + quoted(pattern) + `}}}}`
	}
	tests := map[string]struct {
		body      string
		isRefused bool
	}{
		"chat response_format":      {`{"response_format":{"type":"json_schema","json_schema":{"name":"x","schema":` + schema(deep) + `}}}`, true},
		"chat tool":                 {`{"messages":[],"tools":[{"type":"function","function":{"name":"x","parameters":` + schema(deep) + `}}]}`, true},
		"responses text format":     {`{"input":"hi","text":{"format":{"type":"json_schema","schema":` + schema(deep) + `}}}`, true},
		"responses tool":            {`{"input":[],"tools":[{"type":"function","name":"x","parameters":` + schema(deep) + `}]}`, true},
		"responses tool in input":   {`{"input":[{"type":"additional_tools","tools":[{"parameters":` + schema(deep) + `}]}]}`, true},
		"claude tool":               {`{"tools":[{"name":"x","input_schema":` + schema(deep) + `}]}`, true},
		"claude output format":      {`{"output_config":{"format":{"type":"json_schema","schema":` + schema(deep) + `}}}`, true},
		"long":                      {`{"tools":[{"input_schema":` + schema(long) + `}]}`, true},
		"at both limits":            {`{"tools":[{"input_schema":` + schema(`((`+strings.Repeat("a", 36)+`))`) + `}]}`, false},
		"fine":                      {`{"tools":[{"input_schema":` + schema(fine) + `}]}`, false},
		"escaped name":              {`{"tools":[{"input_schema":{"p\u0061ttern":"((((a))))"}}]}`, true},
		"escaped bracket":           {`{"tools":[{"input_schema":{"pattern":"\u0028\u0028\u0028a)))"}}]}`, true},
		"brackets as text":          {`{"tools":[{"input_schema":` + schema(`\(\(\(\([((((]`) + `}]}`, false},
		"name of a property":        {`{"tools":[{"input_schema":{"properties":{"(((a)))":{"type":"string"}}}}]}`, false},
		"property named pattern":    {`{"tools":[{"input_schema":{"properties":{"pattern":{"type":"string","description":"(((a)))"}}}}]}`, false},
		"its own pattern":           {`{"tools":[{"input_schema":{"properties":{"pattern":{"pattern":"(((a)))"}}}}]}`, true},
		"name as a pattern":         {`{"tools":[{"input_schema":{"patternProperties":{"(((a)))":{"type":"string"}}}}]}`, true},
		"example":                   {`{"tools":[{"input_schema":{"default":{"pattern":"(((a)))"}}}]}`, false},
		"definition":                {`{"tools":[{"input_schema":{"$defs":{"a":{"anyOf":[{"pattern":"(((a)))"}]}}}}]}`, true},
		"pattern in the talk":       {`{"messages":[{"role":"user","content":"{\"pattern\":\"(((a)))\"}"}]}`, false},
		"a tool call in the talk":   {`{"messages":[{"role":"assistant","content":[{"type":"tool_use","input":{"pattern":"(((a)))"}}]}]}`, false},
		"broken text":               {`{"tools":[`, true},
		"deep brackets, no pattern": {`{"tools":[` + strings.Repeat("[", 600) + strings.Repeat("]", 600) + `]}`, true},
	}
	for name, test := range tests {
		if refusal := Inspect(testRules, "qwen3-8b", []byte(test.body)); (refusal != nil) != test.isRefused {
			t.Errorf("%s: %+v", name, refusal)
		}
		if refusal := Inspect(testRules, "another", []byte(test.body)); refusal != nil {
			t.Errorf("%s: a model no rule names is refused", name)
		}
	}
}

func TestRuleNamesModels(t *testing.T) {
	body := []byte(`{"tools":[{"input_schema":{"pattern":"(((a)))"}}]}`)
	for model, isNamed := range map[string]bool{
		"qwen3-8b": true, "QWEN3-8B": true, "qwen3-8b(high)": true, "lab-1": true, "qwen3-8b-x": false, "lab": false, "": false,
	} {
		if got := Inspect(testRules, model, body) != nil; got != isNamed {
			t.Errorf("%q: refused %t", model, got)
		}
	}
}

func TestGroupDepth(t *testing.T) {
	for pattern, want := range map[string]int{
		``: 0, `a`: 0, `(a)(b)`: 1, `((a)b)`: 2, `(?:(?=a))`: 2, `\((a)`: 1, `[(]`: 0, `[\](]`: 0, `a)(b)`: 1, `(((`: 3, `[^(]`: 0,
	} {
		if got := groupDepth(pattern, false); got != want {
			t.Errorf("%s: %d, want %d", pattern, got, want)
		}
	}
	// One engine ends the class at the first ], another reads on.
	if groupDepth(`[](((]`, false) != 3 || groupDepth(`[](((]`, true) != 0 {
		t.Error("a ] that comes first has one reading")
	}
}

func TestRuleCheck(t *testing.T) {
	for _, rule := range []Rule{{}, {Models: []string{"a"}}, {Models: []string{""}, PatternDepthMax: 1}, {PatternDepthMax: 1}, {Models: []string{"a"}, PatternDepthMax: -1, PatternLengthMax: 5}} {
		if rule.Check() == nil {
			t.Errorf("%+v passes", rule)
		}
	}
	if err := testRules[0].Check(); err != nil {
		t.Error(err)
	}
}

func TestRefusalBody(t *testing.T) {
	refusal := Inspect(testRules, "lab-1", []byte(`{"tools":[{"parameters":{"pattern":"(((a)))"}}]}`))
	for _, format := range []string{"claude", "openai", "openai-response"} {
		var answer struct {
			Error struct{ Type, Message string }
		}
		if err := json.Unmarshal(refusal.Body(format), &answer); err != nil || answer.Error.Type != "invalid_request_error" || !strings.Contains(answer.Error.Message, "3 deep") {
			t.Errorf("%s: %s", format, refusal.Body(format))
		}
	}
}

// BenchmarkInspect reads a body of 2 MB with 200 tools and a long talk.
func BenchmarkInspect(b *testing.B) {
	var body strings.Builder
	body.WriteString(`{"model":"qwen3-8b","tools":[`)
	for i := range 200 {
		fmt.Fprintf(&body, `{"type":"function","function":{"name":"t%d","parameters":{"type":"object","properties":{"a":{"type":"string","pattern":"^(a|b)+$"}}}}},`, i)
	}
	body.WriteString(`{}],"messages":[`)
	for body.Len() < 2<<20 {
		body.WriteString(`{"role":"user","content":"` + strings.Repeat(`some text with \"quotes\" and\n `, 30) + `"},`)
	}
	body.WriteString(`{}]}`)
	text := []byte(body.String())
	b.SetBytes(int64(len(text)))
	for b.Loop() {
		if refusal := Inspect(testRules, "qwen3-8b", text); refusal != nil {
			b.Fatal(refusal)
		}
	}
}

// FuzzInspect checks that no body makes the walk stop the program.
func FuzzInspect(f *testing.F) {
	f.Add([]byte(`{"tools":[{"input_schema":{"pattern":"((("}}]}`))
	f.Fuzz(func(t *testing.T, body []byte) {
		started := time.Now()
		Inspect(testRules, "qwen3-8b", body)
		if time.Since(started) > time.Second {
			t.Fatalf("%d bytes took %s", len(body), time.Since(started))
		}
	})
}
