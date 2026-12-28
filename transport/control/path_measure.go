package control

import (
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"time"

	"github.com/iffiX/neutrino/transport/knock"
	"github.com/iffiX/neutrino/transport/relay"
	"github.com/iffiX/neutrino/transport/session"
	"github.com/iffiX/neutrino/transport/tcpinfo"
)

// pathTestCommand is one path's test: its candidates, the probe's hello,
// the bytes each direction moves at most, and whether it is the live
// session's, the test of a hub of 4.
type pathTestCommand struct {
	Binding    string          `json:"binding"`
	Candidates []candidate     `json:"candidates"`
	Hello      json.RawMessage `json:"hello"`
	DownBytes  int64           `json:"down_bytes"`
	UpBytes    int64           `json:"up_bytes"`
	IsLive     bool            `json:"is_live"`
}

// The share of a path's progress each step ends at.
const (
	pathProgressHandshake = 0.05
	pathProgressIdle      = 0.25
	pathProgressDownload  = 0.6
	pathProgressUpload    = 1.0
	// pathProgressInterval is how often a step's progress is told.
	pathProgressInterval = 500 * time.Millisecond
	// pathPingPrefix starts every nonce of the test's pings.
	pathPingPrefix = "rt-"
)

// pathMeasure runs one path_test and builds its answer.
type pathMeasure struct {
	link    *clientLink
	command pathTestCommand
	answer  map[string]any
}

// runPathTest runs one path's steps and returns the answer: the path's
// figures, or its result, handshake and the code that ended it.
func (l *clientLink) runPathTest(command pathTestCommand) map[string]any {
	measure := &pathMeasure{link: l, command: command, answer: map[string]any{}}
	if command.IsLive {
		measure.runLive()
	} else {
		measure.runProbe()
	}
	return measure.answer
}

// step tells the client where the path's test is.
func (m *pathMeasure) step(stage string, progress float64) {
	m.link.control.event(EventPathTestStep, map[string]any{
		"binding": m.link.binding, "stage": stage, "progress": roundTo(progress, 3),
	})
}

// fail ends the path with a code.
func (m *pathMeasure) fail(refusal *session.Refusal) {
	m.answer["code"] = refusal.Code
	m.answer["params"] = refusal.Params
}

// runLive measures the idle round trips on the live session.
func (m *pathMeasure) runLive() {
	peer := m.link.session()
	if peer == nil {
		m.answer["result"] = ResultNoAnswer
		m.fail(session.NewRefusal(CodeNoSession, nil))
		return
	}
	m.answer["result"] = ResultClosed
	m.answer["handshake_ms"] = peer.HandshakeTime.Milliseconds()
	meter := newRoundTripMeter(peer.WriteFrame, pathPingPrefix)
	peer.setPongSink(meter.pong)
	defer peer.setPongSink(nil)
	idle := m.idle(meter, peer.Ended())
	m.answer["loaded_rtt_p95_ms"] = map[string]any{"idle": idle.p95}
}

// runProbe dials the path, opens a probe on it, and runs every step.
func (m *pathMeasure) runProbe() {
	settings, _ := m.link.snapshot()
	if len(settings.hubPublic) == 0 {
		m.answer["result"] = ResultNoAnswer
		m.fail(session.NewRefusal(CodeBindingUnknown, map[string]any{"binding": m.link.binding}))
		return
	}
	settings.protocol = knock.PROTOCOL
	settings.isJoin = false
	m.step(StageHandshake, 0)
	round := dialAtOnce(m.link.ctx, m.command.Candidates, settings, nil, nil)
	if round.session == nil {
		m.answer["result"] = round.failure
		if round.isHandshaken {
			m.answer["result"] = ResultClosed
			m.answer["handshake_ms"] = round.handshakeTime.Milliseconds()
		}
		if round.refusal != nil && round.refusal.Code != session.CodeHubUnreachable {
			m.fail(round.refusal)
		}
		return
	}
	probe := round.session
	defer probe.Close()
	m.answer["result"] = ResultClosed
	m.answer["handshake_ms"] = probe.HandshakeTime.Milliseconds()
	if len(m.command.Hello) == 0 || string(m.command.Hello) == "null" {
		m.step(StageHandshake, pathProgressUpload)
		return
	}
	m.step(StageHandshake, pathProgressHandshake)
	meter, refusal := m.welcome(probe)
	if refusal != nil {
		m.fail(refusal)
		return
	}
	idle := m.idle(meter, probe.Ended())
	if idle.isAllTimedOut {
		m.answer["loaded_rtt_p95_ms"] = map[string]any{"idle": nil}
		return
	}
	down, refusal := m.download(probe, meter)
	if refusal != nil {
		m.fail(refusal)
		return
	}
	up, refusal := m.upload(probe, meter)
	if refusal != nil {
		m.fail(refusal)
		return
	}
	m.answer["loaded_rtt_p95_ms"] = map[string]any{"idle": idle.p95, "download": down, "upload": up}
}

