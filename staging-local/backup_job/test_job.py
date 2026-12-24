"""When a backup runs, which files stay, and that a failed run leaves nothing that looks done."""
import io
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import archive
import job
import sealed

SALT = bytes(16)
PASS = "a long backup passphrase"
PUBLIC = sealed.public_key(PASS, SALT)


def at(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)


class DueTests(unittest.TestCase):
    def test_the_first_one_runs_at_once(self):
        self.assertTrue(job.due(at("2026-12-22T12:00"), None, None))

    def test_daily_at_0333(self):
        done = at("2026-12-22T12:00")
        self.assertFalse(job.due(at("2026-12-23T03:32"), done, done))
        self.assertTrue(job.due(at("2026-12-23T03:33"), done, done))
        done = at("2026-12-23T03:33")
        self.assertFalse(job.due(at("2026-12-23T23:59"), done, done))

    def test_after_the_computer_slept_through_it(self):
        done = at("2026-12-22T03:33")
        self.assertTrue(job.due(at("2026-12-25T09:10"), done, done))

    def test_after_a_failure_hourly(self):
        done, tried = at("2026-12-22T03:33"), at("2026-12-23T03:33")
        self.assertFalse(job.due(at("2026-12-23T04:32"), done, tried))
        self.assertTrue(job.due(at("2026-12-23T04:33"), done, tried))
        self.assertFalse(job.due(at("2026-12-23T03:50"), None, tried))

    def test_a_clock_that_was_ahead_does_not_stop_backups(self):
        ahead = at("2027-06-01T00:00")
        self.assertTrue(job.due(at("2026-12-23T12:00"), ahead, ahead))


class RetentionTests(unittest.TestCase):
    def test_forty_days(self):
        files, start = {}, at("2026-11-02T03:33")
        for day in range(40):
            now = start + timedelta(days=day)
            files[f"f{day}"] = now
            for name in job.to_delete(files, now):
                del files[name]
            ages = sorted((now - made).days for made in files.values())
            # The next chance to delete is a day away.
            self.assertLessEqual(max(ages) + 1, 25)
            self.assertEqual(ages[:7], list(range(min(day + 1, 7))))
            self.assertLessEqual(len(ages), 11)
            if day > 24:
                self.assertGreaterEqual(max(ages), 14)

    def test_the_last_one_goes_too(self):
        self.assertEqual(job.to_delete({"old": at("2026-11-01T00:00")}, at("2026-12-22T00:00")), ["old"])


class FolderTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.state = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.folder / job.MARKER).write_text("folder-1\n")
        self.now = at("2026-12-22T03:33")
        self.config = job.Config(folder=self.folder, folder_id="folder-1", state=self.state, public=PUBLIC, salt=SALT)

    def contents(self, out, _config, moment):
        dump = self.state / "d"
        dump.write_bytes(b"PGDMP")

        class Empty:
            def names(self):
                return []
        return archive.create(out, dump=dump, photos=Empty(), ledger=Empty(), env=b"A=1\n",
                              facts={"restore_point": job.stamp(moment)})

    def run_job(self, make=None, now=None):
        return job.run(self.config, make=make or self.contents, now=lambda: now or self.now)

    def names(self):
        return sorted(p.name for p in self.folder.iterdir() if p.name != job.MARKER)

    def status(self):
        return json.loads((self.state / "status.json").read_text())

    def test_a_good_run(self):
        self.assertTrue(self.run_job())
        self.assertEqual(self.names(), ["dolab-backup-2026-12-22T033300Z.dolab"])
        with (self.folder / self.names()[0]).open("rb") as raw:
            self.assertEqual(archive.read(sealed.Reader(raw, passphrase=PASS), None)["counts"]["photos"], 0)
        self.assertEqual(self.status()["last_success"], "2026-12-22T03:33:00Z")
        self.assertIsNone(self.status()["error"])

    def test_the_folder_is_not_there(self):
        (self.folder / job.MARKER).unlink()
        self.assertFalse(self.run_job())
        self.assertEqual(self.names(), [])
        self.assertIn("folder", self.status()["error"])
        (self.folder / job.MARKER).write_text("another\n")
        self.assertFalse(self.run_job())
        self.assertEqual(self.names(), [])

    def test_a_failure_leaves_no_file_and_keeps_the_last_success(self):
        self.run_job()

        def full(out, *_):
            out.write(b"x" * 3_000_000)
            raise OSError(28, "No space left on device")
        self.assertFalse(self.run_job(full, self.now + timedelta(days=1)))
        self.assertEqual(self.names(), ["dolab-backup-2026-12-22T033300Z.dolab"])
        self.assertEqual(self.status()["last_success"], "2026-12-22T03:33:00Z")
        self.assertIn("No space left", self.status()["error"])

    def test_a_file_the_folder_damaged_is_not_kept(self):
        real = job.verify

        def damaged(path, key, manifest):
            data = bytearray(path.read_bytes())
            data[-1] ^= 1
            path.write_bytes(data)
            return real(path, key, manifest)
        with patch.object(job, "verify", damaged):
            self.assertFalse(self.run_job())
        self.assertEqual(self.names(), [])

    def test_only_our_own_files_are_deleted(self):
        old = self.now - timedelta(days=30)
        self.run_job(now=old)
        ours = self.names()[0]
        (self.folder / "holiday.jpg").write_bytes(b"x")
        (self.folder / "dolab-backup-2026-01-01T000000Z.dolab").write_bytes(b"not a backup")
        (self.folder / ".dolab-backup-2026-01-01T000000Z.partial").write_bytes(b"left by a power cut")
        self.run_job()
        self.assertNotIn(ours, self.names())
        self.assertEqual(self.names(), ["dolab-backup-2026-01-01T000000Z.dolab",
                                        "dolab-backup-2026-12-22T033300Z.dolab", "holiday.jpg"])

    def test_old_files_go_even_when_the_new_one_fails(self):
        self.run_job(now=self.now - timedelta(days=30))

        def broken(*_):
            raise archive.BackupError("the database did not answer")
        self.assertFalse(self.run_job(broken))
        self.assertEqual(self.names(), [])


class KeptDatabaseTests(unittest.TestCase):
    def test_seven_days(self):
        names = ["dolab_before_restore_20261214120000", "dolab_before_restore_20261215120001", "dolab", "postgres",
                 "dolab_before_restore_x"]
        self.assertEqual(job.expired_databases(names, at("2026-12-22T12:00")), names[:1])


if __name__ == "__main__":
    unittest.main()
