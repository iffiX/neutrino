//go:build windows

// The Windows build adds this file to Tailscale's cmd/tailscaled. A
// tailscaled started with --tun requests a Wintun adapter GUID made from that
// name in place of Tailscale's one fixed GUID.
package main

import (
	"crypto/sha1"
	"encoding/binary"
	"os"
	"strings"

	"github.com/tailscale/wireguard-go/tun"
	"golang.org/x/sys/windows"
)

// tunGUIDNamespace prefixes the device name in the digest of its GUID.
const tunGUIDNamespace = "neutrino tailscaled tun "

// The package main init runs after tstun's, which sets the fixed GUID.
func init() {
	name := tunNameOfArgs(os.Args[1:])
	if name == "" || name == "userspace-networking" {
		return
	}
	guid := tunGUIDOfName(name)
	tun.WintunStaticRequestedGUID = &guid
}

// tunNameOfArgs returns the value of --tun in args, or "" when none is given.
func tunNameOfArgs(args []string) string {
	for index, arg := range args {
		flag := strings.TrimLeft(arg, "-")
		if len(flag) == len(arg) || len(arg)-len(flag) > 2 {
			continue
		}
		if value, ok := strings.CutPrefix(flag, "tun="); ok {
			return value
		}
		if flag == "tun" && index+1 < len(args) {
			return args[index+1]
		}
	}
	return ""
}

// tunGUIDOfName returns a name-based GUID, version 5 with the RFC 4122
// variant, of the device name.
func tunGUIDOfName(name string) windows.GUID {
	sum := sha1.Sum([]byte(tunGUIDNamespace + name))
	guid := windows.GUID{
		Data1: binary.BigEndian.Uint32(sum[0:4]),
		Data2: binary.BigEndian.Uint16(sum[4:6]),
		Data3: binary.BigEndian.Uint16(sum[6:8])&0x0fff | 0x5000,
	}
	copy(guid.Data4[:], sum[8:16])
	guid.Data4[0] = guid.Data4[0]&0x3f | 0x80
	return guid
}
