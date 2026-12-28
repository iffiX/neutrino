package engine

import (
	"bufio"
	"encoding/json"
	"io"
	"log"
	"net"
	"os"
	"syscall"
	"testing"
	"time"
)

// fakeApp is the app's end: it writes lines with descriptors beside them and
// reads the engine's lines with theirs.
type fakeApp struct {
	conn *net.UnixConn
}

func dialEngine(t *testing.T) (*ControlChannel, *fakeApp) {
	t.Helper()
	// A socket's path holds at most 107 bytes, so the test names it
	// relative to a directory of its own.
	t.Chdir(t.TempDir())
	path := "engine.sock"
	readyReader, readyWriter := io.Pipe()
	accepted := make(chan *ControlChannel, 1)
	go func() {
		channel, err := AcceptApp(path, readyWriter)
		if err != nil {
			readyWriter.CloseWithError(err)
		}
		accepted <- channel
	}()
	line, err := bufio.NewReader(readyReader).ReadString('\n')
	if err != nil || line != EngineReadyLine+"\n" {
		t.Fatalf("ready line %q, %v", line, err)
	}
	conn, err := net.DialUnix("unix", nil, &net.UnixAddr{Name: path, Net: "unix"})
	if err != nil {
		t.Fatalf("dial: %v", err)
	}
	t.Cleanup(func() { conn.Close() })
	channel := <-accepted
	t.Cleanup(func() { channel.Close() })
	return channel, &fakeApp{conn: conn}
}

func (a *fakeApp) send(t *testing.T, message ControlMessage, fd int) {
	t.Helper()
	line, _ := json.Marshal(message)
	var rights []byte
	if fd >= 0 {
		rights = syscall.UnixRights(fd)
	}
	if _, _, err := a.conn.WriteMsgUnix(append(line, '\n'), rights, nil); err != nil {
		t.Fatalf("send: %v", err)
	}
}

func (a *fakeApp) receive(t *testing.T) (ControlMessage, []int) {
	t.Helper()
	buffer := make([]byte, ControlLineLimit)
	ancillary := make([]byte, syscall.CmsgSpace(4*ControlDescriptorLimit))
	a.conn.SetReadDeadline(time.Now().Add(5 * time.Second))
	n, oobn, _, _, err := a.conn.ReadMsgUnix(buffer, ancillary)
	if err != nil {
		t.Fatalf("receive: %v", err)
	}
	var message ControlMessage
	if err := json.Unmarshal(buffer[:n-1], &message); err != nil {
		t.Fatalf("a line that is not JSON: %q", buffer[:n])
	}
	return message, parseRights(ancillary[:oobn])
}

func pipeEnds(t *testing.T) (*os.File, *os.File) {
	t.Helper()
	reader, writer, err := os.Pipe()
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { reader.Close(); writer.Close() })
	return reader, writer
}

func TestStartCarriesTheMaterial(t *testing.T) {
	channel, app := dialEngine(t)
	app.send(t, ControlMessage{Kind: KindStart, Overlay: json.RawMessage(`{"provider":"tailscale"}`), Hostname: "phone"}, -1)
	start, err := channel.AwaitStart()
	if err != nil {
		t.Fatal(err)
	}
	if start.Hostname != "phone" || string(start.Overlay) != `{"provider":"tailscale"}` {
		t.Fatalf("start %+v", start)
	}
}

func TestRequestTunTakesTheDescriptor(t *testing.T) {
	channel, app := dialEngine(t)
	reader, writer := pipeEnds(t)
	got := make(chan int, 1)
	go func() {
		fd, err := channel.RequestTun(ControlMessage{Addresses: []string{"100.64.0.2/32"}, MTU: 1280})
		if err != nil {
			t.Errorf("request: %v", err)
		}
		got <- fd
	}()
	request, _ := app.receive(t)
	if request.Kind != KindTunRequest || request.Addresses[0] != "100.64.0.2/32" || request.MTU != 1280 {
		t.Fatalf("request %+v", request)
	}
	app.send(t, ControlMessage{Kind: KindTun, IsOK: true}, int(writer.Fd()))
	fd := <-got
	if _, err := syscall.Write(fd, []byte("x")); err != nil {
		t.Fatalf("the descriptor is not the app's: %v", err)
	}
	syscall.Close(fd)
	buffer := make([]byte, 1)
	if n, _ := reader.Read(buffer); n != 1 || buffer[0] != 'x' {
		t.Fatal("the byte did not cross")
	}
}

func TestRequestTunRefused(t *testing.T) {
	channel, app := dialEngine(t)
	got := make(chan error, 1)
	go func() {
		_, err := channel.RequestTun(ControlMessage{})
		got <- err
	}()
	app.receive(t)
	app.send(t, ControlMessage{Kind: KindTun}, -1)
	if err := <-got; err != ErrTunRefused {
		t.Fatalf("err %v", err)
	}
}

