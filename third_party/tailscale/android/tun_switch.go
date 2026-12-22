package main

import (
	"os"
	"sync"

	"github.com/tailscale/wireguard-go/tun"
)

// TunSwitch is the one TUN device the engine is built on, carried over the
// device the app hands it each time the routes change: Android builds a new
// descriptor for every new set. Reads wait while there is none, and writes
// are dropped.
type TunSwitch struct {
	events chan tun.Event

	// lifeMu orders Swap, Shutdown and Close; reads and writes never take it.
	lifeMu sync.Mutex

	mu       sync.Mutex
	current  *tunSlot
	changed  chan struct{}
	isClosed bool
}

// tunSlot is one device the app handed, with the calls in progress on it.
type tunSlot struct {
	device tun.Device
	stop   chan struct{}
	users  sync.WaitGroup
}

// NewTunSwitch returns a switch with no device yet.
func NewTunSwitch() *TunSwitch {
	return &TunSwitch{events: make(chan tun.Event), changed: make(chan struct{})}
}

// Swap makes device the current one and closes the one before it.
func (s *TunSwitch) Swap(device tun.Device) {
	s.lifeMu.Lock()
	defer s.lifeMu.Unlock()
	s.mu.Lock()
	if s.isClosed {
		s.mu.Unlock()
		device.Close()
		return
	}
	previous := s.current
	slot := &tunSlot{device: device, stop: make(chan struct{})}
	slot.users.Add(1)
	go s.forwardEvents(slot)
	s.current = slot
	s.announceLocked()
	s.mu.Unlock()
	previous.shutdown()
}

// Shutdown closes the current device and leaves the switch without one.
func (s *TunSwitch) Shutdown() {
	s.lifeMu.Lock()
	defer s.lifeMu.Unlock()
	s.mu.Lock()
	previous := s.current
	s.current = nil
	s.announceLocked()
	s.mu.Unlock()
	previous.shutdown()
}

// File is not available: the descriptor changes under the switch.
func (s *TunSwitch) File() *os.File { return nil }

// Read reads from the current device, waiting for one when there is none.
func (s *TunSwitch) Read(slab []byte, packets []tun.ReadPacket) (int, error) {
	for {
		slot, changed, isClosed := s.acquire()
		if isClosed {
			return 0, os.ErrClosed
		}
		if slot == nil {
			<-changed
			continue
		}
		n, err := slot.device.Read(slab, packets)
		slot.users.Done()
		if err != nil && slot.isStopped() {
			continue
		}
		return n, err
	}
}

// Write writes to the current device, and drops the packets when there is none.
func (s *TunSwitch) Write(packets [][]byte, offset int) (int, error) {
	for {
		slot, _, isClosed := s.acquire()
		if isClosed {
			return 0, os.ErrClosed
		}
		if slot == nil {
			return 0, nil
		}
		n, err := slot.device.Write(packets, offset)
		slot.users.Done()
		if err != nil && slot.isStopped() {
			if n == 0 {
				continue
			}
			return n, nil
		}
		return n, err
	}
}

// MTU is the device's MTU, or TunMTU while there is none.
func (s *TunSwitch) MTU() (int, error) {
	slot, _, isClosed := s.acquire()
	if isClosed {
		return 0, os.ErrClosed
	}
	if slot == nil {
		return TunMTU, nil
	}
	defer slot.users.Done()
	return slot.device.MTU()
}

// Name is the device's name, empty while there is none.
func (s *TunSwitch) Name() (string, error) {
	slot, _, isClosed := s.acquire()
	if isClosed {
		return "", os.ErrClosed
	}
	if slot == nil {
		return "", nil
	}
	defer slot.users.Done()
	return slot.device.Name()
}

// Events carries the events of every device in turn.
func (s *TunSwitch) Events() <-chan tun.Event { return s.events }

// BatchSize is one: Android refuses the calls batching needs.
func (s *TunSwitch) BatchSize() int { return 1 }

// Close closes the current device and the switch.
func (s *TunSwitch) Close() error {
	s.lifeMu.Lock()
	defer s.lifeMu.Unlock()
	s.mu.Lock()
	if s.isClosed {
		s.mu.Unlock()
		return nil
	}
	s.isClosed = true
	previous := s.current
	s.current = nil
	s.announceLocked()
	s.mu.Unlock()
	err := previous.shutdown()
	close(s.events)
	return err
}

func (s *TunSwitch) acquire() (*tunSlot, <-chan struct{}, bool) {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.isClosed {
		return nil, nil, true
	}
	if s.current != nil {
		s.current.users.Add(1)
	}
	return s.current, s.changed, false
}

func (s *TunSwitch) announceLocked() {
	close(s.changed)
	s.changed = make(chan struct{})
}

func (s *TunSwitch) forwardEvents(slot *tunSlot) {
	defer slot.users.Done()
	events := slot.device.Events()
	for {
		select {
		case event, isOpen := <-events:
			if !isOpen {
				return
			}
			select {
			case s.events <- event:
			case <-slot.stop:
				return
			}
		case <-slot.stop:
			return
		}
	}
}

func (slot *tunSlot) isStopped() bool {
	select {
	case <-slot.stop:
		return true
	default:
		return false
	}
}

// shutdown closes the device and waits for the calls on it to return.
func (slot *tunSlot) shutdown() error {
	if slot == nil {
		return nil
	}
	close(slot.stop)
	err := slot.device.Close()
	slot.users.Wait()
	return err
}
