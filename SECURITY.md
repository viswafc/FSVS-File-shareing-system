# FSVS — Security Policy & Phase 1 Audit

## Upstream Security Policy

FSVS is based on [Gokapi](https://github.com/Forceu/Gokapi) (AGPL-3.0). For vulnerabilities in upstream Gokapi, follow the upstream disclosure process via GitHub Security Advisories at `https://github.com/Forceu/Gokapi/security/advisories/new`.

For FSVS-specific issues, report privately to the repository maintainer before opening a public issue.

---

## Phase 1 Security Review Findings

### Verified Protections
- **Password hashing:** Argon2id (`time=2`, `memory=28 MiB`, `threads=1`, `keyLen=32`, 16-byte random salt) in `internal/configuration/Configuration.go`.
- **CSRF protection:** `gokapi_csrf` HttpOnly cookie + hidden `csrf-token` form field verified on login.
- **Session cookies:** `HttpOnly: true`, `SameSite: http.SameSiteLaxMode` (`internal/webserver/authentication/sessionmanager/SessionManager.go`).
- **Least-privilege API tokens:** `POST /auth/token` requires explicit `permission:` header scopes.
- **Upload safeguards:** File size cap (`MaxFileSizeMB`), disk free-space reserve (`MinFreeSpaceMB`), UUID sanitization (`[a-zA-Z0-9-]`), SVG hotlink exclusion (prevents stored XSS), password-protected files disable hotlinks.
- **Zero-knowledge metadata:** Under Level 5 E2EE, filenames and per-file keys are encrypted client-side in `e2e.wasm`; download keys reside in the URL `#` fragment.
- **Repository hygiene:** `.gitignore` excludes `config/`, `data/`, `*.sqlite*`, `*.log`, `*.exe`, `*.wasm`, `*.crt`, `*.key`, `*.pem`, and `.env` files.

### Identified Risks & Hardening Status (Resolved in Phases 2–4.5)
1. **Unauthenticated initial setup wizard (`internal/configuration/setup/Setup.go`):**
   - **FIXED (Phase 2):** Now binds to `127.0.0.1:<port>` by default; external bind requires explicit `GOKAPI_ALLOW_EXTERNAL_SETUP=true`. Verified by `Setup_security_test.go` and blocked with HTTP `403` in `Caddyfile.example`.
2. **Session cookie `Secure` flag (`SessionManager.go`):**
   - **FIXED (Phase 2):** Sets `Secure: configuration.UsesHttps()` alongside `HttpOnly` and `SameSite=Lax`. Verified over trusted Caddy HTTPS (`Secure=True`, `HttpOnly=True`).
3. **Go stdlib & Alpine container CVEs:**
   - **FIXED (Phase 4.5):** Upgraded `go.mod` and `Dockerfile` to `go1.27.5` (resolving 6 stdlib `govulncheck` advisories and 5 Trivy HIGH Go CVEs) and added `apk upgrade --no-cache` in `alpine:3.23` (resolving 13 Trivy HIGH OS CVEs → **`0 HIGH, 0 CRITICAL`**).
4. **Test mock S3 data race (`Aws_mock.go`):**
   - **FIXED (Phase 4.5):** Synchronized mock globals with `sync.Mutex`; CGO `-race` passes with 0 data races across all 5 critical packages.
5. **High `scrypt` memory requirement for Levels 2 & 4 (`N=1048576`):**
   - Requires ~1 GiB RAM during password unlock (not used in Level 5 E2EE mode).
6. **Local development TLS (`UseSsl: false`):**
   - Acceptable **only** on loopback `127.0.0.1`. Do not expose the HTTP server to LAN/WAN; use `compose.prod.yaml` + `Caddyfile.example` for HTTPS.
7. **Test-only credentials:**
   - Verification credentials are randomly generated per test run and never committed to the repository.
