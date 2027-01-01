package gateway

import (
	"errors"
	"net/http"
	"strings"

	"github.com/router-for-me/CLIProxyAPI/v8/sdk/pluginabi" // scan: allow
)

// ErrConfigInvalid reports a configuration the plugin cannot read.
var ErrConfigInvalid = errors.New("plugin configuration is invalid")

// isThreadRefusal reports whether a request with a thread may pass without
// one. A refusal of the request's shape is one, because the thread is part of
// the shape.
func isThreadRefusal(err error) bool {
	var failure *pluginabi.Error
	if !errors.As(err, &failure) {
		return false
	}
	switch failure.HTTPStatus {
	case http.StatusBadRequest, http.StatusNotFound, http.StatusConflict, http.StatusUnprocessableEntity:
		return true
	}
	return isAboutThreads(err)
}

// isAboutThreads reports whether an error names threads, which the tool knows
// nothing of.
func isAboutThreads(err error) bool { return strings.Contains(strings.ToLower(err.Error()), "thread") }
