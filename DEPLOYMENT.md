# FSVS — Deployment Guide

FSVS is a single-binary self-hosted encrypted file sharing system with expiring links (derived from [Gokapi](https://github.com/Forceu/Gokapi), AGPL-3.0). It uses **SQLite** and **local filesystem storage** — no Redis, PostgreSQL, or extra services are required.

---

## Option A: Windows Native Executable

```powershell
# 1. Build WASM modules and stripped executable
go generate ./...
$env:CGO_ENABLED = "0"
go build -ldflags="-s -w" -o ./gokapi.exe github.com/forceu/gokapi/cmd/gokapi

# 2. Create config/config.json bound to 127.0.0.1:53842 (see DEVELOPMENT.md)
# 3. Initialize superadmin account
.\gokapi.exe --deployment-password "<STRONG_PASSWORD>"

# 4. Run locally
.\gokapi.exe
```

Open `http://127.0.0.1:53842/admin`.

---

## Option B & C: Docker Desktop (Windows/macOS) or Linux Docker Engine

```bash
# 1. Copy example env file and review settings
cp .env.example .env

# 2. Start FSVS bound to localhost only (127.0.0.1:53842)
docker compose up -d

# 3. Check container health & logs
docker compose ps
docker compose logs -f fsvs
```

### Safe First-Start Bootstrap (No Public Setup Wizard)

By default, FSVS binds its initial setup wizard to **`127.0.0.1:53842`** (`GOKAPI_ALLOW_EXTERNAL_SETUP=false`) so an unauthenticated setup page can never be exposed accidentally.

To initialize cleanly inside Docker:

```bash
# Option 1 (recommended): Pre-seed config.json inside the fsvs-config volume
#   pointing to sqlite:///app/data/gokapi.sqlite, Method: 0 (internal auth),
#   Encryption.Level: 5 (E2EE), Port: ":53842" (host port stays bound to 127.0.0.1!)
#   Then initialize the admin password without hardcoding it in compose.yaml:
docker compose run --rm fsvs /app/gokapi --deployment-password "<STRONG_PASSWORD>"
docker compose up -d

# Option 2 (isolated local machine only): Temporarily enable setup wizard on localhost port
#   (still bound to host 127.0.0.1:53842 via compose.yaml):
GOKAPI_ALLOW_EXTERNAL_SETUP=true docker compose up -d
# Visit http://127.0.0.1:53842/setup, complete setup, then unset the variable and restart:
docker compose up -d
```

### Day-2 Operations

```bash
# Stop FSVS
docker compose down

# Update image & recreate container (volumes persist)
docker compose pull
docker compose up -d

# View logs
docker compose logs -f fsvs

# Uninstall (STOP ONLY — keeps persistent data)
docker compose down

# DESTRUCTIVE uninstall (permanently deletes config, SQLite DB, and encrypted files)
docker compose down -v
```

---

## Option D: Optional HTTPS Reverse Proxy (Caddy)

> **Never expose FSVS over plain HTTP to the internet.** HTTPS is required for confidential credentials, `Secure` session cookies, and browser WebCrypto/WASM security contexts.

```bash
cp .env.example .env
cp Caddyfile.example Caddyfile
# Edit Caddyfile: replace share.example.com with your domain
# Edit config/config.json: set ServerUrl to "https://share.example.com/" (enables Secure cookies)

docker compose -f compose.yaml -f compose.prod.yaml up -d
```

Key protections in `Caddyfile.example`:
- Automatic TLS termination and HSTS header.
- Blocks `/setup` and `/setup/*` (`HTTP 403`).
- `flush_interval -1` for SSE (`/uploadStatus`) and large streaming downloads.
- `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`.
- Browsers never transmit URL `#` fragments (which carry E2EE decryption keys) to the proxy or server.

---

## Resource Requirements

- **Minimum:** 1 vCPU, 256 MB RAM (512 MB limit in `compose.yaml`), 100 MB disk + encrypted file storage.
- **Recommended:** 2 vCPU, 512 MB RAM, SSD storage.
- **Note:** Encryption levels 2 & 4 (`scrypt N=1048576`) require ~1 GiB RAM during password unlock; **Level 5 E2EE** (default) does not.
