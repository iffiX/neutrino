// Command neutrino_incremental is the library of the plugin
// neutrino-incremental, which CLIProxyAPI loads.
package main

import "C"

import (
	"unsafe"

	"github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginabi/v2/native" // scan: allow

	"github.com/iffiX/neutrino/third_party/cliproxyapi/incremental"
)

func main() {}

//export cliproxy_plugin_init_v2
func cliproxy_plugin_init_v2(host, plugin unsafe.Pointer) C.int {
	return C.int(native.Init(host, plugin, incremental.NewIncrementalPlugin().Handle, nil))
}
