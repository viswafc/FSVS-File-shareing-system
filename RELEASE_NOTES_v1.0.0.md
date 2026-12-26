# FSVS v1.0.0 — Release Notes (DRAFT — Not Published)

**FSVS — Self-Hosted Encrypted File Sharing System with Expiring Links**  
Built on [Gokapi](https://github.com/Forceu/Gokapi) (`v2.2.5-dev`) · Licensed under **AGPL-3.0**.

## Highlights
- **Zero-Knowledge Level 5 E2EE** in the browser via Go-to-WASM (`e2e.wasm`, `main.wasm`). Decryption keys live in the URL `#` fragment and are never transmitted to the server.
- **Flexible Expiration & Live Countdown** (`5m` to `3650d`, UTC timestamps, server-enforced).
- **Local QR Code Sharing** with Copy Link, Save PNG, and security notice.
- **File Activity Dashboard** with zero PII and zero extra database queries.
- **Modern Light & Dark UI** with original FSVS shield+lock branding and responsive mobile layout.
- **Hardened Docker Deployment** (`108 MB`, non-root `uid 10001`, `1.22s` cold start, `29.8 MiB` idle RAM, Trivy **`0 HIGH, 0 CRITICAL`**).
- **Optional Caddy HTTPS Reverse Proxy** with automatic TLS, HSTS, `/setup*` blocking, `Secure`/`HttpOnly`/`SameSite=Lax` cookies, and SSE streaming.

## Verification Summary
- Go unit & integration tests: **PASS** (`FSVS CI` Ubuntu + Windows, upstream `awsmock` / `noaws` / `integration` / `awstest`).
- `go vet --tags=test,awsmock ./...`: **PASS** (0 warnings).
- CGO `-race` detector (`internal/storage`, `chunking`, `sqlite`, `sessionmanager`, `fileupload`): **PASS** (0 data races).
- `govulncheck ./...` (Go `1.27.5`): **PASS** (0 reachable vulnerabilities).
- Trivy container scan: **`0 HIGH, 0 CRITICAL`**.
- Cross-browser Playwright E2EE: **Chromium (5/5), Firefox (1/1), WebKit (1/1) PASS** (exact SHA-256 match, zero plaintext uploaded, zero URL fragment leak, zero console errors).
- Trusted Caddy HTTPS browser E2EE (`ignore_https_errors=False`): **PASS** (`Secure` + `HttpOnly` cookie, external `https://` share URL, exact SHA-256 match).
- Full E2EE cold backup → clean restore → original share link decrypt: **PASS** (exact SHA-256 match).
- Large-file browser E2EE (Chromium local Windows): `1 MB` (`0.53s`/`1.12s`), `10 MB` (`1.38s`/`2.00s`), `50 MB` (`5.85s`/`8.24s`), `95 MB` (`10.51s`/`14.50s`), all SHA-256 match (`101 MB` rejected safely; exact `100 MiB` rejected with `400` due to E2EE framing overhead under `MaxFileSizeMB=100`).
- Bounded HTTP load & concurrency: `25` clients / `0` errors (`904.8 RPS` peak at 10 clients); 10 concurrent 1-time download workers → **`1 × HTTP 200`, `9 × HTTP 404`**.
- `sio-go` AES-256-GCM throughput (Windows local): `250.3 / 596.9 MB/s` (1 MB), `398.6 / 425.9 MB/s` (10 MB), `373.6 / 490.6 MB/s` (100 MB).

## Disclaimer
FSVS is an open-source self-hosted project and has **not** undergone an independent third-party security audit/certification. Always deploy behind HTTPS for non-localhost access.
