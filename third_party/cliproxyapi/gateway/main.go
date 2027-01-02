// Package main is the hub's build of the AI gateway: CLIProxyAPI's service,
// its plugins, its management API and its file store for accounts, started as
// CLIProxyAPI's own program starts them. The stores in PostgreSQL, Git and
// object storage, the terminal interface, the sign-ins on the command line
// and the search of the LAN are left out.
package main

import (
	"context"
	"flag"
	"fmt"
	"os"
	"strings"

	log "github.com/sirupsen/logrus"

	configaccess "github.com/router-for-me/CLIProxyAPI/v8/internal/access/config_access"
	"github.com/router-for-me/CLIProxyAPI/v8/internal/api"
	"github.com/router-for-me/CLIProxyAPI/v8/internal/buildinfo"
	"github.com/router-for-me/CLIProxyAPI/v8/internal/cmd"
	"github.com/router-for-me/CLIProxyAPI/v8/internal/config"
	"github.com/router-for-me/CLIProxyAPI/v8/internal/githubauth" // scan: allow
	"github.com/router-for-me/CLIProxyAPI/v8/internal/logging"
	"github.com/router-for-me/CLIProxyAPI/v8/internal/managementasset"
	"github.com/router-for-me/CLIProxyAPI/v8/internal/pluginhost" // scan: allow
	"github.com/router-for-me/CLIProxyAPI/v8/internal/redisqueue"
	"github.com/router-for-me/CLIProxyAPI/v8/internal/safemode"
	_ "github.com/router-for-me/CLIProxyAPI/v8/internal/translator"
	"github.com/router-for-me/CLIProxyAPI/v8/internal/util"
	sdkauth "github.com/router-for-me/CLIProxyAPI/v8/sdk/auth"
	coreauth "github.com/router-for-me/CLIProxyAPI/v8/sdk/cliproxy/auth" // scan: allow
)

func main() {
	configPath := flag.String("config", "", "the configuration file")
	flag.Parse()
	fmt.Println(versionLine())
	if err := serve(*configPath); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}

// versionLine returns the line CLIProxyAPI prints at its start.
func versionLine() string {
	return fmt.Sprintf(
		"CLIProxyAPI Version: %s, Commit: %s, BuiltAt: %s",
		buildinfo.Version, buildinfo.Commit, buildinfo.BuildDate,
	)
}

// serve runs the gateway on a configuration file until SIGINT or SIGTERM. Its
// steps are those of CLIProxyAPI's cmd/server/main.go, in the same order. It
// returns the error of a configuration that does not load, and the service's.
func serve(configPath string) error {
	logging.SetupBaseLogger()
	log.SetOutput(os.Stderr)
	log.SetReportCaller(true)
	log.SetFormatter(&logging.LogFormatter{})

	cfg, err := config.LoadConfig(configPath)
	if err != nil {
		return fmt.Errorf("load the configuration: %w", err)
	}
	redisqueue.SetUsageStatisticsEnabled(cfg.UsageStatisticsEnabled)
	redisqueue.SetRetentionSeconds(cfg.RedisUsageQueueRetentionSeconds)
	coreauth.SetQuotaCooldownDisabled(cfg.DisableCooling)
	coreauth.SetTransientErrorCooldownSeconds(cfg.TransientErrorCooldownSeconds)
	if err = logging.ConfigureLogOutput(cfg); err != nil {
		return fmt.Errorf("set up the log: %w", err)
	}
	log.Info(versionLine())
	util.SetLogLevel(cfg)

	if cfg.AuthDir, err = util.ResolveAuthDir(cfg.AuthDir); err != nil {
		return fmt.Errorf("find the accounts' folder: %w", err)
	}
	githubauth.SetToken(cfg.GitHubToken)
	managementasset.SetCurrentConfig(cfg)

	var options []api.ServerOption
	if matches := safemode.ExampleAPIKeys(cfg.APIKeys); len(matches) > 0 {
		log.WithField("api_keys", strings.Join(matches, ",")).Error(
			"unsafe example API key configured; proxy API endpoints disabled until api-keys is updated",
		)
		options = append(options, api.WithExampleAPIKeySafeMode())
	}

	sdkauth.RegisterTokenStore(sdkauth.NewFileTokenStore())
	configaccess.Register(&cfg.SDKConfig)
	plugins := pluginhost.New()
	plugins.ApplyConfig(context.Background(), cfg)
	managementasset.StartAutoUpdater(context.Background(), configPath)
	return cmd.StartServiceWithPluginHost(cfg, configPath, "", plugins, options...)
}
