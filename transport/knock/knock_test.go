package knock

import (
	"bytes"
	"encoding/hex"
	"errors"
	"io"
	"math"
	"testing"
)

type vectors struct {
	HubPublic string
	Magic     string
	Message1  string
	Mac1Key   string
	Mac1      string
	Cookie    string
	Mac2      string
	Knock     string
}

func loadVectors(t *testing.T) vectors {
	t.Helper()
	return knockVectors
}

func unhex(t *testing.T, text string) []byte {
	t.Helper()
	data, err := hex.DecodeString(text)
	if err != nil {
		t.Fatal(err)
	}
	return data
}

func TestVectors(t *testing.T) {
	v := loadVectors(t)
	hubPublic := unhex(t, v.HubPublic)
	message1 := unhex(t, v.Message1)
	cookie := unhex(t, v.Cookie)
	if got := hex.EncodeToString(Mac1Key(hubPublic)); got != v.Mac1Key {
		t.Fatalf("mac1 key %s, want %s", got, v.Mac1Key)
	}
	magic, err := Magic(hubPublic)
	if err != nil {
		t.Fatal(err)
	}
	if got := hex.EncodeToString(magic); got != v.Magic {
		t.Fatalf("magic %s, want %s", got, v.Magic)
	}
	raw, err := Encode(message1, hubPublic, cookie)
	if err != nil {
		t.Fatal(err)
	}
	if got := hex.EncodeToString(raw); got != v.Knock {
		t.Fatalf("knock %s, want %s", got, v.Knock)
	}
	parsed, err := Parse(raw)
	if err != nil {
		t.Fatal(err)
	}
	if got := hex.EncodeToString(parsed.Mac1); got != v.Mac1 {
		t.Fatalf("mac1 %s, want %s", got, v.Mac1)
	}
	if got := hex.EncodeToString(parsed.Mac2); got != v.Mac2 {
		t.Fatalf("mac2 %s, want %s", got, v.Mac2)
	}
	if !parsed.VerifyMac1(hubPublic) || !parsed.VerifyMac2(cookie) {
		t.Fatal("the macs do not verify")
	}
	if !bytes.Equal(parsed.Message1, message1) {
		t.Fatal("message 1 differs")
	}
	noCookie, err := Encode(message1, hubPublic, nil)
	if err != nil {
		t.Fatal(err)
	}
	if !bytes.Equal(noCookie[len(noCookie)-KnockMacBytes:], make([]byte, KnockMacBytes)) {
		t.Fatal("mac2 without a cookie is not zero")
	}
	fromReader, err := ReadBody(bytes.NewReader(raw[KnockHeaderBytes:]), raw[:KnockHeaderBytes])
	if err != nil {
		t.Fatal(err)
	}
	if !bytes.Equal(fromReader.Raw, raw) {
		t.Fatal("the knock read differs from the one encoded")
	}
}

func TestWrongKnocks(t *testing.T) {
	v := loadVectors(t)
	raw := unhex(t, v.Knock)
	otherKey := unhex(t, v.Mac1Key)
	wrongVersion := append([]byte{}, raw...)
	wrongVersion[KnockMagicBytes+1] = 5
	wrongType := append([]byte{}, raw...)
	wrongType[KnockMagicBytes+2] = KnockTypeAnswer
	wrongLength := append([]byte{}, raw...)
	wrongLength[KnockHeaderBytes+1]++
	short := raw[:KnockHeaderBytes+KnockLengthBytes+KnockMacBytes]
	wrongMac1 := append([]byte{}, raw...)
	wrongMac1[len(raw)-2*KnockMacBytes] ^= 1
	tooLong := make([]byte, KnockBytesMax+1)
	copy(tooLong, raw[:KnockHeaderBytes])
	tooLongLength := KnockBytesMax + 1 - KnockHeaderBytes - KnockLengthBytes - 2*KnockMacBytes
	tooLong[KnockHeaderBytes] = byte(tooLongLength >> 8)
	tooLong[KnockHeaderBytes+1] = byte(tooLongLength)
	cases := []struct {
		name string
		raw  []byte
	}{
		{"version", wrongVersion},
		{"type", wrongType},
		{"length", wrongLength},
		{"short", short},
		{"too long", tooLong},
	}
	for _, c := range cases {
		t.Run(c.name, func(t *testing.T) {
			if _, err := Parse(c.raw); !errors.Is(err, ErrKnockMalformed) {
				t.Fatalf("err %v, want malformed", err)
			}
		})
	}
	parsed, err := Parse(wrongMac1)
	if err != nil {
		t.Fatal(err)
	}
	if parsed.VerifyMac1(unhex(t, v.HubPublic)) {
		t.Fatal("a changed mac1 verifies")
	}
	good, _ := Parse(raw)
	if good.VerifyMac1(otherKey) {
		t.Fatal("mac1 verifies under another key")
	}
	if _, err := ReadBody(bytes.NewReader([]byte{0x04, 0x20}), raw[:KnockHeaderBytes]); !errors.Is(err, ErrKnockMalformed) {
		t.Fatalf("err %v, want malformed", err)
	}
	if _, err := ParseHeader(raw[:KnockHeaderBytes], otherKey); !errors.Is(err, ErrKnockMalformed) {
		t.Fatalf("err %v, want malformed for another hub's magic", err)
	}
	header, err := ParseHeader(raw, unhex(t, v.HubPublic))
	if err != nil || header.Type != KnockTypeKnock || header.Version != KnockVersion {
		t.Fatalf("header %+v: %v", header, err)
	}
	for _, key := range [][]byte{unhex(t, v.HubPublic), otherKey, make([]byte, 32)} {
		magic, err := Magic(key)
		if err != nil {
			t.Fatal(err)
		}
		if magic[0] == KnockMagicForbiddenStun || magic[0] == KnockMagicForbiddenTLS {
			t.Fatalf("magic %x starts with a forbidden byte", magic)
		}
	}
	if _, err := Encode(make([]byte, KnockBytesMax), nil, nil); !errors.Is(err, ErrKnockMalformed) {
		t.Fatalf("err %v, want malformed", err)
	}
}

