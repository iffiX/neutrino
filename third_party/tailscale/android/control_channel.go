package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"log"
	"net"
	"os"
	"sync"
	"time"

	"golang.org/x/sys/unix"
)

// ControlMessage is one line of the control channel, in either direction.
type ControlMessage struct {
	Kind          string       `json:"kind"`
	Key           string       `json:"key,omitempty"`
	Hostname      string       `json:"hostname,omitempty"`
	HostDNS       []string     `json:"host_dns,omitempty"`
	IsOK          bool         `json:"is_ok,omitempty"`
	Addresses     []string     `json:"addresses,omitempty"`
	Routes        []string     `json:"routes,omitempty"`
	DNSServers    []string     `json:"dns_servers,omitempty"`
	SearchDomains []string     `json:"search_domains,omitempty"`
	MTU           int          `json:"mtu,omitempty"`
	State         string       `json:"state,omitempty"`
	Address       string       `json:"address,omitempty"`
	Peers         []PeerStatus `json:"peers,omitempty"`
	Detail        string       `json:"detail,omitempty"`
}

// PeerStatus is one other node of the tailnet as a status message names it.
type PeerStatus struct {
	Name     string `json:"name"`
	Address  string `json:"address"`
	IsOnline bool   `json:"is_online"`
}

// ControlChannel is the engine's end of the unix socket the app connects to:
// newline-separated JSON, with descriptors passed beside a line.
type ControlChannel struct {
	conn      *net.UnixConn
	writeMu   sync.Mutex
	protectMu sync.Mutex
	tunMu     sync.Mutex

	starts    chan ControlMessage
	protected chan bool
	tuns      chan int
	stopped   chan struct{}
	done      chan struct{}
	stopOnce  sync.Once
}

// AcceptApp listens on path and returns the channel of the first connection
// from the engine's own user id, which is the app's.
func AcceptApp(path string) (*ControlChannel, error) {
	_ = os.Remove(path)
	listener, err := net.ListenUnix("unix", &net.UnixAddr{Name: path, Net: "unix"})
	if err != nil {
		return nil, fmt.Errorf("listen on %s: %w", path, err)
	}
	defer listener.Close()
	defer os.Remove(path)
	fmt.Println(EngineReadyLine)
	for {
		conn, err := listener.AcceptUnix()
		if err != nil {
			return nil, fmt.Errorf("accept on %s: %w", path, err)
		}
		if err := checkPeer(conn); err != nil {
			log.Printf("control: %v", err)
			conn.Close()
			continue
		}
		return newControlChannel(conn), nil
	}
}

func checkPeer(conn *net.UnixConn) error {
	raw, err := conn.SyscallConn()
	if err != nil {
		return err
	}
	var credentials *unix.Ucred
	var credentialsErr error
	if err := raw.Control(func(fd uintptr) {
		credentials, credentialsErr = unix.GetsockoptUcred(int(fd), unix.SOL_SOCKET, unix.SO_PEERCRED)
	}); err != nil {
		return err
	}
	if credentialsErr != nil {
		return fmt.Errorf("read the peer's credentials: %w", credentialsErr)
	}
	if int(credentials.Uid) != os.Getuid() {
		return fmt.Errorf("%w: uid %d", ErrPeerNotApp, credentials.Uid)
	}
	return nil
}

func newControlChannel(conn *net.UnixConn) *ControlChannel {
	channel := &ControlChannel{
		conn:      conn,
		starts:    make(chan ControlMessage, 1),
		protected: make(chan bool, 1),
		tuns:      make(chan int, 1),
		stopped:   make(chan struct{}),
		done:      make(chan struct{}),
	}
	go channel.read()
	return channel
}

// Send writes one message, with a descriptor beside it when fd is not -1.
func (c *ControlChannel) Send(message ControlMessage, fd int) error {
	line, err := json.Marshal(message)
	if err != nil {
		return err
	}
	line = append(line, '\n')
	var rights []byte
	if fd >= 0 {
		rights = unix.UnixRights(fd)
	}
	c.writeMu.Lock()
	defer c.writeMu.Unlock()
	if _, _, err := c.conn.WriteMsgUnix(line, rights, nil); err != nil {
		return fmt.Errorf("send %s: %w", message.Kind, err)
	}
	return nil
}

