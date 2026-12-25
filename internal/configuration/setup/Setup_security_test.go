package setup

import (
	"testing"

	"github.com/forceu/gokapi/internal/test"
)

func TestGetSetupBindAddressDefaultsToLoopback(t *testing.T) {
	t.Setenv("GOKAPI_ALLOW_EXTERNAL_SETUP", "")
	test.IsEqualString(t, getSetupBindAddress("53842"), "127.0.0.1:53842")

	t.Setenv("GOKAPI_ALLOW_EXTERNAL_SETUP", "false")
	test.IsEqualString(t, getSetupBindAddress("53842"), "127.0.0.1:53842")

	t.Setenv("GOKAPI_ALLOW_EXTERNAL_SETUP", "true")
	test.IsEqualString(t, getSetupBindAddress("53842"), ":53842")
}