// welcome writes the probe's hello and reads the hub's welcome, then reads
// the probe's frames for the meter's pongs.
func (m *pathMeasure) welcome(probe *PeerSession) (*roundTripMeter, *session.Refusal) {
	if err := probe.WriteFrame(m.command.Hello); err != nil {
		return nil, hubUnreachable(err)
	}
	type first struct {
		frame []byte
		err   error
	}
	read := make(chan first, 1)
	go func() {
		frame, err := probe.ReadFrame()
		read <- first{frame, err}
	}()
	var answer first
	select {
	case answer = <-read:
	case <-time.After(session.HelloTimeout):
		return nil, hubUnreachable(errors.New("no welcome"))
	}
	if answer.err != nil {
		return nil, hubUnreachable(answer.err)
	}
	if kind, _ := session.FrameType(answer.frame); kind != session.FrameWelcome {
		if kind == session.FrameRefused {
			return nil, session.ParseRefused(answer.frame)
		}
		return nil, session.NewRefusal(session.CodeHelloInvalid, nil)
	}
	meter := newRoundTripMeter(probe.WriteFrame, pathPingPrefix)
	go func() {
		for {
			frame, err := probe.ReadFrame()
			if err != nil {
				return
			}
			if kind, _ := session.FrameType(frame); kind == session.FramePong {
				meter.pong(frame, time.Now())
			}
		}
	}()
	return meter, nil
}

// idle sends ProbeIdleRoundTrips pings on the quiet connection and records
// the round trips' figures.
func (m *pathMeasure) idle(meter *roundTripMeter, ended <-chan struct{}) roundTripFigures {
	m.step(StageIdle, pathProgressHandshake)
	start := meter.mark()
	done := make(chan struct{})
	go func() {
		meter.send(m.link.ctx, session.ProbeIdleRoundTrips, ended)
		close(done)
	}()
	m.tellProgress(StageIdle, pathProgressHandshake, pathProgressIdle, session.ProbeIdleRoundTrips*session.ProbeRoundTripInterval+session.RoundTripTimeout, done)
	figures := figuresOf(meter.samples(m.link.ctx, start))
	m.answer["rtt_p50_ms"] = figures.p50
	m.answer["rtt_p95_ms"] = figures.p95
	m.answer["rtt_p99_ms"] = figures.p99
	m.answer["jitter_ms"] = figures.jitter
	m.answer["timeout_pct"] = figures.timeoutPct
	return figures
}

// tellProgress tells the step's progress every pathProgressInterval, from
// low toward high over expected, until done closes.
func (m *pathMeasure) tellProgress(stage string, low, high float64, expected time.Duration, done <-chan struct{}) {
	started := time.Now()
	ticker := time.NewTicker(pathProgressInterval)
	defer ticker.Stop()
	for {
		select {
		case <-done:
			return
		case <-m.link.ctx.Done():
			return
		case <-ticker.C:
			share := min(float64(time.Since(started))/float64(expected), 1)
			m.step(stage, low+(high-low)*share)
		}
	}
}

// download reads a bench from the hub for its bytes, pinging beside it,
// and records the speed and the hub's loss. It returns the p95 under load.
func (m *pathMeasure) download(probe *PeerSession, meter *roundTripMeter) (*float64, *session.Refusal) {
	m.step(StageDownload, pathProgressIdle)
	stream, refusal, err := m.openBench(probe, session.BenchDown, m.command.DownBytes)
	if err != nil {
		return nil, hubUnreachable(err)
	}
	if refusal != nil {
		return nil, refusal
	}
	defer stream.Stream.Close()
	start := meter.mark()
	stop := make(chan struct{})
	go meter.send(m.link.ctx, 0, stop)
	done := make(chan struct{})
	go m.tellProgress(StageDownload, pathProgressIdle, pathProgressDownload, session.BenchDurationMax, done)
	accepted := time.Now()
	benchDeadlines(stream.Stream, accepted.Add(session.BenchDurationMax))
	received := int64(0)
	var closeParams map[string]any
	for {
		record, err := session.ReadRecord(stream.Reader)
		if err != nil {
			break
		}
		if record.Type == session.RecordData {
			received += int64(len(record.Payload))
			continue
		}
		if record.Type == session.RecordClose {
			closeParams = closeParamsOf(record.Payload)
			break
		}
	}
	elapsed := time.Since(accepted)
	close(stop)
	close(done)
	m.answer["down_mbps"] = mbps(received, elapsed)
	m.answer["down_loss_pct"] = lossPct(closeParams["sent"], closeParams["retransmitted"])
	return figuresOf(meter.samples(m.link.ctx, start)).p95, nil
}

