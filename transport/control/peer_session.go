package control

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net"
	"sync"
	"time"

	"github.com/flynn/noise"
	"github.com/libp2p/go-yamux/v4"

	"github.com/iffiX/neutrino/transport/handshake"
	"github.com/iffiX/neutrino/transport/relay"
	"github.com/iffiX/neutrino/transport/session"
)

// PeerSession is one live session a peer's transport holds to the hub.
type PeerSession struct {
	// Address is the hub address dialled, with its scheme.
	Address string
	// LocalAddress is the connection's own address.
	LocalAddress string
	// Path is the client's path for the address, empty on the agent.
	Path string
	// HandshakeTime is the time from the connect to message 2.
	HandshakeTime time.Duration
	// Protocol is the number the session speaks, its knock's.
	Protocol int
	// usage counts the bytes of the streams opened on the session, where
	// the client's transport keeps them.
	usage *usageCounter

	session *session.Session
	control *session.ControlStream

	// mu guards refusal, isMoved, isEnded, hubFrames and pongSink.
	mu        sync.Mutex
	refusal   *session.Refusal
	isMoved   bool
	isEnded   bool
	hubFrames chan struct{}
	ended     chan struct{}
	// pongSink takes the pongs of a test's pings on the live session.
	pongSink func([]byte, time.Time) bool
	// checkNonce is the nonce of the ping a round beside the session sent,
	// and checkAnswered is closed by its pong.
	checkNonce    string
	checkAnswered chan struct{}
}

// dialSettings is what every dial of the hub shares.
type dialSettings struct {
	static    noise.DHKey
	hubPublic []byte
	psk       []byte
	protocol  int
	role      string
	isJoin    bool
	timings   session.Timings
	// knockTime gives each knock's time.
	knockTime func() int64
}

// dialed is one dial's outcome: a session, or the refusal the hub said
// under the zero psk, or the dial's error, handshake.ErrHubUntrusted among
// them; with the handshake's time once it completed.
type dialed struct {
	session       *PeerSession
	refusal       *session.Refusal
	err           error
	handshakeTime time.Duration
	isHandshaken  bool
}

// connectSession dials one address, runs the handshake and opens the control
// stream.
func connectSession(ctx context.Context, address, path string, settings dialSettings) dialed {
	result, err := session.Dial(ctx, address, session.DialOptions{
		Static: settings.static, HubPublic: settings.hubPublic, Psk: settings.psk,
		Protocol: settings.protocol, Role: settings.role, IsJoin: settings.isJoin,
		KnockTime: settings.knockTime,
	})
	if err != nil {
		return dialed{err: err}
	}
	outcome := dialed{handshakeTime: result.HandshakeTime, isHandshaken: true}
	timings := settings.timings
	if timings.KeepAliveInterval == 0 {
		timings = session.DefaultTimings
	}
	sess, err := session.NewPeerSession(result.Conn, timings)
	if err != nil {
		result.Conn.Close()
		outcome.err = err
		return outcome
	}
	stream, err := sess.OpenStream(ctx)
	if err != nil {
		sess.Close()
		outcome.err = err
		return outcome
	}
	open, err := session.OpenRecord(session.KindControl, nil)
	if err != nil {
		sess.Close()
		outcome.err = err
		return outcome
	}
	if _, err := stream.Write(open); err != nil {
		sess.Close()
		outcome.err = fmt.Errorf("open control stream: %w", err)
		return outcome
	}
	control := session.NewControlStream(stream)
	_ = stream.SetReadDeadline(time.Now().Add(session.HelloTimeout))
	answer, err := control.ReadAnswer()
	if err != nil {
		sess.Close()
		outcome.err = fmt.Errorf("control stream: %w", err)
		return outcome
	}
	if answer != nil {
		sess.Close()
		outcome.refusal = answer
		return outcome
	}
	if result.IsRefusal {
		frame, err := control.ReadFrame()
		sess.Close()
		if err != nil {
			outcome.err = fmt.Errorf("refusal: %w", err)
			return outcome
		}
		outcome.refusal = session.ParseRefused(frame)
		return outcome
	}
	_ = stream.SetReadDeadline(time.Time{})
	outcome.session = &PeerSession{
		Address:       address,
		LocalAddress:  localAddress(result.Conn.LocalAddr()),
		Path:          path,
		HandshakeTime: result.HandshakeTime,
		Protocol:      settings.protocol,
		session:       sess,
		control:       control,
		hubFrames:     make(chan struct{}),
		ended:         make(chan struct{}),
	}
	return outcome
}

