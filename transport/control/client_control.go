package control

import (
	"context"
	"encoding/json"
	"net"
	"strconv"
	"sync"
	"sync/atomic"
	"time"

	"github.com/libp2p/go-yamux/v4"

	"github.com/iffiX/neutrino/transport/knock"
	"github.com/iffiX/neutrino/transport/relay"
	"github.com/iffiX/neutrino/transport/session"
)

// ClientControl is the client's local channel: one session to every hub the
// client is bound to, each named by its binding, and the client's commands.
type ClientControl struct {
	peerBase
	timings    session.Timings
	knockClock *knock.KnockClock
	ctx        context.Context
	cancel     context.CancelFunc

	// linkMu guards links and forwards.
	linkMu   sync.Mutex
	links    map[string]*clientLink
	forwards map[string]*relay.Forward
}

// clientDialCommand is the client's dial, with its candidates.
type clientDialCommand struct {
	dialCommand
	Binding    string      `json:"binding"`
	Candidates []candidate `json:"candidates"`
}

// NewClientControl makes the client's local channel on listener, every
// knock timed by knockClock.
func NewClientControl(listener net.Listener, secret string, knockClock *knock.KnockClock, timings session.Timings, log relay.EventFunc) *ClientControl {
	ctx, cancel := context.WithCancel(context.Background())
	if timings.KeepAliveInterval == 0 {
		timings = session.DefaultTimings
	}
	return &ClientControl{
		peerBase:   newPeerBase(listener, secret, log),
		timings:    timings,
		knockClock: knockClock,
		ctx:        ctx,
		cancel:     cancel,
		links:      make(map[string]*clientLink),
		forwards:   make(map[string]*relay.Forward),
	}
}

// Serve accepts local connections until Close.
func (c *ClientControl) Serve() {
	c.serve(c.handleLine, c.handleOpen)
}

// Close ends every session, every forward and the listener.
func (c *ClientControl) Close() {
	c.cancel()
	c.linkMu.Lock()
	links := c.links
	c.links = make(map[string]*clientLink)
	forwards := c.forwards
	c.forwards = make(map[string]*relay.Forward)
	c.linkMu.Unlock()
	for _, link := range links {
		link.stop()
	}
	for _, forward := range forwards {
		forward.Stop()
	}
	c.close()
}

func (c *ClientControl) handleLine(line *LineConnection, parsed peerLine) {
	if len(parsed.Frame) > 0 {
		link := c.link(parsed.Binding)
		if link == nil {
			return
		}
		if err := link.writeFrame(parsed.Frame); err != nil {
			c.log("frame_dropped", "binding", parsed.Binding, "error", err.Error())
		}
		return
	}
	switch parsed.Command {
	case CommandDial:
		var command clientDialCommand
		if err := json.Unmarshal(parsed.raw, &command); err != nil {
			c.answer(line, parsed.ID, session.NewRefusal(CodeBodyInvalid, nil), nil)
			return
		}
		if command.Role == "" {
			command.Role = RoleClient
		}
		settings, refusal := settingsOf(command.dialCommand, false, c.timings, c.knockClock)
		if refusal != nil {
			c.answer(line, parsed.ID, refusal, nil)
			return
		}
		candidates := command.Candidates
		for _, address := range command.Addresses {
			candidates = append(candidates, candidate{Address: address})
		}
		c.dial(command.Binding, settings, candidates)
		c.answer(line, parsed.ID, nil, nil)
	case CommandUndial:
		c.linkMu.Lock()
		link, ok := c.links[parsed.Binding]
		delete(c.links, parsed.Binding)
		c.linkMu.Unlock()
		if ok {
			link.stop()
		}
		c.answer(line, parsed.ID, nil, nil)
	case CommandRound:
		link := c.link(parsed.Binding)
		if link == nil {
			c.answer(line, parsed.ID, session.NewRefusal(CodeBindingUnknown, map[string]any{"binding": parsed.Binding}), nil)
			return
		}
		link.roundNow()
		c.answer(line, parsed.ID, nil, nil)
	case CommandJoin, CommandLeave:
		go c.joinOrLeave(line, parsed)
	case CommandForwardStart:
		var command forwardCommand
		if err := json.Unmarshal(parsed.raw, &command); err != nil {
			c.answer(line, parsed.ID, session.NewRefusal(CodeBodyInvalid, nil), nil)
			return
		}
		listen, refusal := c.startForward(command)
		c.answer(line, parsed.ID, refusal, map[string]any{"listen": listen})
	case CommandForwardStop:
		var command forwardCommand
		if err := json.Unmarshal(parsed.raw, &command); err != nil {
			c.answer(line, parsed.ID, session.NewRefusal(CodeBodyInvalid, nil), nil)
			return
		}
		c.answer(line, parsed.ID, c.stopForward(command.Listen, command.Protocol), nil)
	case CommandPathTest:
		var command pathTestCommand
		if err := json.Unmarshal(parsed.raw, &command); err != nil {
			c.answer(line, parsed.ID, session.NewRefusal(CodeBodyInvalid, nil), nil)
			return
		}
		link := c.link(command.Binding)
		if link == nil {
			c.answer(line, parsed.ID, session.NewRefusal(CodeBindingUnknown, map[string]any{"binding": command.Binding}), nil)
			return
		}
		go func() { c.answer(line, parsed.ID, nil, link.runPathTest(command)) }()
	case CommandUsage:
		link := c.link(parsed.Binding)
		if link == nil {
			c.answer(line, parsed.ID, session.NewRefusal(CodeBindingUnknown, map[string]any{"binding": parsed.Binding}), nil)
			return
		}
		c.answer(line, parsed.ID, nil, link.takeUsage())
	default:
		c.answer(line, parsed.ID, session.NewRefusal(CodeCommandUnknown, map[string]any{"command": parsed.Command}), nil)
	}
}

