package tests

import (
	"io"
	"net"
	"runtime"
	"testing"
	"time"

	"github.com/iffiX/neutrino/transport/knock"
	"github.com/iffiX/neutrino/transport/session"
)

// joinedClient is a client joined and dialled with the candidates given,
// its hello answered, and its binding.
func joinedClient(t *testing.T, dir string, hub *hubSide, ticket string, candidates []map[string]any) (*peerSide, string, string) {
	t.Helper()
	hub.records.mu.Lock()
	hub.records.tickets[ticket] = "cli-" + ticket
	hub.records.mu.Unlock()
	client := startClient(t, dir)
	binding, psk := client.join(t, hub, ticket, "cli-"+ticket)
	fields := map[string]any{"hub_key": hub.keyHex, "private_key": client.private, "psk": psk, "role": "client", "protocol": knock.PROTOCOL, "binding": binding, "candidates": candidates}
	if answer := client.python.command("dial", fields); answer["code"] != nil {
		t.Fatalf("dial refused: %v", answer)
	}
	return client, binding, psk
}

// welcomeAs answers the next hello on the hub with a welcome of protocol.
func (h *hubSide) welcomeAs(t *testing.T, protocol int) (map[string]any, string) {
	t.Helper()
	opened := h.python.waitEvent("session_open")
	sessionID, _ := opened["session"].(string)
	hello, _ := h.python.waitFrame("hello")
	h.python.frame(map[string]any{"type": "welcome", "protocol": protocol, "role": "hub", "id": "hub-1", "name": "hub", "software": "neutrino_hub/0.7.0", "time": 1.0, "hub_os": "linux"}, "session", sessionID)
	return hello, sessionID
}

// lateForward is an address that refuses connections for wait, then
// forwards each to the hub: a candidate whose handshake completes after the
// round's winner, its knock built later than the winner's.
func lateForward(t *testing.T, hub *hubSide, wait time.Duration) string {
	t.Helper()
	port := freePort(t)
	go func() {
		time.Sleep(wait)
		listener, err := net.Listen("tcp", net.JoinHostPort("127.0.0.1", itoa(port)))
		if err != nil {
			return
		}
		t.Cleanup(func() { listener.Close() })
		for {
			conn, err := listener.Accept()
			if err != nil {
				return
			}
			go func() {
				far, err := net.Dial("tcp", net.JoinHostPort("127.0.0.1", itoa(hub.port)))
				if err != nil {
					conn.Close()
					return
				}
				go func() { _, _ = io.Copy(far, conn); far.Close() }()
				_, _ = io.Copy(conn, far)
				conn.Close()
			}()
		}
	}()
	return "tcp://" + net.JoinHostPort("127.0.0.1", itoa(port))
}

// delayedForward is an address that accepts at once and forwards to the hub
// what arrives, wait late.
func delayedForward(t *testing.T, hub *hubSide, wait time.Duration) string {
	t.Helper()
	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { listener.Close() })
	go func() {
		for {
			conn, err := listener.Accept()
			if err != nil {
				return
			}
			go func() {
				time.Sleep(wait)
				far, err := net.Dial("tcp", net.JoinHostPort("127.0.0.1", itoa(hub.port)))
				if err != nil {
					conn.Close()
					return
				}
				go func() { _, _ = io.Copy(far, conn); far.Close() }()
				_, _ = io.Copy(conn, far)
				conn.Close()
			}()
		}
	}()
	return "tcp://" + listener.Addr().String()
}

// slowForward is an address that forwards to the hub, carrying what the
// client sends at rate bytes a second and the hub's answers at full speed.
func slowForward(t *testing.T, hub *hubSide, rate int) string {
	t.Helper()
	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatalf("listen: %v", err)
	}
	t.Cleanup(func() { listener.Close() })
	go func() {
		for {
			conn, err := listener.Accept()
			if err != nil {
				return
			}
			go func() {
				far, err := net.Dial("tcp", net.JoinHostPort("127.0.0.1", itoa(hub.port)))
				if err != nil {
					conn.Close()
					return
				}
				go func() { _, _ = io.Copy(conn, far); conn.Close() }()
				buffer := make([]byte, 16*1024)
				for {
					read, err := conn.Read(buffer)
					if read > 0 {
						if _, err := far.Write(buffer[:read]); err != nil {
							break
						}
						time.Sleep(time.Duration(read) * time.Second / time.Duration(rate))
					}
					if err != nil {
						break
					}
				}
				far.Close()
			}()
		}
	}()
	return "tcp://" + listener.Addr().String()
}

