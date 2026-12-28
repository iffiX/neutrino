package forward

import (
	"reflect"
	"strings"
	"testing"

	"golang.org/x/crypto/ssh"
)

func TestEveryDestinationWithAHostIsDialed(t *testing.T) {
	cases := []struct {
		host string
		want []string
	}{
		{"127.0.0.1", []string{"127.0.0.1"}},
		{"::1", []string{"::1"}},
		{"localhost", []string{"127.0.0.1", "::1"}},
		{"LocalHost", []string{"127.0.0.1", "::1"}},
		{"127.0.0.2", []string{"127.0.0.2"}},
		{"192.168.1.1", []string{"192.168.1.1"}},
		{"luna1.example.edu", []string{"luna1.example.edu"}},
		{"", nil},
	}
	for _, test := range cases {
		t.Run(test.host, func(t *testing.T) {
			if got := destinationHosts(test.host); !reflect.DeepEqual(got, test.want) {
				t.Fatalf("got %v, want %v", got, test.want)
			}
		})
	}
}

// FuzzDirectTCPIP reads any bytes as a direct-tcpip request's payload and
// checks that a request read is dialed at a port from 1 to 65535 and at a
// host it names, or rejected.
func FuzzDirectTCPIP(f *testing.F) {
	f.Add(ssh.Marshal(directTCPIP{Host: "localhost", Port: 22, OriginHost: "127.0.0.1", OriginPort: 5000}))
	f.Add(ssh.Marshal(directTCPIP{Host: "192.168.1.1", Port: 70000}))
	f.Add(ssh.Marshal(directTCPIP{Host: "", Port: 80}))
	f.Fuzz(func(t *testing.T, extra []byte) {
		var payload directTCPIP
		if ssh.Unmarshal(extra, &payload) != nil {
			return
		}
		hosts := payload.hosts()
		if len(hosts) == 0 {
			return
		}
		if payload.Port == 0 || payload.Port > 0xFFFF {
			t.Fatalf("port %d dialed", payload.Port)
		}
		for _, host := range hosts {
			if host == "" || (host != payload.Host && !strings.EqualFold(payload.Host, "localhost")) {
				t.Fatalf("host %q dialed for %q", host, payload.Host)
			}
		}
	})
}
