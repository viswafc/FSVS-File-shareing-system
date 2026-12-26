# FSVS — Self-Hosted Encrypted File Sharing System with Expiring Links

[![FSVS CI](https://github.com/viswafc/FSVS-File-shareing-system/actions/workflows/fsvs-ci.yml/badge.svg)](https://github.com/viswafc/FSVS-File-shareing-system/actions/workflows/fsvs-ci.yml)
[![Docker Image](https://github.com/viswafc/FSVS-File-shareing-system/actions/workflows/docker-build.yml/badge.svg)](https://github.com/viswafc/FSVS-File-shareing-system/actions/workflows/docker-build.yml)
[![License: AGPL-3.0](https://img.shields.io/badge/license-AGPL--3.0-blue.svg)](LICENSE.md)

**FSVS** is a lightweight, self-hosted encrypted file sharing system with expiring links and client-side end-to-end encryption (Level 5 E2EE), derived from **[Gokapi](https://github.com/Forceu/Gokapi)** (`v2.2.5-dev`).

> **Upstream Attribution & License:**  
> FSVS derives from **Gokapi** by Forceu (https://github.com/Forceu/Gokapi).  
> Licensed under **AGPL-3.0** — see [LICENSE.md](LICENSE.md). All original Gokapi source code, documentation, and copyright notices are preserved.  
> **Security Disclaimer:** FSVS has **not** undergone an independent third-party security audit or certification. Always terminate TLS via HTTPS for non-localhost deployments.

---

## Core Features

- **Zero-Knowledge Level 5 E2EE:** Files and filenames are encrypted inside the browser via compiled Go-to-WASM modules (`e2e.wasm`, `main.wasm`). Decryption keys reside in the URL `#` fragment and are never transmitted to the server.
- **Flexible Link Expiration:** `5m`, `15m`, `30m`, `1h`, `6h`, `12h`, `24h`, `7d`, `30d`, or custom duration within `[1m, 3650d]` using UTC timestamps (server-enforced independently of background cleanup).
- **Live Expiration Countdown & Status Badges:** Client-side 1s countdown showing `Active`, `Expiring soon`, or `Expired`.
- **Local QR Code Sharing:** In-browser QR generation with Copy Link, Save PNG, security notice, and full `#` fragment preservation (zero external QR APIs).
- **File Activity Dashboard:** Compact strip showing Active Files, Expiring Soon, Total Downloads, Remaining, and Storage Used (zero PII).
- **Password Protection & Download Limits:** Argon2id-hashed download passwords, one-time / N-download caps, manual link revocation, and automatic expired-file cleanup.
- **Responsive Light & Dark UI:** Original FSVS shield+lock branding, blue accent palette, simplified navigation (`Upload`, `Users`, `Status`, `Logout`).
- **Hardened Self-Hosting:** Loopback-default setup wizard (`127.0.0.1`), `HttpOnly`/`SameSite=Lax`/`Secure` (HTTPS) session cookies, CSRF protection, pure-Go SQLite (`CGO_ENABLED=0`), non-root Docker image (`uid 10001`).

---

## Screenshots

| Login (Dark) | Login (Light) |
| :---: | :---: |
| ![Login Dark](docs/screenshots/01-login-dark.png) | ![Login Light](docs/screenshots/02-login-light.png) |

| Dashboard & Activity (Dark) | Recipient Download (E2EE) |
| :---: | :---: |
| ![Dashboard Dark](docs/screenshots/04-dashboard-dark.png) | ![Recipient Download](docs/screenshots/09-recipient-download.png) |

| E2E Setup (Key Redacted) | Expired Link |
| :---: | :---: |
| ![E2E Setup](docs/screenshots/03-e2e-setup.png) | ![Expired Link](docs/screenshots/08-expired-link.png) |

---

## Architecture & Tech Stack

- **Backend:** Go `1.27.5` (`CGO_ENABLED=0`, stripped static binary), `net/http`, pure-Go SQLite (`modernc.org/sqlite`), local filesystem storage.
- **Client Cryptography:** Go-to-WASM (`e2e.wasm`, `main.wasm`), AES-256-GCM streaming (`sio-go`), Argon2id password hashing.
- **Frontend:** Server-rendered HTML templates + vanilla JavaScript + lightweight CSS (`fsvs-theme.css`) + local `qrcode.min.js`.
- **Container & TLS:** Multi-stage `alpine:3.23` image (`108 MB`, `tini`, non-root `uid 10001`) + optional Caddy 2 HTTPS reverse proxy.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the full design and E2EE data-flow overview.

---

## Quick Start

### Option A: Docker Compose (Recommended — Localhost)

```bash
cp .env.example .env
# Edit .env to set your initial deployment password (do NOT commit .env)
docker compose up -d
docker compose logs -f fsvs
```

Open `http://127.0.0.1:53842/admin`. See [DEPLOYMENT.md](DEPLOYMENT.md) for first-start initialization, Caddy HTTPS (`compose.prod.yaml` + `Caddyfile.example`), and upgrades.

### Option B: Windows Native Build

```powershell
# Requires Go 1.27.5+
go generate ./...
$env:CGO_ENABLED = "0"
go build -trimpath -ldflags="-s -w" -o .\fsvs.exe github.com/forceu/gokapi/cmd/gokapi

# Pre-create config/config.json bound to 127.0.0.1:53842 (see DEVELOPMENT.md)
.\fsvs.exe --deployment-password "<STRONG_PASSWORD>"
.\fsvs.exe
```

### Option C: Linux Native Build

```bash
go generate ./...
CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o ./fsvs github.com/forceu/gokapi/cmd/gokapi
chmod +x ./fsvs
./fsvs --deployment-password "<STRONG_PASSWORD>"
./fsvs
```

### Optional HTTPS Deployment (Caddy)

```bash
# Configure your domain & ServerUrl in .env and Caddyfile
docker compose -f compose.yaml -f compose.prod.yaml up -d
```

`Caddyfile.example` enforces automatic TLS, HSTS, security headers, HTTP `403` on `/setup*`, and `flush_interval -1` for SSE/large uploads.

---

## Backup & Recovery

Consistent cold and online SQLite WAL-safe backup/restore procedures are documented in [BACKUP_RESTORE.md](BACKUP_RESTORE.md). Full E2EE cold backup → clean restore → original share link decryption has been verified in CI with exact SHA-256 integrity matching.

---

## Verified Performance & Testing Summary

| Check | Result |
| --- | --- |
| **FSVS CI (Ubuntu + Windows)** | PASS (`go vet`, `go generate`, build, `go test`) |
| **Upstream Unit Tests** | PASS (`awsmock`, `noaws`, `integration`, `awstest`) |
| **CGO Race Detector** | PASS (`0` data races across 5 critical packages) |
| **`govulncheck ./...`** | PASS (`0` reachable vulnerabilities on Go `1.27.5`) |
| **Trivy Container Scan** | **`0 HIGH, 0 CRITICAL`** (`108 MB` image) |
| **Docker Runtime & Startup** | `1,216 ms` startup, `29.8 MiB / 512 MiB` idle RAM, `uid=10001` |
| **Cross-Browser E2EE** | Chromium **5/5**, Firefox **1/1**, WebKit **1/1** (SHA-256 exact match, 0 leaks) |
| **Trusted Caddy HTTPS E2EE** | PASS (`ignore_https_errors=False`, `Secure`+`HttpOnly` cookie, SHA-256 exact match) |
| **Large-File Browser E2EE** | `1 MB` (`0.53s`/`1.12s`), `10 MB` (`1.38s`/`2.00s`), `50 MB` (`5.85s`/`8.24s`), `95 MB` (`10.51s`/`14.50s`), SHA-256 match |
| **Upload Limit Boundary (`100 MB`)** | `101 MB` rejected safely; exact `100 MiB` plaintext returns `400` under E2EE framing overhead |
| **Bounded HTTP Load** | `25` clients / `0` errors; peak `904.8 RPS` at 10 clients |
| **Concurrent 1-Time Download** | `10` workers → `1 × HTTP 200`, `9 × HTTP 404` |
| **`sio-go` AES-256-GCM (local)** | `250.3/596.9 MB/s` (1 MB), `398.6/425.9 MB/s` (10 MB), `373.6/490.6 MB/s` (100 MB) |

---

## Supported Platforms

- **Runtime-verified:** Windows `amd64` (native + Playwright), Linux `amd64` (native + Docker + Caddy + Playwright).
- **Cross-compile targets (`.github/workflows/fsvs-release.yml`):** `windows/amd64`, `linux/amd64`, `linux/arm64`, `darwin/amd64`, `darwin/arm64`. *(Cross-compilation alone does not guarantee runtime verification on ARM64/macOS.)*

---

## Known Limitations

- Default configured upload cap in sample configs is `100 MB` (`MaxFileSizeMB`); because Level 5 E2EE chunk encryption adds small framing/auth-tag overhead, an exact `100 MiB` plaintext file is rejected (`400 Bad Request`). Set `MaxFileSizeMB` slightly higher (e.g., `105`) if you need to accept full `100 MiB` E2EE uploads.
- Docker Engine tests execute on GitHub Actions `ubuntu-latest` (local Windows test host does not run Docker).
- Levels 2 & 4 (`scrypt` `N=1048576`) require ~1 GiB RAM during password unlock (not used by Level 5 E2EE).
- No independent third-party security audit has been performed.

---

## Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md) — System architecture, Level 5 E2EE flow, expiring links
- [DEPLOYMENT.md](DEPLOYMENT.md) — Windows, Linux, Docker Compose, and Caddy HTTPS setup
- [BACKUP_RESTORE.md](BACKUP_RESTORE.md) — WAL-safe backup, encryption, and recovery guide
- [DEVELOPMENT.md](DEVELOPMENT.md) — Build, configuration, API, and test commands
- [SECURITY.md](SECURITY.md) — Security policy, audit findings, and hardening status
- [CHANGELOG.md](CHANGELOG.md) — FSVS changes relative to upstream Gokapi
- [RELEASE_NOTES_v1.0.0.md](RELEASE_NOTES_v1.0.0.md) — Draft v1.0.0 release notes
- [PROJECT_STATUS.md](PROJECT_STATUS.md) — Full milestone and verification tracker

---

## Contributing & License

Contributions are welcome via pull request. Please preserve AGPL-3.0 licensing, upstream Gokapi attribution, and keep credentials/runtime databases/local notes out of commits.

- **License:** [AGPL-3.0](LICENSE.md)
- **Upstream Gokapi:** https://github.com/Forceu/Gokapi
- **Upstream Docs:** https://gokapi.readthedocs.io/