func TestARoundNamesEveryCandidatesResult(t *testing.T) {
	dir := shortTempDir(t)
	hub := startHub(t, dir, freePort(t))
	refusedAddress := "tcp://" + net.JoinHostPort("127.0.0.1", itoa(freePort(t)))
	client, binding, _ := joinedClient(t, dir, hub, "t1", []map[string]any{
		{"address": hub.address(), "path": "lan"},
		{"address": lateForward(t, hub, 500*time.Millisecond), "path": "direct"},
		{"address": refusedAddress, "path": "ssh_relay"},
	})
	opened := client.python.waitEvent("session_open")
	if opened["protocol"] != float64(knock.PROTOCOL) || opened["handshake_ms"] == nil {
		t.Fatalf("session_open %v", opened)
	}
	client.python.frame(map[string]any{"type": "hello", "protocol": knock.PROTOCOL, "role": "client", "id": binding, "name": "c", "software": "neutrino_client/0.7.0"}, "binding", binding)
	hub.welcomeAs(t, knock.PROTOCOL)
	paths := client.python.waitEvent("round_paths")
	results := map[string]string{}
	for _, raw := range paths["candidates"].([]any) {
		candidate := raw.(map[string]any)
		results[candidate["path"].(string)] = candidate["result"].(string)
		if candidate["result"] == "won" || candidate["result"] == "closed" {
			if candidate["handshake_ms"] == nil {
				t.Fatalf("a completed handshake with no time: %v", candidate)
			}
		} else if candidate["handshake_ms"] != nil {
			t.Fatalf("a failed candidate with a time: %v", candidate)
		}
	}
	if opened["path"] != "lan" || results["lan"] != "won" || results["direct"] != "closed" || results["ssh_relay"] != "refused" {
		t.Fatalf("results %v", results)
	}
}

// roundWinner runs a client's first round over candidates and answers the
// path its session opened on and every candidate's result by path.
func roundWinner(t *testing.T, name string, candidates func(hub *hubSide) []map[string]any) (string, map[string]string) {
	t.Helper()
	dir := shortTempDir(t)
	hub := startHub(t, dir, freePort(t))
	client, _, _ := joinedClient(t, dir, hub, name, candidates(hub))
	seen := map[string]map[string]any{}
	deadline := time.After(20 * time.Second)
	for seen["session_open"] == nil || seen["round_paths"] == nil {
		select {
		case event := <-client.python.events:
			seen[event["event"].(string)] = event
		case <-deadline:
			t.Fatalf("events seen: %v", seen)
		}
	}
	opened, paths := seen["session_open"], seen["round_paths"]
	results := map[string]string{}
	for _, raw := range paths["candidates"].([]any) {
		candidate := raw.(map[string]any)
		results[candidate["path"].(string)] = candidate["result"].(string)
	}
	return opened["path"].(string), results
}

func TestARoundTakesABetterPathAnsweringSoonAfterTheFirst(t *testing.T) {
	path, results := roundWinner(t, "t6", func(hub *hubSide) []map[string]any {
		return []map[string]any{
			{"address": hub.address(), "path": "netbird"},
			{"address": delayedForward(t, hub, session.RoundBetterPathWait/4), "path": "lan"},
		}
	})
	if path != "lan" || results["lan"] != "won" || results["netbird"] != "closed" {
		t.Fatalf("opened on %s, results %v", path, results)
	}
}

func TestARoundTakesTheFirstWhenTheBetterPathAnswersPastTheWait(t *testing.T) {
	path, results := roundWinner(t, "t7", func(hub *hubSide) []map[string]any {
		return []map[string]any{
			{"address": hub.address(), "path": "netbird"},
			{"address": delayedForward(t, hub, 5*session.RoundBetterPathWait), "path": "lan"},
		}
	})
	if path != "netbird" || results["netbird"] != "won" || results["lan"] != "closed" {
		t.Fatalf("opened on %s, results %v", path, results)
	}
}

