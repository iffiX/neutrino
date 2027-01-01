package thread

import (
	"bytes"
	"encoding/json"
	"testing"
)

func digestOf(t *testing.T, message string) Digest {
	t.Helper()
	digest, _, err := messageDigest([]byte(message))
	if err != nil {
		t.Fatalf("%s: %v", message, err)
	}
	return digest
}

func TestSameMessageHasOneDigest(t *testing.T) {
	for name, pair := range map[string][2]string{
		"white space":       {`{"role":"user","content":[{"type":"text","text":"a"}]}`, `{ "role" : "user", "content": [ {"type":"text" ,"text":"a"} ] }`},
		"escapes":           {`{"role":"user","content":"é😀\n/"}`, `{"role":"user","content":"\u00e9\ud83d\ude00\u000a\/"}`},
		"text alone":        {`{"role":"user","content":"a"}`, `{"role":"user","content":[{"type":"text","text":"a"}]}`},
		"mark on a block":   {`{"role":"user","content":"a"}`, `{"role":"user","content":[{"type":"text","text":"a","cache_control":{"type":"ephemeral","ttl":"1h"}}]}`},
		"mark that is null": {`{"role":"user","content":[{"type":"x"}]}`, `{"role":"user","content":[{"cache_control":null,"type":"x"}]}`},
		"mark nested deep":  {`{"role":"user","content":[{"type":"new","a":[{"b":{"c":1}}]}]}`, `{"role":"user","content":[{"type":"new","a":[{"b":{"c":1,"cache_control":{"type":"ephemeral"}}}]}]}`},
		"mark on a message": {`{"role":"user","content":"a"}`, `{"role":"user","content":"a","cache_control":{"type":"ephemeral"}}`},
	} {
		if digestOf(t, pair[0]) != digestOf(t, pair[1]) {
			t.Errorf("%s: two digests", name)
		}
	}
}

func TestOtherMessageHasOtherDigest(t *testing.T) {
	for name, pair := range map[string][2]string{
		"text":               {`{"role":"user","content":"a"}`, `{"role":"user","content":"b"}`},
		"role":               {`{"role":"user","content":"a"}`, `{"role":"system","content":"a"}`},
		"escaped backslash":  {`{"role":"user","content":"\\n"}`, `{"role":"user","content":"\n"}`},
		"lone surrogate":     {`{"role":"user","content":"\ud83d"}`, `{"role":"user","content":"\ud83e"}`},
		"surrogate and sign": {`{"role":"user","content":"\ud83d"}`, `{"role":"user","content":"\ufffd"}`},
		"moved border":       {`{"role":"user","content":["ab","c"]}`, `{"role":"user","content":["a","bc"]}`},
		"string and literal": {`{"role":"user","content":[1]}`, `{"role":"user","content":["1"]}`},
		"order of members":   {`{"role":"user","content":[{"a":1,"b":2}]}`, `{"role":"user","content":[{"b":2,"a":1}]}`},
		"nesting":            {`{"role":"user","content":[[1],2]}`, `{"role":"user","content":[[1,2]]}`},
		"member more":        {`{"role":"user","content":"a"}`, `{"role":"user","content":"a","id":"m"}`},
		"mark in an input":   {`{"role":"user","content":[{"input":{"a":1}}]}`, `{"role":"user","content":[{"input":{"a":1,"cache_control":{"type":"ephemeral"}}}]}`},
		"mark that is text":  {`{"role":"user","content":[{"a":1}]}`, `{"role":"user","content":[{"a":1,"cache_control":"x"}]}`},
		"mark in text":       {`{"role":"user","content":"a"}`, `{"role":"user","content":"a\"cache_control\":null"}`},
	} {
		if digestOf(t, pair[0]) == digestOf(t, pair[1]) {
			t.Errorf("%s: one digest", name)
		}
	}
}

func TestMessageWithoutDigest(t *testing.T) {
	for _, message := range []string{
		`[]`, `{}`, `{"role":"user"}`, `{"content":"a"}`, `{"role":"user","content":"a","content":"b"}`,
		`{"role":"user","role":"user","content":"a"}`, `{"role":"user","content":"\x"}`, `{"role":"user","content":"\u12"}`,
		"{\"role\":\"user\",\"content\":\"\xff\"}",
	} {
		if _, _, err := messageDigest([]byte(message)); err == nil {
			t.Errorf("%s has a digest", message)
		}
	}
}

// FuzzMessageDigest checks that two contents with one digest decode to one
// value.
func FuzzMessageDigest(f *testing.F) {
	f.Add([]byte(`["a",{"b":1}]`), []byte(`["a",{"b":2}]`))
	f.Add([]byte(`"\u0061"`), []byte(`"a"`))
	f.Fuzz(func(t *testing.T, a, b []byte) {
		if !json.Valid(a) || !json.Valid(b) {
			return
		}
		message := func(content []byte) []byte {
			return bytes.Join([][]byte{[]byte(`{"role":"user","content":`), content, []byte(`}`)}, nil)
		}
		first, _, errFirst := messageDigest(message(a))
		second, _, errSecond := messageDigest(message(b))
		if errFirst != nil || errSecond != nil || first != second {
			return
		}
		if x, y := plainMessage(t, message(a)), plainMessage(t, message(b)); x != y {
			t.Fatalf("one digest for %s and %s", x, y)
		}
	})
}
