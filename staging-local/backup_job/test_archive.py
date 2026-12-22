"""What is in a backup, in which order, and what is refused on the way back."""
import hashlib
import io
import json
import tarfile
import tempfile
import unittest
from pathlib import Path

import archive

USER = "11111111-1111-4111-8111-111111111111"
PHOTO = "22222222-2222-4222-8222-222222222222"
KEY = f"{USER}/{PHOTO}_original.jpg"
THUMB = f"{USER}/{PHOTO}_thumb.jpg"
ENTRY = "2026/12/22/33333333-3333-4333-8333-333333333333.json"


class Store:
    def __init__(self, objects, log, name, gone=()):
        self.objects, self.log, self.name, self.gone = objects, log, name, gone

    def names(self):
        self.log.append(f"list {self.name}")
        return sorted(self.objects)

    def open(self, name):
        self.log.append(f"get {self.name}")
        if name in self.gone:
            return None
        return len(self.objects[name]), io.BytesIO(self.objects[name])


def entry(user=USER):
    return json.dumps({"v": 1, "user_id": user, "entity_type": "item"}).encode()


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.dump = self.tmp / "made.dump"
        self.dump.write_bytes(b"PGDMP" + bytes(3_000_000))
        self.log = []

    def make(self, photos=None, ledger=None, gone=()):
        out = io.BytesIO()
        manifest = archive.create(
            out, dump=self.dump, env=b"A=1\n", facts={"restore_point": "2026-12-22T03:33:00Z"},
            photos=Store({KEY: b"jpg", THUMB: b"small"} if photos is None else photos, self.log, "photos", gone),
            ledger=Store({ENTRY: entry()} if ledger is None else ledger, self.log, "ledger"))
        out.seek(0)
        return out, manifest

    def test_everything_comes_back(self):
        out, manifest = self.make()
        target = self.tmp / "back"
        self.assertEqual(archive.read(out, target), manifest)
        self.assertEqual((target / "database.dump").read_bytes(), self.dump.read_bytes())
        self.assertEqual((target / "env").read_bytes(), b"A=1\n")
        self.assertEqual((target / "photos" / KEY).read_bytes(), b"jpg")
        self.assertEqual((target / "ledger" / ENTRY).read_bytes(), entry())
        self.assertEqual(manifest["counts"], {"photos": 2, "ledger": 1})
        self.assertEqual(manifest["restore_point"], "2026-12-22T03:33:00Z")

    def test_checking_writes_nothing(self):
        out, manifest = self.make()
        before = sorted(self.tmp.rglob("*"))
        self.assertEqual(archive.read(out, None), manifest)
        self.assertEqual(sorted(self.tmp.rglob("*")), before)

    def test_the_ledger_is_listed_after_the_last_photo(self):
        self.make()
        self.assertEqual(self.log, ["list photos", "get photos", "get photos", "list ledger", "get ledger"])

    def test_a_photo_deleted_meanwhile_is_fine_when_the_ledger_says_so(self):
        _, manifest = self.make(gone=(KEY,))
        self.assertEqual(manifest["counts"]["photos"], 1)

    def test_a_photo_that_vanished_without_a_deletion_fails(self):
        for ledger in ({}, {ENTRY: entry("44444444-4444-4444-8444-444444444444")}):
            with self.assertRaisesRegex(archive.BackupError, "vanished"):
                self.make(gone=(KEY,), ledger=ledger)

    def test_an_empty_trial(self):
        out, manifest = self.make(photos={}, ledger={})
        self.assertEqual(archive.read(out, None)["counts"], {"photos": 0, "ledger": 0})

    # ---- files that were not made by create()

    def craft(self, members, manifest="right"):
        out = io.BytesIO()
        with tarfile.open(fileobj=out, mode="w|") as tar:
            for name, data, kind in members:
                info = tarfile.TarInfo(name)
                info.size, info.type = len(data), kind
                if kind == tarfile.SYMTYPE:
                    info.size, info.linkname = 0, "/etc/passwd"
                tar.addfile(info, io.BytesIO(data))
            if manifest is not None:
                files = {n: {"size": len(d), "sha256": hashlib.sha256(d).hexdigest()} for n, d, _ in members}
                body = {"format": 1, "files": files, "counts": {"photos": 0, "ledger": 0}}
                if manifest != "right":
                    manifest(body)
                raw = json.dumps(body).encode()
                info = tarfile.TarInfo("manifest.json")
                info.size = len(raw)
                tar.addfile(info, io.BytesIO(raw))
        out.seek(0)
        return out

    BASE = [("database.dump", b"d", tarfile.REGTYPE), ("env", b"e", tarfile.REGTYPE)]

    def refused(self, out):
        with self.assertRaises(archive.BackupError):
            archive.read(out, self.tmp / "refused")

    def test_the_crafted_base_is_accepted(self):
        archive.read(self.craft(self.BASE), None)

    def test_unsafe_names_and_links(self):
        for name in ("../x", "/etc/x", "photos/../../x", "photos/a\\b", "photos/C:x", "other", "photos/", "ledger/a//b"):
            self.refused(self.craft(self.BASE + [(name, b"x", tarfile.REGTYPE)]))
        self.refused(self.craft(self.BASE + [("photos/link", b"", tarfile.SYMTYPE)]))
        self.refused(self.craft(self.BASE + [("env", b"twice", tarfile.REGTYPE)]))

    def test_the_manifest_has_to_match(self):
        self.refused(self.craft(self.BASE, manifest=None))
        self.refused(self.craft(self.BASE[:1]))
        self.refused(self.craft(self.BASE, lambda m: m["files"].pop("env")))
        self.refused(self.craft(self.BASE, lambda m: m["files"]["env"].update(sha256="0" * 64)))
        self.refused(self.craft(self.BASE, lambda m: m["files"].update({"photos/x": {"size": 1, "sha256": ""}})))
        self.refused(self.craft(self.BASE, lambda m: m.update(format=2)))


if __name__ == "__main__":
    unittest.main()