// handleOpen opens a stream of the client's own on a hub's live session.
func (c *ClientControl) handleOpen(line *LineConnection, first *FirstLine) {
	link := c.link(first.Binding)
	if link == nil {
		line.Close()
		return
	}
	peer := link.session()
	if peer == nil {
		line.Close()
		return
	}
	stream, err := peer.OpenRaw(c.ctx, first.Open)
	if err != nil {
		line.Close()
		return
	}
	serveOpened(line.StreamConn(), stream, first.Open)
}

func (c *ClientControl) link(binding string) *clientLink {
	c.linkMu.Lock()
	defer c.linkMu.Unlock()
	return c.links[binding]
}

// dial starts a link for a binding, or gives an existing one new candidates
// and keeps its live session; a link a forward made before any dial starts
// dialling now.
func (c *ClientControl) dial(binding string, settings dialSettings, candidates []candidate) {
	c.linkMu.Lock()
	link, ok := c.links[binding]
	if !ok {
		link = newClientLink(c, binding)
		c.links[binding] = link
	}
	c.linkMu.Unlock()
	if link.start(settings, candidates) {
		go link.run()
	}
}

// linkFor is the link of a binding, made undialled when there is none, so a
// forward binds before the first dial.
func (c *ClientControl) linkFor(binding string) *clientLink {
	c.linkMu.Lock()
	defer c.linkMu.Unlock()
	link, ok := c.links[binding]
	if !ok {
		link = newClientLink(c, binding)
		c.links[binding] = link
	}
	return link
}

// joinOrLeave dials a round at once and sends the one join or leave frame on
// its winner.
func (c *ClientControl) joinOrLeave(line *LineConnection, parsed peerLine) {
	var command clientDialCommand
	if err := json.Unmarshal(parsed.raw, &command); err != nil {
		c.answer(line, parsed.ID, session.NewRefusal(CodeBodyInvalid, nil), nil)
		return
	}
	if command.Role == "" {
		command.Role = RoleClient
	}
	isJoin := parsed.Command == CommandJoin
	settings, refusal := settingsOf(command.dialCommand, isJoin, c.timings, c.knockClock)
	if refusal != nil {
		c.answer(line, parsed.ID, refusal, nil)
		return
	}
	candidates := command.Candidates
	for _, address := range command.Addresses {
		candidates = append(candidates, candidate{Address: address})
	}
	for {
		result := dialAtOnce(c.ctx, candidates, settings, nil, nil)
		refusal := result.refusal
		var extra map[string]any
		if refusal == nil {
			extra, refusal = sendJoinOrLeave(result.session, parsed.raw, isJoin, settings.protocol)
		}
		if previous, isAgain := withPrevious(refusal, settings); isAgain {
			settings = previous
			continue
		}
		c.answer(line, parsed.ID, refusal, extra)
		return
	}
}

