# FSVS — Self-Hosted Encrypted File Sharing System with Expiring Links

FSVS is a simplified, security-focused, self-hosted file sharing system with expiring links and client-side end-to-end encryption (Level 5 E2EE), built on top of **[Gokapi](https://github.com/Forceu/Gokapi)** (`v2.2.5-dev`).

> **Upstream Attribution & License:**  
> FSVS derives from **Gokapi** by Forceu (https://github.com/Forceu/Gokapi).  
> Licensed under **AGPL-3.0** — see [LICENSE.md](LICENSE.md). All original Gokapi source code, documentation, and copyright notices are preserved.

## Core Features

- **Expiring file shares** (by download count and/or expiry duration)
- **End-to-end encryption (Level 5)** via compiled Go-to-WASM modules (`e2e.wasm`, `main.wasm`)
- **Password-protected downloads** (Argon2id hashed)
- **Local filesystem storage & SQLite database** (pure Go, no CGO required)
- **Internal user authentication** with CSRF protection and scoped API tokens
- **Automatic cleanup** of expired shares, temporary chunks, and orphaned metadata
- **Optional upstream capabilities** (S3-compatible storage, OIDC, Redis, REST API) — disabled by default in FSVS baseline config

## Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md) — System overview, Level 5 E2EE flow, expiring links, and FSVS modifications
- [DEVELOPMENT.md](DEVELOPMENT.md) — Requirements, WASM build, local config, execution, and test commands
- [SECURITY.md](SECURITY.md) — Security policy, Phase 1 audit findings, and Phase 2 hardening backlog
- [PROJECT_STATUS.md](PROJECT_STATUS.md) — Phase 1 status, verification matrix, test results, and known limitations

## Quick Start (Local Development)

```powershell
# 1. Generate static assets and compile both WASM modules
go generate ./...

# 2. Build the server binary (no CGO required)
$env:CGO_ENABLED = "0"
go build -o ./gokapi.exe github.com/forceu/gokapi/cmd/gokapi

# 3. Create config/config.json (see DEVELOPMENT.md) bound to 127.0.0.1:53842
# 4. Initialize superadmin account
.\gokapi.exe --deployment-password "<STRONG_PASSWORD>"

# 5. Start locally
.\gokapi.exe
```

Open `http://127.0.0.1:53842/admin` in your browser. **Do not expose development instances (`UseSsl: false`) publicly.**

## Upstream Gokapi

For full upstream documentation, Docker images, and donation links, visit:
- Repository: https://github.com/Forceu/Gokapi
- Documentation: https://gokapi.readthedocs.io/
