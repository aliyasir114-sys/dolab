"""Make the secrets for the local staging (notice #129) into staging-local/.env.

    python3 staging-local/setup.py            # from the repository root
    python3 staging-local/setup.py --force    # replace an existing .env (the data no longer opens)

Standard library only, so it runs anywhere Python 3.10+ does. Without Python on the computer:
    docker run --rm -v "$PWD:/w" -w /w python:3.12-slim python staging-local/setup.py

Every value is random and new, and none is the published test key (the server refuses those in
staging, SIG10). The restore generation comes from the deploy gate, as on AWS (docs/ops/deploy.md).
The file is git-ignored; keep it on this computer.
"""
from __future__ import annotations

import argparse
import base64
import os
import secrets
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT / "staging-local" / ".env"


def password() -> str:
    return secrets.token_hex(24)  # letters and digits only: safe inside URLs and shell lines


def restore_generation() -> str:
    """DOLAB_RESTORE_GENERATION from the deploy gate: the register on this checkout, the image's
    release.json. On AWS the register comes from the head of main; here, keep the checkout current."""
    result = subprocess.run(
        [sys.executable, str(ROOT / "ops" / "deploy_gate.py"), "plan",
         "--register", str(ROOT / "ops" / "restore-generations.json"),
         "--release", str(ROOT / "services" / "api" / "release.json")],
        capture_output=True, text=True, check=False,
    )
    if result.returncode != 0:
        sys.exit(f"the deploy gate refused: {result.stderr.strip() or result.stdout.strip()}")
    line = result.stdout.strip().splitlines()[-1]
    name, _, value = line.partition("=")
    if name != "DOLAB_RESTORE_GENERATION" or not value.isdigit():
        sys.exit(f"unexpected answer from the deploy gate: {line!r}")
    return value


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--force", action="store_true", help="replace an existing .env")
    args = parser.parse_args()
    if ENV_FILE.exists() and not args.force:
        sys.exit(f"{ENV_FILE} exists; keep it (the database and storage were made with it) or use --force")

    values = {
        # PostgreSQL: the administrator (bootstrap only) and one password per login role.
        "POSTGRES_PASSWORD": password(),
        "PG_DEPLOY_PASSWORD": password(),
        "PG_APP_PASSWORD": password(),
        "PG_RECONCILER_PASSWORD": password(),
        "PG_FILE_CLEANER_PASSWORD": password(),
        "PG_RESTORER_PASSWORD": password(),
        # MinIO: the administrator (storage set-up only), and one identity per use.
        "MINIO_ROOT_PASSWORD": password(),
        "S3_API_SECRET": password(),
        "S3_FILE_CLEANER_SECRET": password(),
        "S3_LEDGER_READER_SECRET": password(),
        # MinIO's static encryption key (SSE-S3 at rest): "<name>:<32 bytes, base64>".
        "MINIO_KMS_SECRET_KEY": "dolab-local:" + base64.b64encode(secrets.token_bytes(32)).decode(),
        # The API.
        "DOLAB_JWT_SECRET": secrets.token_urlsafe(48),
        # The ledger's Ed25519 seed: 32 bytes, base64url without padding.
        "DOLAB_LEDGER_SIGNING_KEY": base64.urlsafe_b64encode(secrets.token_bytes(32)).decode().rstrip("="),
        "DOLAB_LEDGER_KEY_ID": "local-1",
        "DOLAB_RESTORE_GENERATION": restore_generation(),
    }
    text = "# Local staging secrets (staging-local/setup.py). Do not commit; do not share.\n"
    text += "".join(f"{name}={value}\n" for name, value in values.items())
    ENV_FILE.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(ENV_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"wrote {ENV_FILE.relative_to(ROOT)} (restore generation {values['DOLAB_RESTORE_GENERATION']})")


if __name__ == "__main__":
    main()
