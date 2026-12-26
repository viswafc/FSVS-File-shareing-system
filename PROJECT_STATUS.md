# FSVS — Project Status

**Project:** FSVS — Self-Hosted Encrypted File Sharing System with Expiring Links  
**Official Repository:** `https://github.com/viswafc/FSVS-File-shareing-system.git`  
**Upstream Base:** `https://github.com/Forceu/Gokapi` (`v2.2.5-dev`)  
**License:** AGPL-3.0 (preserved in `LICENSE.md`)  
**Verified Baseline:** `main` at `f99722a4904ed7ca21b82efbbd79cc269980d523`  
**Active Branch:** `feat/fsvs-phase4` (under feature freeze — Docker packaging & deployment)  
**Last Updated:** 2026-12-26

---

## Phase 4 Status Summary

| Milestone | Status | Notes |
|---|---|---|
| **4.1 Deployment Baseline** | **PASS** | Branched `feat/fsvs-phase4` from `main` (`f99722a`); confirmed Docker/Podman are **not installed** on the local Windows host |
| **4.2 Docker Packaging** | **PASS (CI-verified)** | Hardened multi-stage `Dockerfile` (`golang:1.27.5-alpine` + `alpine:3.23` with `apk upgrade --no-cache`, WASM build, stripped `CGO_ENABLED=0` binary, non-root `fsvs` `10001:10001`, `tini`, `HEALTHCHECK`, `LICENSE.md`) + `.dockerignore` |
| **4.3 Docker Compose** | **PASS** | Added `compose.yaml` (`127.0.0.1:53842:53842`, named volumes, healthcheck, resource limits, `no-new-privileges`, `cap_drop: ALL`) + `.env.example` |
| **4.4 First-Start Experience** | **PASS** | Documented safe bootstrap (`GOKAPI_ALLOW_EXTERNAL_SETUP=false` default, `--deployment-password` flow, no hardcoded credentials) |
| **4.5 HTTPS Deployment** | **PASS (CI-verified)** | Optional `compose.prod.yaml` and `Caddyfile.example` verified in CI with trusted Caddy internal CA (`ignore_https_errors=False` in Chromium, `Secure`+`HttpOnly`+`SameSite=Lax` cookie, `/setup*` `403`, HSTS/nosniff/DENY, spoofed headers blocked, E2EE SHA-256 exact match) |
| **4.6 Backup & Recovery** | **PASS (CI-verified)** | Full E2EE Upload → Cold WAL-safe backup → Clean restore → Original share link decrypt → **exact SHA-256 match** verified in GitHub Actions |
| **4.7 Installation Guide** | **PASS** | Created `DEPLOYMENT.md` covering Windows native, Docker Desktop, Linux Docker Engine, and optional Caddy HTTPS |
| **4.8 GHCR CI Workflow** | **PASS** | Added `.github/workflows/docker-build.yml` (Buildx `linux/amd64`, `108 MB`, Trivy **`0 HIGH, 0 CRITICAL`**; no stable `v1.0.0` release published) |
| **4.9 Cross-Browser, Load & Deep Verification** | **PASS** | Chromium (5/5 multitype), Firefox (1/1), WebKit (1/1) E2EE passed; bounded load (`25` clients, `0` errors, `904.8 RPS` peak at 10 clients); concurrent 1-time download (`10` workers → `1×200, 9×404`); large-file browser E2EE (`1 MB`, `10 MB`, `50 MB`); failure recovery (wrong key, unauth redirect, corrupted ciphertext); CGO `-race` (`0` races across 5 critical packages) |
| **4.9 `bigfile` History & Screenshot Audit** | **PASS** | Confirmed `7e85aa6:internal/storage/bigfile` was a 20 MiB synthetic test fixture (zero secrets; git history left intact). All 10 screenshots verified clean (`03-e2e-setup.png` key redacted). |
| **4.10 Documentation & PR** | **PASS** | Updated `PROJECT_STATUS.md`, `SECURITY.md`, `CHANGELOG.md`, `RELEASE_NOTES_v1.0.0.md`, created `DEPLOYMENT.md` & `BACKUP_RESTORE.md`; PR #2 open (`feat/fsvs-phase4` → `main`). |

