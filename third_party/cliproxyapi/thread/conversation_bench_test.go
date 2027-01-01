package thread

import (
	"fmt"
	"strings"
	"testing"
)

// benchBody writes a conversation of one size in parts of one size.
func benchBody(size, part int) []byte {
	var out strings.Builder
	out.WriteString(`{"model":"claude-opus-5-6","max_tokens":9,"tools":[],"messages":[`)
	data := strings.Repeat("iVBORw0KGgoAAAANSUhEUgAA", part/24+1)[:part]
	for out.Len() < size {
		fmt.Fprintf(&out, `{"role":"user","content":[{"type":"image","source":{"type":"base64","media_type":"image/png","data":"%s"}}]},{"role":"assistant","content":[{"type":"text","text":"seen"}]},`, data)
	}
	out.WriteString(`{"role":"user","content":"and now?"}],"stream":true}`)
	return []byte(out.String())
}

// BenchmarkContinue reads, compares and shortens one request.
func BenchmarkContinue(b *testing.B) {
	for _, test := range []struct {
		name       string
		size, part int
	}{
		{"1MB in parts of 4kB", 1 << 20, 4 << 10},
		{"4MB in parts of 200kB", 4 << 20, 200 << 10},
		{"15MB in parts of 200kB", 15 << 20, 200 << 10},
		{"30MB in parts of 200kB", 30 << 20, 200 << 10},
		{"20MB in one part", 20 << 20, 20 << 20},
		{"8MB in parts of 1kB", 8 << 20, 1 << 10},
	} {
		body := benchBody(test.size, test.part)
		b.Run(test.name, func(b *testing.B) {
			b.SetBytes(int64(len(body)))
			b.ReportAllocs()
			for b.Loop() {
				request, err := ReadToolRequest(body)
				if err != nil {
					b.Fatal(err)
				}
				conversation, err := request.Compare(Digest{})
				if err != nil {
					b.Fatal(err)
				}
				if _, err = request.ContinueBody(conversation, KeptAnswer{MessageID: "msg_1"}); err != nil {
					b.Fatal(err)
				}
			}
		})
	}
}
