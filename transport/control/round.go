package control

import (
	"context"
	"time"

	"github.com/iffiX/neutrino/transport/knock"
	"github.com/iffiX/neutrino/transport/session"
)

// candidate is one address of a round with its path.
type candidate struct {
	Address string `json:"address"`
	Path    string `json:"path"`
}

// candidateResult is what one candidate did in a round.
type candidateResult struct {
	Address string `json:"address"`
	Path    string `json:"path"`
	// Result is won, closed, refused or no_answer.
	Result string `json:"result"`
	// HandshakeMs is null unless the handshake completed.
	HandshakeMs *int64 `json:"handshake_ms"`
}

// roundResult is what a round ends with: a session, or the refusal that
// names why there is none, with the handshake's time where one completed,
// and the best result of a round no candidate's handshake completed in.
type roundResult struct {
	session       *PeerSession
	refusal       *session.Refusal
	handshakeTime time.Duration
	isHandshaken  bool
	failure       string
}

// dialOutcome is one candidate's dial in a round.
type dialOutcome struct {
	index         int
	session       *PeerSession
	refusal       *session.Refusal
	err           error
	handshakeTime time.Duration
	isHandshaken  bool
}

// dialAtOnce is a round of an agent or a client: every candidate at once,
// each within DialTimeout from the round's start, an address refusing the
// connection dialled again every RedialInterval. The first handshake that
// completes wins and every other connection is closed before any hello. At a
// join, an answer under neither psk before the winner ends the round with
// hub_untrusted.
//
// With onPaths nil the other dials are cut at the round's outcome. With
// onPaths set, a client's round, the other dials run on until their
// handshake completes or their DialTimeout ends, and onPaths receives every
// candidate's result once all of them ended; the round's outcome returns
// before that.
func dialAtOnce(ctx context.Context, candidates []candidate, settings dialSettings, onPaths func([]candidateResult)) roundResult {
	ctx, cancel := context.WithTimeout(ctx, session.DialTimeout)
	results := make(chan dialOutcome, len(candidates))
	started := make([]int, 0, len(candidates))
	for index, c := range candidates {
		if _, err := session.ParseAddress(c.Address); err != nil {
			continue
		}
		started = append(started, index)
		go func(index int, c candidate) {
			for {
				dialed := connectSession(ctx, c.Address, c.Path, settings)
				if dialed.err != nil && isRefusedConnection(dialed.err) && ctx.Err() == nil {
					select {
					case <-ctx.Done():
					case <-time.After(session.RedialInterval):
						continue
					}
				}
				results <- dialOutcome{
					index: index, session: dialed.session, refusal: dialed.refusal, err: dialed.err,
					handshakeTime: dialed.handshakeTime, isHandshaken: dialed.isHandshaken,
				}
				return
			}
		}(index, c)
	}
	collected := make([]candidateResult, len(candidates))
	for index, c := range candidates {
		collected[index] = candidateResult{Address: c.Address, Path: c.Path, Result: ResultNoAnswer}
	}
	var lastErr error
	isUntrustedSeen := false
	var winner *PeerSession
	var refusal *session.Refusal
	var decidedBy dialOutcome
	isDecided := false
	finish := func(remaining int) {
		for i := 0; i < remaining; i++ {
			outcome := <-results
			collected[outcome.index] = resultOf(candidates[outcome.index], outcome, false)
			if outcome.session != nil {
				outcome.session.Close()
			}
		}
		cancel()
		if onPaths != nil {
			onPaths(collected)
		}
	}
	for i := 0; i < len(started); i++ {
		outcome := <-results
		collected[outcome.index] = resultOf(candidates[outcome.index], outcome, outcome.session != nil && !isDecided)
		switch {
		case outcome.session != nil:
			if !isDecided {
				winner = outcome.session
				decidedBy = outcome
				isDecided = true
			} else {
				outcome.session.Close()
			}
		case outcome.refusal != nil:
			if !isDecided {
				refusal = outcome.refusal
				decidedBy = outcome
				isDecided = true
			}
		case isUntrusted(outcome.err):
			isUntrustedSeen = true
			if settings.isJoin && !isDecided {
				refusal = session.NewRefusal(session.CodeHubUntrusted, nil)
				isDecided = true
			}
		default:
			lastErr = outcome.err
		}
		if !isDecided {
			continue
		}
		remaining := len(started) - i - 1
		if onPaths == nil || remaining == 0 {
			cancel()
			finish(remaining)
		} else {
			go finish(remaining)
		}
		break
	}
	failure := ResultNoAnswer
	if !isDecided {
		for _, result := range collected {
			if result.Result == ResultRefused {
				failure = ResultRefused
			}
		}
		finish(0)
	}
	decided := roundResult{handshakeTime: decidedBy.handshakeTime, isHandshaken: decidedBy.isHandshaken, failure: failure}
	switch {
	case winner != nil:
		decided.session = winner
	case refusal != nil:
		decided.refusal = refusal
	case isUntrustedSeen:
		decided.refusal = session.NewRefusal(session.CodeHubUntrusted, nil)
	default:
		decided.refusal = hubUnreachable(lastErr)
	}
	return decided
}

// resultOf words one dial's outcome: the round's winner, a handshake that
// completed and was closed, a host that refused the connection, or none.
func resultOf(c candidate, outcome dialOutcome, isWinner bool) candidateResult {
	result := candidateResult{Address: c.Address, Path: c.Path, Result: ResultNoAnswer}
	switch {
	case isWinner:
		result.Result = ResultWon
	case outcome.isHandshaken:
		result.Result = ResultClosed
	case outcome.err != nil && isRefusedConnection(outcome.err):
		result.Result = ResultRefused
	}
	if outcome.isHandshaken {
		milliseconds := outcome.handshakeTime.Milliseconds()
		result.HandshakeMs = &milliseconds
	}
	return result
}

// withPrevious is the settings of a client's dial again at the previous
// number, and true, when a hub of 4 refused the last one protocol_too_new.
func withPrevious(refusal *session.Refusal, settings dialSettings) (dialSettings, bool) {
	if refusal == nil || refusal.Code != session.CodeProtocolTooNew || settings.protocol <= knock.ProtocolPrevious {
		return settings, false
	}
	if hub, _ := refusal.Params["hub"].(float64); int(hub) != knock.ProtocolPrevious {
		return settings, false
	}
	settings.protocol = knock.ProtocolPrevious
	return settings, true
}

// candidatesOf is an agent's addresses as candidates with no path.
func candidatesOf(addresses []string) []candidate {
	candidates := make([]candidate, 0, len(addresses))
	for _, address := range addresses {
		candidates = append(candidates, candidate{Address: address})
	}
	return candidates
}

// isFinal reports whether a refusal ends the dialling until the next dial
// command.
func isFinal(refusal *session.Refusal) bool {
	return refusal.Code == session.CodeReplaced || refusal.Code == session.CodeBindingUnknown
}

// waitAfterRefusal is the wait before dialling again after the hub refused:
// RedialBackoffMax, or retry_after_s when the refusal names one.
func waitAfterRefusal(refusal *session.Refusal) time.Duration {
	if seconds, ok := refusal.Params["retry_after_s"].(float64); ok && seconds > 0 {
		return time.Duration(seconds * float64(time.Second))
	}
	return session.RedialBackoffMax
}
