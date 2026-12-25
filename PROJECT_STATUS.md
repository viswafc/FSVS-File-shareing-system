# FSVS — Project Status

**Project:** FSVS — Self-Hosted Encrypted File Sharing System with Expiring Links  
**Official Repository:** `https://github.com/viswafc/FSVS-File-shareing-system.git`  
**Upstream Base:** `https://github.com/Forceu/Gokapi` (`v2.2.5-dev`)  
**License:** AGPL-3.0 (preserved in `LICENSE.md`)  
**Branches:** `main` (Phase 1 baseline `036c5d8`), `feat/fsvs-phase2` (Phase 2 active)  
**Local Application URL:** `http://127.0.0.1:53842/admin` (loopback only)  
**Last Updated:** 2026-12-25

---

## Phase 2 Progress Summary

| Milestone | Status | Details |
|---|---|---|
| **2.1 Baseline Verification** | **PASS (Browser E2EE Blocked)** | Verified `origin/main` & `origin/feat/fsvs-phase1-stabilization` at `036c5d8`. Replaced fixed sleeps in `TestDeleteFile` with bounded polling (`Api_test.go`). Browser E2EE remains blocked because Chrome remote debugging is disabled on this host. |
| **2.2 Security Hardening** | **PASS** | Defaulted first-start setup wizard bind to `127.0.0.1:<port>` (`GOKAPI_ALLOW_EXTERNAL_SETUP=true` opt-in). Added `Secure: configuration.UsesHttps()` to `session_token` cookie. Added regression tests (`Setup_security_test.go`, `SessionManager_security_test.go`). Fixed unbuffered `os.Signal` channel in `cmd/gokapi/Main.go`. |
| **2.3 Feature Simplification** | **PASS** | Simplified default header nav (`Upload`, `Users`, `Status`, `Logout`); hid `File Requests` and `API` links from default nav without breaking internal APIs. |
| **2.4 FSVS Branding** | **PASS** | Added original shield+lock SVG logo (`fsvs-logo.svg`), SVG favicon reference, FSVS footer with Gokapi AGPL-3.0 attribution. |
| **2.5 Frontend Redesign** | **PASS** | Added minimal responsive theme stylesheet (`css/fsvs-theme.css`) with light/dark theme toggle, blue accent (`#2563eb` / `#3b82f6`), clean typography, mobile breakpoints, and accessible focus states — zero heavy JS frameworks added. |
| **2.6 GitHub & CI/CD** | **PASS** | Established `main` at Phase 1 baseline, branched `feat/fsvs-phase2`, added `.github/workflows/fsvs-ci.yml` (Linux + Windows matrix: secret check, `go generate`, advisory `go vet`, `CGO_ENABLED=0` build, full `go test`). |
| **2.7 Final Validation** | **PASS (with noted blockers)** | Rebuilt `gokapi.exe` + both WASM modules + minified CSS; updated documentation; awaiting approval before merging `feat/fsvs-phase2` → `main` or starting Phase 3. |

---

## Known Blockers & Limitations

- **Real browser E2EE round-trip (BLOCKED):** Chrome DevTools `DevToolsActivePort` is not active on this host, and exposing a personal browser profile is intentionally avoided. Enable an isolated browser session / Playwright to complete interactive DOM hash-match verification.
- **`internal/configuration/setup` rapid rebind on Windows:** Existing `Setup_test.go` starts and shuts down multiple setup listeners sequentially on hardcoded port `53842`; our new `TestGetSetupBindAddressDefaultsToLoopback` passes, while rapid Windows socket reuse can hit `address already in use`.
- **Pre-existing upstream `go vet` warnings:** Unkeyed struct literals in `internal/webserver/Webserver_test.go` (left untouched to minimize churn). `cmd/gokapi/Main.go` unbuffered signal channel was fixed.
- **Local dev TLS (`UseSsl: false`):** Loopback testing only.

---

## Phase 3 Readiness

**Ready to review and merge `feat/fsvs-phase2` into `main` once CI passes and isolated browser E2EE verification is executed.** Do not start Phase 3 without explicit approval.
