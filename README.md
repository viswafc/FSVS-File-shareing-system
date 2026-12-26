# FSVS — Self-Hosted Encrypted File Sharing System with Expiring Links

FSVS is a simplified, security-focused, self-hosted file sharing system with expiring links and client-side end-to-end encryption (Level 5 E2EE), built on top of **[Gokapi](https://github.com/Forceu/Gokapi)** (`v2.2.5-dev`).

> **Upstream Attribution & License:**  
> FSVS derives from **Gokapi** by Forceu (https://github.com/Forceu/Gokapi).  
> Licensed under **AGPL-3.0** — see [LICENSE.md](LICENSE.md). All original Gokapi source code, documentation, and copyright notices are preserved.

## Core Features

- **Level 5 End-to-End Encryption** via compiled Go-to-WASM modules (`e2e.wasm`, `main.wasm`) — zero plaintext uploaded, decryption key stays in the URL `#` fragment
- **Flexible Link Expiration** (`5m`, `15m`, `30m`, `1h`, `6h`, `12h`, `24h`, `7d`, `30d`, or custom duration within `[1m, 3650d]`, UTC timestamps)
- **Live Expiration Countdown** & status badges (`Active`, `Expiring soon`, `Expired`)
- **Local QR Code Sharing** (Copy Link, Save PNG, zero external QR APIs, full E2EE fragment preserved)
- **File Activity Dashboard** (Active Files, Expiring Soon, Total Downloads, Remaining, Storage Used)
- **Password-Protected Downloads** (Argon2id hashed) & **Download Count Limits**
- **Modern Responsive UI** with light & dark themes, FSVS shield logo, and blue accent palette
- **Hardened Baseline** — loopback-default setup wizard (`127.0.0.1`), `HttpOnly`/`SameSite=Lax`/`Secure` (HTTPS) session cookies, CSRF protection, pure-Go SQLite (`CGO_ENABLED=0`)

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

## Quick Start

```powershell
# 1. Generate static assets and compile both WASM modules
go generate ./...

# 2. Build stripped server binary (no CGO required)
$env:CGO_ENABLED = "0"
go build -ldflags="-s -w" -o ./gokapi.exe github.com/forceu/gokapi/cmd/gokapi

# 3. Create config/config.json bound to 127.0.0.1:53842 (see DEVELOPMENT.md)
# 4. Initialize superadmin password
.\gokapi.exe --deployment-password "<STRONG_PASSWORD>"

# 5. Start locally
.\gokapi.exe
```

Open `http://127.0.0.1:53842/admin`. **Never expose development instances (`UseSsl: false`) publicly.**

## Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md) — System architecture, Level 5 E2EE flow, expiring links
- [DEVELOPMENT.md](DEVELOPMENT.md) — Build, configuration, API, and test commands
- [SECURITY.md](SECURITY.md) — Security policy, audit findings, and hardening notes
- [PROJECT_STATUS.md](PROJECT_STATUS.md) — Verified test results, Playwright E2EE evidence, and benchmarks

## Upstream Gokapi

- Repository: https://github.com/Forceu/Gokapi
- Documentation: https://gokapi.readthedocs.io/
