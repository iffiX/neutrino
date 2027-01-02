package thread

import (
	"bytes"
	"crypto/sha256"
	"encoding/binary"
	"hash"
	"strconv"
	"unicode/utf16"
	"unicode/utf8"

	"github.com/iffiX/neutrino/third_party/cliproxyapi/jsonscan"
)

// Digest identifies a part of a conversation.
type Digest [sha256.Size]byte

// Token marks. None of the last three occurs in UTF-8 text.
const (
	markString    = 's'
	markLiteral   = 'n'
	markSurrogate = 0xfe
	markEnd       = 0xff
)

const (
	cacheMarkName = "cache_control"
	inputName     = "input"
)

// contentDigester computes the digest of JSON values. Two values have one
// digest when they decode to the same strings, literals and order, whatever
// their white space and escapes.
type contentDigester struct {
	jsonscan.Scanner
	sum    hash.Hash
	buffer []byte
	// isMarkDropped leaves the cache marks out of the digest.
	isMarkDropped bool
	// inputDepth counts the open values under a member named input.
	inputDepth int
	depth      int
}

func newContentDigester(text []byte, isMarkDropped bool) *contentDigester {
	return &contentDigester{
		Scanner:       jsonscan.Scanner{Text: text},
		sum:           sha256.New(),
		buffer:        make([]byte, 0, 4096),
		isMarkDropped: isMarkDropped,
	}
}

func (d *contentDigester) finish() (out Digest) {
	d.sum.Write(d.buffer)
	d.buffer = d.buffer[:0]
	d.sum.Sum(out[:0])
	d.sum.Reset()
	return out
}

func (d *contentDigester) write(data []byte) {
	if len(d.buffer)+len(data) > cap(d.buffer) {
		d.sum.Write(d.buffer)
		d.buffer = d.buffer[:0]
		if len(data) > cap(d.buffer) {
			d.sum.Write(data)
			return
		}
	}
	d.buffer = append(d.buffer, data...)
}

func (d *contentDigester) writeByte(b byte) { d.write([]byte{b}) }

// value adds the value at the scanner's position.
func (d *contentDigester) value() error {
	if d.depth++; d.depth > jsonscan.DepthMax {
		return jsonscan.ErrInvalid
	}
	defer func() { d.depth-- }()
	switch d.SkipSpace() {
	case '{':
		d.writeByte('{')
		if err := d.Members(d.member); err != nil {
			return err
		}
		d.writeByte('}')
		return nil
	case '[':
		d.writeByte('[')
		if err := d.Elements(d.value); err != nil {
			return err
		}
		d.writeByte(']')
		return nil
	case '"':
		span, isEscaped, err := d.String()
		if err != nil {
			return err
		}
		return d.text8(span.Of(d.Text), isEscaped)
	}
	span, err := d.Literal()
	if err != nil {
		return err
	}
	d.writeByte(markLiteral)
	d.write(span.Of(d.Text))
	d.writeByte(markEnd)
	return nil
}

// member adds one member of an object. A cache mark is left out unless it is
// under an input, where the name belongs to the tool's own data. A name with an
// escape counts as an input.
func (d *contentDigester) member(name jsonscan.Span, isEscaped bool) error {
	raw := name.Of(d.Text)
	if d.isMarkDropped && d.inputDepth == 0 && string(raw) == cacheMarkName {
		if first := d.SkipSpace(); first == '{' || first == 'n' {
			_, err := d.Skip()
			return err
		}
	}
	if err := d.text8(raw, isEscaped); err != nil {
		return err
	}
	if isEscaped || string(raw) == inputName {
		d.inputDepth++
		defer func() { d.inputDepth-- }()
	}
	return d.value()
}

// text8 adds a string's decoded bytes. A lone surrogate has no UTF-8 form and
// is added as its own mark.
func (d *contentDigester) text8(raw []byte, isEscaped bool) error {
	if bytes.IndexByte(raw, markEnd) >= 0 || bytes.IndexByte(raw, markSurrogate) >= 0 {
		return jsonscan.ErrInvalid
	}
	d.writeByte(markString)
	for isEscaped {
		slash := bytes.IndexByte(raw, '\\')
		if slash < 0 {
			break
		}
		d.write(raw[:slash])
		if raw = raw[slash+1:]; len(raw) == 0 {
			return jsonscan.ErrInvalid
		}
		escape := raw[0]
		raw = raw[1:]
		switch escape {
		case '"', '\\', '/':
			d.writeByte(escape)
		case 'b':
			d.writeByte('\b')
		case 'f':
			d.writeByte('\f')
		case 'n':
			d.writeByte('\n')
		case 'r':
			d.writeByte('\r')
		case 't':
			d.writeByte('\t')
		case 'u':
			unit, ok := hexUnit(raw)
			if !ok {
				return jsonscan.ErrInvalid
			}
			raw = raw[4:]
			character := rune(unit)
			if utf16.IsSurrogate(character) {
				character = utf8.RuneError
				if len(raw) >= 6 && raw[0] == '\\' && raw[1] == 'u' {
					if low, okLow := hexUnit(raw[2:]); okLow {
						character = utf16.DecodeRune(rune(unit), rune(low))
					}
				}
				if character == utf8.RuneError {
					d.write(append(binary.BigEndian.AppendUint16([]byte{markSurrogate}, unit), markSurrogate))
					continue
				}
				raw = raw[6:]
			}
			var encoded [utf8.UTFMax]byte
			d.write(encoded[:utf8.EncodeRune(encoded[:], character)])
		default:
			return jsonscan.ErrInvalid
		}
	}
	d.write(raw)
	d.writeByte(markEnd)
	return nil
}

func hexUnit(raw []byte) (uint16, bool) {
	if len(raw) < 4 {
		return 0, false
	}
	unit, err := strconv.ParseUint(string(raw[:4]), 16, 16)
	return uint16(unit), err == nil
}

// joinDigests chains a part onto what came before it.
func joinDigests(before, part Digest) Digest {
	return sha256.Sum256(append(append(make([]byte, 0, 2*sha256.Size), before[:]...), part[:]...))
}

// NameDigest returns the digest of a list of names.
func NameDigest(names ...string) Digest {
	sum := sha256.New()
	for _, name := range names {
		sum.Write([]byte(strconv.Itoa(len(name)) + ":" + name))
	}
	var out Digest
	sum.Sum(out[:0])
	return out
}
