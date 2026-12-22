"""The whole life of a trial backup against the real containers (notice #184): set-up on a trial
that already runs, a backup, deletions, a restore, going back, a restore that must stop, and a
restore on an empty computer. In CI: .github/workflows/trial-backup.yml.

    DOLAB_STACK_TEST=erases-this-trial python staging-local/test_backup_stack.py

IT ERASES THE LOCAL STAGING (docker compose down -v). It refuses to start without that variable,
or when staging-local/.env was not made for a test (no TEST_STACK=1 line). It needs the API
running: setup.py, then `docker compose -f staging-local/docker-compose.yml up -d --build --wait api`.
Standard library only.
"""
import json
import os
import struct
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
import uuid
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENV = HERE / ".env"
API = "http://127.0.0.1:8000"
PASS = "stack test passphrase"
BASE = ["docker", "compose", "-f", str(HERE / "docker-compose.yml")]
BACKUP = [*BASE, "-f", str(HERE / "docker-compose.backup.yml")]


def png(side: int = 64) -> bytes:
    """A plain grey square."""
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = (b"\0" + bytes([90]) * side) * side
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", side, side, 8, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


PNG = png()


def sh(*command: str, stdin: str = "", ok: bool = True) -> str:
    result = subprocess.run(command, input=stdin, text=True, encoding="utf-8", stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, check=False)
    print("$", " ".join(command)[-150:], "->", result.returncode, flush=True)
    if ok != (result.returncode == 0):
        raise AssertionError(result.stdout)
    return result.stdout


def backup(*args: str, answers: tuple[str, ...] = (), ok: bool = True) -> str:
    out = sh(sys.executable, str(HERE / "backup.py"), *args, stdin="".join(a + "\n" for a in answers), ok=ok)
    print("   " + out.strip().replace("\n", "\n   "), flush=True)
    return out


def warnings() -> str:
    return sh(sys.executable, "-c", f"import sys; sys.path.insert(0, {str(HERE)!r}); import backup; "
                                    "print(chr(10).join(backup.start_with_trial()))")


STORAGE_RIGHTS = """
import job
from botocore.exceptions import ClientError
client, photos, ledger = job.s3(), "dolab-staging-photos", "dolab-staging-ledger"
name = job.Bucket(client, photos).names()[0]
job.Bucket(client, ledger).names()
print("read ok", len(job.Bucket(client, photos).open(name)[1].read()))
for call in (lambda: client.put_object(Bucket=photos, Key="x", Body=b"x"),
             lambda: client.put_object(Bucket=ledger, Key="x", Body=b"x"),
             lambda: client.delete_object(Bucket=photos, Key="x")):
    try:
        call()
    except ClientError as error:
        print(error.response["Error"]["Code"])
"""


def psql(statement: str, database: str = "dolab") -> str:
    return sh(*BASE, "exec", "-T", "postgres", "psql", "-U", "postgres", "-d", database, "-tAc", statement).strip()


