package knock

import (
	"bytes"
	"crypto/hmac"
	"encoding/binary"
	"fmt"
	"io"

	"golang.org/x/crypto/blake2s"
)

// Header is the eight bytes that open every message of the member path: the
// hub's magic, the version, the message type and a reserved byte.
type Header struct {
	Magic   []byte
	Version uint16
	Type    byte
}

// Knock is one parsed knock: the first bytes a peer writes on a connection.
type Knock struct {
	// Raw is the whole knock as it was on the wire.
	Raw []byte
	// Message1 is the Noise message 1 inside it.
	Message1 []byte
	// Mac1 is BLAKE2s-128 under the hub's public key over every byte before it.
	Mac1 []byte
	// Mac2 is BLAKE2s-128 under the peer's cookie, or zero while it has none.
	Mac2 []byte
}

// Magic is the four bytes a hub's members open every message with. For the
// counter c = 0, 1, 2, ... it is the first four bytes of BLAKE2s-256 of
// KnockMagicLabel, the hub's public key and the one byte c, taken at the
// first c whose first byte is neither KnockMagicForbiddenStun nor
// KnockMagicForbiddenTLS. A member knows it from the link's key; a share
// link carries no key. It returns ErrMagicNotFound when no counter gives
// one.
func Magic(hubPublic []byte) ([]byte, error) {
	input := make([]byte, 0, len(KnockMagicLabel)+len(hubPublic)+1)
	input = append(input, KnockMagicLabel...)
	input = append(input, hubPublic...)
	for counter := 0; counter < 256; counter++ {
		sum := blake2s.Sum256(append(input, byte(counter)))
		if sum[0] != KnockMagicForbiddenStun && sum[0] != KnockMagicForbiddenTLS {
			return sum[:KnockMagicBytes], nil
		}
	}
	return nil, ErrMagicNotFound
}

// EncodeHeader writes the header of a message of messageType under
// hubPublic. It returns ErrMagicNotFound when the key gives no magic.
func EncodeHeader(hubPublic []byte, messageType byte) ([]byte, error) {
	magic, err := Magic(hubPublic)
	if err != nil {
		return nil, err
	}
	header := make([]byte, 0, KnockHeaderBytes)
	header = append(header, magic...)
	header = binary.BigEndian.AppendUint16(header, KnockVersion)
	header = append(header, messageType, 0)
	return header, nil
}

// ParseHeader reads the eight bytes of a header under hubPublic. It returns
// ErrKnockMalformed when the bytes are too few, the magic is another hub's,
// the version is not KnockVersion or the type is none of the three, and
// ErrMagicNotFound when hubPublic gives no magic.
func ParseHeader(raw, hubPublic []byte) (Header, error) {
	if len(raw) < KnockHeaderBytes {
		return Header{}, fmt.Errorf("%w: header of %d bytes", ErrKnockMalformed, len(raw))
	}
	magic, err := Magic(hubPublic)
	if err != nil {
		return Header{}, err
	}
	if !bytes.Equal(raw[:KnockMagicBytes], magic) {
		return Header{}, fmt.Errorf("%w: magic", ErrKnockMalformed)
	}
	version := binary.BigEndian.Uint16(raw[KnockMagicBytes:])
	if version != KnockVersion {
		return Header{}, fmt.Errorf("%w: version %d", ErrKnockMalformed, version)
	}
	messageType := raw[KnockMagicBytes+2]
	if messageType < KnockTypeKnock || messageType > KnockTypeCookieReply {
		return Header{}, fmt.Errorf("%w: type %d", ErrKnockMalformed, messageType)
	}
	return Header{Magic: raw[:KnockMagicBytes], Version: version, Type: messageType}, nil
}

// Encode writes a knock for message 1: the header, the length, message 1,
// mac1 under hubPublic and mac2 under cookie, or 16 zero bytes when cookie
// is nil. It returns ErrKnockMalformed when the knock would exceed
// KnockBytesMax, ErrMagicNotFound when hubPublic gives no magic, and the
// MAC's error for a cookie past its key size.
func Encode(message1, hubPublic, cookie []byte) ([]byte, error) {
	size := KnockHeaderBytes + KnockLengthBytes + len(message1) + 2*KnockMacBytes
	if size > KnockBytesMax {
		return nil, fmt.Errorf("%w: %d bytes", ErrKnockMalformed, size)
	}
	header, err := EncodeHeader(hubPublic, KnockTypeKnock)
	if err != nil {
		return nil, err
	}
	raw := make([]byte, 0, size)
	raw = append(raw, header...)
	raw = binary.BigEndian.AppendUint16(raw, uint16(len(message1))) // #nosec G115 -- the size is checked against KnockBytesMax above
	raw = append(raw, message1...)
	mac1, err := Mac1(hubPublic, raw)
	if err != nil {
		return nil, err
	}
	raw = append(raw, mac1...)
	mac2, err := Mac2(cookie, raw)
	if err != nil {
		return nil, err
	}
	raw = append(raw, mac2...)
	return raw, nil
}

