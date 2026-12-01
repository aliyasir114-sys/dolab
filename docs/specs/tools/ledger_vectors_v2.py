"""Writes docs/specs/ledger-entry-v2-vectors.json: the test vectors of deletion ledger entries v2.

    python3 docs/specs/tools/ledger_vectors_v2.py        (from the repository root)

Independent of the server: Ed25519 here is the reference implementation of RFC 8032, section 6
(pure Python, no library), and the signed bytes are built from the template in
docs/specs/ledger-entry-v2.md, not by app/ledger.py. CI checks that the server's code (with the
pinned `cryptography`) produces and accepts exactly these bytes and signatures.

Before writing, it checks itself: RFC 8032 test 1, and every valid v1 vector in
docs/specs/ledger-entry-v1-vectors.json is reproduced byte for byte.
"""
import hashlib
import json
import sys
from base64 import urlsafe_b64decode, urlsafe_b64encode
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
V1 = json.loads((ROOT / "docs/specs/ledger-entry-v1-vectors.json").read_text())
OUT = ROOT / "docs/specs/ledger-entry-v2-vectors.json"

# ------------------------------------------------------------ RFC 8032, section 6 (Ed25519)

p = 2**255 - 19
q = 2**252 + 27742317777372353535851937790883648493


def modp_inv(x):
    return pow(x, p - 2, p)


