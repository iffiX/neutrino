package session

import (
	"context"
	"crypto/tls"
	"errors"
	"io"
	"net"
	"sync"
	"time"

	"github.com/gorilla/websocket"
)

// cloudflareTLSConfig is the WebSocket's TLS configuration; nil trusts the
// system's roots.
var cloudflareTLSConfig *tls.Config

// cloudflareConn carries a byte stream as binary WebSocket messages, each
// Write one message.
type cloudflareConn struct {
	*websocket.Conn
	reader io.Reader

	// writeMu guards the write deadline the WebSocket keeps against a Write.
	writeMu sync.Mutex
}

// Read returns the bytes of the messages in order; the far end's close is
// io.EOF.
func (c *cloudflareConn) Read(p []byte) (int, error) {
	for {
		if c.reader == nil {
			_, reader, err := c.NextReader()
			if err != nil {
				return 0, cloudflareReadError(err)
			}
			c.reader = reader
		}
		n, err := c.reader.Read(p)
		if err == io.EOF {
			c.reader = nil
			if n > 0 {
				return n, nil
			}
			continue
		}
		return n, err
	}
}

// Write sends p as one binary message.
func (c *cloudflareConn) Write(p []byte) (int, error) {
	c.writeMu.Lock()
	defer c.writeMu.Unlock()
	if err := c.WriteMessage(websocket.BinaryMessage, p); err != nil {
		return 0, err
	}
	return len(p), nil
}

// SetDeadline sets the read and the write deadline.
func (c *cloudflareConn) SetDeadline(t time.Time) error {
	if err := c.SetReadDeadline(t); err != nil {
		return err
	}
	return c.SetWriteDeadline(t)
}

// SetWriteDeadline ends a Write in progress at t, and every later one.
func (c *cloudflareConn) SetWriteDeadline(t time.Time) error {
	if err := c.UnderlyingConn().SetWriteDeadline(t); err != nil {
		return err
	}
	c.writeMu.Lock()
	defer c.writeMu.Unlock()
	return c.Conn.SetWriteDeadline(t)
}

// cloudflareReadError is io.EOF for a close the far end sent, else err.
func cloudflareReadError(err error) error {
	var closeErr *websocket.CloseError
	if errors.As(err, &closeErr) {
		return io.EOF
	}
	return err
}

// dialCloudflare opens a WebSocket to wss://host, the edge of a Cloudflare
// tunnel whose origin is the hub's loopback listener, and returns it as a
// byte stream.
func dialCloudflare(ctx context.Context, host string) (net.Conn, error) {
	dialer := websocket.Dialer{
		HandshakeTimeout: DialTimeout,
		ReadBufferSize:   CloudflareBufferBytes,
		WriteBufferSize:  CloudflareBufferBytes,
		TLSClientConfig:  cloudflareTLSConfig,
	}
	conn, response, err := dialer.DialContext(ctx, CloudflareWebSocketScheme+host, nil)
	if response != nil && response.Body != nil {
		response.Body.Close()
	}
	if err != nil {
		return nil, err
	}
	return &cloudflareConn{Conn: conn}, nil
}

// dialTCP opens a TCP connection to host:port.
func dialTCP(ctx context.Context, hostPort string) (net.Conn, error) {
	var dialer net.Dialer
	return dialer.DialContext(ctx, "tcp", hostPort)
}