func TestALiveSessionMovesOffAPathNoCandidateHolds(t *testing.T) {
	dir := shortTempDir(t)
	hub := startHub(t, dir, freePort(t))
	client, binding, psk := joinedClient(t, dir, hub, "t5", []map[string]any{{"address": hub.address(), "path": "lan"}})
	client.python.waitEvent("session_open")
	hello := map[string]any{"type": "hello", "protocol": knock.PROTOCOL, "role": "client", "id": binding, "name": "c", "software": "neutrino_client/0.7.0"}
	client.python.frame(hello, "binding", binding)
	hub.welcomeAs(t, knock.PROTOCOL)
	client.python.waitFrame("welcome")

	fields := map[string]any{"hub_key": hub.keyHex, "private_key": client.private, "psk": psk, "role": "client", "protocol": knock.PROTOCOL, "binding": binding, "candidates": []map[string]any{{"address": hub.address(), "path": "direct"}}}
	if answer := client.python.command("dial", fields); answer["code"] != nil {
		t.Fatalf("dial refused: %v", answer)
	}
	client.python.command("round", map[string]any{"binding": binding})
	moved := client.python.waitEvent("session_open")
	if moved["path"] != "direct" {
		t.Fatalf("session_open %v", moved)
	}
}

func TestAFrameWrittenBeforeAMovesHelloGoesOnTheSessionMovedOff(t *testing.T) {
	dir := shortTempDir(t)
	hub := startHub(t, dir, freePort(t))
	client, binding, psk := joinedClient(t, dir, hub, "t9", []map[string]any{{"address": hub.address(), "path": "direct"}})
	client.python.waitEvent("session_open")
	hello := map[string]any{"type": "hello", "protocol": knock.PROTOCOL, "role": "client", "id": binding, "name": "c", "software": "neutrino_client/0.7.0"}
	client.python.frame(hello, "binding", binding)
	_, movedOff := hub.welcomeAs(t, knock.PROTOCOL)
	client.python.waitFrame("welcome")

	fields := map[string]any{"hub_key": hub.keyHex, "private_key": client.private, "psk": psk, "role": "client", "protocol": knock.PROTOCOL, "binding": binding, "candidates": []map[string]any{{"address": hub.address(), "path": "lan"}}}
	if answer := client.python.command("dial", fields); answer["code"] != nil {
		t.Fatalf("dial refused: %v", answer)
	}
	client.python.command("round", map[string]any{"binding": binding})
	if moved := client.python.waitEvent("session_open"); moved["path"] != "lan" {
		t.Fatalf("session_open %v", moved)
	}
	client.python.frame(map[string]any{"type": "report", "state_hash": "early"}, "binding", binding)
	report, line := hub.python.waitFrame("report")
	if report["state_hash"] != "early" || line["session"] != movedOff {
		t.Fatalf("report %v on %v", report, line["session"])
	}
	client.python.frame(hello, "binding", binding)
	if _, movedTo := hub.welcomeAs(t, knock.PROTOCOL); movedTo == movedOff {
		t.Fatalf("hello on the session moved off: %s", movedTo)
	}
	client.python.waitFrame("welcome")
	client.python.noEvent("session_end", 500*time.Millisecond)
}

