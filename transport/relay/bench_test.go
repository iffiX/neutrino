package relay

import (
	"context"
	"encoding/json"
	"runtime"
	"testing"
	"time"

	"github.com/iffiX/neutrino/transport/knock"
	"github.com/iffiX/neutrino/transport/session"
)

// admitProbe connects a bound client and walks a probe through hello and
// welcome.
func (p *peer) admitProbe(t *testing.T, hub *testHub, address, id string) (*connected, string) {
	t.Helper()
	c := p.connect(t, address, hub.key.Public, p.psk(), false)
	frame := must(session.MakeFrame(session.FrameHello, map[string]any{"id": id, "protocol": knock.PROTOCOL, "role": p.role, "name": "n", "software": "neutrino_client/0.7.0", "is_probe": true}))
	if err := c.control.WriteFrame(frame); err != nil {
		t.Fatal(err)
	}
	opened := hub.python.waitEvent(t, "session_open")
	sessionID := opened["session"].(string)
	hub.python.waitFrame(t, session.FrameHello)
	welcome := must(session.MakeFrame(session.FrameWelcome, map[string]any{"id": "hub", "protocol": knock.PROTOCOL, "role": "hub", "name": "h", "software": "neutrino_hub/0.7.0", "time": 1.5}))
	if err := hub.hub.WriteFrame(sessionID, welcome, false); err != nil {
		t.Fatal(err)
	}
	if kind, _ := c.readFrame(t); kind != session.FrameWelcome {
		t.Fatalf("first frame %s, want welcome", kind)
	}
	return c, sessionID
}

// openOn opens a stream with an open record and returns it with its answer.
func (c *connected) openOn(t *testing.T, open map[string]any) (*RecordStream, *session.Refusal) {
	t.Helper()
	stream, err := c.session.OpenStream(context.Background())
	if err != nil {
		t.Fatal(err)
	}
	encoded, _ := json.Marshal(open)
	record, refusal, err := OpenOn(stream, encoded)
	if err != nil {
		t.Fatal(err)
	}
	return record, refusal
}

// readClose reads a stream's records to its close and returns the data
// bytes and the close's params.
func readClose(t *testing.T, record *RecordStream) (int, map[string]any) {
	t.Helper()
	received := 0
	for {
		read, err := session.ReadRecord(record.Reader)
		if err != nil {
			t.Fatal(err)
		}
		switch read.Type {
		case session.RecordData:
			received += len(read.Payload)
		case session.RecordClose:
			return received, closeOf(read.Payload)
		}
	}
}

func closeOf(payload []byte) map[string]any {
	var closed map[string]any
	_ = json.Unmarshal(payload, &closed)
	params, _ := closed["params"].(map[string]any)
	if code, _ := closed["code"].(string); code != "" {
		params["code"] = code
	}
	return params
}

func TestAProbeNeverReplacesTheLiveSessionAndASecondReplacesTheFirst(t *testing.T) {
	hub := newTestHub(t)
	address := hub.listen(t)
	client := newPeer(t, hub, "cli1", "client")
	live, liveID := client.admit(t, hub, address, "cli1")
	first, firstID := client.admitProbe(t, hub, address, "cli1")
	_, secondID := client.admitProbe(t, hub, address, "cli1")

	kind, frame := first.readFrame(t)
	if kind != session.FrameRefused || session.ParseRefused(frame).Code != session.CodeReplaced {
		t.Fatalf("first probe got %s %s", kind, frame)
	}
	if ended := hub.python.waitEvent(t, "session_end"); ended["session"] != firstID {
		t.Fatalf("ended %v", ended)
	}
	for _, id := range []string{liveID, secondID} {
		if _, err := hub.hub.Session(id); err != nil {
			t.Fatalf("session %s is gone", id)
		}
	}
	_ = live.control.WriteFrame(must(session.MakeFrame(session.FramePing, map[string]any{"nonce": "live"})))
	if kind, _ := live.readFrame(t); kind != session.FramePong {
		t.Fatalf("the live session answered %s", kind)
	}
}

