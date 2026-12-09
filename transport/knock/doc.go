// Package knock is the first message a peer sends on the agent port and
// everything the hub judges before it spends a Diffie-Hellman on it: the
// knock's layout, mac1 under the hub's static public key, mac2 under a
// cookie, the cookie reply the hub writes under load, the replay window per
// static key, the dialer's knock time that never goes back, the counts of
// unadmitted connections and handshakes in flight with their limits, the
// door's random draws, and the padding of the handshake's two messages.
package knock
