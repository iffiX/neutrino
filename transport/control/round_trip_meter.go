package control

import (
	"context"
	"encoding/json"
	"math"
	"sort"
	"strconv"
	"sync"
	"time"

	"github.com/iffiX/neutrino/transport/session"
)

// roundTripMeter sends the test's pings on one control stream and times
// each pong with its nonce.
type roundTripMeter struct {
	write  func([]byte) error
	prefix string

	// mu guards next, sentAt and answered.
	mu       sync.Mutex
	next     int
	sentAt   []time.Time
	answered []time.Duration
}

// newRoundTripMeter sends its pings through write, each nonce starting
// with prefix.
func newRoundTripMeter(write func([]byte) error, prefix string) *roundTripMeter {
	return &roundTripMeter{write: write, prefix: prefix}
}

// pong times the pong of one of the meter's pings. It returns false for a
// pong the meter did not ask for.
func (m *roundTripMeter) pong(frame []byte, at time.Time) bool {
	var body struct {
		Nonce string `json:"nonce"`
	}
	if json.Unmarshal(frame, &body) != nil || len(body.Nonce) <= len(m.prefix) || body.Nonce[:len(m.prefix)] != m.prefix {
		return false
	}
	index, err := strconv.Atoi(body.Nonce[len(m.prefix):])
	m.mu.Lock()
	defer m.mu.Unlock()
	if err == nil && index >= 0 && index < len(m.sentAt) && m.answered[index] == 0 {
		m.answered[index] = max(at.Sub(m.sentAt[index]), time.Nanosecond)
	}
	return true
}

// mark is where the next ping starts, for a phase's samples.
func (m *roundTripMeter) mark() int {
	m.mu.Lock()
	defer m.mu.Unlock()
	return m.next
}

// send writes pings every ProbeRoundTripInterval until count are sent, or
// until stop closes when count is 0, or until ctx ends.
func (m *roundTripMeter) send(ctx context.Context, count int, stop <-chan struct{}) {
	ticker := time.NewTicker(session.ProbeRoundTripInterval)
	defer ticker.Stop()
	for sent := 0; count == 0 || sent < count; sent++ {
		m.mu.Lock()
		index := m.next
		m.next++
		m.sentAt = append(m.sentAt, time.Now())
		m.answered = append(m.answered, 0)
		m.mu.Unlock()
		frame, err := session.MakeFrame(session.FramePing, map[string]any{"nonce": m.prefix + strconv.Itoa(index)})
		if err != nil || m.write(frame) != nil {
			return
		}
		select {
		case <-ctx.Done():
			return
		case <-stop:
			return
		case <-ticker.C:
		}
	}
}

// samples waits until every ping from start on is answered or
// RoundTripTimeout passed since the last was sent, and returns their round
// trips in the order sent, a timeout as a negative duration.
func (m *roundTripMeter) samples(ctx context.Context, start int) []time.Duration {
	for {
		m.mu.Lock()
		end := m.next
		isAll := true
		for index := start; index < end; index++ {
			if m.answered[index] == 0 {
				isAll = false
				break
			}
		}
		var lastSent time.Time
		if end > start {
			lastSent = m.sentAt[end-1]
		}
		m.mu.Unlock()
		if isAll || end == start || time.Since(lastSent) >= session.RoundTripTimeout || ctx.Err() != nil {
			break
		}
		select {
		case <-ctx.Done():
		case <-time.After(session.ProbeRoundTripInterval):
		}
	}
	m.mu.Lock()
	defer m.mu.Unlock()
	taken := make([]time.Duration, 0, m.next-start)
	for index := start; index < m.next; index++ {
		rtt := m.answered[index]
		if rtt == 0 || rtt > session.RoundTripTimeout {
			rtt = -1
		}
		taken = append(taken, rtt)
	}
	return taken
}

// roundTripFigures are one step's round trips, in milliseconds, a figure
// past RoundTripTimeout nil.
type roundTripFigures struct {
	p50, p95, p99 *float64
	jitter        *float64
	timeoutPct    float64
	isAllTimedOut bool
}

// figuresOf computes the nearest-rank percentiles with a timeout ranked
// past every round trip, the mean difference of successive pairs that both
// came back, and the share that timed out.
func figuresOf(samples []time.Duration) roundTripFigures {
	figures := roundTripFigures{}
	if len(samples) == 0 {
		return figures
	}
	sorted := make([]float64, len(samples))
	timeouts := 0
	for index, rtt := range samples {
		if rtt < 0 {
			sorted[index] = math.Inf(1)
			timeouts++
			continue
		}
		sorted[index] = float64(rtt) / float64(time.Millisecond)
	}
	sort.Float64s(sorted)
	figures.p50 = nearestRank(sorted, 50)
	figures.p95 = nearestRank(sorted, 95)
	figures.p99 = nearestRank(sorted, 99)
	figures.timeoutPct = roundTo(float64(timeouts)*100/float64(len(samples)), 2)
	figures.isAllTimedOut = timeouts == len(samples)
	differences, pairs := 0.0, 0
	for index := 1; index < len(samples); index++ {
		if samples[index] < 0 || samples[index-1] < 0 {
			continue
		}
		differences += math.Abs(float64(samples[index]-samples[index-1])) / float64(time.Millisecond)
		pairs++
	}
	if pairs > 0 {
		jitter := roundTo(differences/float64(pairs), 1)
		figures.jitter = &jitter
	}
	return figures
}

// nearestRank is the p-th percentile of sorted by nearest rank, nil when it
// falls on a timeout.
func nearestRank(sorted []float64, p float64) *float64 {
	rank := int(math.Ceil(p / 100 * float64(len(sorted))))
	rank = min(max(rank, 1), len(sorted))
	value := sorted[rank-1]
	if math.IsInf(value, 1) {
		return nil
	}
	value = roundTo(value, 1)
	return &value
}

// roundTo rounds value to digits after the point.
func roundTo(value float64, digits int) float64 {
	scale := math.Pow(10, float64(digits))
	return math.Round(value*scale) / scale
}
