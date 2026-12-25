# FSVS — Development Guide

## Requirements

- **Go:** `1.27.4+` (verified with `go1.27.5` on `windows/amd64`)
- **CGO:** Not required (`CGO_ENABLED=0`; pure-Go SQLite via `modernc.org/sqlite`)
- **Git:** For cloning and branch management
- **Optional:** Docker / Podman for containerized builds

## Setup & Build

From the repository root:

```powershell
# 1. Generate static assets, copy wasm_exec.js/openapi.json, minify JS/CSS, and compile both WASM modules
go generate ./...

# 2. Build the server binary (Windows)
$env:CGO_ENABLED = "0"
go build -o ./gokapi.exe github.com/forceu/gokapi/cmd/gokapi

# Linux / macOS:
# CGO_ENABLED=0 go build -o ./gokapi github.com/forceu/gokapi/cmd/gokapi
```

### WASM Compilation Details

`go generate ./...` executes `build/go-generate/buildWasm.go`, which runs:

```powershell
$env:GOOS = "js"; $env:GOARCH = "wasm"
go build -o internal/webserver/web/main.wasm github.com/forceu/gokapi/cmd/wasmdownloader
go build -o internal/webserver/web/e2e.wasm github.com/forceu/gokapi/cmd/wasme2e
```

And `build/go-generate/copyStaticFiles.go` copies `GOROOT/lib/wasm/wasm_exec.js`, `go.mod`, and `openapi.json`.

## Local Configuration (SQLite + Internal Auth + Level 5 E2EE)

To avoid exposing the unauthenticated initial setup wizard on all interfaces, create `config/config.json` directly (git-ignored):

```json
{
  "Authentication": {
    "Method": 0,
    "Username": "fsvsadmin",
    "OnlyRegisteredUsers": true
  },
  "Port": "127.0.0.1:53842",
  "ServerUrl": "http://127.0.0.1:53842/",
  "RedirectUrl": "http://127.0.0.1:53842/login",
  "PublicName": "FSVS",
  "DataDir": "data",
  "DatabaseUrl": "sqlite://data/gokapi.sqlite",
  "ConfigVersion": 23,
  "MaxFileSizeMB": 100,
  "MaxMemory": 50,
  "ChunkSize": 45,
  "MaxParallelUploads": 3,
  "Encryption": {
    "Level": 5
  },
  "UseSsl": false,
  "PicturesAlwaysLocal": true,
  "SaveIp": false,
  "IncludeFilename": false
}
```

## Running Locally

```powershell
# Initialize superadmin password (exits after saving Argon2id hash to SQLite)
.\gokapi.exe --deployment-password "<STRONG_PASSWORD>"

# Start server on http://127.0.0.1:53842/admin
.\gokapi.exe
```

## Running Tests

```powershell
# Full automated test suite (uses AWS mock)
go test ./... -parallel 8 --tags=test,awsmock

# Targeted package test
go test -count=1 --tags=test,awsmock ./internal/configuration/database/provider/sqlite
```

## API Usage Note

- Most REST API endpoints read parameters from **HTTP headers** (e.g., `apikey`, `id`, `friendlyName`, `increaseCounter`).
- **`POST /api/files/add` reads `password`, `expiryDays`, and `allowedDownloads` from multipart form fields**, not HTTP headers.
- Obtain a short-lived, least-privilege API token after session login via `POST /auth/token` with a `permission:` header (e.g., `PERM_VIEW,PERM_UPLOAD,PERM_DOWNLOAD,PERM_EDIT,PERM_DELETE`).

## Branching & Upstream Sync

- Upstream remote: `https://github.com/Forceu/Gokapi.git`
- FSVS remote: `https://github.com/viswafc/FSVS-File-shareing-system.git`
- Keep `config/`, `data/`, `*.exe`, `*.wasm`, `*.sqlite*`, and `.env` untracked.
