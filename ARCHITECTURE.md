# FSVS — Architecture

FSVS (Self-Hosted Encrypted File Sharing System with Expiring Links) is built on top of [Gokapi](https://github.com/Forceu/Gokapi) (`v2.2.5-dev`, AGPL-3.0). It runs as a single Go binary with embedded templates, static assets, and two compiled Go-to-WASM cryptographic modules.

## System Overview

```mermaid
flowchart LR
    Client["Browser / REST Client / CLI"]
    WASM["Embedded WASM\nmain.wasm & e2e.wasm"]
    Web["internal/webserver\n(net/http ServeMux)"]
    Auth["authentication\n(Internal / OIDC / Header / Disabled)"]
    API["internal/webserver/api\n(Header & Multipart REST API)"]
    Storage["internal/storage\n(Chunking, Dedup, Expiry, Hotlinks)"]
    Enc["internal/encryption\n(AES-256-GCM + sio-go DARE)"]
    DB["database abstraction\n(SQLite / Redis + dbcache)"]
    FS["Storage backends\n(Local disk / S3-compatible)"]

    Client --> Web
    Client -.-> WASM
    Web --> Auth
    Web --> API
    API --> Storage
    Web --> Storage
    Storage --> Enc
    Storage --> DB
    Storage --> FS
```

## Components

| Directory | Responsibility |
|---|---|
| `cmd/gokapi` | Main server entry point, flags, startup sequence, graceful shutdown |
| `cmd/cli-uploader` | CLI uploader client for the REST API |
| `cmd/wasmdownloader` | Compiled to `internal/webserver/web/main.wasm` — streaming AES-256-GCM decryption (`GokapiDecrypt`, `GokapiEncrypt`) |
| `cmd/wasme2e` | Compiled to `internal/webserver/web/e2e.wasm` — client-side E2E chunk encryption and encrypted file-index management |
| `internal/configuration` | Config loading (`config/config.json`), Argon2id password hashing, DB connection |
| `internal/configuration/database` | `dbabstraction` interface + `sqlite` (pure-Go `modernc.org/sqlite`) and `redis` providers + `dbcache` write throttling |
| `internal/configuration/setup` | Interactive first-start / `--reconfigure` setup wizard |
| `internal/encryption` | Levels 0–5 encryption engine (`scrypt`, AES-256-GCM, `sio-go` streaming chunks) |
| `internal/encryption/end2end` | E2E metadata blob serialization (`gob`) and AES-256-GCM encryption |
| `internal/storage` | Upload assembly, SHA-1 deduplication, hotlinks, download counting, expiry & hourly cleanup |
| `internal/storage/chunking` | Resumable chunked uploads (`chunk-<uuid>`) with disk free-space guard |
| `internal/storage/filesystem` | Local disk driver and optional S3-compatible driver |
| `internal/webserver` | HTTP server, route registration, embedded templates/static/WASM, SSE upload/download events |
| `internal/webserver/api` | Permission-bitmask REST API (`/api/...`) and unpublished E2E metadata routes (`/e2e/...`) |
| `internal/webserver/authentication` | Session manager, CSRF tokens, internal auth, OIDC, reverse-proxy header auth |

## Encryption Architecture (Level 5 E2EE)

Gokapi supports 6 encryption levels (`0` plaintext, `1–2` local server-side, `3–4` full server-side, `5` client-side end-to-end). FSVS baseline uses **Level 5 (`EndToEndEncryption`)**:

1. **Key generation:** The browser generates a 32-byte random master key inside `e2e.wasm`.
2. **Per-file encryption:** Each uploaded file gets its own random 32-byte key and is encrypted client-side in streaming chunks via `sio-go` (AES-256-GCM) before upload.
3. **Encrypted index:** File metadata (`Uuid`, `Id`, `Filename`, `Cipher`) is `gob`-encoded and AES-256-GCM encrypted with the user's E2E master key, then synced via `/api/e2e/mutex/lock`, `/api/e2e/set`, `/api/e2e/get`, and `/api/e2e/mutex/unlock`.
4. **Sharing links:** Download links encode `{Filename, Cipher}` in base64 inside the URL `#` fragment, which browsers do not transmit to the server in HTTP requests.
5. **Decryption:** `main.wasm` downloads ciphertext and streams decrypted plaintext in 1 MB chunks via `ReadableStream`.

## Expiring Link Behavior

- Every file specifies `ExpireAt` (timestamp or `UnlimitedTime`) and `DownloadsRemaining` (count or `UnlimitedDownloads`).
- `ServeFile` locks a per-file mutex (`apimutex.TypeMetaData`), rechecks `DownloadsRemaining`, atomically updates the counter in SQLite/Redis, logs the download, and broadcasts updates via SSE.
- `storage.CleanUp(true)` runs at startup and every hour:
  - Skips expired files while an active download is tracked in `downloadstatus`.
  - Deletes backing blobs only when no other metadata record references the same `SHA1`.
  - Cleans temporary `upload*` and `chunk-*` files older than 24 hours, plus orphaned hotlinks, API keys, and file requests.
- `DELETE /api/files/delete` marks a file expired immediately and triggers cleanup asynchronously (or after `delay` seconds).

## FSVS-Specific Modifications (Phase 1 Stabilization)

1. `internal/configuration/database/provider/sqlite/Sqlite.go`: Set `SetMaxOpenConns(1)` and `SetMaxIdleConns(1)` to serialize in-process SQLite pool access and prevent `SQLITE_BUSY` panics under concurrent writes on Windows.
2. `internal/webserver/ssl/Ssl.go`: Added missing `defer file.Close()` in `getDaysRemaining()` to prevent leaking the certificate file handle (which blocked deletion on Windows).
3. `internal/storage/filesystem/localstorage/Localstorage.go`: Normalized `config.DataPath` with `filepath.Clean` before appending `os.PathSeparator` to prevent mixed separators (e.g., `test2/\`) on Windows.
4. `internal/storage/filesystem/localstorage/Localstorage_test.go`: Updated separator expectations to use `filepath.FromSlash(...)` for cross-platform accuracy.
5. `.gitignore`: Expanded to exclude Windows binaries (`*.exe`), SQLite databases/WAL/SHM, certificates/keys, logs, and `.env.*` variants.
6. Documentation: Added `ARCHITECTURE.md`, `DEVELOPMENT.md`, `PROJECT_STATUS.md`, and updated `SECURITY.md` and `README.md` with FSVS baseline details and upstream attribution.