def call(method: str, path: str, body=None, token: str | None = None, photo: bytes | None = None):
    headers, data = {}, None
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if photo is not None:
        mark = uuid.uuid4().hex
        data = (f'--{mark}\r\nContent-Disposition: form-data; name="file"; filename="p.png"\r\n'
                "Content-Type: image/png\r\n\r\n").encode() + photo + f"\r\n--{mark}--\r\n".encode()
        headers["Content-Type"] = f"multipart/form-data; boundary={mark}"
    elif body is not None:
        data, headers["Content-Type"] = json.dumps(body).encode(), "application/json"
    request = urllib.request.Request(API + path if path.startswith("/") else path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read()
            return response.status, (json.loads(raw) if raw[:1] in (b"{", b"[") else raw)
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def up() -> None:
    sh(*BASE, "up", "-d", "--wait", "api", "scheduler")


class Person:
    def __init__(self, name: str) -> None:
        self.email, self.password = f"{name}-{uuid.uuid4().hex[:6]}@example.com", "first-password-1"
        status, _ = call("POST", "/v1/auth/register", {"email": self.email, "password": self.password, "locale": "ar"})
        assert status == 201, status
        assert self.sign_in() == 200

    def sign_in(self) -> int:
        status, body = call("POST", "/v1/auth/login", {"email": self.email, "password": self.password})
        if status == 200:
            self.token, self.refresh = body["access_token"], body["refresh_token"]
        return status

    def add(self, name: str) -> dict:
        status, item = call("POST", "/v1/items", {"name": name, "category": "shirt"}, self.token)
        assert status == 201, status
        status, photo = call("POST", f"/v1/items/{item['id']}/photos", token=self.token, photo=PNG)
        assert status == 201, (status, photo)
        return {"id": item["id"], "photo": photo["id"]}

    def item(self, item: dict):
        return call("GET", f"/v1/items/{item['id']}", token=self.token)

    def photos(self, item: dict) -> list:
        status, body = call("GET", f"/v1/items/{item['id']}/photos", token=self.token)
        assert status == 200, status
        return body

    def photo_opens(self, item: dict) -> bool:
        url = next(p for p in self.photos(item) if p["id"] == item["photo"])["url"]
        status, raw = call("GET", url)
        return status == 200 and isinstance(raw, bytes) and len(raw) > 20


def health() -> int:
    return call("GET", "/health")[1]["restore_generation"]


class StackTest(unittest.TestCase):
    """Two stories, each in order; CI runs each on its own machine."""

    def test_the_whole_life(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        up()
        ali, sara = Person("ali"), Person("sara")
        kept, item_goes, photo_goes = ali.add("kept"), ali.add("item goes"), ali.add("photo goes")
        sara.add("with the account")
        self.assertTrue(ali.photo_opens(kept))

        # ---- set-up on a trial that runs already, with nothing lost
        self.assertIn("not set up", backup("now", ok=False))
        self.assertIn("the two differ", backup("setup", "--folder", str(folder), answers=(PASS, PASS + "x"), ok=False))
        self.assertNotIn("TRIAL_BACKUP_DIR", ENV.read_text())
        backup("setup", "--folder", str(folder), answers=(PASS, PASS, "yes"))
        self.assertNotIn(PASS, ENV.read_text())
        first = sorted(folder.glob("*.dolab"))[-1]
        self.assertIn(first.name, backup("list"))
        checked = backup("check", first.name, answers=(PASS,))
        self.assertIn("2 accounts, 4 items, 8 photo files", checked)

        # ---- what tunnel.py says about it
        self.assertIn("The last backup: ", warnings())
        marker = folder / ".dolab-backup-folder"
        marker.rename(folder / "unplugged")
        backup("now", ok=False)
        self.assertIn("THE LAST BACKUP FAILED: the backup folder is not there", warnings())
        (folder / "unplugged").rename(marker)
        self.assertEqual(len(list(folder.glob("*.dolab"))), 1)

        # ---- its storage identity can only read
        out = sh(*BACKUP, "run", "--rm", "-T", "backup", "-c", STORAGE_RIGHTS)
        self.assertIn("read ok", out)
        if not os.environ.get("TEST_S3_EMULATOR"):  # an emulator checks no rights
            self.assertEqual(out.count("AccessDenied"), 3, out)
        sh(*BACKUP, "stop", "backup")

        # ---- the database identity can only read
        password = next(line for line in ENV.read_text().splitlines() if line.startswith("PG_BACKUP_PASSWORD=")).split("=")[1]
        for statement in ("DELETE FROM dolab.users", "CREATE TABLE dolab.x (a int)", "CREATE TABLE public.x (a int)"):
            out = sh(*BASE, "exec", "-T", "postgres", "psql", f"postgresql://dolab_backup:{password}@localhost/dolab",
                     "-c", statement, ok=False)
            self.assertIn("permission denied", out)

        # ---- after the backup: deletions, an addition
        old_refresh = ali.refresh
        self.assertEqual(call("DELETE", f"/v1/items/{item_goes['id']}", token=ali.token)[0], 204)
        self.assertEqual(call("DELETE", f"/v1/items/{photo_goes['id']}/photos/{photo_goes['photo']}", token=ali.token)[0], 204)
        status, _ = call("DELETE", "/v1/me", token=sara.token)
        self.assertEqual(status, 204)
        added = ali.add("added after")
        before = health()

        # ---- files that must be refused, with nothing changed
        self.assertIn("wrong passphrase", backup("restore", first.name, answers=("not the passphrase",), ok=False))
        data = first.read_bytes()
        for name, bad in (("cut", data[:-100]), ("changed", data[:-100] + bytes([data[-100] ^ 1]) + data[-99:])):
            (folder / name).write_bytes(bad)
            self.assertIn("damaged", backup("restore", str(folder / name), answers=(PASS,), ok=False))
        self.assertIn("nothing was changed", backup("restore", first.name, answers=(PASS, "no"), ok=False))
        self.assertEqual(health(), before)
        self.assertEqual(ali.item(added)[0], 200)

        # ---- the restore, on the same computer
        backup("restore", first.name, "--no-start", answers=(PASS, "RESTORE"))
        up()
        self.assertGreater(health(), before)
        self.assertEqual(call("POST", "/v1/auth/refresh", {"refresh_token": old_refresh})[0], 401)
        self.assertEqual(ali.sign_in(), 200)
        self.assertTrue(ali.photo_opens(kept))
        self.assertEqual(ali.item(item_goes)[0], 404)
        self.assertEqual(ali.photos(photo_goes), [])
        self.assertEqual(ali.item(added)[0], 404)
        self.assertEqual(sara.sign_in(), 401)
        self.assertNotIn("dolab-restore-work", sh("docker", "volume", "ls", "-q"))
        out = sh(*BASE, "exec", "-T", "scheduler", "python", "/scheduler/scheduler.py", "--run", "verify")
        self.assertIn("verify exit 0", out)
        # The files of what was deleted go again (the queue job), and only those.
        self.assertEqual(psql("SELECT count(*) FROM dolab.pending_file_deletions"), "6")
        psql("UPDATE dolab.pending_file_deletions SET next_try_at = now()")  # it waits five minutes by itself
        sh(*BASE, "exec", "-T", "scheduler", "python", "/scheduler/scheduler.py", "--run", "file-deletions")
        self.assertEqual(psql("SELECT count(*) FROM dolab.pending_file_deletions"), "0")
        self.assertTrue(ali.photo_opens(kept))

        # ---- and back to the data before it, but not what was deleted since
        late = ali.add("added after the restore")
        self.assertEqual(call("DELETE", f"/v1/items/{kept['id']}", token=ali.token)[0], 204)
        backup("undo-restore", "--no-start", answers=("UNDO",))
        up()
        self.assertEqual(ali.sign_in(), 200)
        self.assertTrue(ali.photo_opens(added))
        for gone in (late, kept, item_goes):
            self.assertEqual(ali.item(gone)[0], 404)

        # ---- the database a restore replaced goes after its 7 days
        kept_database = psql("SELECT datname FROM pg_database WHERE datname LIKE 'dolab_before_restore_%'")
        psql(f"ALTER DATABASE {kept_database} RENAME TO dolab_before_restore_20260101000000", "postgres")
        backup("now")
        self.assertEqual(psql("SELECT count(*) FROM pg_database WHERE datname LIKE 'dolab_before_restore_%'"), "0")

    def test_a_stopped_restore_and_a_new_computer(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        up()
        ali, sara = Person("ali"), Person("sara")
        added, kept = ali.add("stays"), ali.add("goes before the backup")
        backup("setup", "--folder", str(folder), answers=(PASS, PASS, "yes"))
        self.assertEqual(call("DELETE", f"/v1/items/{kept['id']}", token=ali.token)[0], 204)
        self.assertEqual(call("DELETE", "/v1/me", token=sara.token)[0], 204)

        # ---- a deletion nobody can settle: the restore stops, the site stays closed
        psql("INSERT INTO dolab.deletion_intents (entry_id, entity_type, entity_id, user_id, created_at) "
             "SELECT gen_random_uuid(), 'item', gen_random_uuid(), id, now() - interval '2 days' FROM dolab.users LIMIT 1")
        time.sleep(1)
        backup("now")
        stuck = sorted(folder.glob("dolab-backup-*.dolab"))[-1]
        psql("DELETE FROM dolab.deletion_intents")
        out = backup("restore", stuck.name, "--no-start", answers=(PASS, "RESTORE"), ok=False)
        self.assertIn("STOPPED", out)
        self.assertIn("UNRESOLVED", out)
        self.assertIn("did not finish", sh(sys.executable, str(HERE / "tunnel.py"), ok=False))
        self.assertEqual(psql("SELECT count(*) FROM dolab.deletion_intents"), "0")  # the live one is untouched
        backup("cancel-restore")
        self.assertNotIn("dolab_restoring", psql("SELECT datname FROM pg_database"))
        up()
        self.assertEqual(ali.sign_in(), 200)
        self.assertTrue(ali.photo_opens(added))

        # ---- a new computer: nothing but the repository, the file and the passphrase
        time.sleep(1)
        backup("now")
        last = sorted(folder.glob("dolab-backup-*.dolab"))[-1]
        generation = health()
        sh(*BACKUP, "--profile", "restore", "down", "-v")
        for path in (HERE / "local").glob("restore-*"):
            path.unlink()
        ENV.unlink()
        sh(sys.executable, str(HERE / "setup.py"))
        self.assertIn("another trial", backup("restore", str(last), answers=(PASS,), ok=False))
        ENV.unlink()
        backup("restore", str(last), "--no-start", answers=(PASS,))
        self.assertNotIn("TRIAL_BACKUP_DIR", ENV.read_text())
        up()
        self.assertGreater(health(), generation)
        self.assertEqual(ali.sign_in(), 200)
        self.assertTrue(ali.photo_opens(added))
        self.assertEqual(ali.item(kept)[0], 404)
        self.assertEqual(sara.sign_in(), 401)
        # Backups can be set up here again, in the same folder.
        backup("setup", "--folder", str(folder), answers=(PASS, PASS, "yes"))


if __name__ == "__main__":
    if os.environ.get("DOLAB_STACK_TEST") != "erases-this-trial" or not ENV.exists() or "\nTEST_STACK=1" not in ENV.read_text():
        sys.exit("this test erases the local staging; read its first lines")
    unittest.main()
