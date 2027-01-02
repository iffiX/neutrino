package redis

import (
	"context"
	"time"
)

// Client has the commands the gateway sends. Each fails with ErrNotAvailable.
type Client struct {
	options *Options
}

// Conn is one connection of a client, with the client's commands.
type Conn struct {
	Client
}

// NewClient returns a client that never connects.
func NewClient(options *Options) *Client {
	return &Client{options: options}
}

// Options returns the settings the client was made with.
func (c *Client) Options() *Options { return c.options }

// WithTimeout returns the client itself.
func (c *Client) WithTimeout(time.Duration) *Client { return c }

// Conn returns a connection that is not open.
func (c *Client) Conn() *Conn { return &Conn{Client{options: c.options}} }

// Close returns nil.
func (*Client) Close() error { return nil }

// Process fails with ErrNotAvailable.
func (*Client) Process(context.Context, Cmder) error { return ErrNotAvailable }

// Subscribe returns a subscription that receives nothing.
func (*Client) Subscribe(context.Context, ...string) *PubSub { return &PubSub{} }

// Do is any command.
func (*Client) Do(context.Context, ...any) *Cmd[any] { return &Cmd[any]{} }

// Ping is the PING command.
func (*Client) Ping(context.Context) *Cmd[string] { return &Cmd[string]{} }

// Get is the GET command.
func (*Client) Get(context.Context, string) *Cmd[string] { return &Cmd[string]{} }

// MGet is the MGET command.
func (*Client) MGet(context.Context, ...string) *Cmd[[]any] { return &Cmd[[]any]{} }

// Del is the DEL command.
func (*Client) Del(context.Context, ...string) *Cmd[int64] { return &Cmd[int64]{} }

// IncrBy is the INCRBY command.
func (*Client) IncrBy(context.Context, string, int64) *Cmd[int64] { return &Cmd[int64]{} }

// Expire is the EXPIRE command.
func (*Client) Expire(context.Context, string, time.Duration) *Cmd[bool] { return &Cmd[bool]{} }

// TTL is the TTL command.
func (*Client) TTL(context.Context, string) *Cmd[time.Duration] { return &Cmd[time.Duration]{} }

// LPush is the LPUSH command.
func (*Client) LPush(context.Context, string, ...any) *Cmd[int64] { return &Cmd[int64]{} }

// RPush is the RPUSH command.
func (*Client) RPush(context.Context, string, ...any) *Cmd[int64] { return &Cmd[int64]{} }

// RPop is the RPOP command.
func (*Client) RPop(context.Context, string) *Cmd[string] { return &Cmd[string]{} }
