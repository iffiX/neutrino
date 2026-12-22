//go:build android

package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"log"
	"os"
	"path/filepath"
	"slices"
	"sync"
	"time"

	"github.com/iffiX/neutrino/client/android/engine"
	"github.com/netbirdio/netbird/client/android"
)

// NetbirdOverlay is what the engine reads of the hub's overlay object.
type NetbirdOverlay struct {
	SetupKey      string `json:"setup_key"`
	ManagementURL string `json:"management_url"`
}

// NetbirdEngine is NetBird's client: the peer registers once with the hub's
// setup key, then runs from its kept configuration until stopped. When the
// core says its routes or search domains changed, the TUN device is built
// again with the whole new set and handed back to the core.
type NetbirdEngine struct {
	channel *engine.ControlChannel
	client  *android.Client
	ended   chan struct{}

	mu        sync.Mutex
	isStopped bool
	isReady   bool
	hostDNS   []string
	shape     *engine.ControlMessage
	address   string
	reported  string
}

// StartNetbirdEngine registers the peer when its configuration is missing or
// was registered with another setup key, then runs NetBird.
func StartNetbirdEngine(channel *engine.ControlChannel, stateDir string, start engine.ControlMessage) (*NetbirdEngine, error) {
	var overlay NetbirdOverlay
	if err := json.Unmarshal(start.Overlay, &overlay); err != nil || overlay.SetupKey == "" {
		return nil, &engine.Refusal{Code: engine.CodeJoinFailed, Detail: "the overlay object names no setup key"}
	}
	running := &NetbirdEngine{channel: channel, ended: make(chan struct{}), hostDNS: start.HostDNS}
	running.client = android.NewClient(
		start.SDKInt,
		start.Hostname,
		start.Version,
		&tunAdapter{engine: running},
		interfaceDiscover{channel: channel},
		networkChanges{engine: running},
	)
	running.client.SetConnectionListener(connectionListener{engine: running})
	channel.Status(engine.PhaseJoining, "", nil)
	if err := register(stateDir, overlay, start.Hostname); err != nil {
		return nil, &engine.Refusal{Code: engine.CodeJoinFailed, Detail: err.Error()}
	}
	files := platformFiles{dir: stateDir}
	go running.run(files)
	go running.followApp()
	return running, nil
}

// register logs the peer in with the setup key and keeps the configuration,
// unless the kept configuration was registered with the same key.
func register(stateDir string, overlay NetbirdOverlay, hostname string) error {
	config := filepath.Join(stateDir, ConfigFileName)
	digestPath := filepath.Join(stateDir, KeyDigestName)
	sum := sha256.Sum256([]byte(overlay.SetupKey))
	digest := hex.EncodeToString(sum[:])
	kept, err := os.ReadFile(digestPath)
	if _, statErr := os.Stat(config); statErr == nil && err == nil && string(kept) == digest {
		return nil
	}
	management := overlay.ManagementURL
	if management == "" {
		management = DefaultManagementURL
	}
	auth, err := android.NewAuth(config, management)
	if err != nil {
		return err
	}
	done := make(chan error, 1)
	auth.LoginWithSetupKeyAndSaveConfig(loginListener{done: done}, overlay.SetupKey, hostname)
	if err := <-done; err != nil {
		return err
	}
	return os.WriteFile(digestPath, []byte(digest), StateDirFileMode)
}

func (e *NetbirdEngine) run(files platformFiles) {
	defer close(e.ended)
	err := e.client.RunWithoutLogin(files, dnsList(e.currentHostDNS()), dnsReady{engine: e}, android.NewEnvList())
	e.mu.Lock()
	isStopped := e.isStopped
	e.mu.Unlock()
	if isStopped {
		return
	}
	detail := "NetBird stopped"
	if err != nil {
		detail = err.Error()
	}
	e.channel.End(engine.CodeJoinFailed, detail)
}

// Close stops NetBird and waits for its run to return.
func (e *NetbirdEngine) Close() {
	e.mu.Lock()
	e.isStopped = true
	e.mu.Unlock()
	e.client.Stop()
	select {
	case <-e.ended:
	case <-time.After(StopTimeout):
		log.Printf("netbird: the run did not return in %s", StopTimeout)
	}
}

func (e *NetbirdEngine) currentHostDNS() []string {
	e.mu.Lock()
	defer e.mu.Unlock()
	return slices.Clone(e.hostDNS)
}

// followApp hands each new set of the phone's resolvers to the core once
// its resolver is ready, and builds the device again at each ask of the
// app's.
func (e *NetbirdEngine) followApp() {
	for {
		select {
		case <-e.ended:
			return
		case <-e.channel.Renewals():
			e.renew(true)
		case servers := <-e.channel.HostDNS():
			e.mu.Lock()
			e.hostDNS = servers
			isReady := e.isReady
			e.mu.Unlock()
			if !isReady {
				continue
			}
			if err := e.client.OnUpdatedHostDNS(dnsList(servers)); err != nil {
				log.Printf("netbird: the phone's resolvers: %v", err)
			}
		}
	}
}