func localAddress(address net.Addr) string {
	if tcp, ok := address.(*net.TCPAddr); ok {
		return tcp.IP.String()
	}
	host, _, err := net.SplitHostPort(address.String())
	if err != nil {
		return address.String()
	}
	return host
}

// WriteFrame writes one frame of the Python's on the control stream.
func (p *PeerSession) WriteFrame(frame []byte) error {
	return p.control.WriteFrame(frame)
}

// ReadFrame returns the next frame from the hub, recording a refused frame's
// code; it returns the stream's error when the session ends.
func (p *PeerSession) ReadFrame() ([]byte, error) {
	frame, err := p.control.ReadFrame()
	if err != nil {
		return nil, err
	}
	p.mu.Lock()
	select {
	case <-p.hubFrames:
	default:
		close(p.hubFrames)
	}
	p.mu.Unlock()
	if frameType, _ := session.FrameType(frame); frameType == session.FrameRefused {
		p.mu.Lock()
		p.refusal = session.ParseRefused(frame)
		p.mu.Unlock()
	}
	return frame, nil
}

// setPongSink hands the pongs sink claims to it; nil hands none.
func (p *PeerSession) setPongSink(sink func([]byte, time.Time) bool) {
	p.mu.Lock()
	defer p.mu.Unlock()
	p.pongSink = sink
}

// isTestPong reports whether a frame is a pong the live session's test or
// a round's check took.
func (p *PeerSession) isTestPong(frame []byte) bool {
	if kind, _ := session.FrameType(frame); kind != session.FramePong {
		return false
	}
	var body struct {
		Nonce string `json:"nonce"`
	}
	if err := json.Unmarshal(frame, &body); err != nil {
		return false
	}
	p.mu.Lock()
	sink := p.pongSink
	if p.checkNonce != "" && body.Nonce == p.checkNonce {
		close(p.checkAnswered)
		p.checkNonce, p.checkAnswered = "", nil
		p.mu.Unlock()
		return true
	}
	p.mu.Unlock()
	if sink == nil {
		return false
	}
	return sink(frame, time.Now())
}

// isAnswering sends one ping under nonce on the session and reports
// whether its pong came within wait. A session the hub has sent no frame on
// yet gets no ping and is answering.
func (p *PeerSession) isAnswering(nonce string, wait time.Duration) bool {
	select {
	case <-p.hubFrames:
	default:
		return true
	}
	answered := make(chan struct{})
	p.mu.Lock()
	p.checkNonce, p.checkAnswered = nonce, answered
	p.mu.Unlock()
	defer func() {
		p.mu.Lock()
		if p.checkNonce == nonce {
			p.checkNonce, p.checkAnswered = "", nil
		}
		p.mu.Unlock()
	}()
	ping, err := session.MakeFrame(session.FramePing, map[string]any{"nonce": nonce})
	if err != nil {
		return false
	}
	if err := p.WriteFrame(ping); err != nil {
		return false
	}
	timer := time.NewTimer(wait)
	defer timer.Stop()
	select {
	case <-answered:
		return true
	case <-timer.C:
		return false
	case <-p.CloseChan():
		return false
	}
}

// HubFrames is closed once the first frame from the hub was read.
func (p *PeerSession) HubFrames() <-chan struct{} {
	return p.hubFrames
}

// Refusal is the refused frame's code, nil when none came.
func (p *PeerSession) Refusal() *session.Refusal {
	p.mu.Lock()
	defer p.mu.Unlock()
	return p.refusal
}

// MarkMoved marks the session as moved off: its frames are dropped and its
// end reported to nobody.
func (p *PeerSession) MarkMoved() {
	p.mu.Lock()
	defer p.mu.Unlock()
	p.isMoved = true
}

// IsMoved reports whether the session was moved off.
func (p *PeerSession) IsMoved() bool {
	p.mu.Lock()
	defer p.mu.Unlock()
	return p.isMoved
}

// AcceptStream returns the next stream the hub opened.
func (p *PeerSession) AcceptStream() (*yamux.Stream, error) {
	return p.session.AcceptStream()
}

