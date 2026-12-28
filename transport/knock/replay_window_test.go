package knock

import (
	"encoding/binary"
	"testing"
)

// replayFuzzWindowMax is the window of FuzzReplayWindow's second window,
// small enough for the fuzzed keys to fill it.
const replayFuzzWindowMax = 4

// FuzzReplayWindow reads the input as knocks of nine bytes each, a key's
// first byte and a big-endian time, and checks that a time accepted for a key
// is refused at every later arrival and that a window keeps at most its
// maximum of keys.
func FuzzReplayWindow(f *testing.F) {
	f.Add([]byte{1, 0, 0, 0, 0, 0, 0, 0, 10, 1, 0, 0, 0, 0, 0, 0, 0, 10, 2, 0, 0, 0, 0, 0, 0, 0, 9})
	f.Add([]byte{1, 0x7f, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 1, 0x80, 0, 0, 0, 0, 0, 0, 0})
	f.Fuzz(func(t *testing.T, data []byte) {
		whole := NewReplayWindow(KnockReplayKeysMax)
		small := NewReplayWindow(replayFuzzWindowMax)
		accepted := map[[2]int64]bool{}
		for len(data) >= 9 {
			key := make([]byte, 32)
			key[0] = data[0]
			time := int64(binary.BigEndian.Uint64(data[1:9]))
			data = data[9:]
			seen := [2]int64{int64(key[0]), time}
			if whole.Accept(key, time) {
				if accepted[seen] {
					t.Fatalf("time %d of key %d accepted twice", time, key[0])
				}
				accepted[seen] = true
			}
			small.Accept(key, time)
			if small.Len() > replayFuzzWindowMax {
				t.Fatalf("a window of %d keys holds %d", replayFuzzWindowMax, small.Len())
			}
		}
	})
}
