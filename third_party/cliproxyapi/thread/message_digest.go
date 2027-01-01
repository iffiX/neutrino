package thread

import "github.com/iffiX/neutrino/third_party/cliproxyapi/jsonscan"

// textBlockOpen and textBlockClose are the tokens around a text that stands
// alone as a message's content.
var (
	textBlockOpen  = []byte("[{" + "stype\xff" + "stext\xff" + "stext\xff")
	textBlockClose = []byte("}]")
)

// messageDigest returns the digest of one message and its role. Cache marks
// are left out at any depth. A content that is a string has the digest of one
// text block, the form the same message has while it carries a mark. It
// returns jsonscan.ErrInvalid for a message that names its role or its content
// twice.
func messageDigest(text []byte) (Digest, string, error) {
	return newContentDigester(nil, true).message(text)
}

// message is messageDigest for a digester that serves many messages.
func (d *contentDigester) message(text []byte) (Digest, string, error) {
	scanner := jsonscan.Scanner{Text: text}
	var role, content jsonscan.Span
	var others []jsonscan.Span
	err := scanner.Members(func(name jsonscan.Span, _ bool) error {
		span, errSkip := scanner.Skip()
		if errSkip != nil {
			return errSkip
		}
		switch string(name.Of(text)) {
		case "role":
			if role.End > 0 {
				return jsonscan.ErrInvalid
			}
			role = span
		case "content":
			if content.End > 0 {
				return jsonscan.ErrInvalid
			}
			content = span
		default:
			others = append(others, jsonscan.Span{Start: name.Start - 1, End: span.End})
		}
		return nil
	})
	if err != nil {
		return Digest{}, "", err
	}
	if role.End-role.Start < 2 || content.End == 0 {
		return Digest{}, "", jsonscan.ErrInvalid
	}
	d.Scanner = jsonscan.Scanner{Text: text, At: role.Start}
	if err = d.value(); err != nil {
		return Digest{}, "", err
	}
	d.At = content.Start
	if text[content.Start] == '"' {
		d.write(textBlockOpen)
		err = d.value()
		d.write(textBlockClose)
	} else {
		err = d.value()
	}
	if err != nil {
		return Digest{}, "", err
	}
	for _, other := range others {
		d.At = other.Start
		name, isEscaped, errName := d.String()
		if errName != nil {
			return Digest{}, "", errName
		}
		if errName = d.Take(':'); errName != nil {
			return Digest{}, "", errName
		}
		if errName = d.member(name, isEscaped); errName != nil {
			return Digest{}, "", errName
		}
	}
	return d.finish(), string(text[role.Start+1 : role.End-1]), nil
}
