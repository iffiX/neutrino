package knock

import (
	cryptorand "crypto/rand"
	"math/rand/v2"
)

// Padding returns 0 to KnockPaddingBytesMax random bytes, the count drawn
// for each call.
func Padding() []byte {
	padding := make([]byte, rand.IntN(KnockPaddingBytesMax+1)) // #nosec G404 -- a length, not a secret; the bytes come from crypto/rand
	_, _ = cryptorand.Read(padding)
	return padding
}
