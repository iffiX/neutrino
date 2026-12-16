package forward

import (
	"reflect"
	"testing"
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
