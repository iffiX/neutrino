// Package redis stands in for github.com/redis/go-redis/v9 in the gateway's
// build. The gateway uses that package for Home alone, its control plane for
// many gateways, which the hub configures nowhere. Every call fails with
// ErrNotAvailable and opens no connection.
package redis
