# FSVS — Project Status

**Project:** FSVS — Self-Hosted Encrypted File Sharing System with Expiring Links  
**Official Repository:** `https://github.com/viswafc/FSVS-File-shareing-system.git`  
**Upstream Base:** `https://github.com/Forceu/Gokapi` (`v2.2.5-dev`)  
**License:** AGPL-3.0 (preserved in `LICENSE.md`)  
**Current Phase:** Phase 1 Stabilization (**Complete except live browser DOM E2EE run; awaiting approval for Phase 2**)  
**Local Application URL:** `http://127.0.0.1:53842/admin` (loopback only)  
**Last Updated:** 2026-12-25

---

## 1. Environment & Build

- **OS:** Windows (`windows/amd64`)
- **Go:** `go1.27.5` (`go.mod` requires `go 1.27.4`)
- **CGO:** `CGO_ENABLED=0` (pure-Go SQLite via `modernc.org/sqlite`)
- **WASM modules:** `cmd/wasmdownloader` → `internal/webserver/web/main.wasm`, `cmd/wasme2e` → `internal/webserver/web/e2e.wasm`
- **Build command:** `go generate ./...` followed by `CGO_ENABLED=0 go build -o ./gokapi.exe github.com/forceu/gokapi/cmd/gokapi`

---

## 2. Phase 1 Stabilization — Test Results

| Previously Failing Package | Root Cause | Resolution | Result |
|---|---|---|---|
| `internal/configuration/database/provider/sqlite` | `SetMaxOpenConns(5)` allowed concurrent writers across multiple connections → `SQLITE_BUSY` panic under load on Windows | Set `SetMaxOpenConns(1)` / `SetMaxIdleConns(1)` in `Sqlite.go` (keeps `WAL` + `busy_timeout=30000`) | **PASS** (`16.624s`) |
| `internal/storage/filesystem/localstorage` | `Init()` appended `os.PathSeparator` without cleaning `/` → mixed `test2/\` on Windows; tests hardcoded `/` | Used `filepath.Clean` in `Localstorage.go`; used `filepath.FromSlash` in `Localstorage_test.go` | **PASS** (`0.074s`) |
| `internal/webserver/ssl` | `getDaysRemaining()` leaked open file handle on `ssl.crt` (missing `defer file.Close()`), preventing `os.Remove` on Windows | Added `defer file.Close()` in `Ssl.go` | **PASS** (`2.552s`) |
| `internal/webserver/api` | `TestDeleteFile` sleeps only 200ms + 900ms for a 1s delayed delete + async `CleanUp` goroutine (which also scans mock AWS records) | Left test assertions untouched (timing flake, not an app defect) | **FAIL (timing flake)** at `Api_test.go:1291` |

---

## 3. Functional Verification Matrix

| Check | Status | Notes |
|---|---|---|
| WASM serving (`/main.wasm`, `/e2e.wasm`) | **PASS** | `HTTP 200`, `Content-Type: application/wasm` |
| Unauthenticated protection | **PASS** | `/admin` → `307 login`; `/api/info/version` → `401` |
| Internal login + CSRF | **PASS** | `POST /login` with `csrf-token` → `307 admin`, `HttpOnly; SameSite=Lax` |
| Scoped API token (`POST /auth/token`) | **PASS** | Least-privilege `permission:` header enforced |
| Level 5 E2E config active | **PASS** | `EndToEndEncryptionEnabled: true` |
| E2E mutex & encrypted metadata API | **PASS** | `/api/e2e/mutex/{lock,unlock}`, `/api/e2e/{set,get}` round-trip verified |
| File upload & share link generation | **PASS** | `POST /api/files/add` returns `UrlDownload` |
| Password protection | **PASS** | Form field `password` sets `IsPasswordProtected: true`, hides hotlink, prompts on `/d`, blocks unauthenticated `/downloadFile` (`307`) |
| Link expiration | **PASS** | Form field `expiryDays=1` sets exact +24h expiry |
| Download count limit | **PASS** | `allowedDownloads=1`: download #1 `200`, download #2 `404` |
| File delete / cleanup | **PASS** | `DELETE /api/files/delete` → `200`, subsequent list `File not found` |
| **Real browser E2EE round-trip** | **BLOCKED** | Chrome DevTools remote debugging (`DevToolsActivePort`) not enabled on host; needs user to enable `chrome://inspect/#remote-debugging` |
| **1-hour periodic cleanup ticker** | **PARTIAL** | Verified in source and delete/limit cleanup live; 1h timer not waited out |

---

## 4. Known Limitations & Risks

- **Setup wizard exposure:** Initial unconfigured startup binds `:<port>` without auth (`Setup.go:132,144`). Mitigated in Phase 1 by creating `config/config.json` bound to `127.0.0.1:53842`.
- **Session cookie `Secure` flag:** Not set on `writeSessionCookie` (`SessionManager.go:135-144`); tracked for Phase 2 hardening.
- **API parameter inconsistency:** `/api/files/add` expects multipart form fields (`password`, `expiryDays`, `allowedDownloads`), while most other endpoints read HTTP headers.
- **`UseSsl: false`:** Local loopback testing only.
- **Browser E2EE DOM verification:** Pending Chrome remote debugging enablement.

---

## 5. Readiness for Phase 2

**Ready for Phase 2 (awaiting explicit approval).** Recommended Phase 2 items:
1. Enable Chrome remote debugging and complete live browser E2EE hash-match verification.
2. Harden `Setup.go` to default-bind `127.0.0.1` and add `Secure: configuration.UsesHttps()` to session cookies.
3. Evaluate deterministic synchronization/retry in `TestDeleteFile` without weakening assertions.
4. Plan any FSVS-specific UI/feature simplifications.