// TestPaddedKnockVector checks the knock over a padded message 1 against
// paddedKnockVector, its size within KnockBytesMax.
func TestPaddedKnockVector(t *testing.T) {
	v := loadVectors(t)
	raw, err := Encode(unhex(t, paddedKnockVector.Message1), unhex(t, v.HubPublic), unhex(t, v.Cookie))
	if err != nil {
		t.Fatal(err)
	}
	if got := hex.EncodeToString(raw); got != paddedKnockVector.Knock {
		t.Fatalf("knock %s, want %s", got, paddedKnockVector.Knock)
	}
	parsed, err := ReadBody(bytes.NewReader(raw[KnockHeaderBytes:]), raw[:KnockHeaderBytes])
	if err != nil || !parsed.VerifyMac1(unhex(t, v.HubPublic)) || len(raw) > KnockBytesMax {
		t.Fatalf("a knock of %d bytes: %v", len(raw), err)
	}
}

func TestPayload(t *testing.T) {
	data, err := Payload{Protocol: PROTOCOL, Role: KnockRoleClient, IsJoin: true, Time: 1234}.Marshal()
	if err != nil {
		t.Fatal(err)
	}
	if string(data) != `{"protocol":5,"role":"client","is_join":true,"time":1234}` {
		t.Fatalf("payload %s", data)
	}
	payload, err := ParsePayload(data)
	if err != nil || payload.Time != 1234 || !payload.IsJoin {
		t.Fatalf("parse: %+v %v", payload, err)
	}
	for _, bad := range []string{`{"role":"hub"}`, `nope`, ``} {
		if _, err := ParsePayload([]byte(bad)); !errors.Is(err, ErrKnockMalformed) {
			t.Fatalf("%q: %v", bad, err)
		}
	}
}

func TestReplayWindow(t *testing.T) {
	window := NewReplayWindow(2)
	a := bytes.Repeat([]byte{1}, 32)
	b := bytes.Repeat([]byte{2}, 32)
	c := bytes.Repeat([]byte{3}, 32)
	cases := []struct {
		name string
		key  []byte
		time int64
		want bool
	}{
		{"the first knock of a key", a, 10, true},
		{"the same time again", a, 10, false},
		{"an earlier time within the span", a, 9, true},
		{"that earlier time again", a, 9, false},
		{"a later time", a, 11, true},
		{"another key with an earlier time", b, 5, true},
		{"a third key pushes the one used longest ago out", c, 1, true},
		{"the pushed-out key starts afresh", a, 1, true},
	}
	for _, step := range cases {
		if got := window.Accept(step.key, step.time); got != step.want {
			t.Fatalf("%s: %v, want %v", step.name, got, step.want)
		}
	}
	if window.Len() != 2 {
		t.Fatalf("window holds %d keys", window.Len())
	}
}

func TestReplayWindowTakesAKeysKnocksOutOfOrderOnce(t *testing.T) {
	window := NewReplayWindow(1)
	key := bytes.Repeat([]byte{1}, 32)
	start := int64(1_000_000_000_000)
	span := int64(KnockReplaySpan)
	cases := []struct {
		name string
		time int64
		want bool
	}{
		{"the round's third knock arrives first", start + 3, true},
		{"its first knock arrives late", start + 1, true},
		{"its second knock arrives last", start + 2, true},
		{"the first knock replayed", start + 1, false},
		{"a knock of the next round", start + span, true},
		{"a knock a whole span before the latest", start, false},
		{"a knock just inside the span", start + 4, true},
	}
	for _, step := range cases {
		if got := window.Accept(key, step.time); got != step.want {
			t.Fatalf("%s: %v, want %v", step.name, got, step.want)
		}
	}
}

