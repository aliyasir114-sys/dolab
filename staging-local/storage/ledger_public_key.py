"""Derive the ledger's PUBLIC key for the reconciliation job (notice #131): the scheduler gets
"<key id>:<public key>" from /generated/ledger-public-keys and never the signing key. Run by the
"certs" set-up service, which is the only set-up step that sees the seed."""
import os
from pathlib import Path

from app.ledger import private_key_from_seed, public_key_text

key = private_key_from_seed(os.environ["DOLAB_LEDGER_SIGNING_KEY"])
spec = f"{os.environ['DOLAB_LEDGER_KEY_ID']}:{public_key_text(key)}\n"
Path("/generated/ledger-public-keys").write_text(spec, encoding="utf-8")
print("ledger public key written")
