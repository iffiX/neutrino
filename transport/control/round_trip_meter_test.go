package control

import (
	"testing"
	"time"

	"github.com/iffiX/neutrino/transport/session"
)

func milliseconds(values ...int) []time.Duration {
	samples := make([]time.Duration, len(values))
	for index, value := range values {
		if value < 0 {
			samples[index] = -1
			continue
		}
		samples[index] = time.Duration(value) * time.Millisecond
	}
	return samples
}

func valueOf(figure *float64) float64 {
	if figure == nil {
		return -1
	}
	return *figure
}

func TestPercentilesAreNearestRank(t *testing.T) {
	samples := make([]int, 100)
	for index := range samples {
		samples[index] = index + 1
	}
	figures := figuresOf(milliseconds(samples...))
	if valueOf(figures.p50) != 50 || valueOf(figures.p95) != 95 || valueOf(figures.p99) != 99 {
		t.Fatalf("figures %v %v %v", valueOf(figures.p50), valueOf(figures.p95), valueOf(figures.p99))
	}
	if figures.timeoutPct != 0 || valueOf(figures.jitter) != 1 {
		t.Fatalf("timeouts %v jitter %v", figures.timeoutPct, valueOf(figures.jitter))
	}
}

func TestATimeoutRanksPastEveryRoundTripAndHasNoValue(t *testing.T) {
	samples := make([]int, 100)
	for index := range samples {
		samples[index] = 10
	}
	samples[0], samples[1] = -1, -1
	figures := figuresOf(milliseconds(samples...))
	if figures.p99 != nil {
		t.Fatalf("p99 %v past 1%% timeouts", valueOf(figures.p99))
	}
	if valueOf(figures.p95) != 10 || figures.timeoutPct != 2 {
		t.Fatalf("p95 %v timeouts %v", valueOf(figures.p95), figures.timeoutPct)
	}
}

func TestJitterTakesOnlyPairsThatBothCameBack(t *testing.T) {
	figures := figuresOf(milliseconds(10, -1, 30, 34, -1))
	if valueOf(figures.jitter) != 4 {
		t.Fatalf("jitter %v", valueOf(figures.jitter))
	}
	if none := figuresOf(milliseconds(10, -1, 30)); none.jitter != nil {
		t.Fatalf("jitter with no pair %v", valueOf(none.jitter))
	}
}

func TestEveryRoundTripTimedOut(t *testing.T) {
	figures := figuresOf(milliseconds(-1, -1, -1))
	if !figures.isAllTimedOut || figures.p50 != nil || figures.timeoutPct != 100 {
		t.Fatalf("figures %+v", figures)
	}
}

func TestAPongTimesItsOwnPingAndNoOther(t *testing.T) {
	written := [][]byte{}
	meter := newRoundTripMeter(func(frame []byte) error {
		written = append(written, frame)
		return nil
	}, "rt-")
	stop := make(chan struct{})
	close(stop)
	meter.send(t.Context(), 1, stop)
	if len(written) != 1 {
		t.Fatalf("written %d", len(written))
	}
	if meter.pong([]byte(`{"type":"pong","nonce":"other"}`), time.Now()) {
		t.Fatal("a pong of another nonce was taken")
	}
	if !meter.pong([]byte(`{"type":"pong","nonce":"rt-0"}`), time.Now().Add(5*time.Millisecond)) {
		t.Fatal("the meter's pong was not taken")
	}
	samples := meter.samples(t.Context(), 0)
	if len(samples) != 1 || samples[0] <= 0 || samples[0] > session.RoundTripTimeout {
		t.Fatalf("samples %v", samples)
	}
}

func TestAHubOfFourIsDialledAgainAtFour(t *testing.T) {
	settings := dialSettings{protocol: 5}
	refusal := session.NewRefusal(session.CodeProtocolTooNew, map[string]any{"peer": 5.0, "hub": 4.0, "min": 4.0})
	again, isAgain := withPrevious(refusal, settings)
	if !isAgain || again.protocol != 4 {
		t.Fatalf("again %v %v", again.protocol, isAgain)
	}
	if _, isAgain := withPrevious(refusal, again); isAgain {
		t.Fatal("a dial at 4 was dialled again")
	}
	if _, isAgain := withPrevious(session.NewRefusal(session.CodeProtocolTooNew, map[string]any{"hub": 3.0}), settings); isAgain {
		t.Fatal("a hub of 3 was dialled again")
	}
	if _, isAgain := withPrevious(session.NewRefusal("client_disabled", nil), settings); isAgain {
		t.Fatal("another refusal was dialled again")
	}
}

func TestUsageIsTakenByKeyAndStartsAgain(t *testing.T) {
	usage := newUsageCounter()
	key := usageKeyOf("lan", []byte(`{"kind":"connect","id":"web_1"}`))
	if key != (usageKey{Path: "lan", Kind: "connect", ID: "web_1"}) {
		t.Fatalf("key %+v", key)
	}
	panel := usageKeyOf("direct", []byte(`{"kind":"connect","is_panel":true}`))
	if !panel.IsPanel {
		t.Fatalf("panel key %+v", panel)
	}
	usage.counts[key] = &usageCount{}
	usage.counts[key].up.Add(10)
	usage.counts[key].down.Add(20)
	usage.counts[panel] = &usageCount{}
	taken := usage.take()
	if len(taken) != 1 || taken[0]["up"] != uint64(10) || taken[0]["down"] != uint64(20) || taken[0]["id"] != "web_1" {
		t.Fatalf("taken %v", taken)
	}
	if again := usage.take(); len(again) != 0 {
		t.Fatalf("taken again %v", again)
	}
}