func (c *ClientControl) startForward(command forwardCommand) (string, *session.Refusal) {
	if command.Binding == "" {
		return "", session.NewRefusal(CodeBodyInvalid, map[string]any{"field": "binding"})
	}
	link := c.linkFor(command.Binding)
	protocol := command.Protocol
	if protocol == "" {
		protocol = session.ProtocolTCP
	}
	onEnd := func(forward *relay.Forward, refusal *session.Refusal) {
		c.linkMu.Lock()
		delete(c.forwards, forwardKey(forward.Listen, protocol))
		c.linkMu.Unlock()
		code, params := refusalFields(refusal)
		c.event(EventForwardEnd, map[string]any{"listen": forward.Listen, "protocol": protocol, "code": code, "params": params})
	}
	forward, refusal, err := relay.StartForward(c.ctx, command.Listen, protocol, command.Open, link, onEnd)
	if err != nil {
		return "", session.NewRefusal(CodeBodyInvalid, map[string]any{"detail": err.Error()})
	}
	if refusal != nil {
		return "", refusal
	}
	key := forwardKey(forward.Listen, protocol)
	c.linkMu.Lock()
	if earlier, ok := c.forwards[key]; ok {
		earlier.Stop()
	}
	c.forwards[key] = forward
	c.linkMu.Unlock()
	return forward.Listen, nil
}

func (c *ClientControl) stopForward(listen, protocol string) *session.Refusal {
	key := forwardKey(listen, protocol)
	c.linkMu.Lock()
	forward, ok := c.forwards[key]
	delete(c.forwards, key)
	c.linkMu.Unlock()
	if !ok {
		return session.NewRefusal(CodeForwardUnknown, map[string]any{"listen": listen})
	}
	forward.Stop()
	return nil
}

// clientLink is one binding's dialling loop: rounds at once, the redial
// rule, and the move to a better path when a round beside the live session
// wins.
type clientLink struct {
	control *ClientControl
	binding string
	ctx     context.Context
	cancel  context.CancelFunc
	wake    chan struct{}

	// mu guards settings, candidates, isDialling, current, moving and ready.
	mu         sync.Mutex
	settings   dialSettings
	candidates []candidate
	isDialling bool
	current    *PeerSession
	// moving is the session a move made, nil once the client wrote its
	// hello. Until then the client's frames go on current.
	moving *PeerSession
	ready  chan struct{}

	// usage counts the bytes of the streams the binding's sessions carry.
	usage *usageCounter
	// roundSerial numbers the rounds; a round's paths are told only while
	// no newer round started.
	roundSerial atomic.Uint64
	// checks numbers the pings a round beside the live session sends; only
	// serveLive's goroutine touches it.
	checks uint64
}

// newClientLink makes a link that holds no session and dials nothing until
// start.
func newClientLink(control *ClientControl, binding string) *clientLink {
	ctx, cancel := context.WithCancel(control.ctx)
	return &clientLink{control: control, binding: binding, ctx: ctx, cancel: cancel, wake: make(chan struct{}, 1), ready: make(chan struct{}), usage: newUsageCounter()}
}

// start gives the link its settings and candidates. It returns true the
// first time, when the caller starts run; a later call replaces the
// candidates and keeps the live session.
func (l *clientLink) start(settings dialSettings, candidates []candidate) bool {
	l.mu.Lock()
	defer l.mu.Unlock()
	l.settings = settings
	l.candidates = candidates
	if l.isDialling {
		return false
	}
	l.isDialling = true
	return true
}

// roundNow asks for a round at once: it ends a wait, or runs beside the live
// session.
func (l *clientLink) roundNow() {
	select {
	case l.wake <- struct{}{}:
	default:
	}
}

// hasPath reports whether the link's candidates still hold a path: a live
// session on a path no candidate holds now moves to any round's winner.
func (l *clientLink) hasPath(path string) bool {
	l.mu.Lock()
	defer l.mu.Unlock()
	for _, c := range l.candidates {
		if c.Path == path {
			return true
		}
	}
	return false
}

func (l *clientLink) snapshot() (dialSettings, []candidate) {
	l.mu.Lock()
	defer l.mu.Unlock()
	return l.settings, append([]candidate(nil), l.candidates...)
}

