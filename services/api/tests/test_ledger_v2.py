"""Deletion ledger entries v2 (docs/specs/ledger-entry-v2.md): the server's reader on the v2 test
vectors, made by docs/specs/tools/ledger_vectors_v2.py independently of this code. Version 2
changes only v=2 and adds the type "profile" (entity_id = user_id). Readers accept v1 and v2; the
server still writes v1 until every reader does (docs/proposals/profile-deletion-ledger-v2.md)."""
import json
from pathlib import Path

import pytest

from app import ledger

ROOT = Path(__file__).resolve().parents[3]
V1 = json.loads((ROOT / "docs/specs/ledger-entry-v1-vectors.json").read_text())
V2 = json.loads((ROOT / "docs/specs/ledger-entry-v2-vectors.json").read_text())
SPEC = (ROOT / "docs/specs/ledger-entry-v2.md").read_text()
KEYS = {k["key_id"]: ledger.private_key_from_seed(k["seed_b64url"]) for k in V2["keys"]}
PUBLIC = ledger.public_keys(",".join(f"{k['key_id']}:{k['public_b64url']}" for k in V2["keys"]))


def test_the_v2_vectors_use_the_published_test_keys_and_rfc_8032_case():
    assert V2["keys"] == V1["keys"]
    assert V2["rfc8032_test_1"] == V1["rfc8032_test_1"]
    assert V2["spec"] == "docs/specs/ledger-entry-v2.md"


def test_the_spec_template_is_the_one_the_code_builds():
    import re

    block = re.search(r"```\n(DOLAB-LEDGER-ENTRY\n.*?)```", SPEC, re.S).group(1)
    names = [line.split("=")[0] for line in block.strip().splitlines()]
    entry = ledger.parse_entry(V2["valid"][3]["json"].encode())  # profile
    built = ledger.signed_bytes(entry).decode()
    assert names == [line.split("=")[0] for line in built.strip().splitlines()]
    assert built.splitlines()[1] == "v=2"


# --------------------------------------------------------------- SIG1: same bytes, same signature

@pytest.mark.parametrize("case", V2["valid"], ids=lambda c: c["name"])
def test_every_valid_v2_vector_is_built_signed_and_accepted_exactly(case):
    entry = ledger.verify_entry(case["json"].encode(), case["object_name"], PUBLIC)
    assert entry.v == 2
    assert ledger.signed_bytes(entry).hex() == case["signed_bytes_hex"]
    assert entry.sig == case["signature_b64url"]
    again = ledger.make_entry(KEYS[entry.key_id], entry.key_id, entry.entity_type, entry.entity_id,
                              entry.user_id, entry.deleted_at, entry_id=entry.entry_id, environment="test",
                              version=2)
    assert again == entry


def test_the_stored_v2_object_is_compact_json_in_spec_order():
    for case in V2["valid"][:4]:
        entry = ledger.parse_entry(case["json"].encode())
        assert entry.to_json().decode() == case["json"]
        assert entry.object_name == case["object_name"]


def test_all_four_types_are_covered_and_the_profile_names_its_user():
    entries = [ledger.parse_entry(c["json"].encode()) for c in V2["valid"][:4]]
    assert [e.entity_type for e in entries] == ["item", "photo", "user", "profile"]
    assert entries[3].entity_id == entries[3].user_id


# --------------------------------------------------------------- refusals

@pytest.mark.parametrize("case", V2["invalid"], ids=lambda c: f"{c['test']}-{c['name']}")
def test_every_invalid_v2_vector_is_refused_with_its_reason(case):
    with pytest.raises(ledger.LedgerError) as refused:
        ledger.verify_entry(case["json"].encode(), case["object_name"], PUBLIC)
    assert refused.value.code == case["error"]


def test_the_invalid_v2_vectors_cover_what_is_new_and_the_old_rules():
    tests = {c["test"] for c in V2["invalid"]}
    assert tests == {f"SIG{n}" for n in (2, 4, 5, 6, 7, 8, 9)} | {f"V2-{n}" for n in range(1, 7)}
    changed = {c["name"] for c in V2["invalid"] if c["test"] == "SIG2"}
    assert {f"changed-{f}" for f in ("entry_id", "entity_type", "entity_id", "user_id", "deleted_at", "sig")} <= changed


@pytest.mark.parametrize("case", V2["valid"][:4], ids=lambda c: c["name"])
def test_a_version_1_only_reader_refuses_v2_as_an_unsupported_version(case):
    with pytest.raises(ledger.LedgerError) as refused:
        ledger.verify_entry(case["json"].encode(), case["object_name"], PUBLIC, versions=(1,))
    assert refused.value.code == "unsupported_version"


def test_v1_entries_are_still_accepted_unchanged_by_the_reader_of_both():
    for case in V1["valid"]:
        entry = ledger.verify_entry(case["json"].encode(), case["object_name"], PUBLIC)
        assert entry.v == 1
        assert ledger.signed_bytes(entry).hex() == case["signed_bytes_hex"]


# --------------------------------------------------------------- the writer

def test_the_server_still_writes_version_1():
    assert ledger.WRITE_VERSION == 1
    entry = ledger.make_entry(KEYS["test-1"], "test-1", "item", "5c1f9e2d-8b3a-4f6e-a1d7-9e0c2b4f6a18",
                              "a3d8f1c2-4b6e-4d9a-8f2c-1e7b5a9c3d40", "2026-12-01T10:02:47.538211Z", environment="test")
    assert entry.v == 1
    assert json.loads(entry.to_json())["v"] == 1
    assert ledger.signed_bytes(entry).splitlines()[1] == b"v=1"


def test_signing_refuses_a_profile_in_version_1_and_a_profile_of_someone_else():
    user = "a3d8f1c2-4b6e-4d9a-8f2c-1e7b5a9c3d40"
    with pytest.raises(ledger.LedgerError, match="entity_type"):
        ledger.make_entry(KEYS["test-1"], "test-1", "profile", user, user, "2026-12-01T10:02:47.538211Z",
                          environment="test", version=1)
    with pytest.raises(ledger.LedgerError, match="its user_id"):
        ledger.make_entry(KEYS["test-1"], "test-1", "profile", "4e2b7c9d-1a3f-4b8e-9c6d-2f5a8e1b7c30", user,
                          "2026-12-01T10:02:47.538211Z", environment="test", version=2)
    with pytest.raises(ledger.LedgerError) as refused:
        ledger.make_entry(KEYS["test-1"], "test-1", "item", user, user, "2026-12-01T10:02:47.538211Z",
                          environment="test", version=3)
    assert refused.value.code == "unsupported_version"


@pytest.mark.parametrize("version", [True, False, 1.0, 2.0, "2", None], ids=repr)
def test_signing_takes_the_version_as_an_int_exactly(version):
    # True, 1.0 and 2.0 equal 1 and 2 in Python; the reader refuses them, so signing does too.
    user = "a3d8f1c2-4b6e-4d9a-8f2c-1e7b5a9c3d40"
    with pytest.raises(ledger.LedgerError) as refused:
        ledger.make_entry(KEYS["test-1"], "test-1", "item", user, user, "2026-12-01T10:02:47.538211Z",
                          environment="test", version=version)
    assert refused.value.code == "unsupported_version"
    entry = ledger.Entry(key_id="test-1", entry_id=user, entity_type="item", entity_id=user, user_id=user,
                         deleted_at="2026-12-01T10:02:47.538211Z", v=version)
    with pytest.raises(ledger.LedgerError):
        ledger.signed_bytes(entry)