func TestARoundBesideALiveChannelNamesItsWinnerWonOnlyWhenItTakesTheChannel(t *testing.T) {
	cases := []struct {
		name       string
		livePath   string
		candidates func(t *testing.T, hub *hubSide) []map[string]any
		results    map[string]string
		movedPath  string
	}{
		{
			name:     "a winner no better than the live channel is closed",
			livePath: "lan",
			candidates: func(t *testing.T, hub *hubSide) []map[string]any {
				return []map[string]any{
					{"address": delayedForward(t, hub, 5*session.RoundBetterPathWait), "path": "lan"},
					{"address": hub.address(), "path": "direct"},
				}
			},
			results: map[string]string{"lan": "closed", "direct": "closed"},
		},
		{
			name:     "a better winner is won and takes the channel",
			livePath: "direct",
			candidates: func(t *testing.T, hub *hubSide) []map[string]any {
				return []map[string]any{
					{"address": hub.address(), "path": "lan"},
					{"address": delayedForward(t, hub, session.RoundBetterPathWait/4), "path": "direct"},
				}
			},
			results:   map[string]string{"lan": "won", "direct": "closed"},
			movedPath: "lan",
		},
	}
	for index, c := range cases {
		t.Run(c.name, func(t *testing.T) {
			dir := shortTempDir(t)
			hub := startHub(t, dir, freePort(t))
			client, binding, psk := joinedClient(t, dir, hub, "t8"+itoa(index), []map[string]any{{"address": hub.address(), "path": c.livePath}})
			client.python.waitEvent("session_open")
			client.python.frame(map[string]any{"type": "hello", "protocol": knock.PROTOCOL, "role": "client", "id": binding, "name": "c", "software": "neutrino_client/0.7.0"}, "binding", binding)
			hub.welcomeAs(t, knock.PROTOCOL)
			client.python.waitFrame("welcome")

			fields := map[string]any{"hub_key": hub.keyHex, "private_key": client.private, "psk": psk, "role": "client", "protocol": knock.PROTOCOL, "binding": binding, "candidates": c.candidates(t, hub)}
			if answer := client.python.command("dial", fields); answer["code"] != nil {
				t.Fatalf("dial refused: %v", answer)
			}
			client.python.command("round", map[string]any{"binding": binding})
			seen := map[string]map[string]any{}
			deadline := time.After(20 * time.Second)
			for seen["round_paths"] == nil || (c.movedPath != "" && seen["session_open"] == nil) {
				select {
				case event := <-client.python.events:
					seen[event["event"].(string)] = event
				case <-deadline:
					t.Fatalf("events seen: %v", seen)
				}
			}
			results := map[string]string{}
			for _, raw := range seen["round_paths"]["candidates"].([]any) {
				candidate := raw.(map[string]any)
				results[candidate["path"].(string)] = candidate["result"].(string)
			}
			for path, result := range c.results {
				if results[path] != result {
					t.Fatalf("results %v", results)
				}
			}
			if c.movedPath == "" {
				if seen["session_open"] != nil {
					t.Fatalf("moved: %v", seen["session_open"])
				}
				client.python.noEvent("session_open", 500*time.Millisecond)
			} else if seen["session_open"]["path"] != c.movedPath {
				t.Fatalf("session_open %v", seen["session_open"])
			}
		})
	}
}

func TestAPathTestMeasuresAProbeBesideTheLiveSession(t *testing.T) {
	dir := shortTempDir(t)
	hub := startHub(t, dir, freePort(t))
	candidates := []map[string]any{{"address": hub.address(), "path": "lan"}}
	client, binding, _ := joinedClient(t, dir, hub, "t2", candidates)
	client.python.waitEvent("session_open")
	client.python.frame(map[string]any{"type": "hello", "protocol": knock.PROTOCOL, "role": "client", "id": binding, "name": "c", "software": "neutrino_client/0.7.0"}, "binding", binding)
	_, liveSession := hub.welcomeAs(t, knock.PROTOCOL)
	client.python.waitFrame("welcome")

	answers := make(chan map[string]any, 1)
	go func() {
		answers <- client.python.command("path_test", map[string]any{
			"binding": binding, "candidates": candidates,
			"hello":      map[string]any{"type": "hello", "protocol": knock.PROTOCOL, "role": "client", "id": binding, "name": "c", "software": "neutrino_client/0.7.0", "is_probe": true},
			"down_bytes": 2 << 20, "up_bytes": 2 << 20,
		})
	}()
	hello, probeSession := hub.welcomeAs(t, knock.PROTOCOL)
	if hello["is_probe"] != true || probeSession == liveSession {
		t.Fatalf("probe hello %v on %s", hello, probeSession)
	}
	var answer map[string]any
	select {
	case answer = <-answers:
	case <-time.After(40 * time.Second):
		t.Fatal("no path_test answer")
	}
	if answer["code"] != nil || answer["result"] != "closed" || answer["handshake_ms"] == nil {
		t.Fatalf("answer %v", answer)
	}
	for _, field := range []string{"rtt_p50_ms", "rtt_p95_ms", "rtt_p99_ms", "jitter_ms"} {
		if answer[field] == nil {
			t.Fatalf("%s missing: %v", field, answer)
		}
	}
	if answer["timeout_pct"] != float64(0) {
		t.Fatalf("timeouts on loopback: %v", answer)
	}
	if down, _ := answer["down_mbps"].(float64); down <= 0 {
		t.Fatalf("down %v", answer)
	}
	if up, _ := answer["up_mbps"].(float64); up <= 0 {
		t.Fatalf("up %v", answer)
	}
	if runtime.GOOS == "linux" && (answer["down_loss_pct"] == nil || answer["up_loss_pct"] == nil) {
		t.Fatalf("loss missing on Linux: %v", answer)
	}
	loaded, _ := answer["loaded_rtt_p95_ms"].(map[string]any)
	if loaded["idle"] == nil || loaded["download"] == nil || loaded["upload"] == nil {
		t.Fatalf("loaded %v", answer)
	}
	client.python.noEvent("session_end", 500*time.Millisecond)
	client.python.frame(map[string]any{"type": "ping", "nonce": "live"}, "binding", binding)
	if pong, _ := client.python.waitFrame("pong"); pong["nonce"] != "live" {
		t.Fatalf("live pong %v", pong)
	}

	reach := client.python.command("path_test", map[string]any{"binding": binding, "candidates": candidates})
	if reach["result"] != "closed" || reach["handshake_ms"] == nil || reach["rtt_p50_ms"] != nil {
		t.Fatalf("reach-only %v", reach)
	}
	live := client.python.command("path_test", map[string]any{"binding": binding, "is_live": true})
	if live["result"] != "closed" || live["rtt_p50_ms"] == nil || live["down_mbps"] != nil {
		t.Fatalf("live %v", live)
	}
}