// AwaitStart returns the app's start message.
func (c *ControlChannel) AwaitStart() (ControlMessage, error) {
	select {
	case message := <-c.starts:
		return message, nil
	case <-c.done:
		return ControlMessage{}, ErrChannelClosed
	case <-time.After(StartTimeout):
		return ControlMessage{}, ErrTimeout
	}
}

// Protect hands one socket to the app, which keeps it off the TUN device.
func (c *ControlChannel) Protect(fd int) error {
	c.protectMu.Lock()
	defer c.protectMu.Unlock()
	if err := c.Send(ControlMessage{Kind: KindProtect}, fd); err != nil {
		return err
	}
	select {
	case isOK := <-c.protected:
		if !isOK {
			return ErrProtectRefused
		}
		return nil
	case <-c.done:
		return ErrChannelClosed
	case <-time.After(ProtectTimeout):
		return ErrTimeout
	}
}

// RequestTun asks the app to build the TUN device and returns its descriptor.
func (c *ControlChannel) RequestTun(request ControlMessage) (int, error) {
	c.tunMu.Lock()
	defer c.tunMu.Unlock()
	request.Kind = KindTunRequest
	if err := c.Send(request, -1); err != nil {
		return -1, err
	}
	select {
	case fd := <-c.tuns:
		if fd < 0 {
			return -1, ErrTunRefused
		}
		return fd, nil
	case <-c.done:
		return -1, ErrChannelClosed
	case <-time.After(TunTimeout):
		return -1, ErrTimeout
	}
}

// Stopped is closed when the app asks the engine to stop.
func (c *ControlChannel) Stopped() <-chan struct{} { return c.stopped }

// Done is closed when the app's end of the channel is gone.
func (c *ControlChannel) Done() <-chan struct{} { return c.done }

// Close closes the socket.
func (c *ControlChannel) Close() error { return c.conn.Close() }

func (c *ControlChannel) read() {
	defer close(c.done)
	var pending []byte
	var descriptors []int
	buffer := make([]byte, ControlLineLimit)
	ancillary := make([]byte, unix.CmsgSpace(4*ControlDescriptorLimit))
	for {
		n, oobn, _, _, err := c.conn.ReadMsgUnix(buffer, ancillary)
		if oobn > 0 {
			descriptors = append(descriptors, parseRights(ancillary[:oobn])...)
		}
		if err != nil || n == 0 {
			for _, fd := range descriptors {
				unix.Close(fd)
			}
			return
		}
		pending = append(pending, buffer[:n]...)
		for {
			end := bytes.IndexByte(pending, '\n')
			if end < 0 {
				break
			}
			var message ControlMessage
			if err := json.Unmarshal(pending[:end], &message); err != nil {
				log.Printf("control: a line that is not JSON: %v", err)
			} else {
				descriptors = c.dispatch(message, descriptors)
			}
			pending = pending[end+1:]
		}
		if len(pending) > ControlLineLimit {
			log.Printf("control: a line over %d bytes", ControlLineLimit)
			return
		}
	}
}

func (c *ControlChannel) dispatch(message ControlMessage, descriptors []int) []int {
	switch message.Kind {
	case KindStart:
		select {
		case c.starts <- message:
		default:
		}
	case KindProtected:
		select {
		case c.protected <- message.IsOK:
		default:
		}
	case KindTun:
		fd := -1
		if message.IsOK {
			if len(descriptors) == 0 {
				log.Printf("control: %v", ErrNoDescriptor)
			} else {
				fd, descriptors = descriptors[0], descriptors[1:]
			}
		}
		select {
		case c.tuns <- fd:
		default:
			if fd >= 0 {
				unix.Close(fd)
			}
		}
	case KindStop:
		c.stopOnce.Do(func() { close(c.stopped) })
	default:
		log.Printf("control: an unknown kind %q", message.Kind)
	}
	return descriptors
}

func parseRights(ancillary []byte) []int {
	messages, err := unix.ParseSocketControlMessage(ancillary)
	if err != nil {
		return nil
	}
	var descriptors []int
	for _, message := range messages {
		rights, err := unix.ParseUnixRights(&message)
		if err == nil {
			descriptors = append(descriptors, rights...)
		}
	}
	return descriptors
}
