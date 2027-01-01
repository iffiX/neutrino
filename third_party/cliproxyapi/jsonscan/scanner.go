package jsonscan

import "bytes"

// Scanner walks a JSON text by byte position. It copies nothing.
type Scanner struct {
	Text []byte
	At   int
}

// Span is a half-open byte range of a JSON text.
type Span struct {
	Start, End int
}

// Of returns the range's bytes.
func (s Span) Of(text []byte) []byte { return text[s.Start:s.End] }

// SkipSpace moves to the next byte that is no white space and returns it, or
// 0 at the end.
func (s *Scanner) SkipSpace() byte {
	for ; s.At < len(s.Text); s.At++ {
		switch s.Text[s.At] {
		case ' ', '\n', '\r', '\t':
		default:
			return s.Text[s.At]
		}
	}
	return 0
}

// Take moves past the expected byte after white space.
func (s *Scanner) Take(expected byte) error {
	if s.SkipSpace() != expected {
		return ErrInvalid
	}
	s.At++
	return nil
}

// String moves past a string and returns the range between its quotes,
// and whether it holds an escape.
func (s *Scanner) String() (Span, bool, error) {
	if err := s.Take('"'); err != nil {
		return Span{}, false, err
	}
	start, isEscaped, quote := s.At, false, -1
	for {
		if quote < s.At {
			found := bytes.IndexByte(s.Text[s.At:], '"')
			if found < 0 {
				return Span{}, false, ErrInvalid
			}
			quote = s.At + found
		}
		slash := bytes.IndexByte(s.Text[s.At:quote], '\\')
		if slash < 0 {
			s.At = quote + 1
			return Span{start, quote}, isEscaped, nil
		}
		isEscaped = true
		s.At += slash + 2
	}
}

// Literal moves past a number, true, false or null.
func (s *Scanner) Literal() (Span, error) {
	s.SkipSpace()
	start := s.At
	for s.At < len(s.Text) {
		switch c := s.Text[s.At]; {
		case c >= '0' && c <= '9', c >= 'a' && c <= 'z', c >= 'A' && c <= 'Z', c == '-', c == '+', c == '.':
			s.At++
			continue
		}
		break
	}
	if s.At == start {
		return Span{}, ErrInvalid
	}
	return Span{start, s.At}, nil
}

// Skip moves past one value and returns its range.
func (s *Scanner) Skip() (Span, error) {
	first := s.SkipSpace()
	start, depth := s.At, 0
	switch first {
	case '{', '[':
	case '"':
		_, _, err := s.String()
		return Span{start, s.At}, err
	default:
		return s.Literal()
	}
	var open [DepthMax]byte
	for s.At < len(s.Text) {
		switch c := s.Text[s.At]; c {
		case '"':
			if _, _, err := s.String(); err != nil {
				return Span{}, err
			}
			continue
		case '{', '[':
			if depth == DepthMax {
				return Span{}, ErrInvalid
			}
			open[depth] = c + 2
			depth++
		case '}', ']':
			depth--
			if open[depth] != c {
				return Span{}, ErrInvalid
			}
			if depth == 0 {
				s.At++
				return Span{start, s.At}, nil
			}
		}
		s.At++
	}
	return Span{}, ErrInvalid
}

// Members calls visit with each member's raw name at the start of its value.
// visit moves past the value.
func (s *Scanner) Members(visit func(name Span, isEscaped bool) error) error {
	if err := s.Take('{'); err != nil {
		return err
	}
	if s.SkipSpace() == '}' {
		s.At++
		return nil
	}
	for {
		name, isEscaped, err := s.String()
		if err != nil {
			return err
		}
		if err = s.Take(':'); err != nil {
			return err
		}
		if err = visit(name, isEscaped); err != nil {
			return err
		}
		switch s.SkipSpace() {
		case ',':
			s.At++
		case '}':
			s.At++
			return nil
		default:
			return ErrInvalid
		}
	}
}

// Elements calls visit at the start of each element. visit moves past it.
func (s *Scanner) Elements(visit func() error) error {
	if err := s.Take('['); err != nil {
		return err
	}
	if s.SkipSpace() == ']' {
		s.At++
		return nil
	}
	for {
		if err := visit(); err != nil {
			return err
		}
		switch s.SkipSpace() {
		case ',':
			s.At++
		case ']':
			s.At++
			return nil
		default:
			return ErrInvalid
		}
	}
}