func TestProtectHandsTheSocketOver(t *testing.T) {
	channel, app := dialEngine(t)
	_, writer := pipeEnds(t)
	got := make(chan error, 1)
	go func() { got <- channel.Protect(int(writer.Fd())) }()
	request, fds := app.receive(t)
	if request.Kind != KindProtect || len(fds) != 1 {
		t.Fatalf("request %+v with %d descriptors", request, len(fds))
	}
	syscall.Close(fds[0])
	app.send(t, ControlMessage{Kind: KindProtected, IsOK: true}, -1)
	if err := <-got; err != nil {
		t.Fatal(err)
	}
}

func TestInterfacesAreAsked(t *testing.T) {
	channel, app := dialEngine(t)
	got := make(chan string, 1)
	go func() {
		text, _ := channel.Interfaces()
		got <- text
	}()
	request, _ := app.receive(t)
	if request.Kind != KindInterfaces {
		t.Fatalf("request %+v", request)
	}
	app.send(t, ControlMessage{Kind: KindInterfaces, Text: "wlan0 3 1500"}, -1)
	if text := <-got; text != "wlan0 3 1500" {
		t.Fatalf("text %q", text)
	}
}

func TestHostDNSKeepsTheNewest(t *testing.T) {
	channel, app := dialEngine(t)
	app.send(t, ControlMessage{Kind: KindHostDNS, HostDNS: []string{"10.0.0.1"}}, -1)
	app.send(t, ControlMessage{Kind: KindHostDNS, HostDNS: []string{"10.0.0.2"}}, -1)
	app.send(t, ControlMessage{Kind: KindStop}, -1)
	<-channel.Stopped()
	if servers := <-channel.HostDNS(); servers[0] != "10.0.0.2" {
		t.Fatalf("servers %v", servers)
	}
}

func TestRenewalsCountOnceUntilTaken(t *testing.T) {
	channel, app := dialEngine(t)
	app.send(t, ControlMessage{Kind: KindRenew}, -1)
	app.send(t, ControlMessage{Kind: KindRenew}, -1)
	app.send(t, ControlMessage{Kind: KindStop}, -1)
	<-channel.Stopped()
	<-channel.Renewals()
	select {
	case <-channel.Renewals():
		t.Fatal("two asks before a take counted twice")
	default:
	}
}

func TestEndReportsTheRefusal(t *testing.T) {
	channel, app := dialEngine(t)
	channel.End(CodeKeyNeeded, "")
	<-channel.Ended()
	message, _ := app.receive(t)
	if message.Kind != KindFailed || message.Code != CodeKeyNeeded {
		t.Fatalf("message %+v", message)
	}
}

func TestDoneWhenTheAppGoes(t *testing.T) {
	channel, app := dialEngine(t)
	app.conn.Close()
	select {
	case <-channel.Done():
	case <-time.After(5 * time.Second):
		t.Fatal("the channel did not end")
	}
	if _, err := channel.AwaitStart(); err != ErrChannelClosed {
		t.Fatalf("err %v", err)
	}
}

// unixPair is the two ends of a unix stream socket pair.
func unixPair(t *testing.T) (*net.UnixConn, *net.UnixConn) {
	t.Helper()
	fds, err := syscall.Socketpair(syscall.AF_UNIX, syscall.SOCK_STREAM, 0)
	if err != nil {
		t.Fatal(err)
	}
	ends := make([]*net.UnixConn, 2)
	for i, fd := range fds {
		file := os.NewFile(uintptr(fd), "control")
		conn, err := net.FileConn(file)
		file.Close()
		if err != nil {
			t.Fatal(err)
		}
		ends[i] = conn.(*net.UnixConn)
	}
	return ends[0], ends[1]
}

// FuzzControlChannelRead writes any bytes as the app's lines and checks that
// the engine's reading ends when the app goes.
func FuzzControlChannelRead(f *testing.F) {
	f.Add([]byte(`{"kind":"start","hostname":"phone","sdk_int":35}` + "\n" + `{"kind":"tun","is_ok":true}` + "\n"))
	f.Add([]byte(`{"kind":"host_dns","host_dns":["192.0.2.1"]}` + "\n" + `{"kind":"stop"}` + "\nnot json\n"))
	f.Add([]byte(`{"kind":"renew"}{"kind":"renew"}`))
	log.SetOutput(io.Discard)
	defer log.SetOutput(os.Stderr)
	f.Fuzz(func(t *testing.T, data []byte) {
		app, engine := unixPair(t)
		channel := NewControlChannel(engine)
		defer channel.Close()
		_, _ = app.Write(data)
		app.Close()
		select {
		case <-channel.Done():
		case <-time.After(5 * time.Second):
			t.Fatal("the channel still reads after the app went")
		}
	})
}
