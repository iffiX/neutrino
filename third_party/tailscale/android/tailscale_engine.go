//go:build android

package main

import (
	"context"
	"encoding/json"
	"fmt"
	"log"
	"path/filepath"
	"slices"
	"strings"
	"sync"
	"time"

	"github.com/iffiX/neutrino/client/android/engine"
	_ "tailscale.com/feature/androidbin"
	_ "tailscale.com/feature/c2n"
	_ "tailscale.com/feature/condregister/portmapper"
	"tailscale.com/hostinfo"
	"tailscale.com/ipn"
	"tailscale.com/ipn/ipnauth"
	"tailscale.com/ipn/ipnlocal"
	"tailscale.com/ipn/store"
	"tailscale.com/net/netmon"
	"tailscale.com/net/netns"
	"tailscale.com/net/tsdial"
	"tailscale.com/tsd"
	"tailscale.com/types/logger"
	"tailscale.com/types/logid"
	"tailscale.com/wgengine"
	"tailscale.com/wgengine/netstack"
)

// TailscaleOverlay is what the engine reads of the hub's overlay object.
type TailscaleOverlay struct {
	Tailnet string `json:"tailnet"`
	AuthKey string `json:"auth_key"`
}

// TailscaleEngine is one running node: Tailscale's local backend over the
// userspace WireGuard engine, on the TUN device the app hands it.
type TailscaleEngine struct {
	channel *engine.ControlChannel
	backend *ipnlocal.LocalBackend
	devices *TunSwitch
	cancel  context.CancelFunc
	tailnet string

	mu       sync.Mutex
	isKeyed  bool
	reported string
}

// StartTailscaleEngine builds the node from the state in stateDir and starts
// it on the hub's tailnet. A state holding a node of another tailnet is
// logged out first; with no node of the hub's tailnet, the start message's
// key logs in, and with no key the engine stops on overlay_key_needed. A key
// Tailscale refuses stops it on overlay_key_refused.
func StartTailscaleEngine(channel *engine.ControlChannel, stateDir string, start engine.ControlMessage) (*TailscaleEngine, error) {
	var overlay TailscaleOverlay
	if err := json.Unmarshal(start.Overlay, &overlay); err != nil {
		return nil, &engine.Refusal{Code: engine.CodeJoinFailed, Detail: "the overlay object does not read"}
	}
	logf := logger.Logf(log.Printf)
	uploadNoLogs()
	hostinfo.SetPackage(HostinfoPackage)
	netns.SetAndroidProtectFunc(func(fd int) error {
		if err := channel.Protect(fd); err != nil {
			log.Printf("protect %d: %v", fd, err)
			return err
		}
		return nil
	})

	system := tsd.NewSystem()
	stateStore, err := store.New(logf, filepath.Join(stateDir, StateFileName))
	if err != nil {
		return nil, fmt.Errorf("open the state: %w", err)
	}
	system.Set(stateStore)
	monitor, err := netmon.New(system.Bus.Get(), logf)
	if err != nil {
		return nil, fmt.Errorf("watch the network: %w", err)
	}
	devices := NewTunSwitch()
	facade := NewVpnFacade(channel, devices, start.HostDNS)
	dialer := new(tsdial.Dialer)
	wireguard, err := wgengine.NewUserspaceEngine(logf, wgengine.Config{
		Tun:            devices,
		Router:         facade,
		DNS:            facade,
		ReconfigureVPN: facade.Flush,
		Dialer:         dialer,
		SetSubsystem:   system.Set,
		NetMon:         monitor,
		HealthTracker:  system.HealthTracker.Get(),
		Metrics:        system.UserMetricsRegistry(),
		EventBus:       system.Bus.Get(),
	})
	if err != nil {
		return nil, fmt.Errorf("build the engine: %w", err)
	}
	system.Set(wireguard)
	stack, err := netstack.Create(logf, system.Tun.Get(), wireguard, system.MagicSock.Get(), dialer, system.DNSManager.Get(), system.ProxyMapper())
	if err != nil {
		return nil, fmt.Errorf("build the netstack: %w", err)
	}
	system.Set(stack)
	stack.ProcessLocalIPs = false
	stack.ProcessSubnets = false
	if wrapper, ok := system.Tun.GetOK(); ok {
		wrapper.Start()
	}
	logID, err := logid.NewPrivateID()
	if err != nil {
		return nil, err
	}
	backend, err := ipnlocal.NewLocalBackend(logf, logID.Public(), system, 0)
	if err != nil {
		wireguard.Close()
		return nil, fmt.Errorf("build the backend: %w", err)
	}
	backend.SetVarRoot(stateDir)
	if err := stack.Start(backend); err != nil {
		return nil, fmt.Errorf("start the netstack: %w", err)
	}
	ctx, cancel := context.WithCancel(context.Background())
	running := &TailscaleEngine{
		channel: channel,
		backend: backend,
		devices: devices,
		cancel:  cancel,
		tailnet: overlay.Tailnet,
	}
	if held := backend.CurrentProfile().NetworkProfile().MagicDNSName; held != "" && held != overlay.Tailnet {
		log.Printf("tailscale: leaving the tailnet %s", held)
		if err := backend.Logout(ctx, ipnauth.Self); err != nil {
			log.Printf("tailscale: logout: %v", err)
		}
	}
	go backend.WatchNotifications(ctx, ipn.NotifyInitialState|ipn.NotifyPeerChanges, nil, running.onNotify)
	go running.reportEvery(ctx)
	go running.followApp(ctx, facade, system)

	prefs := ipn.NewPrefs()
	prefs.WantRunning = true
	prefs.Hostname = start.Hostname
	prefs.RouteAll = true
	prefs.CorpDNS = true
	if err := backend.Start(ipn.Options{UpdatePrefs: prefs, AuthKey: overlay.AuthKey}); err != nil {
		running.Close()
		return nil, fmt.Errorf("start the backend: %w", err)
	}
	if backend.State() == ipn.NeedsLogin {
		if overlay.AuthKey == "" {
			running.Close()
			return nil, &engine.Refusal{Code: engine.CodeKeyNeeded}
		}
		running.mu.Lock()
		running.isKeyed = true
		running.mu.Unlock()
		if err := backend.StartLoginInteractive(ctx); err != nil {
			running.Close()
			return nil, fmt.Errorf("log in: %w", err)
		}
	}
	return running, nil
}

