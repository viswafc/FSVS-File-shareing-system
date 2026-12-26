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
- Trivy container scan: **`0 HIGH, 0 CRITICAL`**.
- Playwright Chromium E2EE round-trip (native & inside Docker container): **PASS** (exact SHA-256 match, zero plaintext uploaded, zero URL fragment leak, zero console errors).
- `sio-go` AES-256-GCM throughput (Windows local): `250.3 / 596.9 MB/s` (1 MB), `398.6 / 425.9 MB/s` (10 MB), `373.6 / 490.6 MB/s` (100 MB).

## Disclaimer
FSVS is an open-source self-hosted project and has **not** undergone an independent third-party security audit/certification. Always deploy behind HTTPS for non-localhost access.
