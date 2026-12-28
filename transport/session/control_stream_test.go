package session

import (
	"bytes"
	"errors"
	"io"
	"net"
	"strconv"
	"testing"
	"time"
)

func TestControlStreamLines(t *testing.T) {
	near, far := net.Pipe()
	writer := NewControlStream(near)
	reader := NewControlStream(far)
	big := must(MakeFrame(FrameState, map[string]any{"blob": string(bytes.Repeat([]byte{'s'}, 3*RecordBytesMax))}))
	frames := [][]byte{[]byte(`{"type":"hello","id":"b1"}`), big, []byte(`{"type":"ping","nonce":"1"}`)}
	go func() {
		for _, frame := range frames {
			if err := writer.WriteFrame(frame); err != nil {
				t.Error(err)
				return
			}
		}
		_ = writer.WriteRaw(EncodeRecord(RecordResize, []byte(`{"cols":1}`)))
		_ = writer.WriteRaw(must(CloseRecord("", nil)))
	}()
	for _, want := range frames {
		got, err := reader.ReadFrame()
		if err != nil {
			t.Fatal(err)
		}
		if !bytes.Equal(got, want) {
			t.Fatalf("frame of %d bytes, want %d", len(got), len(want))
		}
	}
	if _, err := reader.ReadFrame(); !errors.Is(err, io.EOF) {
		t.Fatalf("after the close: %v", err)
	}
}

func TestControlStreamFrameCap(t *testing.T) {
	near, far := net.Pipe()
	writer := NewControlStream(near)
	reader := NewControlStream(far)
	if err := writer.WriteFrame(make([]byte, ControlFrameBytesMax)); !errors.Is(err, ErrFrameTooLarge) {
		t.Fatalf("write: %v", err)
	}
	go func() {
		line := bytes.Repeat([]byte{'x'}, ControlFrameBytesMax+1)
		for len(line) > 0 {
			chunk := min(len(line), RecordBytesMax)
			if err := WriteRecord(near, RecordData, line[:chunk]); err != nil {
				return
			}
			line = line[chunk:]
		}
	}()
	if _, err := reader.ReadFrame(); !errors.Is(err, ErrFrameTooLarge) {
		t.Fatalf("read: %v", err)
	}
	near.Close()
}

func TestControlStreamAnswer(t *testing.T) {
	near, far := net.Pipe()
	go func() {
		_, _ = near.Write(AcceptRecord())
		_, _ = near.Write(must(CloseRecord(CodeHelloInvalid, nil)))
	}()
	reader := NewControlStream(far)
	if refusal, err := reader.ReadAnswer(); err != nil || refusal != nil {
		t.Fatalf("accept: %v %v", refusal, err)
	}
	if refusal, err := reader.ReadAnswer(); err != nil || refusal.Code != CodeHelloInvalid {
		t.Fatalf("close: %v %v", refusal, err)
	}
}

// controlStreamReadBudget is far past a linear read of the largest frame in
// one-byte records and far short of a read that scans the frame again for
// each record.
const controlStreamReadBudget = 10 * time.Second

// readOnlyStream is a stream that reads from bytes and takes no writes.
type readOnlyStream struct{ *bytes.Reader }

func (readOnlyStream) Write(p []byte) (int, error) { return len(p), nil }
func (readOnlyStream) Close() error                { return nil }

// splitLine encodes one line as data records of size bytes each.
func splitLine(lineBytes, size int) []byte {
	line := append(bytes.Repeat([]byte{'x'}, lineBytes-1), '\n')
	var out bytes.Buffer
	for len(line) > 0 {
		chunk := min(len(line), size)
		_ = WriteRecord(&out, RecordData, line[:chunk])
		line = line[chunk:]
	}
	return out.Bytes()
}

func TestControlStreamSmallRecordsLinear(t *testing.T) {
	encoded := splitLine(ControlFrameBytesMax-1, 1)
	read := make(chan error, 1)
	go func() {
		reader := NewControlStream(readOnlyStream{bytes.NewReader(encoded)})
		_, err := reader.ReadFrame()
		read <- err
	}()
	select {
	case err := <-read:
		if err != nil {
			t.Fatal(err)
		}
	case <-time.After(controlStreamReadBudget):
		t.Fatalf("a frame of one-byte records took past %s", controlStreamReadBudget)
	}
}

func BenchmarkControlStreamSmallRecords(b *testing.B) {
	for _, lineBytes := range []int{16 * 1024, 64 * 1024, 256 * 1024} {
		encoded := splitLine(lineBytes, 1)
		b.Run(strconv.Itoa(lineBytes), func(b *testing.B) {
			for b.Loop() {
				reader := NewControlStream(readOnlyStream{bytes.NewReader(encoded)})
				if _, err := reader.ReadFrame(); err != nil {
					b.Fatal(err)
				}
			}
		})
	}
}

// FuzzControlStreamReadFrame reads any bytes as a control stream's records
// and checks that every frame is one line under ControlFrameBytesMax and that
// the bytes pending stay under it.
func FuzzControlStreamReadFrame(f *testing.F) {
	f.Add(splitLine(64, 7))
	f.Add(append(EncodeRecord(RecordData, []byte("{\"type\":\"hello\"}\n\n{")), must(CloseRecord("", nil))...))
	f.Add(EncodeRecord(RecordAccept, nil))
	f.Fuzz(func(t *testing.T, data []byte) {
		reader := NewControlStream(readOnlyStream{bytes.NewReader(data)})
		for {
			frame, err := reader.ReadFrame()
			if len(reader.pending) > ControlFrameBytesMax {
				t.Fatalf("%d bytes pending", len(reader.pending))
			}
			if err != nil {
				return
			}
			if len(frame) == 0 || len(frame) > ControlFrameBytesMax || bytes.IndexByte(frame, '\n') >= 0 {
				t.Fatalf("a frame of %d bytes", len(frame))
			}
			_, _ = FrameType(frame)
			ParseRefused(frame)
			if pong, err := PongFrame(frame); err != nil || len(pong) > PingNonceCharsMax*6+32 {
				t.Fatalf("a pong of %d bytes, %v", len(pong), err)
			}
		}
	})
}
