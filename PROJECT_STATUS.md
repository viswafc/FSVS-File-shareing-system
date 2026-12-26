# FSVS — Project Status

**Project:** FSVS — Self-Hosted Encrypted File Sharing System with Expiring Links  
**Official Repository:** `https://github.com/viswafc/FSVS-File-shareing-system.git`  
**Upstream Base:** `https://github.com/Forceu/Gokapi` (`v2.2.5-dev`)  
**License:** AGPL-3.0 (preserved in `LICENSE.md`)  
**Branches:** `main` (Phase 1 baseline `036c5d8`), `feat/fsvs-phase2` (Gate A fixes + Phase 3 features; NOT yet merged to `main` pending browser E2EE verification)  
**Local Application URL:** `http://127.0.0.1:53842/admin` (loopback only)  
**Last Updated:** 2026-12-26

---

## Gate A & Phase 3 Summary

| Item | Status | Evidence |
|---|---|---|
| Remote git & GitHub Actions inspection | **PASS** | Inspected `FSVS CI` run `51759688879`; diagnosed exact Ubuntu & Windows failures |
| `go vet --tags=test,awsmock ./...` | **PASS** | Exit `0` (all unkeyed struct literals in `Webserver_test.go` keyed; `Main.go` signal channel buffered) |
| `internal/storage` (`CleanUp` O(N²) + `synctest`) | **PASS** (`27.492s`) | Cached `allMeta`, deleted entries on removal, added `cleanUpMu` mutex, synced `TestServeFileParallel` |
| `internal/storage/chunking` | **PASS** (`3.719s`) | Closed handle before `os.Remove`; NTFS chmod guard on Windows |
| `Setup_test.go` `TestIsErrorAddressAlreadyInUse` | **FIXED** | Switched hardcoded `:19888` to ephemeral `127.0.0.1:0` with `defer l.Close()` |
| **Milestone 3.1 Flexible Link Expiration** | **PASS** | Added `ParseExpiryDuration` (`5m`, `15m`, `30m`, `1h`, `6h`, `12h`, `24h`, `7d`, `30d`, custom `[1m, 3650d]`, UTC timestamps, no DB migration) + `Expiry_test.go` |
| **Milestone 3.2 Live Expiration Countdown** | **PASS** | Client-side 1s countdown + `Active`/`Expiring soon`/`Expired` badges in `html_admin.tmpl` (backend remains authoritative) |
| **Milestone 3.3 Local QR Code Sharing** | **PASS** | Enhanced built-in `qrcode.min.js` modal with Copy Link, Save PNG, full `#` fragment preservation, and security warning (zero external APIs) |
| **Milestone 3.4 File Activity Dashboard** | **PASS** | Compact summary strip (Active Files, Expiring Soon, Total Downloads, Remaining, Storage Used) computed from existing view data |
| **Milestone 3.5 Performance Optimization** | **PASS** | Real `sio-go` AES-256-GCM measurements recorded below; eliminated O(N²) `GetAllMetadata()` scan inside `CleanUp` |
| **Milestone 3.6 UI Polish** | **PASS** | Responsive CSS grid, tabular countdown numerals, accessible QR card, light/dark themes preserved |
| **Isolated Browser E2EE & Screenshots** | **BLOCKED** | Playwright Python package not installed and Chrome remote debugging disabled (personal profile intentionally unexposed). **Per Gate A rules, `feat/fsvs-phase2` was NOT merged into `main`.** |

---

## Measured `sio-go` AES-256-GCM Throughput (Local Windows Host)

| File Size | Encrypt | Decrypt | Overhead | SHA-256 Match |
|---|---|---|---|---|
| **1 MB** | `4ms` (`250.3 MB/s`) | `2ms` (`596.9 MB/s`) | `1,024 B` | `true` |
| **10 MB** | `25ms` (`398.6 MB/s`) | `23ms` (`425.9 MB/s`) | `10,240 B` | `true` |
| **100 MB** | `268ms` (`373.6 MB/s`) | `204ms` (`490.6 MB/s`) | `102,400 B` | `true` |

---

## Remaining Risks & Merge Gate

1. **Browser E2EE round-trip & screenshots:** Install isolated Playwright (`npx playwright install chromium` or `pip install playwright`) and verify login → E2E setup → ciphertext-only upload → fragment link → separate context decrypt → SHA-256 match.
2. **GitHub default branch:** Currently `feat/fsvs-phase1-stabilization` on GitHub; switch to `main` in repository settings once `feat/fsvs-phase2` passes CI and is merged.
3. **`Setup_test.go` sequential port `53842` rebind:** On Windows, rapid sequential start/stop tests on hardcoded `53842` can transiently collide.
4. **Local dev TLS (`UseSsl: false`):** Loopback testing only.

**Phase 4 Readiness:** Do not start Phase 4 until isolated browser E2EE verification passes and `feat/fsvs-phase2` is merged into `main`.
