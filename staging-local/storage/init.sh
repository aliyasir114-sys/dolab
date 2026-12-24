#!/bin/sh
# Storage set-up for the local staging (notice #129), run by the "storage-init" service with
# MinIO's administrator. Safe to run again: it creates what is missing and sets the rest again.
#
#   dolab-staging-photos  versions kept; old versions expire after 25 days (ops/storage/
#                         photos-lifecycle.json, the same file AWS will get); encrypted (SSE-S3)
#   dolab-staging-ledger  Object Lock in COMPLIANCE mode, 30 days (plan 4.10.1): nobody, not even
#                         this administrator, can delete or replace an entry before then; encrypted
#   identities            dolab-api (photos, and writing ledger entries only), dolab-file-cleaner
#                         (deleting photo files only), dolab-ledger-reader (listing and reading the
#                         ledger only), and dolab-backup (reading both) once backups are set up
set -eu

mkdir -p /tmp/mc/certs/CAs
cp /certs/ca.crt /tmp/mc/certs/CAs/dolab-local-ca.crt
m() { mc --config-dir /tmp/mc --quiet "$@"; }

# MinIO's image has no health check (no shell), so wait for it here, over HTTPS with our CA.
i=0
until m alias set local https://minio:9000 "$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD" > /dev/null 2>&1 \
  && m ready local > /dev/null 2>&1; do
  i=$((i + 1))
  [ "$i" -lt 60 ] || { echo "MinIO did not answer within 60 seconds" >&2; m ready local; exit 1; }
  sleep 1
done

m mb --ignore-existing --with-versioning local/dolab-staging-photos
m mb --ignore-existing --with-lock local/dolab-staging-ledger
m version enable local/dolab-staging-photos > /dev/null
m encrypt set sse-s3 local/dolab-staging-photos
m encrypt set sse-s3 local/dolab-staging-ledger
m retention set --default COMPLIANCE 30d local/dolab-staging-ledger
m ilm import local/dolab-staging-photos < /ops-storage/photos-lifecycle.json

# One identity per use, each with its own policy (the API never gets the administrator).
identity() {  # name, secret, policy file
  m admin user add local "$1" "$2" > /dev/null
  m admin policy create local "$1" "$3" > /dev/null
  out=$(m admin policy attach local "$1" --user "$1" 2>&1) || case "$out" in
    *already*) ;;
    *) echo "$out" >&2; exit 1 ;;
  esac
}
identity dolab-api "$S3_API_SECRET" /storage/api-policy.json
identity dolab-file-cleaner "$S3_FILE_CLEANER_SECRET" /generated/file-cleaner-policy.json
identity dolab-ledger-reader "$S3_LEDGER_READER_SECRET" /storage/ledger-reader-policy.json
# Only once backups are set up (backup.py setup; notice #184): lists and reads both, writes nothing.
[ -z "${S3_BACKUP_SECRET:-}" ] || identity dolab-backup "$S3_BACKUP_SECRET" /storage/backup-policy.json

echo "storage ready:"
m ilm rule ls local/dolab-staging-photos
m retention info --default local/dolab-staging-ledger