---

## Verified Test & Measurement Results

- **Cross-browser E2EE (isolated Playwright):**
  - Chromium: **5/5 PASS** (`fsvs_verify.txt`, `sample binary.bin` 64 KB, `empty_file.txt`, `doc with spaces.pdf`, `unicode_файл_测试.txt`).
  - Firefox: **1/1 PASS** (`fsvs_verify.txt`).
  - WebKit: **1/1 PASS** (`fsvs_verify.txt`).
  - All: exact SHA-256 match, `FragmentLeaked=False`, `PlaintextLeaked=False`, `ConsoleErrors=0`.
- **Large-file browser E2EE (Chromium, local Windows):**
  - `1 MB`: enc+upload `0.53s` (`1.9 MB/s`), dl+dec `1.12s` (`0.9 MB/s`), SHA-256 match.
  - `10 MB`: enc+upload `1.38s` (`7.2 MB/s`), dl+dec `2.00s` (`5.0 MB/s`), SHA-256 match.
  - `50 MB`: enc+upload `5.85s` (`8.5 MB/s`), dl+dec `8.24s` (`6.1 MB/s`), SHA-256 match.
  - `95 MB`: enc+upload `10.51s` (`9.0 MB/s`), dl+dec `14.50s` (`6.6 MB/s`), SHA-256 match.
  - Boundary (`MaxFileSizeMB=100`): `101 MB` rejected safely; exact `100 MiB` plaintext returns `400 Bad Request` due to E2EE ciphertext framing overhead.
- **Bounded HTTP load (`tests/e2e/test_fsvs_load.py`, local Windows):**
  - `1` client: `106.5 RPS`, p50 `2.7ms`, p95 `24.2ms`, `0` errors.
  - `5` clients: `520.9 RPS`, p50 `5.2ms`, p95 `9.7ms`, `0` errors.
  - `10` clients: `904.8 RPS`, p50 `8.7ms`, p95 `12.1ms`, `0` errors.
  - `25` clients: `761.2 RPS`, p50 `17.0ms`, p95 `27.6ms`, `0` errors.
  - Concurrent 1-time download (`10` workers): **`1 × HTTP 200`, `9 × HTTP 404`**.
- **Failure recovery (Chromium, local Windows):** Wrong E2EE key rejected, unauthenticated `/admin` redirected to `/login`, corrupted ciphertext rejected.
- **Docker container (GitHub Actions `ubuntu-latest`):** `108 MB` image, `uid=10001(fsvs)`, `1,216 ms` startup, `29.8 MiB / 512 MiB` idle RAM, Trivy **`0 HIGH, 0 CRITICAL`**.
- **Full E2EE Backup & Restore (GitHub Actions):** Original share link decrypted on clean restored container — exact SHA-256 match.
- **Trusted Caddy HTTPS Browser E2EE (GitHub Actions):** `ignore_https_errors=False` with Caddy internal CA trusted in OS+NSS store — `Secure` + `HttpOnly` cookie, external `https://` share URL, exact SHA-256 match.
- **CGO Race Detector & `govulncheck` (GitHub Actions `ubuntu-latest`, run `51894430201`):** **PASS** (0 data races across `internal/storage`, `internal/storage/chunking`, `sqlite`, `sessionmanager`, `fileupload`; `govulncheck ./...` exit `0` on Go `1.27.5`).
- **`sio-go` AES-256-GCM throughput (Phase 3.5 local Windows):** 1 MB `250.3 / 596.9 MB/s`, 10 MB `398.6 / 425.9 MB/s`, 100 MB `373.6 / 490.6 MB/s` (enc / dec).
- **Windows stripped binary:** `58,678,784` bytes (`CGO_ENABLED=0`, `-ldflags="-s -w"`).

---

## Remaining Limitations

- Docker Engine is not installed on the local Windows machine; container runtime, backup/restore, and Caddy HTTPS tests run reproducibly on GitHub Actions `ubuntu-latest`.
- Do not merge PR #2, publish `v1.0.0`, or start Phase 5 without explicit owner approval.
