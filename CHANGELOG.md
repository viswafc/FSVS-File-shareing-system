# Changelog

All notable FSVS changes on top of upstream [Gokapi](https://github.com/Forceu/Gokapi) (`v2.2.5-dev`, AGPL-3.0) are documented here.

## [Unreleased — v1.0.0 Draft]

### Added
- **FSVS branding & UI redesign:** Original shield+lock SVG logo (`fsvs-logo.svg`), responsive light/dark themes (`fsvs-theme.css`), blue accent palette, simplified navigation (`Upload`, `Users`, `Status`, `Logout`).
- **Flexible link expiration:** `ParseExpiryDuration` supporting `5m`, `15m`, `30m`, `1h`, `6h`, `12h`, `24h`, `7d`, `30d`, and custom durations within `[1m, 3650d]` using UTC timestamps (no DB migration).
- **Live expiration countdown:** Client-side 1s countdown and `Active` / `Expiring soon` / `Expired` status badges.
- **Enhanced local QR code sharing:** Copy Link, Save PNG, full E2EE `#` fragment preservation, security warning, zero external APIs.
- **File Activity Summary:** Compact strip displaying Active Files, Expiring Soon, Total Downloads, Remaining, and Storage Used.
- **Docker & HTTPS deployment:** Multi-stage hardened `Dockerfile` (`golang:1.27.5-alpine` → `alpine:3.23`, non-root `uid 10001`, `tini`, `HEALTHCHECK`), localhost-only `compose.yaml`, optional Caddy HTTPS (`compose.prod.yaml`, `Caddyfile.example`), `.env.example`, `DEPLOYMENT.md`, `BACKUP_RESTORE.md`.
- **Automated CI/CD & verification:** `fsvs-ci.yml` (Ubuntu + Windows), `docker-build.yml` (Buildx + Trivy scan), `docker-runtime-e2e.yml` (live Docker runtime, non-root check, `docker stats`, Playwright Chromium E2EE, WAL-safe backup integrity, and Caddy HTTPS internal-CA verification).
- **Regression tests:** `Setup_security_test.go`, `SessionManager_security_test.go`, `Expiry_test.go`, `fsvs_security_regression_test.go`, and `tests/e2e/test_fsvs_e2ee.py`.

### Fixed
- **SQLite concurrency:** Set `SetMaxOpenConns(1)` / `SetMaxIdleConns(1)` to eliminate `SQLITE_BUSY` panics under concurrent writes on Windows.
- **SSL cert handle leak:** Added `defer file.Close()` in `getDaysRemaining()`.
- **Windows path normalization:** Used `filepath.Clean` in `localstorage.Init()` and `filepath.FromSlash` in `Localstorage_test.go`.
- **Setup wizard exposure:** Defaulted initial setup bind to `127.0.0.1:<port>` (opt-in `GOKAPI_ALLOW_EXTERNAL_SETUP=true`).
- **Session cookie hardening:** Added `Secure: configuration.UsesHttps()` alongside `HttpOnly` and `SameSite=Lax`.
- **Async cleanup races:** Serialized `CleanUp` with `cleanUpMu` + `cleanUpWg`, cached `allMeta` to eliminate O(N²) DB scans, and synchronized `TestServeFileParallel` before `synctest.Test`.
- **Setup server race:** Changed global `var srv http.Server` to `*http.Server` to prevent `sync: negative WaitGroup counter` panics.
- **`go vet` cleanliness:** Buffered signal channel in `cmd/gokapi/Main.go` and keyed all struct literals in `Webserver_test.go`.

### Security
- Remediated **18 HIGH (0 CRITICAL)** Trivy container vulnerabilities via `golang:1.27.5-alpine` and `apk upgrade --no-cache` in `alpine:3.23` → **`0 HIGH, 0 CRITICAL`**.
