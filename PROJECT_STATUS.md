# FSVS — Project Status

**Project:** FSVS — Self-Hosted Encrypted File Sharing System with Expiring Links  
**Official Repository:** `https://github.com/viswafc/FSVS-File-shareing-system.git`  
**Upstream Base:** `https://github.com/Forceu/Gokapi` (`v2.2.5-dev`)  
**License:** AGPL-3.0 (preserved in `LICENSE.md`)  
**Local Application URL:** `http://127.0.0.1:53842/admin` (loopback only)  
**Last Updated:** 2026-12-26

---

## Phase 3.5 Completion Gate

| Check | Status | Evidence |
|---|---|---|
| Browser E2EE round-trip (isolated Playwright Chromium) | **PASS** | `tests/e2e/test_fsvs_e2ee.py` completed login → `/e2eSetup` → encrypted upload → separate incognito context download → WASM decryption |
| Original & downloaded SHA-256 hash match | **PASS** | `746b22f5bee167532c98aeb2c1d9c1051530ed66230daf741907c76b6dee4298` exact match |
| Zero plaintext in upload / zero `#` fragment leak | **PASS** | `Plaintext seen in /uploadChunk: False`, `URL fragment leaked in HTTP request: False`, `Console errors: 0` |
| `go vet --tags=test,awsmock ./...` | **PASS** | Exit `0` (zero warnings) |
| `internal/storage` (`awsmock` & `noaws`) | **PASS** | Fixed O(N²) `CleanUp` + race-free `cleanUpWg` before `synctest.Test` |
| `internal/storage/chunking` | **PASS** | `file.Close()` + Windows NTFS chmod guard |
| `internal/webserver/fileupload` (`Expiry_test.go`) | **PASS** | Presets, custom durations, invalid bounds, backward compat |
| `internal/webserver/api` (`TestDeleteFile`) | **PASS** | Bounded condition polling |
| `internal/configuration/database/provider/sqlite` | **PASS** | `SetMaxOpenConns(1)` eliminated `SQLITE_BUSY` |
| `internal/webserver/ssl` & `localstorage` | **PASS** | File handle leak & Windows path separator fixes |
| Stripped production executable (`-ldflags="-s -w"`) | **PASS** | `58,678,784` bytes (`CGO_ENABLED=0`) |
| Linux & Windows CI (`FSVS CI`) | **PASS** | Run `51886766636` succeeded on both `ubuntu-latest` and `windows-latest` |
| Application screenshots (`docs/screenshots/`) | **PASS** | Login (dark/light/mobile), E2E setup (redacted), Dashboard (dark/light/mobile), Expired link, Recipient download |
| No secrets / binaries / DBs committed | **PASS** | Verified clean git index; `.venv-e2e/` added to `.gitignore` |

---

## Measured `sio-go` AES-256-GCM Throughput

| File Size | Encrypt | Decrypt | Overhead | SHA-256 Match |
|---|---|---|---|---|
| **1 MB** | `4ms` (`250.3 MB/s`) | `2ms` (`596.9 MB/s`) | `1,024 B` | `true` |
| **10 MB** | `25ms` (`398.6 MB/s`) | `23ms` (`425.9 MB/s`) | `10,240 B` | `true` |
| **100 MB** | `268ms` (`373.6 MB/s`) | `204ms` (`490.6 MB/s`) | `102,400 B` | `true` |

---

## Browser E2EE Verification Command

```powershell
py -m venv .venv-e2e
.\.venv-e2e\Scripts\python.exe -m pip install playwright
.\.venv-e2e\Scripts\python.exe -m playwright install chromium

$env:FSVS_URL = "http://127.0.0.1:53842"
$env:FSVS_USER = "fsvsadmin"
$env:FSVS_PASS = "<your-password>"
.\.venv-e2e\Scripts\python.exe tests\e2e\test_fsvs_e2ee.py
```

---

## Remaining Limitations

- Local dev configuration uses `UseSsl: false` (loopback `127.0.0.1` only; always use HTTPS in production).
- Upstream `Setup_test.go` rapid sequential port-`53842` tests can collide under Windows `TIME_WAIT` if re-run back-to-back.
- Do not start Phase 4 without explicit approval.
