# Trial backup Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** One encrypted backup a day of the closed trial, in a folder Ali picks, and one command that restores it.

**Architecture:** A separate `backup` container (compose overlay) with read-only identities writes the files on a schedule. A standard-library host command, `staging-local/backup.py`, sets it up and drives a restore in steps, each in its own container with only the identity it needs. The restore fills a new database beside the live one and swaps only after `app.restore` closes cleanly.

**Tech Stack:** Python 3.12, `cryptography`, `boto3`, PostgreSQL 16 client tools, Docker Compose.

**Spec:** `docs/superpowers/specs/2026-12-22-trial-backup-design.md`

## Global Constraints
- Passphrase 12 characters or more, asked twice, never stored on the computer.
- Files are kept 25 days at most, even the last one; every one from the last 7 days, then one a week.
- Order: database, photos, ledger last. File name `dolab-backup-<UTC>.dolab`.
- Nothing starts the site while a restore is unfinished.
- The existing trial is upgraded without erasing data. No new Python dependency.
- Everything on the host runs on Windows, macOS and Linux with Python 3.10+ and Docker only.

## Review Focus
1. The folder's drive is missing when the trial starts: the trial still starts, with a warning (Task 4).
2. The restore is interrupted (power cut): the site does not start on half the data; the restore can run again or be cancelled (Task 5).
3. `setup.py` was run on the new computer before `restore`: refused with what to do, nothing changed (Task 5).
4. A forged file is put in a synced folder: the public key is not in the file, so it does not open (Task 1).
5. The computer sleeps through 03:33: the backup runs when it wakes (Task 3).

## Files (all under `staging-local/` unless said)
| File | Responsibility |
|---|---|
| `backup_job/sealed.py` | The encrypted stream: keys, write, read |
| `backup_job/archive.py` | What goes in a backup, its manifest, and checking it |
| `backup_job/job.py` | Schedule, folder, retention, status |
| `backup_job/load.py` | The restore's database and storage steps |
| `backup_job/Dockerfile` | PostgreSQL 16 tools plus the API image's Python and packages |
| `backup_job/test_*.py` | Unit tests |
| `backup.py` | Ali's commands: `setup now list check restore undo-restore cancel-restore` |
| `docker-compose.backup.yml` | `backup`, and the restore steps under the `restore` profile |
| `storage/backup-policy.json`, `storage/init.sh` | The read-only storage identity |
| `tunnel.py`, `scheduler.py`, `docker-compose.yml` | Warnings, local generation register |
| `test_backup_stack.py`, `.github/workflows/trial-backup.yml` | The whole cycle, in CI |

### Task 1: The encrypted stream
**Produces:** `public_key(passphrase: str, salt: bytes) -> bytes`; `Writer(raw, public: bytes, salt: bytes, created: str)` (file-like, `.close()` writes the final chunk, `.file_key`); `Reader(raw, *, passphrase=None, file_key=None)` (file-like, `.created`); `read_header(raw) -> dict`; `SealedError`.
- [ ] Tests: round trip at 0 bytes, 1 chunk, chunk+1; wrong passphrase; one changed byte in the header and in each chunk; truncation at a chunk edge; two chunks swapped; bytes after the end; the public key is not in the file.
- [ ] Implement: scrypt (n=2^17, r=8, p=1) to an X25519 key; ephemeral key; HKDF-SHA256; AES-256-GCM over 1 MiB chunks, nonce = 11-byte counter + final flag, header hash as associated data.
- [ ] Tests pass; commit.

### Task 2: The archive
**Consumes:** Task 1. **Produces:** `create(out, *, dump: Path, photos, ledger, env: bytes, facts: dict) -> dict` (manifest); `read(stream, target: Path | None) -> dict`; `BackupError`.
- [ ] Tests: contents come back byte for byte; ledger is read after photos; a photo that vanished is fine when the ledger names it and fails when not; unsafe member names, a missing member and a wrong hash are refused.
- [ ] Implement as a tar stream, `manifest.json` last with size and SHA-256 of each member. Commit.

### Task 3: The job
**Produces:** `python job.py loop|now|status|list`; pure functions `due(now, last_success, last_try)`, `to_delete(files, now)`.
- [ ] Tests: `due` at 03:33 UTC, after sleep, hourly after a failure; `to_delete` over 40 simulated days never keeps a file past 25 days and keeps about 10; foreign files and files with our name but not our header stay; missing marker fails and writes nothing; a full disk leaves no final name; leftovers of ours are removed.
- [ ] Implement: temporary name, fsync, read back with the file key, rename. Drop kept databases after 7 days. Commit.

### Task 4: Identities, overlay, `setup`, `now`, `list`, `check`, warnings
- [ ] `dolab_backup` role: LOGIN, `pg_read_all_data`, CONNECT; made by `setup`, safe to repeat. Storage identity: list and get on both buckets.
- [ ] `tunnel.py` starts `backup` after the site; failure warns and never stops the trial; `stop` stops it.
- [ ] Commit.

### Task 5: `restore`, `undo-restore`, `cancel-restore`
Order: open and check the whole file, compare `.env`, check the schema revision, confirm, mark `.restore-in-progress`, stop the site, load, migrate, `app.restore`, finish (sessions, swap), generation, unmark, start.
- [ ] `app.restore` exit 0 or 1 goes on (1 warns); anything else stops with the live database untouched.
- [ ] Generation = minutes since 2026-01-01 UTC, always above the current one, in `local/restore-generations.json`; the scheduler's `verify` reads it when it exists.
- [ ] Undo runs the same steps on the kept database, with T = when it was taken offline, and brings back photo files removed since.
- [ ] Commit.

### Task 6: The whole cycle, docs
- [ ] `test_backup_stack.py`: spec tests 1, 2, 4, 5 and 8 against the running stack; locally with an S3 emulator, in CI with MinIO.
- [ ] `docs/ops/trial-tunnel.md`, plan 4.10, `docs/WORKLOG.md`. Commit.