func TestAnUploadTheLinkCannotCarryEndsAtTheBenchsEnd(t *testing.T) {
	dir := shortTempDir(t)
	hub := startHub(t, dir, freePort(t))
	slow := slowForward(t, hub, 1<<20)
	client, binding, _ := joinedClient(t, dir, hub, "t6", []map[string]any{{"address": hub.address(), "path": "lan"}})
	client.python.waitEvent("session_open")
	client.python.frame(map[string]any{"type": "hello", "protocol": knock.PROTOCOL, "role": "client", "id": binding, "name": "c", "software": "neutrino_client/0.7.0"}, "binding", binding)
	hub.welcomeAs(t, knock.PROTOCOL)
	client.python.waitFrame("welcome")

	started := time.Now()
	answers := make(chan map[string]any, 1)
	go func() {
		answers <- client.python.command("path_test", map[string]any{
			"binding": binding, "candidates": []map[string]any{{"address": slow, "path": "direct"}},
			"hello":      map[string]any{"type": "hello", "protocol": knock.PROTOCOL, "role": "client", "id": binding, "name": "c", "software": "neutrino_client/0.7.0", "is_probe": true},
			"down_bytes": 1 << 20, "up_bytes": 64 << 20,
		})
	}()
	hub.welcomeAs(t, knock.PROTOCOL)
	var answer map[string]any
	select {
	case answer = <-answers:
	case <-time.After(40 * time.Second):
		t.Fatal("no path_test answer")
	}
	if elapsed := time.Since(started); elapsed > session.BenchDurationMax+12*time.Second {
		t.Fatalf("the path took %v", elapsed)
	}
	up, _ := answer["up_mbps"].(float64)
	if answer["result"] != "closed" || up <= 0 || up > 12 {
		t.Fatalf("answer %v", answer)
	}
}

func TestAClientSpeaksFourToAHubOfFour(t *testing.T) {
	dir := shortTempDir(t)
	hub := startHub(t, dir, freePort(t))
	hub.records.mu.Lock()
	hub.records.protocolMax = knock.ProtocolPrevious
	hub.records.mu.Unlock()
	client, _, _ := joinedClient(t, dir, hub, "t3", []map[string]any{{"address": hub.address(), "path": "lan"}})
	opened := client.python.waitEvent("session_open")
	if opened["protocol"] != float64(knock.ProtocolPrevious) {
		t.Fatalf("session_open %v", opened)
	}
}

