// Package forward serves a local forward, a direct-tcpip channel: it dials
// the requested destination, a port on the machine or any host the machine
// reaches, and relays bytes both ways until both sides end.
package forward