// OpenStream opens a stream on the session with an open record and reads
// its answer.
func (p *PeerSession) OpenStream(ctx context.Context, open json.RawMessage) (*relay.RecordStream, *session.Refusal, error) {
	stream, err := p.session.OpenStream(ctx)
	if err != nil {
		return nil, nil, err
	}
	return relay.OpenOn(p.counted(stream, open), open)
}

// OpenRaw opens a stream and writes the open record, leaving the answer to
// the caller.
func (p *PeerSession) OpenRaw(ctx context.Context, open json.RawMessage) (io.ReadWriteCloser, error) {
	stream, err := p.session.OpenStream(ctx)
	if err != nil {
		return nil, err
	}
	if _, err := stream.Write(session.EncodeRecord(session.RecordOpen, open)); err != nil {
		stream.Close()
		return nil, err
	}
	return p.counted(stream, open), nil
}

// counted is a stream whose bytes count toward the binding's usage, by the
// path the session is on and the entry its open names.
func (p *PeerSession) counted(stream *yamux.Stream, open json.RawMessage) io.ReadWriteCloser {
	if p.usage == nil {
		return stream
	}
	return p.usage.wrap(stream, usageKeyOf(p.Path, open))
}

// WireBytes is what the session's connection carried each way since it
// opened, lengths and encryption included.
func (p *PeerSession) WireBytes() (up, down uint64) {
	if wire, ok := p.session.Conn().(interface{ WireBytes() (uint64, uint64) }); ok {
		return wire.WireBytes()
	}
	return 0, 0
}

// Close ends the session.
func (p *PeerSession) Close() {
	p.mu.Lock()
	if p.isEnded {
		p.mu.Unlock()
		return
	}
	p.isEnded = true
	close(p.ended)
	p.mu.Unlock()
	_ = p.session.Close()
}

// Ended is closed once Close was called.
func (p *PeerSession) Ended() <-chan struct{} {
	return p.ended
}

// CloseChan is closed once the yamux session ended.
func (p *PeerSession) CloseChan() <-chan struct{} {
	return p.session.CloseChan()
}

// pathRank orders a client's paths, best first; an unknown path ranks last.
func pathRank(path string) int {
	switch path {
	case PathLan:
		return 1
	case PathDirect:
		return 2
	case PathNetbird, PathEasytier, PathTailscale:
		return 3
	case PathFrps, PathSakuraFrp, PathOpenFrp, PathChmlFrp:
		return 4
	case PathCloudflare:
		return 5
	case PathSshRelay:
		return 6
	}
	return 7
}

// isBetter reports whether a round's winner takes the channel from the live
// session: a better path, or the same path with a shorter handshake.
func isBetter(winner, live *PeerSession) bool {
	winnerRank, liveRank := pathRank(winner.Path), pathRank(live.Path)
	if winnerRank != liveRank {
		return winnerRank < liveRank
	}
	return winner.HandshakeTime < live.HandshakeTime
}

// isRefusedConnection reports whether a dial met a host that is up with the
// port closed.
func isRefusedConnection(err error) bool {
	var operr *net.OpError
	if !errors.As(err, &operr) {
		return false
	}
	return relay.ConnectFailed(err).Params["reason"] == session.ReasonRefused
}

// isRedialed reports whether a round dials an address again after this
// error: a refused connection, or one closed before any answer.
func isRedialed(err error) bool {
	return isRefusedConnection(err) || errors.Is(err, session.ErrClosedBeforeAnswer)
}

// backoff is the wait between failed rounds: RedialBackoffMin doubling to
// RedialBackoffMax, put back at the floor by a round that wins.
type backoff struct {
	next time.Duration
}

func newBackoff() *backoff {
	return &backoff{next: session.RedialBackoffMin}
}

// take returns the wait before the next round and doubles it for the one
// after.
func (b *backoff) take() time.Duration {
	wait := b.next
	b.next = min(b.next*2, session.RedialBackoffMax)
	return wait
}

func (b *backoff) reset() {
	b.next = session.RedialBackoffMin
}

// hubUnreachable is the refusal of a round no address answered.
func hubUnreachable(err error) *session.Refusal {
	return session.NewRefusal(session.CodeHubUnreachable, map[string]any{"detail": relay.ErrorText(err)})
}

// isUntrusted reports whether a dial's error is a message 2 under neither psk.
func isUntrusted(err error) bool {
	return errors.Is(err, handshake.ErrHubUntrusted)
}