func TestUsageCountsAForwardsBytesByItsEntry(t *testing.T) {
	dir := shortTempDir(t)
	hub := startHub(t, dir, freePort(t))
	echoPort := echoServer(t)
	hub.records.mu.Lock()
	hub.records.entries["echo"] = map[string]any{"kind": "port", "device_id": "", "target": map[string]any{"address": "127.0.0.1", "port": echoPort, "protocol": "tcp"}}
	hub.records.mu.Unlock()
	candidates := []map[string]any{{"address": hub.address(), "path": "lan"}}
	client, binding, _ := joinedClient(t, dir, hub, "t4", candidates)
	client.python.waitEvent("session_open")
	client.python.frame(map[string]any{"type": "hello", "protocol": knock.PROTOCOL, "role": "client", "id": binding, "name": "c", "software": "neutrino_client/0.7.0"}, "binding", binding)
	hub.welcomeAs(t, knock.PROTOCOL)
	client.python.waitFrame("welcome")
	forward := client.python.command("forward_start", map[string]any{"binding": binding, "listen": "127.0.0.1:0", "protocol": "tcp", "open": map[string]any{"kind": "connect", "id": "echo"}})
	conn, err := net.Dial("tcp", forward["listen"].(string))
	if err != nil {
		t.Fatal(err)
	}
	payload := make([]byte, 64*1024)
	if _, err := conn.Write(payload); err != nil {
		t.Fatal(err)
	}
	got := make([]byte, len(payload))
	_ = conn.SetReadDeadline(time.Now().Add(10 * time.Second))
	if _, err := io.ReadFull(conn, got); err != nil {
		t.Fatal(err)
	}
	conn.Close()
	usage := client.python.command("usage", map[string]any{"binding": binding})
	if up, _ := usage["session_up_bytes"].(float64); up < float64(len(payload)) {
		t.Fatalf("session bytes %v", usage)
	}
	streams, _ := usage["streams"].([]any)
	if len(streams) != 1 {
		t.Fatalf("streams %v", usage)
	}
	stream := streams[0].(map[string]any)
	if stream["id"] != "echo" || stream["path"] != "lan" || stream["up"].(float64) < float64(len(payload)) || stream["down"].(float64) < float64(len(payload)) {
		t.Fatalf("stream %v", stream)
	}
	if again := client.python.command("usage", map[string]any{"binding": binding}); len(again["streams"].([]any)) != 0 {
		t.Fatalf("usage taken twice %v", again)
	}
}

// freezableForward is an address that forwards to the hub until freeze is
// called, then holds every connection open and carries nothing more.
func freezableForward(t *testing.T, hub *hubSide) (string, func()) {
	t.Helper()
	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { listener.Close() })
	frozen := make(chan struct{})
	copyUntilFrozen := func(to, from net.Conn) {
		buffer := make([]byte, 16*1024)
		for {
			read, err := from.Read(buffer)
			select {
			case <-frozen:
				return
			default:
			}
			if read > 0 {
				if _, err := to.Write(buffer[:read]); err != nil {
					return
				}
			}
			if err != nil {
				return
			}
		}
	}
	go func() {
		for {
			conn, err := listener.Accept()
			if err != nil {
				return
			}
			go func() {
				far, err := net.Dial("tcp", net.JoinHostPort("127.0.0.1", itoa(hub.port)))
				if err != nil {
					conn.Close()
					return
				}
				t.Cleanup(func() { conn.Close(); far.Close() })
				go copyUntilFrozen(far, conn)
				copyUntilFrozen(conn, far)
			}()
		}
	}()
	return "tcp://" + listener.Addr().String(), func() { close(frozen) }
}

// welcomedClient is a client joined over the candidates given, its first
// session welcomed, and its binding and psk.
func welcomedClient(t *testing.T, name string, candidates func(hub *hubSide) []map[string]any) (*hubSide, *peerSide, string, string) {
	t.Helper()
	dir := shortTempDir(t)
	hub := startHub(t, dir, freePort(t))
	client, binding, psk := joinedClient(t, dir, hub, name, candidates(hub))
	client.python.waitEvent("session_open")
	client.python.frame(map[string]any{"type": "hello", "protocol": knock.PROTOCOL, "role": "client", "id": binding, "name": "c", "software": "neutrino_client/0.7.2"}, "binding", binding)
	hub.welcomeAs(t, knock.PROTOCOL)
	client.python.waitFrame("welcome")
	return hub, client, binding, psk
}

func TestALiveSessionThatMissesTheRoundsPingGivesWayToAWorseWinner(t *testing.T) {
	var freeze func()
	hub, client, binding, psk := welcomedClient(t, "t20", func(hub *hubSide) []map[string]any {
		address, frozen := freezableForward(t, hub)
		freeze = frozen
		return []map[string]any{{"address": address, "path": "lan"}}
	})
	freeze()
	fields := map[string]any{"hub_key": hub.keyHex, "private_key": client.private, "psk": psk, "role": "client", "protocol": knock.PROTOCOL, "binding": binding, "candidates": []map[string]any{
		{"address": silentAddress(t), "path": "lan"},
		{"address": hub.address(), "path": "ssh_relay"},
	}}
	if answer := client.python.command("dial", fields); answer["code"] != nil {
		t.Fatalf("dial refused: %v", answer)
	}
	started := time.Now()
	client.python.command("round", map[string]any{"binding": binding})
	moved := client.python.waitEvent("session_open")
	if moved["path"] != "ssh_relay" {
		t.Fatalf("session_open %v", moved)
	}
	if waited := time.Since(started); waited < session.RoundLiveCheckWait {
		t.Fatalf("moved after %v, before the check's wait", waited)
	}
}

