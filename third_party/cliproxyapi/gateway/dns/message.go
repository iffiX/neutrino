package dns

import "net"

// Values of a message's fields the gateway names.
const (
	OpcodeQuery  = 0
	RcodeSuccess = 0

	ClassINET uint16 = 1

	TypeA    uint16 = 1
	TypePTR  uint16 = 12
	TypeTXT  uint16 = 16
	TypeAAAA uint16 = 28
	TypeSRV  uint16 = 33
)

// MsgHdr is a message's header.
type MsgHdr struct {
	Id        uint16
	Opcode    int
	Rcode     int
	Response  bool
	Truncated bool
}

// Question asks for the records of a name.
type Question struct {
	Name   string
	Qtype  uint16
	Qclass uint16
}

// Msg is a message.
type Msg struct {
	MsgHdr
	Question []Question
	Answer   []RR
	Extra    []RR
}

// Pack fails with ErrNotAvailable.
func (*Msg) Pack() ([]byte, error) { return nil, ErrNotAvailable }

// Unpack fails with ErrNotAvailable.
func (*Msg) Unpack([]byte) error { return ErrNotAvailable }

// RRHeader is what every record starts with.
type RRHeader struct {
	Name   string
	Rrtype uint16
	Class  uint16
	Ttl    uint32
}

// Header returns the header itself.
func (h *RRHeader) Header() *RRHeader { return h }

// RR is a record.
type RR interface {
	Header() *RRHeader
	String() string
}

// PTR names another name.
type PTR struct {
	RRHeader
	Ptr string
}

// SRV names a service's host and port.
type SRV struct {
	RRHeader
	Port   uint16
	Target string
}

// TXT holds texts.
type TXT struct {
	RRHeader
	Txt []string
}

// A holds an IPv4 address.
type A struct {
	RRHeader
	A net.IP
}

// AAAA holds an IPv6 address.
type AAAA struct {
	RRHeader
	AAAA net.IP
}

// String returns the record's name.
func (h *RRHeader) String() string { return h.Name }

// Copy returns the record itself: no message unpacks, so there is none to
// copy.
func Copy(record RR) RR { return record }
