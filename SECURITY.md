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

### Identified Risks & Hardening Backlog (for Phase 2)
1. **Unauthenticated initial setup wizard (`internal/configuration/setup/Setup.go:132,144`):**
   - When `config/config.json` does not exist, the setup webserver binds `:<port>` (all interfaces) with `basicAuth` bypassed.
   - **Mitigation:** Always deploy with a pre-created `config/config.json` bound to `127.0.0.1` or inside an isolated network. Hardening the setup default bind address is recommended for Phase 2.
2. **Session cookie `Secure` flag (`SessionManager.go:135-144`):**
   - `writeSessionCookie` does not currently set `Secure: configuration.UsesHttps()`.
   - **Mitigation:** Always serve behind HTTPS in non-localhost deployments; add `Secure: configuration.UsesHttps()` in Phase 2.
3. **High `scrypt` memory requirement for Levels 2 & 4 (`N=1048576`):**
   - Requires ~1 GiB RAM during password unlock (not used in Level 5 E2EE mode).
4. **Local development TLS (`UseSsl: false`):**
   - Acceptable **only** on loopback `127.0.0.1`. Do not expose the HTTP server to LAN/WAN.
5. **Test-only password warning:**
   - Local verification credentials used in Phase 1 are never stored in the repository; change the superadmin password before any shared or persistent use.