func TestALiveSessionThatAnswersTheRoundsPingKeepsTheChannel(t *testing.T) {
	hub, client, binding, psk := welcomedClient(t, "t21", func(hub *hubSide) []map[string]any {
		return []map[string]any{{"address": hub.address(), "path": "lan"}}
	})
	fields := map[string]any{"hub_key": hub.keyHex, "private_key": client.private, "psk": psk, "role": "client", "protocol": knock.PROTOCOL, "binding": binding, "candidates": []map[string]any{
		{"address": silentAddress(t), "path": "lan"},
		{"address": hub.address(), "path": "ssh_relay"},
	}}
	if answer := client.python.command("dial", fields); answer["code"] != nil {
		t.Fatalf("dial refused: %v", answer)
	}
	client.python.command("round", map[string]any{"binding": binding})
	client.python.noEvent("session_open", session.RoundLiveCheckWait+500*time.Millisecond)
}

func TestALiveSessionOnAPathSwitchedOffMovesToAPathStillOn(t *testing.T) {
	for index, path := range []string{"direct", "netbird", "ssh_relay"} {
		t.Run(path, func(t *testing.T) {
			hub, client, binding, psk := welcomedClient(t, "t22"+itoa(index), func(hub *hubSide) []map[string]any {
				return []map[string]any{{"address": hub.address(), "path": path}}
			})
			fields := map[string]any{"hub_key": hub.keyHex, "private_key": client.private, "psk": psk, "role": "client", "protocol": knock.PROTOCOL, "binding": binding, "candidates": []map[string]any{
				{"address": delayedForward(t, hub, session.RoundBetterPathWait), "path": "openfrp"},
			}}
			if answer := client.python.command("dial", fields); answer["code"] != nil {
				t.Fatalf("dial refused: %v", answer)
			}
			client.python.command("round", map[string]any{"binding": binding})
			if moved := client.python.waitEvent("session_open"); moved["path"] != "openfrp" {
				t.Fatalf("session_open %v", moved)
			}
		})
	}
}

func TestALiveSessionOnAPathSwitchedOffEndsWhenNoPathStillOnAnswers(t *testing.T) {
	for index, path := range []string{"lan", "easytier"} {
		t.Run(path, func(t *testing.T) {
			hub, client, binding, psk := welcomedClient(t, "t23"+itoa(index), func(hub *hubSide) []map[string]any {
				return []map[string]any{{"address": hub.address(), "path": path}}
			})
			fields := map[string]any{"hub_key": hub.keyHex, "private_key": client.private, "psk": psk, "role": "client", "protocol": knock.PROTOCOL, "binding": binding, "candidates": []map[string]any{
				{"address": silentAddress(t), "path": "sakurafrp"},
			}}
			if answer := client.python.command("dial", fields); answer["code"] != nil {
				t.Fatalf("dial refused: %v", answer)
			}
			client.python.command("round", map[string]any{"binding": binding})
			if ended := client.python.waitEvent("session_end"); ended["code"] != "" {
				t.Fatalf("session_end %v", ended)
			}
		})
	}
}

func TestARoundBeforeTheWelcomeSendsNoPingAheadOfTheHello(t *testing.T) {
	dir := shortTempDir(t)
	hub := startHub(t, dir, freePort(t))
	client, binding, _ := joinedClient(t, dir, hub, "t24", []map[string]any{{"address": hub.address(), "path": "lan"}})
	client.python.waitEvent("session_open")
	client.python.command("round", map[string]any{"binding": binding})
	time.Sleep(session.RoundBetterPathWait)
	client.python.frame(map[string]any{"type": "hello", "protocol": knock.PROTOCOL, "role": "client", "id": binding, "name": "c", "software": "neutrino_client/0.7.2"}, "binding", binding)
	hub.welcomeAs(t, knock.PROTOCOL)
	client.python.waitFrame("welcome")
}
