package dns

import "strings"

// Fqdn returns a name with its final dot.
func Fqdn(name string) string { return strings.TrimSuffix(name, ".") + "." }

// SplitDomainName returns a name's labels.
func SplitDomainName(name string) []string {
	return strings.Split(strings.TrimSuffix(name, "."), ".")
}
