package sessionmanager

import (
	"net/http"
	"net/http/httptest"
	"testing"
	"time"

	"github.com/forceu/gokapi/internal/configuration"
	"github.com/forceu/gokapi/internal/test"
)

func TestWriteSessionCookieSecurityAttributes(t *testing.T) {
	rr := httptest.NewRecorder()
	expiry := time.Now().Add(time.Hour)
	writeSessionCookie(rr, "test-token", expiry)

	cookies := rr.Result().Cookies()
	test.IsEqualInt(t, len(cookies), 1)
	c := cookies[0]
	test.IsEqualString(t, c.Name, "session_token")
	test.IsEqualBool(t, c.HttpOnly, true)
	test.IsEqualBool(t, c.Secure, configuration.UsesHttps())
	test.IsEqualBool(t, c.SameSite == http.SameSiteLaxMode, true)
}