// ReadBody reads the rest of a knock after its header, the eight bytes
// already read, and returns the whole knock parsed. It returns
// ErrKnockMalformed for a length past KnockBytesMax and the reader's error
// when the bytes end.
func ReadBody(r io.Reader, header []byte) (*Knock, error) {
	if len(header) != KnockHeaderBytes {
		return nil, fmt.Errorf("%w: header of %d bytes", ErrKnockMalformed, len(header))
	}
	var length [KnockLengthBytes]byte
	if _, err := io.ReadFull(r, length[:]); err != nil {
		return nil, fmt.Errorf("read knock length: %w", err)
	}
	size := KnockHeaderBytes + KnockLengthBytes + int(binary.BigEndian.Uint16(length[:])) + 2*KnockMacBytes
	if size > KnockBytesMax {
		return nil, fmt.Errorf("%w: %d bytes", ErrKnockMalformed, size)
	}
	raw := make([]byte, size)
	copy(raw, header)
	copy(raw[KnockHeaderBytes:], length[:])
	if _, err := io.ReadFull(r, raw[KnockHeaderBytes+KnockLengthBytes:]); err != nil {
		return nil, fmt.Errorf("read knock: %w", err)
	}
	return Parse(raw)
}

// Parse splits a whole knock into its parts. It returns ErrKnockMalformed
// when the version, the type or the length does not fit the bytes; the
// magic is covered by mac1, which VerifyMac1 checks.
func Parse(raw []byte) (*Knock, error) {
	if len(raw) < KnockHeaderBytes+KnockLengthBytes+2*KnockMacBytes || len(raw) > KnockBytesMax {
		return nil, fmt.Errorf("%w: %d bytes", ErrKnockMalformed, len(raw))
	}
	if version := binary.BigEndian.Uint16(raw[KnockMagicBytes:]); version != KnockVersion {
		return nil, fmt.Errorf("%w: version %d", ErrKnockMalformed, version)
	}
	if raw[KnockMagicBytes+2] != KnockTypeKnock {
		return nil, fmt.Errorf("%w: type %d", ErrKnockMalformed, raw[KnockMagicBytes+2])
	}
	length := int(binary.BigEndian.Uint16(raw[KnockHeaderBytes:]))
	if KnockHeaderBytes+KnockLengthBytes+length+2*KnockMacBytes != len(raw) {
		return nil, fmt.Errorf("%w: length %d in %d bytes", ErrKnockMalformed, length, len(raw))
	}
	mac1Start := KnockHeaderBytes + KnockLengthBytes + length
	return &Knock{
		Raw:      raw,
		Message1: raw[KnockHeaderBytes+KnockLengthBytes : mac1Start],
		Mac1:     raw[mac1Start : mac1Start+KnockMacBytes],
		Mac2:     raw[mac1Start+KnockMacBytes:],
	}, nil
}

// VerifyMac1 reports whether the knock's mac1 is the one hubPublic gives.
func (k *Knock) VerifyMac1(hubPublic []byte) bool {
	mac1, err := Mac1(hubPublic, k.Raw[:len(k.Raw)-2*KnockMacBytes])
	return err == nil && hmac.Equal(k.Mac1, mac1)
}

// VerifyMac2 reports whether the knock's mac2 is the one cookie gives.
func (k *Knock) VerifyMac2(cookie []byte) bool {
	mac2, err := Mac2(cookie, k.Raw[:len(k.Raw)-KnockMacBytes])
	return err == nil && hmac.Equal(k.Mac2, mac2)
}

// Mac1Key is BLAKE2s-256 of KnockMac1Label followed by the hub's public key.
func Mac1Key(hubPublic []byte) []byte {
	sum := blake2s.Sum256(append([]byte(KnockMac1Label), hubPublic...))
	return sum[:]
}

// Mac1 is BLAKE2s-128 keyed by Mac1Key over before, the bytes before mac1.
// It returns the MAC's error, which a key of Mac1Key's 32 bytes never meets.
func Mac1(hubPublic, before []byte) ([]byte, error) {
	return keyedMac(Mac1Key(hubPublic), before)
}

// Mac2 is BLAKE2s-128 keyed by cookie over before, the bytes before mac2, or
// 16 zero bytes when cookie is nil. It returns the MAC's error for a cookie
// past BLAKE2s's key size.
func Mac2(cookie, before []byte) ([]byte, error) {
	if cookie == nil {
		return make([]byte, KnockMacBytes), nil
	}
	return keyedMac(cookie, before)
}

// keyedMac is BLAKE2s-128 keyed by key over data. It returns the MAC's error
// for a key past BLAKE2s's key size.
func keyedMac(key, data []byte) ([]byte, error) {
	mac, err := blake2s.New128(key)
	if err != nil {
		return nil, fmt.Errorf("blake2s mac: %w", err)
	}
	mac.Write(data)
	return mac.Sum(nil), nil
}
