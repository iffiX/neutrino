package main

import (
	"context"
	"fmt"
	"log"
	"path/filepath"
	"slices"
	"time"

	_ "tailscale.com/feature/androidbin"
	_ "tailscale.com/feature/c2n"
	_ "tailscale.com/feature/condregister/portmapper"
	"tailscale.com/hostinfo"
	"tailscale.com/ipn"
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

// TailscaleEngine is one running node: Tailscale's local backend over the
// userspace WireGuard engine, on the TUN device the app hands it.
type TailscaleEngine struct {
	channel *ControlChannel
	backend *ipnlocal.LocalBackend
	devices *TunSwitch
	cancel  context.CancelFunc
}

// StartTailscaleEngine builds the node from the state in stateDir and starts
// it, logging in with the start message's key when the state has no login.
func StartTailscaleEngine(channel *ControlChannel, stateDir string, start ControlMessage) (*TailscaleEngine, error) {
	logf := logger.Logf(log.Printf)
	hostinfo.SetPackage(HostinfoPackage)
	if start.Hostname != "" {
		hostinfo.SetDeviceModel(start.Hostname)
	}
	netns.SetAndroidProtectFunc(func(fd int) error {
		if err := channel.Protect(fd); err != nil {
			log.Printf("protect %d: %v", fd, err)
			return err
		}
		log.Printf("protect %d: kept off the TUN device", fd)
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
	engine, err := wgengine.NewUserspaceEngine(logf, wgengine.Config{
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
	system.Set(engine)
	stack, err := netstack.Create(logf, system.Tun.Get(), engine, system.MagicSock.Get(), dialer, system.DNSManager.Get(), system.ProxyMapper())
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
		engine.Close()
		return nil, fmt.Errorf("build the backend: %w", err)
	}
	backend.SetVarRoot(stateDir)
	if err := stack.Start(backend); err != nil {
		return nil, fmt.Errorf("start the netstack: %w", err)
	}
	ctx, cancel := context.WithCancel(context.Background())
	running := &TailscaleEngine{channel: channel, backend: backend, devices: devices, cancel: cancel}
	go backend.WatchNotifications(ctx, ipn.NotifyInitialState|ipn.NotifyPeerChanges, nil, running.onNotify)
	go running.reportEvery(ctx)

	prefs := ipn.NewPrefs()
	prefs.WantRunning = true
	prefs.Hostname = start.Hostname
	if err := backend.Start(ipn.Options{UpdatePrefs: prefs, AuthKey: start.Key}); err != nil {
		running.Close()
		return nil, fmt.Errorf("start the backend: %w", err)
	}
	if backend.State() == ipn.NeedsLogin && start.Key != "" {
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
	if notify.State == nil && notify.SelfChange == nil && notify.PeersChanged == nil &&
		notify.PeersRemoved == nil && notify.ErrMessage == nil {
		return true
	}
	if notify.ErrMessage != nil {
		e.send(ControlMessage{Kind: KindFailed, Detail: *notify.ErrMessage})
	}
	e.send(e.status())
	return true
}

func (e *TailscaleEngine) reportEvery(ctx context.Context) {
	ticker := time.NewTicker(StatusInterval)
	defer ticker.Stop()
	for {
		select {
		case <-ctx.Done():
			return
		case <-ticker.C:
			e.send(e.status())
		}
	}
}

func (e *TailscaleEngine) status() ControlMessage {
	status := e.backend.Status()
	message := ControlMessage{Kind: KindStatus, State: status.BackendState}
	for _, address := range status.TailscaleIPs {
		if address.Is4() {
			message.Address = address.String()
		}
	}
	for _, peer := range status.Peer {
		entry := PeerStatus{Name: peer.HostName, IsOnline: peer.Online}
		if len(peer.TailscaleIPs) > 0 {
			entry.Address = peer.TailscaleIPs[0].String()
		}
		message.Peers = append(message.Peers, entry)
	}
	slices.SortFunc(message.Peers, func(a, b PeerStatus) int {
		if a.Name < b.Name {
			return -1
		}
		if a.Name > b.Name {
			return 1
		}
		return 0
	})
	return message
}

func (e *TailscaleEngine) send(message ControlMessage) {
	if err := e.channel.Send(message, -1); err != nil {
		log.Printf("status: %v", err)
	}
}