// upload writes a bench to the hub for its bytes or BenchDurationMax, pinging
// beside it, and records the speed and this side's loss. It returns the
// p95 under load.
func (m *pathMeasure) upload(probe *PeerSession, meter *roundTripMeter) (*float64, *session.Refusal) {
	m.step(StageUpload, pathProgressDownload)
	stream, refusal, err := m.openBench(probe, session.BenchUp, m.command.UpBytes)
	if err != nil {
		return nil, hubUnreachable(err)
	}
	if refusal != nil {
		return nil, refusal
	}
	defer stream.Stream.Close()
	conn := probe.session.Conn()
	before, beforeErr := tcpinfo.Read(conn)
	start := meter.mark()
	stop := make(chan struct{})
	go meter.send(m.link.ctx, 0, stop)
	done := make(chan struct{})
	go m.tellProgress(StageUpload, pathProgressDownload, pathProgressUpload, session.BenchDurationMax, done)
	accepted := time.Now()
	deadline := accepted.Add(session.BenchDurationMax)
	benchDeadlines(stream.Stream, deadline)
	full := session.EncodeRecord(session.RecordData, make([]byte, session.BenchRecordBytes))
	sent := int64(0)
	for sent < m.command.UpBytes && time.Now().Before(deadline) && m.link.ctx.Err() == nil {
		size := min(int64(session.BenchRecordBytes), m.command.UpBytes-sent)
		encoded := full
		if size < session.BenchRecordBytes {
			encoded = session.EncodeRecord(session.RecordData, make([]byte, size))
		}
		if _, err := stream.Stream.Write(encoded); err != nil {
			break
		}
		sent += size
	}
	_, _ = stream.Stream.Write(session.EncodeRecord(session.RecordEof, nil))
	received := int64(0)
	for {
		record, err := session.ReadRecord(stream.Reader)
		if err != nil {
			break
		}
		if record.Type == session.RecordClose {
			if bytes, ok := closeParamsOf(record.Payload)["bytes"].(float64); ok {
				received = int64(bytes)
			}
			break
		}
	}
	elapsed := time.Since(accepted)
	close(stop)
	close(done)
	m.answer["up_mbps"] = mbps(received, elapsed)
	m.answer["up_loss_pct"] = nil
	if after, afterErr := tcpinfo.Read(conn); beforeErr == nil && afterErr == nil {
		grown := tcpinfo.Grown(before, after)
		m.answer["up_loss_pct"] = lossPct(float64(grown.Sent), float64(grown.Retransmitted))
	}
	return figuresOf(meter.samples(m.link.ctx, start)).p95, nil
}

// timedStream is a stream whose reads and writes take deadlines, as a yamux
// stream's do.
type timedStream interface {
	SetReadDeadline(time.Time) error
	SetWriteDeadline(time.Time) error
}

// benchDeadlines ends a bench stream's writes at the bench's end and its
// reads RoundTripTimeout past it, so a hub that stopped reading at its own
// end, or answers nothing, ends the step there.
func benchDeadlines(stream io.ReadWriteCloser, end time.Time) {
	if timed, ok := stream.(timedStream); ok {
		_ = timed.SetWriteDeadline(end)
		_ = timed.SetReadDeadline(end.Add(session.RoundTripTimeout))
	}
}

// openBench opens a bench stream on the probe and reads its answer.
func (m *pathMeasure) openBench(probe *PeerSession, direction string, bytes int64) (*relay.RecordStream, *session.Refusal, error) {
	open, err := json.Marshal(map[string]any{"kind": session.KindBench, "direction": direction, "bytes": bytes})
	if err != nil {
		return nil, nil, fmt.Errorf("bench open: %w", err)
	}
	return probe.OpenStream(m.link.ctx, open)
}

// closeParamsOf reads a close record's params, empty for a payload with
// none or one that is not a JSON object.
func closeParamsOf(payload []byte) map[string]any {
	var closed struct {
		Params map[string]any `json:"params"`
	}
	if err := json.Unmarshal(payload, &closed); err != nil || closed.Params == nil {
		return map[string]any{}
	}
	return closed.Params
}

// mbps is bytes over elapsed in Mbit/s, to one decimal; 0 for no time.
func mbps(bytes int64, elapsed time.Duration) float64 {
	if elapsed <= 0 {
		return 0
	}
	return roundTo(float64(bytes)*8/elapsed.Seconds()/1e6, 1)
}

// lossPct is retransmitted over sent in percent, to two decimals; nil when
// either is missing or nothing was sent.
func lossPct(sent, retransmitted any) *float64 {
	sentValue, isSent := sent.(float64)
	retransmittedValue, isRetransmitted := retransmitted.(float64)
	if !isSent || !isRetransmitted || sentValue <= 0 {
		return nil
	}
	loss := roundTo(retransmittedValue*100/sentValue, 2)
	return &loss
}
