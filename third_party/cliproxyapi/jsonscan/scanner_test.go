package jsonscan

import (
	"bytes"
	"encoding/json"
	"strings"
	"testing"
)

func TestSkipReturnsTheValue(t *testing.T) {
	for _, value := range []string{
		`"a"`, `""`, `"a\"b"`, `"\\"`, `"\\\""`, `"]}"`, `-1.5e+3`, `true`, `null`,
		`{}`, `[]`, `{"a":[1,{"b":"}"}]}`, "[ 1 ,\n2 ]",
	} {
		scanner := Scanner{Text: []byte(" \t" + value + " ,1")}
		span, err := scanner.Skip()
		if err != nil || string(span.Of(scanner.Text)) != value || scanner.At != span.End {
			t.Errorf("%s: got %q at %d, %v", value, span.Of(scanner.Text), scanner.At, err)
		}
	}
}

func TestSkipRefusesBrokenText(t *testing.T) {
	deep := strings.Repeat("[", DepthMax+1) + strings.Repeat("]", DepthMax+1)
	for _, text := range []string{``, `"a`, `"a\`, `"a\"`, `{`, `[1`, `{]`, `[}`, `,`, deep} {
		if _, err := (&Scanner{Text: []byte(text)}).Skip(); err == nil {
			t.Errorf("%.20s passes", text)
		}
	}
}

func TestMembersAndElements(t *testing.T) {
	scanner := Scanner{Text: []byte(`{"a": 1, "b\"": [2, "3"], "c":{}}`)}
	var got []string
	err := scanner.Members(func(name Span, isEscaped bool) error {
		if scanner.SkipSpace() != '[' {
			value, err := scanner.Skip()
			got = append(got, string(name.Of(scanner.Text))+"="+string(value.Of(scanner.Text)))
			return err
		}
		if !isEscaped {
			t.Error("the escape of a name is not reported")
		}
		return scanner.Elements(func() error {
			value, err := scanner.Skip()
			got = append(got, string(value.Of(scanner.Text)))
			return err
		})
	})
	if want := `a=1 2 "3" c={}`; err != nil || strings.Join(got, " ") != want {
		t.Fatalf("got %v, %v", got, err)
	}
	for _, text := range []string{`{"a"}`, `{"a":1,}`, `{"a":1 "b":2}`, `{a:1}`, `[1,]`, `[1 2]`} {
		scanner := Scanner{Text: []byte(text)}
		skip := func() error { _, err := scanner.Skip(); return err }
		if text[0] == '{' {
			err = scanner.Members(func(Span, bool) error { return skip() })
		} else {
			err = scanner.Elements(skip)
		}
		if err == nil {
			t.Errorf("%s passes", text)
		}
	}
}

// FuzzSkip checks that every valid text is taken whole.
func FuzzSkip(f *testing.F) {
	f.Add([]byte(`{"a":[1,"\\\"",{"b":null}]}`))
	f.Add([]byte(`"\u00e9"`))
	f.Fuzz(func(t *testing.T, text []byte) {
		scanner := Scanner{Text: text}
		span, err := scanner.Skip()
		if !json.Valid(text) || bytes.Count(text, []byte("["))+bytes.Count(text, []byte("{")) > DepthMax {
			return
		}
		if err != nil || !bytes.Equal(span.Of(text), bytes.Trim(text, " \n\r\t")) {
			t.Fatalf("%q: got %q, %v", text, span.Of(text), err)
		}
	})
}