// run dials rounds until stopped, by the redial rule.
func (l *clientLink) run() {
	wait := newBackoff()
	isWaitingForPerson := false
	for l.ctx.Err() == nil {
		if isWaitingForPerson {
			select {
			case <-l.ctx.Done():
				return
			case <-l.wake:
				isWaitingForPerson = false
			}
		}
		settings, candidates := l.snapshot()
		result := l.round(settings, candidates, nil)
		if l.ctx.Err() != nil {
			return
		}
		if result.session == nil {
			refusal := result.refusal
			var next time.Duration
			switch {
			case isFinal(refusal):
				isWaitingForPerson = true
			case refusal.Code == session.CodeHubUnreachable:
				next = wait.take()
			case refusal.Code == session.CodeHubUntrusted:
				next = session.RedialBackoffMax
			default:
				next = waitAfterRefusal(refusal)
			}
			l.control.event(EventRoundEnd, map[string]any{"binding": l.binding, "code": refusal.Code, "params": refusal.Params, "next_round_s": next.Seconds()})
			if isWaitingForPerson {
				continue
			}
			select {
			case <-l.ctx.Done():
				return
			case <-time.After(next):
			case <-l.wake:
				wait.reset()
			}
			continue
		}
		wait.reset()
		live := result.session
		l.setSession(live)
		l.announce(live)
		refusal := l.serveLive(live)
		if l.ctx.Err() != nil {
			return
		}
		switch {
		case refusal == nil:
			continue
		case isFinal(refusal):
			isWaitingForPerson = true
		default:
			select {
			case <-l.ctx.Done():
				return
			case <-time.After(waitAfterRefusal(refusal)):
			case <-l.wake:
			}
		}
	}
}

// round dials one round with the link's settings, telling the client each
// candidate's result once all ended, and dials it again at once at 4 when a
// hub of 4 refused its number. accept is dialAtOnce's, nil for a round with
// no live channel.
func (l *clientLink) round(settings dialSettings, candidates []candidate, accept func(*PeerSession) bool) roundResult {
	for {
		serial := l.roundSerial.Add(1)
		onPaths := func(results []candidateResult) {
			if l.roundSerial.Load() != serial || l.ctx.Err() != nil {
				return
			}
			l.control.event(EventRoundPaths, map[string]any{"binding": l.binding, "candidates": results})
		}
		result := dialAtOnce(l.ctx, candidates, settings, onPaths, accept)
		previous, isAgain := withPrevious(result.refusal, settings)
		if !isAgain {
			return result
		}
		settings = previous
	}
}

// takeUsage is the usage command's answer: the live session's bytes since
// it opened, and every stream key's bytes since the last take.
func (l *clientLink) takeUsage() map[string]any {
	up, down := uint64(0), uint64(0)
	if peer := l.session(); peer != nil {
		up, down = peer.WireBytes()
	}
	return map[string]any{"session_up_bytes": up, "session_down_bytes": down, "streams": l.usage.take()}
}

// announce tells the client a session is open and starts serving it.
func (l *clientLink) announce(live *PeerSession) {
	l.control.log("session_open", "binding", l.binding, "address", live.Address, "path", live.Path)
	l.control.event(EventSessionOpen, map[string]any{
		"binding": l.binding, "address": live.Address, "path": live.Path,
		"handshake_ms": live.HandshakeTime.Milliseconds(), "protocol": live.Protocol,
	})
	go l.readFrames(live)
	go l.closeStreams(live)
}

