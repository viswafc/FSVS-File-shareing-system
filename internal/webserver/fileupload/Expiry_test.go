package fileupload

import (
	"net/url"
	"testing"
	"time"

	"github.com/forceu/gokapi/internal/test"
)

func TestParseExpiryDurationPresetsAndCustom(t *testing.T) {
	cases := []struct {
		raw  string
		want time.Duration
	}{
		{"5m", 5 * time.Minute},
		{"15m", 15 * time.Minute},
		{"30m", 30 * time.Minute},
		{"1h", time.Hour},
		{"6h", 6 * time.Hour},
		{"12h", 12 * time.Hour},
		{"24h", 24 * time.Hour},
		{"7d", 7 * 24 * time.Hour},
		{"30d", 30 * 24 * time.Hour},
		{"45m", 45 * time.Minute},
		{"2h30m", 2*time.Hour + 30*time.Minute},
	}
	for _, tc := range cases {
		got, err := ParseExpiryDuration(tc.raw)
		test.IsNil(t, err)
		test.IsEqualBool(t, got == tc.want, true)
	}
}

func TestParseExpiryDurationRejectsInvalid(t *testing.T) {
	invalid := []string{"", "30s", "0m", "-5m", "0d", "-1d", "3651d", "abc"}
	for _, raw := range invalid {
		_, err := ParseExpiryDuration(raw)
		test.IsNotNil(t, err)
	}
}

func TestParseConfigFlexibleExpiryAndBackwardCompatibility(t *testing.T) {
	// Preset duration
	v := url.Values{}
	v.Set("expiryDuration", "15m")
	v.Set("allowedDownloads", "2")
	before := time.Now().UTC().Add(15 * time.Minute).Unix()
	cfg, err := parseConfig(v)
	test.IsNil(t, err)
	after := time.Now().UTC().Add(15 * time.Minute).Unix()
	test.IsEqualBool(t, cfg.ExpiryTimestamp >= before && cfg.ExpiryTimestamp <= after, true)
	test.IsEqualBool(t, cfg.UnlimitedTime, false)

	// Seconds parameter
	v2 := url.Values{}
	v2.Set("expirySeconds", "3600")
	before = time.Now().UTC().Add(time.Hour).Unix()
	cfg, err = parseConfig(v2)
	test.IsNil(t, err)
	after = time.Now().UTC().Add(time.Hour).Unix()
	test.IsEqualBool(t, cfg.ExpiryTimestamp >= before && cfg.ExpiryTimestamp <= after, true)

	// Invalid duration rejected
	v3 := url.Values{}
	v3.Set("expiryDuration", "10s")
	_, err = parseConfig(v3)
	test.IsNotNil(t, err)

	// Backward-compatible expiryDays
	v4 := url.Values{}
	v4.Set("expiryDays", "3")
	before = time.Now().UTC().Add(3 * 24 * time.Hour).Unix()
	cfg, err = parseConfig(v4)
	test.IsNil(t, err)
	after = time.Now().UTC().Add(3 * 24 * time.Hour).Unix()
	test.IsEqualBool(t, cfg.ExpiryTimestamp >= before && cfg.ExpiryTimestamp <= after, true)
}
