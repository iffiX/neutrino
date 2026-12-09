package relay

import (
	"encoding/json"
	"math"
	"sync"
	"time"

	"github.com/iffiX/neutrino/transport/session"
	"github.com/iffiX/neutrino/transport/tcpinfo"
)

// benchOpen is a bench stream's open record.
type benchOpen struct {
	Direction string `json:"direction"`
	Bytes     int64  `json:"bytes"`
}

// benchGate lets one bench stream run on the hub at a time.
type benchGate struct {
	// mu guards until.
	mu    sync.Mutex
	until time.Time
}

// take holds the gate until the bench's longest end. It returns false and
// the wait until the running bench ends at the latest while one runs.
func (g *benchGate) take(now time.Time) (bool, time.Duration) {
	g.mu.Lock()
	defer g.mu.Unlock()
	if now.Before(g.until) {
		return false, g.until.Sub(now)
	}
	g.until = now.Add(session.BenchDurationMax + RelayBenchCloseGrace)
	return true, 0
}

// release frees the gate once the bench closed.
func (g *benchGate) release() {
	g.mu.Lock()
	defer g.mu.Unlock()
	g.until = time.Time{}
}

// serveBench serves a bench stream on a probe: down sends bytes and closes
// with the hub's TCP counters' growth, up reads and drops the client's bytes
// and closes with their count. A second bench while one runs is refused
// bench_busy.
func (rs *RelaySession) serveBench(record *RecordStream, open []byte) {
	stream := record.Stream
	defer stream.Close()
	var args benchOpen
	if err := json.Unmarshal(open, &args); err != nil || (args.Direction != session.BenchDown && args.Direction != session.BenchUp) {
		_, _ = stream.Write(session.CloseRecord(session.CodeKindUnknown, map[string]any{"kind": session.KindBench, "direction": args.Direction}))
		return
	}
	bytes := min(max(args.Bytes, 0), session.BenchBytesMax)
	isTaken, wait := rs.hub.bench.take(time.Now())
	if !isTaken {
		retryAfter := int(math.Ceil(wait.Seconds()))
		_, _ = stream.Write(session.CloseRecord(session.CodeBenchBusy, map[string]any{"retry_after_s": retryAfter}))
		return
	}
	defer rs.hub.bench.release()
	if _, err := stream.Write(session.AcceptRecord()); err != nil {
		return
	}
	deadline := time.Now().Add(session.BenchDurationMax)
	var params map[string]any
	if args.Direction == session.BenchDown {
		params = rs.benchDown(record, bytes, deadline)
	} else {
		params = map[string]any{"bytes": benchUp(record, bytes, deadline)}
	}
	_, _ = stream.Write(session.CloseRecord("", params))
}

// benchDown writes bytes as data records until they are written or the
// deadline passed, and returns the close's params: the bytes sent and the
// growth of the session's TCP counters where the system gives them.
func (rs *RelaySession) benchDown(record *RecordStream, bytes int64, deadline time.Time) map[string]any {
	conn := rs.session.Conn()
	before, beforeErr := tcpinfo.Read(conn)
	full := session.EncodeRecord(session.RecordData, make([]byte, session.BenchRecordBytes))
	sent := int64(0)
	for sent < bytes && time.Now().Before(deadline) {
		size := min(int64(session.BenchRecordBytes), bytes-sent)
		encoded := full
		if size < session.BenchRecordBytes {
			encoded = session.EncodeRecord(session.RecordData, make([]byte, size))
		}
		if _, err := record.Stream.Write(encoded); err != nil {
			break
		}
		sent += size
	}
	params := map[string]any{"bytes": sent}
	after, afterErr := tcpinfo.Read(conn)
	if beforeErr == nil && afterErr == nil {
		grown := tcpinfo.Grown(before, after)
		params["sent"] = grown.Sent
		params["retransmitted"] = grown.Retransmitted
	}
	return params
}

// benchUp reads the client's records until bytes arrived, its eof, or the
// deadline, and returns the data bytes read.
func benchUp(record *RecordStream, bytes int64, deadline time.Time) int64 {
	type readStream interface {
		SetReadDeadline(time.Time) error
	}
	if timed, ok := record.Stream.(readStream); ok {
		_ = timed.SetReadDeadline(deadline)
		defer func() { _ = timed.SetReadDeadline(time.Time{}) }()
	}
	received := int64(0)
	for received < bytes {
		read, err := session.ReadRecord(record.Reader)
		if err != nil || read.Type == session.RecordEof || read.Type == session.RecordClose {
			break
		}
		if read.Type == session.RecordData {
			received += int64(len(read.Payload))
		}
	}
	return received
}