// serveLive waits on the live session, running a round beside it on each
// wake and moving to a better winner, until the channel's session ends. It
// returns the refusal that ended it, if any.
func (l *clientLink) serveLive(live *PeerSession) *session.Refusal {
	winners := make(chan *PeerSession, 1)
	isRoundRunning, isRoundAgain := false, false
	for {
		select {
		case <-l.ctx.Done():
			live.Close()
			return nil
		case <-live.CloseChan():
			refusal := live.Refusal()
			l.setSession(nil)
			live.Close()
			code, params := refusalFields(refusal)
			l.control.log("session_end", "binding", l.binding, "code", code)
			l.control.event(EventSessionEnd, map[string]any{"binding": l.binding, "code": code, "params": params})
			return refusal
		case <-l.wake:
			if isRoundRunning {
				isRoundAgain = true
				continue
			}
			isRoundRunning = true
			settings, candidates := l.snapshot()
			current := live
			l.checks++
			nonce := ControlCheckNoncePrefix + strconv.FormatUint(l.checks, 10)
			go func() {
				answered := make(chan bool, 1)
				go func() { answered <- current.isAnswering(nonce, session.RoundLiveCheckWait) }()
				isLiveAnswering := sync.OnceValue(func() bool { return <-answered })
				result := l.round(settings, candidates, func(winner *PeerSession) bool {
					return isBetter(winner, current) || !l.hasPath(current.Path) || !isLiveAnswering()
				})
				if result.session == nil && !l.hasPath(current.Path) {
					current.Close()
				}
				winners <- result.session
			}()
		case winner := <-winners:
			isRoundRunning = false
			if isRoundAgain {
				isRoundAgain = false
				l.roundNow()
			}
			if winner == nil {
				continue
			}
			old := live
			live = winner
			l.setMoving(live)
			l.control.log("session_moved", "binding", l.binding, "address", live.Address, "path", live.Path)
			l.announce(live)
			go func() {
				select {
				case <-live.HubFrames():
					time.Sleep(ControlMoveGrace)
				case <-old.CloseChan():
				case <-time.After(session.HelloTimeout):
				}
				old.Close()
			}()
		}
	}
}

// readFrames passes every frame from the hub to the client, dropping those
// of a session moved off.
func (l *clientLink) readFrames(peer *PeerSession) {
	for {
		frame, err := peer.ReadFrame()
		if err != nil {
			return
		}
		if peer.IsMoved() || peer.isTestPong(frame) {
			continue
		}
		l.control.frame(frame, "binding", l.binding)
	}
}

// closeStreams closes every stream the hub opens on a client, which takes
// none.
func (l *clientLink) closeStreams(peer *PeerSession) {
	for {
		stream, err := peer.AcceptStream()
		if err != nil {
			return
		}
		go func(stream *yamux.Stream) {
			_ = session.WriteClose(stream, session.CodeKindUnknown, nil)
			stream.Close()
		}(stream)
	}
}

func (l *clientLink) setSession(peer *PeerSession) {
	l.mu.Lock()
	defer l.mu.Unlock()
	if peer != nil {
		peer.usage = l.usage
	}
	wasLive := l.current != nil
	l.current = peer
	l.moving = nil
	if peer != nil && !wasLive {
		close(l.ready)
	} else if peer == nil && wasLive {
		l.ready = make(chan struct{})
	}
}

// setMoving names the session a move made. The channel moves to it at the
// client's next hello.
func (l *clientLink) setMoving(peer *PeerSession) {
	l.mu.Lock()
	defer l.mu.Unlock()
	peer.usage = l.usage
	l.moving = peer
}

func (l *clientLink) session() *PeerSession {
	l.mu.Lock()
	defer l.mu.Unlock()
	return l.current
}

// sessionFor is the session a frame of the client's goes on. A hello while
// a move waits for one moves the channel to that session and marks the
// session moved off. Every other frame goes on the session the channel is
// on.
func (l *clientLink) sessionFor(frame []byte) *PeerSession {
	l.mu.Lock()
	defer l.mu.Unlock()
	if l.moving != nil {
		if frameType, _ := session.FrameType(frame); frameType == session.FrameHello {
			l.current.MarkMoved()
			l.current, l.moving = l.moving, nil
		}
	}
	return l.current
}

func (l *clientLink) writeFrame(frame []byte) error {
	peer := l.sessionFor(frame)
	if peer == nil {
		return relay.ErrNoSession
	}
	return peer.WriteFrame(frame)
}

func (l *clientLink) stop() {
	l.cancel()
	if peer := l.session(); peer != nil {
		peer.Close()
	}
}

// OpenStream opens a stream on the live session for a forward.
func (l *clientLink) OpenStream(ctx context.Context, open json.RawMessage) (*relay.RecordStream, *session.Refusal, error) {
	peer := l.session()
	if peer == nil {
		return nil, nil, relay.ErrNoSession
	}
	return peer.OpenStream(ctx, open)
}

// Ready is closed while a session is live.
func (l *clientLink) Ready() <-chan struct{} {
	l.mu.Lock()
	defer l.mu.Unlock()
	return l.ready
}