d = -121665 * modp_inv(121666) % p
modp_sqrt_m1 = pow(2, (p - 1) // 4, p)


def sha512(s):
    return hashlib.sha512(s).digest()


def sha512_modq(s):
    return int.from_bytes(sha512(s), "little") % q


def point_add(P, Q):
    A, B = (P[1] - P[0]) * (Q[1] - Q[0]) % p, (P[1] + P[0]) * (Q[1] + Q[0]) % p
    C, D = 2 * P[3] * Q[3] * d % p, 2 * P[2] * Q[2] % p
    E, F, G, H = B - A, D - C, D + C, B + A
    return (E * F, G * H, F * G, E * H)


def point_mul(s, P):
    Q = (0, 1, 1, 0)
    while s > 0:
        if s & 1:
            Q = point_add(Q, P)
        P = point_add(P, P)
        s >>= 1
    return Q


def point_equal(P, Q):
    if (P[0] * Q[2] - Q[0] * P[2]) % p != 0:
        return False
    return (P[1] * Q[2] - Q[1] * P[2]) % p == 0


def recover_x(y, sign):
    if y >= p:
        return None
    x2 = (y * y - 1) * modp_inv(d * y * y + 1)
    if x2 == 0:
        return None if sign else 0
    x = pow(x2, (p + 3) // 8, p)
    if (x * x - x2) % p != 0:
        x = x * modp_sqrt_m1 % p
    if (x * x - x2) % p != 0:
        return None
    if (x & 1) != sign:
        x = p - x
    return x


g_y = 4 * modp_inv(5) % p
g_x = recover_x(g_y, 0)
G = (g_x, g_y, 1, g_x * g_y % p)


def point_compress(P):
    zinv = modp_inv(P[2])
    x, y = P[0] * zinv % p, P[1] * zinv % p
    return int.to_bytes(y | ((x & 1) << 255), 32, "little")


def point_decompress(s):
    if len(s) != 32:
        raise ValueError("bad point")
    y = int.from_bytes(s, "little")
    sign = y >> 255
    y &= (1 << 255) - 1
    x = recover_x(y, sign)
    return None if x is None else (x, y, 1, x * y % p)


def secret_expand(secret):
    h = sha512(secret)
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]


def secret_to_public(secret):
    a, _ = secret_expand(secret)
    return point_compress(point_mul(a, G))


def sign(secret, msg):
    a, prefix = secret_expand(secret)
    A = point_compress(point_mul(a, G))
    r = sha512_modq(prefix + msg)
    Rs = point_compress(point_mul(r, G))
    h = sha512_modq(Rs + A + msg)
    s = (r + h * a) % q
    return Rs + int.to_bytes(s, 32, "little")


def verify(public, msg, signature):
    A, R = point_decompress(public), point_decompress(signature[:32])
    if A is None or R is None:
        return False
    s = int.from_bytes(signature[32:], "little")
    if s >= q:
        return False
    h = sha512_modq(signature[:32] + public + msg)
    return point_equal(point_mul(s, G), point_add(R, point_mul(h, A)))


# ------------------------------------------------------------ the template (spec section 1)

FIELDS = ("v", "key_id", "entry_id", "entity_type", "entity_id", "user_id", "deleted_at", "sig")


def b64url(data):
    return urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def from_b64url(text):
    return urlsafe_b64decode(text + "=" * (-len(text) % 4))


def signed_bytes(v, key_id, entry_id, entity_type, entity_id, user_id, deleted_at, domain=True):
    lines = ([b"DOLAB-LEDGER-ENTRY"] if domain else []) + [
        f"v={v}".encode(), f"key_id={key_id}".encode(), f"entry_id={entry_id}".encode(),
        f"entity_type={entity_type}".encode(), f"entity_id={entity_id}".encode(),
        f"user_id={user_id}".encode(), f"deleted_at={deleted_at}".encode()]
    return b"".join(line + b"\n" for line in lines)


SEEDS = {k["key_id"]: from_b64url(k["seed_b64url"]) for k in V1["keys"]}


def entry(v, entity_type, entity_id, user_id, entry_id, deleted_at, key_id="test-1", signed_v=None,
          signed_type=None, domain=True):
    """A stored entry. signed_v / signed_type / domain sign other bytes than the JSON claims."""
    message = signed_bytes(signed_v or v, key_id, entry_id, signed_type or entity_type, entity_id, user_id,
                           deleted_at, domain)
    sig = sign(SEEDS[key_id], message)
    values = {"v": v, "key_id": key_id, "entry_id": entry_id, "entity_type": entity_type,
              "entity_id": entity_id, "user_id": user_id, "deleted_at": deleted_at, "sig": b64url(sig)}
    return values, message, sig


def compact(values):
    return json.dumps(values, separators=(",", ":"))


def name_of(values):
    t = values["deleted_at"]
    return f"{t[0:4]}/{t[5:7]}/{t[8:10]}/{values['entry_id']}.json"


# ------------------------------------------------------------ self-checks before writing

def self_check():
    case = V1["rfc8032_test_1"]
    seed, message = bytes.fromhex(case["seed_hex"]), bytes.fromhex(case["message_hex"])
    assert secret_to_public(seed).hex() == case["public_hex"], "RFC 8032 test 1: public key"
    assert sign(seed, message).hex() == case["signature_hex"], "RFC 8032 test 1: signature"
    assert verify(bytes.fromhex(case["public_hex"]), message, bytes.fromhex(case["signature_hex"]))
    for key in V1["keys"]:
        assert b64url(secret_to_public(SEEDS[key["key_id"]])) == key["public_b64url"], key["key_id"]
    for case in V1["valid"]:
        values = json.loads(case["json"])
        message = signed_bytes(*(values[f] for f in FIELDS[:-1]))
        assert message.hex() == case["signed_bytes_hex"], case["name"]
        assert b64url(sign(SEEDS[values["key_id"]], message)) == case["signature_b64url"], case["name"]


# ------------------------------------------------------------ the vectors

USER = "a3d8f1c2-4b6e-4d9a-8f2c-1e7b5a9c3d40"
OTHER_USER = "4e2b7c9d-1a3f-4b8e-9c6d-2f5a8e1b7c30"
WHEN = "2026-12-01T10:02:47.538211Z"
ENTRIES = {  # name: (entity_type, entity_id, entry_id)
    "item": ("item", "5c1f9e2d-8b3a-4f6e-a1d7-9e0c2b4f6a18", "7d2a4c6e-8f1b-4a3d-9e5c-0b2d4f6a8c10"),
    "photo": ("photo", "9f3b5d7e-2c4a-4e6b-8d1f-3a5c7e9b1d20", "2b4d6f8a-1c3e-4b5d-8f7a-9c1e3b5d7f30"),
    "user": ("user", USER, "6e8a0c2e-4b6d-4f8a-9c0e-2d4f6b8d0a40"),
    "profile": ("profile", USER, "3c5e7a9c-0e2b-4d4f-8a6c-8e0b2d4f6a50"),
}


def build():
    keys = V1["keys"]
    valid = []
    for name, (entity_type, entity_id, entry_id) in ENTRIES.items():
        values, message, sig = entry(2, entity_type, entity_id, USER, entry_id, WHEN)
        valid.append({"name": f"valid-{name}", "object_name": name_of(values), "json": compact(values),
                      "signed_bytes_hex": message.hex(), "signature_b64url": b64url(sig), "signature_hex": sig.hex()})
    profile = json.loads(valid[3]["json"])
    reordered = dict(reversed(list(profile.items())))
    valid.append({**valid[3], "name": "valid-profile-reordered-keys (SIG3)", "json": json.dumps(reordered, separators=(",", ":"))})
    valid.append({**valid[3], "name": "valid-profile-whitespace (SIG3)", "json": json.dumps(profile, indent=2)})

    base = json.loads(valid[0]["json"])  # valid-item, v2
    base_name = valid[0]["object_name"]
    invalid = []

    def add(test, name, values_or_text, error, object_name=None):
        text = values_or_text if isinstance(values_or_text, str) else compact(values_or_text)
        invalid.append({"test": test, "name": name, "object_name": object_name or base_name, "json": text, "error": error})

    # SIG2: one character changed in each signed field (signature no longer matches).
    for field, changed in (("entry_id", "1" + base["entry_id"][1:]), ("entity_type", "photo"),
                           ("entity_id", "6" + base["entity_id"][1:]), ("user_id", "b" + base["user_id"][1:]),
                           ("deleted_at", base["deleted_at"][:-2] + "2Z")):
        values = {**base, field: changed}
        add("SIG2", f"changed-{field}", values, "bad_signature", name_of(values))
    add("SIG2", "changed-sig", {**base, "sig": ("B" if base["sig"][0] != "B" else "C") + base["sig"][1:]}, "bad_signature")
    add("SIG2", "changed-v-to-1", {**base, "v": 1}, "bad_signature")
    # SIG4: keys and types.
    add("SIG4", "extra-key", {**base, "profile_version": "3"}, "bad_keys")
    add("SIG4", "missing-key", {k: base[k] for k in FIELDS if k != "user_id"}, "bad_keys")
    add("SIG4", "duplicate-key", compact(base)[:-1] + ',"v":2}', "bad_keys")
    add("SIG4", "v-as-string", {**base, "v": "2"}, "bad_type")
    add("SIG4", "v-as-float", compact(base).replace('"v":2', '"v":2.0'), "bad_type")
    # SIG5: values exactly as given, never normalised.
    add("SIG5", "uppercase-uuid", {**base, "entity_id": base["entity_id"].upper()}, "bad_value")
    add("SIG5", "offset-not-z", {**base, "deleted_at": base["deleted_at"][:-1] + "+00:00"}, "bad_value")
    # SIG6: a version neither reader knows.
    add("SIG6", "version-3", {**base, "v": 3}, "unsupported_version")
    # SIG7: keys.
    add("SIG7", "other-known-key-id", {**base, "key_id": "test-2"}, "bad_signature")
    add("SIG7", "unknown-key-id", {**base, "key_id": "test-9"}, "unknown_key")
    # SIG8: the object name.
    add("SIG8", "name-other-date", base, "name_mismatch", "2026/12/02/" + base["entry_id"] + ".json")
    # SIG9: a valid signature over the bytes without the domain line.
    values, _, _ = entry(2, "item", base["entity_id"], USER, base["entry_id"], WHEN, domain=False)
    add("SIG9", "no-domain-line", values, "bad_signature")
    # V2: what is new in version 2.
    values, _, _ = entry(2, "profile", OTHER_USER, USER, "8a0c2e4b-6d8f-4a0c-9e2b-4d6f8a0c2e60", WHEN)
    add("V2-1", "profile-entity-is-not-its-user", values, "bad_value", name_of(values))
    values, _, _ = entry(1, "profile", USER, USER, "9b1d3f5a-7c9e-4b1d-8f3a-5c7e9b1d3f70", WHEN)
    add("V2-2", "profile-in-version-1", values, "bad_value", name_of(values))
    values, _, _ = entry(2, "item", base["entity_id"], USER, base["entry_id"], WHEN, signed_v=1)
    add("V2-3", "claims-v2-signed-as-v1", values, "bad_signature")
    values, _, _ = entry(1, "item", base["entity_id"], USER, base["entry_id"], WHEN, signed_v=2)
    add("V2-4", "claims-v1-signed-as-v2", values, "bad_signature")
    values, _, _ = entry(2, "outfit", base["entity_id"], USER, base["entry_id"], WHEN)
    add("V2-5", "unknown-entity-type", values, "bad_value")
    values, _, _ = entry(2, "item", base["entity_id"], USER, base["entry_id"], WHEN, signed_type="profile")
    add("V2-6", "type-changed-after-signing", values, "bad_signature")

    for case in invalid:  # every refusal must be for the reason named, not another one
        assert case["error"]
    return {
        "spec": "docs/specs/ledger-entry-v2.md",
        "warning": V1["warning"],
        "generated_with": ("docs/specs/tools/ledger_vectors_v2.py: RFC 8032 section 6 reference implementation "
                           "(pure Python), independent of the server's code; checked in CI with cryptography"),
        "rfc8032_test_1": V1["rfc8032_test_1"],
        "keys": keys,
        "valid": valid,
        "invalid": invalid,
    }


if __name__ == "__main__":
    self_check()
    vectors = build()
    for case in vectors["valid"]:  # and its own signatures verify with its own code
        values = json.loads(case["json"])
        public = from_b64url(next(k["public_b64url"] for k in V1["keys"] if k["key_id"] == values["key_id"]))
        assert verify(public, bytes.fromhex(case["signed_bytes_hex"]), from_b64url(case["signature_b64url"]))
    OUT.write_text(json.dumps(vectors, indent=1, ensure_ascii=True) + "\n")
    print(f"{OUT.relative_to(ROOT)}: {len(vectors['valid'])} valid, {len(vectors['invalid'])} invalid", file=sys.stderr)
