package engine

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"log"
	"net"
	"os"
	"sync"
	"syscall"
	"time"
)

// ControlChannel is the engine's end of the unix socket the app connects to.
type ControlChannel struct {
	conn       *net.UnixConn
	writeMu    sync.Mutex
	protectMu  sync.Mutex
	tunMu      sync.Mutex
	interfaceM sync.Mutex

	starts     chan ControlMessage
	protected  chan bool
	tuns       chan int
	interfaces chan string
	hostDNS    chan []string
	renewals   chan struct{}
	stopped    chan struct{}
	ended      chan struct{}
	done       chan struct{}
	stopOnce   sync.Once
	endOnce    sync.Once
}

// AcceptApp listens on path, writes EngineReadyLine to ready once it
// listens, and returns the channel of the first connection from the
// engine's own user id, which is the app's.
func AcceptApp(path string, ready io.Writer) (*ControlChannel, error) {
	_ = os.Remove(path)
	listener, err := net.ListenUnix("unix", &net.UnixAddr{Name: path, Net: "unix"})
	if err != nil {
		return nil, fmt.Errorf("listen on %s: %w", path, err)
	}
	defer listener.Close()
	defer os.Remove(path)
	if _, err := fmt.Fprintln(ready, EngineReadyLine); err != nil {
		return nil, err
	}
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
		return NewControlChannel(conn), nil
	}
}

// NewControlChannel starts reading conn.
func NewControlChannel(conn *net.UnixConn) *ControlChannel {
	channel := &ControlChannel{
		conn:       conn,
		starts:     make(chan ControlMessage, 1),
		protected:  make(chan bool, 1),
		tuns:       make(chan int, 1),
		interfaces: make(chan string, 1),
		hostDNS:    make(chan []string, 1),
		renewals:   make(chan struct{}, 1),
		stopped:    make(chan struct{}),
		ended:      make(chan struct{}),
		done:       make(chan struct{}),
	}
	go channel.read()
	return channel
}

func checkPeer(conn *net.UnixConn) error {
	raw, err := conn.SyscallConn()
	if err != nil {
		return err
	}
	var credentials *syscall.Ucred
	var credentialsErr error
	if err := raw.Control(func(fd uintptr) {
		credentials, credentialsErr = syscall.GetsockoptUcred(int(fd), syscall.SOL_SOCKET, syscall.SO_PEERCRED)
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

// Send writes one message, with a descriptor beside it when fd is not -1.
func (c *ControlChannel) Send(message ControlMessage, fd int) error {
	line, err := json.Marshal(message)
	if err != nil {
		return err
	}
	line = append(line, '\n')
	var rights []byte
	if fd >= 0 {
		rights = syscall.UnixRights(fd)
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
	case <-time.After(ControlAnswerTimeout):
		return ErrTimeout
	}
}

// RequestTun asks the app to build the TUN device of shape's addresses,
// routes, resolvers and MTU, and returns its descriptor, which the engine
// owns from then on.
func (c *ControlChannel) RequestTun(shape ControlMessage) (int, error) {
	c.tunMu.Lock()
	defer c.tunMu.Unlock()
	shape.Kind = KindTunRequest
	if err := c.Send(shape, -1); err != nil {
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

// Interfaces asks the app for the phone's interfaces, which Android does
// not let the engine read itself.
func (c *ControlChannel) Interfaces() (string, error) {
	c.interfaceM.Lock()
	defer c.interfaceM.Unlock()
	if err := c.Send(ControlMessage{Kind: KindInterfaces}, -1); err != nil {
		return "", err
	}
	select {
	case text := <-c.interfaces:
		return text, nil
	case <-c.done:
		return "", ErrChannelClosed
	case <-time.After(ControlAnswerTimeout):
		return "", ErrTimeout
	}
}

// Status reports the engine's phase, this phone's address with its prefix
// length, and the other members.
func (c *ControlChannel) Status(phase, address string, peers []string) {
	message := ControlMessage{Kind: KindStatus, Phase: phase, Address: address, Peers: peers}
	if err := c.Send(message, -1); err != nil {
		log.Printf("control: %v", err)
	}
}

// End reports the refusal the engine stops on and ends the program's wait.
func (c *ControlChannel) End(code, detail string) {
	c.endOnce.Do(func() {
		if err := c.Send(ControlMessage{Kind: KindFailed, Code: code, Detail: detail}, -1); err != nil {
			log.Printf("control: %v", err)
		}
		close(c.ended)
	})
}

// HostDNS carries each new set of the phone's own resolvers.
func (c *ControlChannel) HostDNS() <-chan []string { return c.hostDNS }

// Renewals receives one value each time the app asks for the TUN device
// again; asks made before the last one was taken count once.
func (c *ControlChannel) Renewals() <-chan struct{} { return c.renewals }

// Stopped is closed when the app asks the engine to stop.
func (c *ControlChannel) Stopped() <-chan struct{} { return c.stopped }

// Ended is closed when the engine reported the refusal it stops on.
func (c *ControlChannel) Ended() <-chan struct{} { return c.ended }

// Done is closed when the app's end of the channel is gone.
func (c *ControlChannel) Done() <-chan struct{} { return c.done }

// Close closes the socket.
func (c *ControlChannel) Close() error { return c.conn.Close() }

func (c *ControlChannel) read() {
	defer close(c.done)
	var pending []byte
	var descriptors []int
	buffer := make([]byte, ControlLineLimit)
	ancillary := make([]byte, syscall.CmsgSpace(4*ControlDescriptorLimit))
	defer func() {
		for _, fd := range descriptors {
			syscall.Close(fd)
		}
	}()
	for {
		n, oobn, _, _, err := c.conn.ReadMsgUnix(buffer, ancillary)
		if oobn > 0 {
			descriptors = append(descriptors, parseRights(ancillary[:oobn])...)
		}
		if err != nil || n == 0 {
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
			log.Printf("control: %v", ErrLineTooLong)
			return
		}
	}
}

func (c *ControlChannel) dispatch(message ControlMessage, descriptors []int) []int {
	switch message.Kind {
	case KindStart:
		offer(c.starts, message)
	case KindProtected:
		offer(c.protected, message.IsOK)
	case KindInterfaces:
		offer(c.interfaces, message.Text)
	case KindHostDNS:
		select {
		case <-c.hostDNS:
		default:
		}
		offer(c.hostDNS, message.HostDNS)
	case KindTun:
		fd := -1
		if message.IsOK && len(descriptors) > 0 {
			fd, descriptors = descriptors[0], descriptors[1:]
		}
		if !offer(c.tuns, fd) && fd >= 0 {
			syscall.Close(fd)
		}
	case KindRenew:
		offer(c.renewals, struct{}{})
	case KindStop:
		c.stopOnce.Do(func() { close(c.stopped) })
	default:
		log.Printf("control: an unknown kind %q", message.Kind)
	}
	return descriptors
}

func offer[T any](channel chan T, value T) bool {
	select {
	case channel <- value:
		return true
	default:
		return false
	}
}

func parseRights(ancillary []byte) []int {
	messages, err := syscall.ParseSocketControlMessage(ancillary)
	if err != nil {
		return nil
	}
	var descriptors []int
	for _, message := range messages {
		rights, err := syscall.ParseUnixRights(&message)
		if err == nil {
			descriptors = append(descriptors, rights...)
		}
	}
	return descriptors
}
