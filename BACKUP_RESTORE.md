# FSVS — Backup and Recovery Guide

## What Must Be Backed Up

1. **SQLite database:** `/app/data/gokapi.sqlite` (contains users, file metadata, expiration timestamps, download counters, and the encrypted E2E file index).
2. **Encrypted file storage:** `/app/data/` (content-addressed encrypted blobs).
3. **Configuration:** `/app/config/config.json` (server settings, encryption level, salts).

> **CRITICAL — WAL Consistency:**  
> FSVS runs SQLite in **WAL mode** (`gokapi.sqlite-wal` and `gokapi.sqlite-shm`). **Do not simply copy `gokapi.sqlite` while the server is running**, as recent writes may still reside in the WAL file.

---

## Consistent Backup Procedure

### Option 1: Cold Backup (Recommended & Simplest)

```bash
# 1. Stop FSVS so SQLite checkpoints WAL cleanly
docker compose stop fsvs

# 2. Archive config + data volumes
mkdir -p backups
TS=$(date -u +%Y%m%dT%H%M%SZ)
docker run --rm \
  -v fsvs_fsvs-config:/config:ro \
  -v fsvs_fsvs-data:/data:ro \
  -v "$(pwd)/backups:/backup" \
  alpine:3.23 tar -czf "/backup/fsvs-backup-${TS}.tar.gz" -C / config data

# 3. Restart FSVS
docker compose start fsvs
```

### Option 2: Online SQLite Snapshot (Minimal Downtime)

If `sqlite3` is installed on the host/container:

```bash
sqlite3 data/gokapi.sqlite ".backup 'backups/gokapi-consistent.sqlite'"
```

Or using SQL:

```sql
VACUUM INTO 'backups/gokapi-consistent.sqlite';
```

Then back up `config/config.json` and the encrypted blobs in `data/`.

---

## Backup Encryption & Storage Security

- **Encrypt backup archives before storing off-host** (e.g., `age`, `gpg`, or encrypted object storage).
- Restrict permissions (`chmod 600 backups/*.tar.gz*`).
- Store backups separately from the host running FSVS.
- Never commit backups to Git or upload them to public buckets.

---

## Restore Procedure

```bash
# 1. Stop FSVS
docker compose stop fsvs

# 2. Restore archive into volumes (adjust volume names if project name differs)
docker run --rm \
  -v fsvs_fsvs-config:/config \
  -v fsvs_fsvs-data:/data \
  -v "$(pwd)/backups:/backup:ro" \
  alpine:3.23 sh -c "rm -rf /config/* /data/* && tar -xzf /backup/fsvs-backup-<TS>.tar.gz -C /"

# 3. Fix ownership for non-root runtime user (uid/gid 10001)
docker run --rm \
  -v fsvs_fsvs-config:/config \
  -v fsvs_fsvs-data:/data \
  alpine:3.23 chown -R 10001:10001 /config /data

# 4. Restart FSVS and verify health
docker compose up -d
docker compose ps
```

---

## E2EE Key Recovery Limitations

Under **Level 5 End-to-End Encryption**:
- **The server never possesses the user's E2EE master key or per-file decryption keys.**
- Restoring the database and storage blobs restores **ciphertext** and the encrypted metadata index, **not** plaintext access.
- **Users are solely responsible for safeguarding their E2EE recovery password** (displayed once during `/e2eSetup`) and sharing links.
- If the E2EE recovery password is lost and browser storage is cleared, **existing encrypted files cannot be recovered**.