func TestAProbeAnswersPingAndPassesNoOtherFrame(t *testing.T) {
	hub := newTestHub(t)
	address := hub.listen(t)
	client := newPeer(t, hub, "cli2", "client")
	probe, _ := client.admitProbe(t, hub, address, "cli2")

	_ = probe.control.WriteFrame(must(session.MakeFrame(session.FrameReport, map[string]any{"state_hash": "x"})))
	_ = probe.control.WriteFrame(must(session.MakeFrame(session.FramePing, map[string]any{"nonce": "p"})))
	if kind, _ := probe.readFrame(t); kind != session.FramePong {
		t.Fatalf("the probe answered %s", kind)
	}
	select {
	case frame := <-hub.python.frames:
		t.Fatalf("a probe's frame reached the Python: %s", frame.frame)
	case <-time.After(200 * time.Millisecond):
	}
	if _, refusal := probe.openOn(t, map[string]any{"kind": "connect", "id": "echo"}); refusal == nil || refusal.Code != session.CodeKindUnknown {
		t.Fatalf("a probe's connect: %v", refusal)
	}
}

func TestABenchOutsideAProbeIsKindUnknown(t *testing.T) {
	hub := newTestHub(t)
	address := hub.listen(t)
	client := newPeer(t, hub, "cli3", "client")
	live, _ := client.admit(t, hub, address, "cli3")
	if _, refusal := live.openOn(t, map[string]any{"kind": "bench", "direction": "down", "bytes": 1024}); refusal == nil || refusal.Code != session.CodeKindUnknown {
		t.Fatalf("a bench on the live session: %v", refusal)
	}
}

func TestABenchCarriesItsBytesEachWay(t *testing.T) {
	hub := newTestHub(t)
	address := hub.listen(t)
	client := newPeer(t, hub, "cli4", "client")
	probe, _ := client.admitProbe(t, hub, address, "cli4")

	down, refusal := probe.openOn(t, map[string]any{"kind": "bench", "direction": "down", "bytes": 1 << 20})
	if refusal != nil {
		t.Fatalf("down refused %v", refusal)
	}
	received, params := readClose(t, down)
	if received != 1<<20 || params["bytes"] != float64(1<<20) {
		t.Fatalf("down carried %d, closed %v", received, params)
	}
	if runtime.GOOS == "linux" {
		if sent, _ := params["sent"].(float64); sent <= 0 {
			t.Fatalf("down closed without the hub's counters: %v", params)
		}
	}

	up, refusal := probe.openOn(t, map[string]any{"kind": "bench", "direction": "up", "bytes": 1 << 20})
	if refusal != nil {
		t.Fatalf("up refused %v", refusal)
	}
	payload := session.EncodeRecord(session.RecordData, make([]byte, 64*1024))
	for written := 0; written < 1<<19; written += 64 * 1024 {
		if _, err := up.Stream.Write(payload); err != nil {
			t.Fatal(err)
		}
	}
	_, _ = up.Stream.Write(session.EncodeRecord(session.RecordEof, nil))
	if _, params := readClose(t, up); params["bytes"] != float64(1<<19) {
		t.Fatalf("up closed %v", params)
	}
}

func TestASecondBenchIsBusyWhileOneRuns(t *testing.T) {
	hub := newTestHub(t)
	address := hub.listen(t)
	client := newPeer(t, hub, "cli5", "client")
	probe, _ := client.admitProbe(t, hub, address, "cli5")
	if isTaken, _ := hub.hub.bench.take(time.Now()); !isTaken {
		t.Fatal("the gate was held")
	}

	_, refusal := probe.openOn(t, map[string]any{"kind": "bench", "direction": "down", "bytes": 1024})
	if refusal == nil || refusal.Code != session.CodeBenchBusy {
		t.Fatalf("a second bench: %v", refusal)
	}
	if seconds, _ := refusal.Params["retry_after_s"].(float64); seconds < 1 || seconds > (session.BenchDurationMax+RelayBenchCloseGrace).Seconds() {
		t.Fatalf("retry_after_s %v", refusal.Params)
	}
	hub.hub.bench.release()
	if isTaken, _ := hub.hub.bench.take(time.Now()); !isTaken {
		t.Fatal("a released gate stayed held")
	}
}
