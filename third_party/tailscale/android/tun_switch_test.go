package main

import (
	"os"
	"sync"
	"testing"
	"time"

	"github.com/tailscale/wireguard-go/tun"
)

// fakeDevice is a TUN device whose reads take packets from a channel and
// whose writes are kept.
type fakeDevice struct {
	packets chan []byte
	events  chan tun.Event
	closed  chan struct{}
	once    sync.Once

	mu      sync.Mutex
	written [][]byte
}

func newFakeDevice() *fakeDevice {
	return &fakeDevice{packets: make(chan []byte, 4), events: make(chan tun.Event), closed: make(chan struct{})}
}

func (d *fakeDevice) File() *os.File { return nil }

func (d *fakeDevice) Read(slab []byte, packets []tun.ReadPacket) (int, error) {
	select {
	case packet := <-d.packets:
		copy(slab, packet)
		packets[0] = tun.ReadPacket{Size: len(packet)}
		return 1, nil
	case <-d.closed:
		return 0, os.ErrClosed
	}
}

func (d *fakeDevice) Write(packets [][]byte, offset int) (int, error) {
	d.mu.Lock()
	defer d.mu.Unlock()
	for _, packet := range packets {
		d.written = append(d.written, packet[offset:])
	}
	return len(packets), nil
}

func (d *fakeDevice) MTU() (int, error)        { return 1500, nil }
func (d *fakeDevice) Name() (string, error)    { return "fake", nil }
func (d *fakeDevice) Events() <-chan tun.Event { return d.events }
func (d *fakeDevice) BatchSize() int           { return 1 }
func (d *fakeDevice) Close() error             { d.once.Do(func() { close(d.closed) }); return nil }
func (d *fakeDevice) isClosed() bool {
	select {
	case <-d.closed:
		return true
	default:
		return false
	}
}
func (d *fakeDevice) writtenCount() int { d.mu.Lock(); defer d.mu.Unlock(); return len(d.written) }

func TestWritesWithNoDeviceAreDropped(t *testing.T) {
	devices := NewTunSwitch()
	defer devices.Close()
	n, err := devices.Write([][]byte{{1}}, 0)
	if n != 0 || err != nil {
		t.Fatalf("n %d err %v", n, err)
	}
	if mtu, _ := devices.MTU(); mtu != TunMTU {
		t.Fatalf("mtu %d", mtu)
	}
}

func TestReadWaitsForTheFirstDevice(t *testing.T) {
	devices := NewTunSwitch()
	defer devices.Close()
	read := make(chan int, 1)
	go func() {
		slab := make([]byte, 64)
		packets := make([]tun.ReadPacket, 1)
		n, _ := devices.Read(slab, packets)
		read <- packets[0].Size * n
	}()
	device := newFakeDevice()
	devices.Swap(device)
	device.packets <- []byte{1, 2, 3}
	select {
	case size := <-read:
		if size != 3 {
			t.Fatalf("size %d", size)
		}
	case <-time.After(5 * time.Second):
		t.Fatal("the read did not reach the device")
	}
}

func TestSwapClosesThePreviousDeviceAndReadsGoOn(t *testing.T) {
	devices := NewTunSwitch()
	defer devices.Close()
	first, second := newFakeDevice(), newFakeDevice()
	devices.Swap(first)
	read := make(chan int, 1)
	go func() {
		slab := make([]byte, 64)
		packets := make([]tun.ReadPacket, 1)
		n, err := devices.Read(slab, packets)
		if err != nil {
			t.Errorf("read: %v", err)
		}
		read <- n
	}()
	time.Sleep(50 * time.Millisecond)
	devices.Swap(second)
	if !first.isClosed() {
		t.Fatal("the previous device stayed open")
	}
	second.packets <- []byte{9}
	select {
	case n := <-read:
		if n != 1 {
			t.Fatalf("n %d", n)
		}
	case <-time.After(5 * time.Second):
		t.Fatal("the read did not move to the new device")
	}
	devices.Write([][]byte{{7}}, 0)
	if second.writtenCount() != 1 || first.writtenCount() != 0 {
		t.Fatal("the write did not go to the current device")
	}
}

func TestCloseEndsReads(t *testing.T) {
	devices := NewTunSwitch()
	device := newFakeDevice()
	devices.Swap(device)
	devices.Close()
	if !device.isClosed() {
		t.Fatal("the device stayed open")
	}
	if _, err := devices.Read(make([]byte, 8), make([]tun.ReadPacket, 1)); err != os.ErrClosed {
		t.Fatalf("err %v", err)
	}
}