func TestReplayWindowRefusesAtAndBelowATimeItLetGo(t *testing.T) {
	window := NewReplayWindow(1)
	key := bytes.Repeat([]byte{1}, 32)
	for offset := int64(1); offset <= KnockReplayTimesMax+1; offset++ {
		if !window.Accept(key, 100+offset) {
			t.Fatalf("knock %d refused", offset)
		}
	}
	if window.Accept(key, 101) {
		t.Fatal("the time the window let go was accepted again")
	}
	if window.Accept(key, 100) {
		t.Fatal("a time below the one let go was accepted")
	}
	if !window.Accept(key, 102+KnockReplayTimesMax) {
		t.Fatal("a new time was refused")
	}
	for offset := int64(2); offset <= KnockReplayTimesMax+2; offset++ {
		if window.Accept(key, 100+offset) {
			t.Fatalf("knock %d accepted twice", offset)
		}
	}
}

func TestReplayWindowAtTheEndsOfTime(t *testing.T) {
	window := NewReplayWindow(1)
	key := bytes.Repeat([]byte{1}, 32)
	if !window.Accept(key, math.MinInt64+1) {
		t.Fatal("the earliest time was refused")
	}
	if !window.Accept(key, math.MaxInt64) {
		t.Fatal("the latest time was refused")
	}
	if window.Accept(key, math.MinInt64+2) {
		t.Fatal("a time far before the latest was accepted")
	}
}

// TestMacOfALongCookie checks that a cookie past BLAKE2s's key size is an
// error and verifies no mac2.
func TestMacOfALongCookie(t *testing.T) {
	cookie := make([]byte, 33)
	if _, err := Mac2(cookie, []byte("before")); err == nil {
		t.Fatal("a mac2 under a 33-byte cookie")
	}
	raw, err := Encode([]byte("message one"), make([]byte, 32), nil)
	if err != nil {
		t.Fatal(err)
	}
	parsed, err := Parse(raw)
	if err != nil {
		t.Fatal(err)
	}
	if parsed.VerifyMac2(cookie) {
		t.Fatal("a mac2 verified under a 33-byte cookie")
	}
}

// countingReader counts the bytes read through it.
type countingReader struct {
	reader io.Reader
	count  int
}

func (r *countingReader) Read(p []byte) (int, error) {
	n, err := r.reader.Read(p)
	r.count += n
	return n, err
}

// FuzzParse reads any bytes as a knock, whole and from a stream after its
// header, and checks the parts against the bytes and an encoded knock
// against its parse.
func FuzzParse(f *testing.F) {
	hubPublic, _ := hex.DecodeString(knockVectors.HubPublic)
	vector, _ := hex.DecodeString(knockVectors.Knock)
	f.Add(vector)
	f.Add(vector[:KnockHeaderBytes+KnockLengthBytes])
	f.Fuzz(func(t *testing.T, raw []byte) {
		if header, err := ParseHeader(raw, hubPublic); err == nil && !bytes.Equal(header.Magic, raw[:KnockMagicBytes]) {
			t.Fatal("a header with another hub's magic parsed")
		}
		if parsed, err := Parse(raw); err == nil {
			if len(raw) > KnockBytesMax {
				t.Fatalf("a knock of %d bytes parsed", len(raw))
			}
			if len(parsed.Mac1) != KnockMacBytes || len(parsed.Mac2) != KnockMacBytes {
				t.Fatalf("macs of %d and %d bytes", len(parsed.Mac1), len(parsed.Mac2))
			}
			parsed.VerifyMac1(hubPublic)
			parsed.VerifyMac2(parsed.Mac1)
			encoded, err := Encode(parsed.Message1, hubPublic, nil)
			if err != nil {
				t.Fatal(err)
			}
			again, err := Parse(encoded)
			if err != nil || !bytes.Equal(again.Message1, parsed.Message1) || !again.VerifyMac1(hubPublic) {
				t.Fatalf("an encoded knock parsed back as %v, %v", again, err)
			}
		}
		if len(raw) < KnockHeaderBytes {
			return
		}
		body := &countingReader{reader: bytes.NewReader(raw[KnockHeaderBytes:])}
		read, err := ReadBody(body, raw[:KnockHeaderBytes])
		if body.count > KnockBytesMax-KnockHeaderBytes {
			t.Fatalf("%d bytes read past the header", body.count)
		}
		if err == nil && (len(read.Raw) > KnockBytesMax || !bytes.Equal(read.Raw, raw[:len(read.Raw)])) {
			t.Fatal("the knock read differs from the bytes")
		}
	})
}