// Close stops the node and drops the device.
func (e *TailscaleEngine) Close() {
	e.cancel()
	e.backend.Shutdown()
	e.devices.Close()
}

func (e *TailscaleEngine) onNotify(notify *ipn.Notify) bool {
	if notify.ErrMessage != nil {
		e.onError(*notify.ErrMessage)
	}
	if notify.State == nil && notify.SelfChange == nil && notify.PeersChanged == nil && notify.PeersRemoved == nil {
		return true
	}
	e.report()
	return true
}

// onError stops the engine on a key Tailscale refused while it logs in with one.
func (e *TailscaleEngine) onError(words string) {
	log.Printf("tailscale: %s", words)
	e.mu.Lock()
	isKeyed := e.isKeyed
	e.mu.Unlock()
	if !isKeyed || e.backend.State() != ipn.NeedsLogin {
		return
	}
	lower := strings.ToLower(words)
	for _, mark := range KeyRefusedMarks {
		if strings.Contains(lower, mark) {
			e.channel.End(engine.CodeKeyRefused, words)
			return
		}
	}
}

func (e *TailscaleEngine) reportEvery(ctx context.Context) {
	ticker := time.NewTicker(StatusInterval)
	defer ticker.Stop()
	for {
		select {
		case <-ctx.Done():
			return
		case <-ticker.C:
			e.report()
		}
	}
}

// followApp takes the phone's new resolvers and each ask of the app's for the
// device again.
func (e *TailscaleEngine) followApp(ctx context.Context, facade *VpnFacade, system *tsd.System) {
	for {
		select {
		case <-ctx.Done():
			return
		case <-e.channel.Renewals():
			if err := facade.Renew(); err != nil {
				log.Printf("tailscale: the rebuilt device: %v", err)
			}
		case servers := <-e.channel.HostDNS():
			facade.SetHostDNS(servers)
			if manager, ok := system.DNSManager.GetOK(); ok {
				if err := manager.RecompileDNSConfig(); err != nil {
					log.Printf("tailscale: the phone's resolvers: %v", err)
				}
			}
		}
	}
}

// report sends the node's phase, its IPv4 address and the online peers,
// when they changed since the last report.
func (e *TailscaleEngine) report() {
	status := e.backend.Status()
	if held := status.CurrentTailnet; held != nil && held.MagicDNSSuffix != "" && e.tailnet != "" && held.MagicDNSSuffix != e.tailnet {
		log.Printf("tailscale: on the tailnet %s, not the hub's", held.MagicDNSSuffix)
		if err := e.backend.Logout(context.Background(), ipnauth.Self); err != nil {
			log.Printf("tailscale: logout: %v", err)
		}
		e.channel.End(engine.CodeKeyNeeded, "")
		return
	}
	phase, address := engine.PhaseJoining, ""
	if status.BackendState == ipn.Running.String() {
		for _, ip := range status.TailscaleIPs {
			if ip.Is4() {
				phase, address = engine.PhaseOn, ip.String()+"/32"
			}
		}
	}
	var peers []string
	for _, peer := range status.Peer {
		if peer.Online && len(peer.TailscaleIPs) > 0 {
			peers = append(peers, peer.TailscaleIPs[0].String())
		}
	}
	slices.Sort(peers)
	text := phase + " " + address + " " + strings.Join(peers, ",")
	e.mu.Lock()
	if text == e.reported {
		e.mu.Unlock()
		return
	}
	e.reported = text
	e.mu.Unlock()
	e.channel.Status(phase, address, peers)
}