// renew builds the TUN device again when the core's routes or search
// domains changed, or whatever changed when isForced.
func (e *NetbirdEngine) renew(isForced bool) {
	e.mu.Lock()
	shape := e.shape
	e.mu.Unlock()
	if shape == nil {
		return
	}
	settings, err := e.client.GetTunSettings()
	if err != nil {
		log.Printf("netbird: the routes could not be read: %v", err)
		return
	}
	routes, domains := parseList(settings.Routes), parseList(settings.SearchDomains)
	if !isForced && slices.Equal(routes, shape.Routes) && slices.Equal(domains, shape.SearchDomains) {
		return
	}
	renewed := *shape
	renewed.Routes, renewed.SearchDomains = routes, domains
	fd, err := e.channel.RequestTun(renewed)
	if err != nil {
		log.Printf("netbird: the rebuilt device: %v", err)
		return
	}
	if err := e.client.RenewTun(fd); err != nil {
		log.Printf("netbird: the core did not take the rebuilt device: %v", err)
		return
	}
	e.mu.Lock()
	e.shape = &renewed
	e.mu.Unlock()
	log.Printf("netbird: the device carries %v", routes)
}

// report sends the phase, the address and the peers, when they changed.
func (e *NetbirdEngine) report(phase string) {
	e.mu.Lock()
	address := e.address
	e.mu.Unlock()
	if phase != engine.PhaseOn {
		address = ""
	}
	var peers []string
	list := e.client.PeersList()
	for index := 0; index < list.Size(); index++ {
		if peer := list.Get(index); peer != nil && peer.IP != "" {
			peers = append(peers, peer.IP)
		}
	}
	slices.Sort(peers)
	text := phase + " " + address + " " + joined(peers)
	e.mu.Lock()
	if text == e.reported {
		e.mu.Unlock()
		return
	}
	e.reported = text
	e.mu.Unlock()
	e.channel.Status(phase, address, peers)
}

func joined(items []string) string {
	data, _ := json.Marshal(items)
	return string(data)
}

func dnsList(servers []string) *android.DNSList {
	list := &android.DNSList{}
	for _, server := range servers {
		if err := list.Add(server); err != nil {
			log.Printf("netbird: the resolver %s: %v", server, err)
		}
	}
	return list
}

// tunAdapter builds NetBird's TUN device through the app.
type tunAdapter struct {
	engine *NetbirdEngine
}

func (a *tunAdapter) ConfigureInterface(address string, addressV6 string, mtu int, dns string, searchDomains string, routes string) (int, error) {
	shape := engine.ControlMessage{
		Addresses:     []string{address},
		Routes:        parseList(routes),
		SearchDomains: parseList(searchDomains),
		MTU:           mtu,
	}
	if addressV6 != "" {
		shape.Addresses = append(shape.Addresses, addressV6)
	}
	if dns != "" {
		shape.DNSServers = []string{dns}
	}
	fd, err := a.engine.channel.RequestTun(shape)
	if err != nil {
		return -1, err
	}
	a.engine.mu.Lock()
	a.engine.shape = &shape
	a.engine.mu.Unlock()
	log.Printf("netbird: the device carries %v", shape.Routes)
	return fd, nil
}

func (a *tunAdapter) UpdateAddr(address string) error { return nil }

func (a *tunAdapter) ProtectSocket(fd int32) bool {
	if err := a.engine.channel.Protect(int(fd)); err != nil {
		log.Printf("protect %d: %v", fd, err)
		return false
	}
	return true
}

// interfaceDiscover reads the phone's interfaces through the app.
type interfaceDiscover struct {
	channel *engine.ControlChannel
}

func (d interfaceDiscover) IFaces() (string, error) { return d.channel.Interfaces() }

// networkChanges builds the device again when the core's routes change.
type networkChanges struct {
	engine *NetbirdEngine
}

func (c networkChanges) OnNetworkChanged(string) { go c.engine.renew(false) }
func (c networkChanges) SetInterfaceIP(string)   {}
func (c networkChanges) SetInterfaceIPv6(string) {}

// dnsReady marks the core's resolver ready for the phone's resolvers.
type dnsReady struct {
	engine *NetbirdEngine
}

func (r dnsReady) OnReady() {
	r.engine.mu.Lock()
	r.engine.isReady = true
	r.engine.mu.Unlock()
}

// connectionListener turns the core's connection events into status reports.
type connectionListener struct {
	engine *NetbirdEngine
}

func (l connectionListener) OnStateChanged(int) {}
func (l connectionListener) OnConnected()       { l.engine.report(engine.PhaseOn) }
func (l connectionListener) OnDisconnected()    { l.engine.report(engine.PhaseJoining) }
func (l connectionListener) OnConnecting()      { l.engine.report(engine.PhaseJoining) }
func (l connectionListener) OnDisconnecting()   {}
func (l connectionListener) OnAddressChanged(fqdn string, ip string) {
	l.engine.mu.Lock()
	l.engine.address = ip
	l.engine.mu.Unlock()
}
func (l connectionListener) OnPeersListChanged(int) { l.engine.report(engine.PhaseOn) }

// loginListener carries the setup key login's result.
type loginListener struct {
	done chan error
}

func (l loginListener) OnSuccess() { l.done <- nil }
func (l loginListener) OnError(err error) {
	if err == nil {
		err = ErrLoginFailed
	}
	l.done <- err
}

// platformFiles names NetBird's files under the state directory.
type platformFiles struct {
	dir string
}

func (f platformFiles) ConfigurationFilePath() string { return filepath.Join(f.dir, ConfigFileName) }
func (f platformFiles) StateFilePath() string         { return filepath.Join(f.dir, StateFileName) }
func (f platformFiles) CacheDir() string {
	dir := filepath.Join(f.dir, CacheDirName)
	os.MkdirAll(dir, 0o700)
	return dir
}
