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
| **4.2 Docker Packaging** | **PASS (CI-verified)** | Hardened multi-stage `Dockerfile` (`golang:1.27.4-alpine` + `alpine:3.23`, WASM build, stripped `CGO_ENABLED=0` binary, non-root `fsvs` `10001:10001`, `tini`, `HEALTHCHECK`, `LICENSE.md`) + `.dockerignore` |
| **4.3 Docker Compose** | **PASS** | Added `compose.yaml` (`127.0.0.1:53842:53842`, named volumes, healthcheck, resource limits, `no-new-privileges`, `cap_drop: ALL`) + `.env.example` |
| **4.4 First-Start Experience** | **PASS** | Documented safe bootstrap (`GOKAPI_ALLOW_EXTERNAL_SETUP=false` default, `--deployment-password` flow, no hardcoded credentials) |
| **4.5 HTTPS Deployment** | **PASS** | Added optional `compose.prod.yaml` and `Caddyfile.example` (TLS termination, blocks `/setup*`, `flush_interval -1` for SSE/large uploads, security headers) |
| **4.6 Backup & Recovery** | **PASS** | Created `BACKUP_RESTORE.md` (cold backup & online WAL-safe `.backup`/`VACUUM INTO`, backup encryption, non-root restore chown, E2EE recovery limits) |
| **4.7 Installation Guide** | **PASS** | Created `DEPLOYMENT.md` covering Windows native, Docker Desktop, Linux Docker Engine, and optional Caddy HTTPS |
| **4.8 GHCR CI Workflow** | **PASS** | Added `.github/workflows/docker-build.yml` (Buildx `linux/amd64`, image size report, Trivy HIGH/CRITICAL scan; no stable `v1.0.0` release published) |
| **4.9 Local Docker Runtime Test** | **BLOCKED (Host)** | Docker Engine is not installed on this Windows host; image build is verified by GitHub Actions `docker-build.yml`. Local runtime/compose/backup-restore container execution requires a host with Docker. |
| **4.9 `bigfile` History & Screenshot Audit** | **PASS** | Confirmed `7e85aa6:internal/storage/bigfile` was a 20 MiB synthetic test fixture (zero secrets; git history left intact). All 10 screenshots verified clean (`03-e2e-setup.png` key redacted). |
| **4.10 Documentation & PR** | **PASS** | Updated `PROJECT_STATUS.md`, created `DEPLOYMENT.md` & `BACKUP_RESTORE.md`, pushing `feat/fsvs-phase4` and opening PR into `main`. |

---

## Verified Test & Measurement Baseline (Phase 3.5)

- **Browser E2EE (isolated Playwright Chromium):** Exact SHA-256 match (`746b22f5bee167532c98aeb2c1d9c1051530ed66230daf741907c76b6dee4298`), zero plaintext in `/uploadChunk`, zero URL fragment leakage, `0` console errors.
- **`sio-go` AES-256-GCM throughput:** 1 MB `250.3 / 596.9 MB/s`, 10 MB `398.6 / 425.9 MB/s`, 100 MB `373.6 / 490.6 MB/s` (enc / dec).
- **Windows stripped binary:** `58,678,784` bytes (`CGO_ENABLED=0`, `-ldflags="-s -w"`).
- **GitHub Actions on `main`:** `FSVS CI` (Ubuntu + Windows) and upstream `Compile and run unit tests` both **PASS**.

---

## Remaining Limitations

- Local container runtime test (starting `docker compose up -d` and testing live restart/backup/restore/Caddy HTTPS) was not executed locally because Docker is not installed on this Windows machine.
- GitHub Actions `docker-build.yml` validates the actual production `Dockerfile` build and reports image size & Trivy scan results without publishing a public `v1.0.0` release.
- Do not start Phase 5 without explicit approval.
