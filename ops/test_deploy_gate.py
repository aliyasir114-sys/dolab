"""Tests of ops/deploy_gate.py (step H3, notice #97): python -m unittest."""

import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import deploy_gate as G

SUPPORTS = json.dumps({"service": "dolab-api", "supports_restore_generation": True})
REGISTER = json.dumps([{"date": "2027-01-10", "backup_id": "snap-1", "generation": 1},
                       {"date": "2027-02-02", "backup_id": "snap-1", "generation": 2}])


class Plan(unittest.TestCase):
    def test_a_release_that_supports_the_composite_version_gets_mains_generation(self):
        # Design 6, case 1: a rollback to such a release, with a newer generation on main since it
        # was built, is deployed with the current generation.
        self.assertEqual(G.plan(REGISTER, SUPPORTS), 2)
        self.assertEqual(G.plan("[]", SUPPORTS), 0)

    def test_a_release_that_does_not_support_it_is_refused_with_the_reason(self):
        # Design 6, case 2.
        for release in (None, json.dumps({"service": "dolab-api"}),
                        json.dumps({"supports_restore_generation": "true"}),
                        json.dumps({"supports_restore_generation": False}), "[]", "not json"):
            with self.subTest(release=release):
                with self.assertRaises(G.Refused) as refused:
                    G.plan(REGISTER, release)
                self.assertTrue(str(refused.exception))

    def test_an_invalid_register_on_main_refuses_every_deploy(self):
        for register in ("not json", "{}", json.dumps([{"date": "2027-01-10", "backup_id": "s", "generation": 0}])):
            with self.subTest(register=register):
                with self.assertRaisesRegex(G.Refused, "register on main is not valid"):
                    G.plan(register, SUPPORTS)

    def test_the_repository_release_manifest_and_register_pass(self):
        root = Path(__file__).resolve().parent.parent
        release = (root / "services" / "api" / "release.json").read_text(encoding="utf-8")
        register = (root / "ops" / "restore-generations.json").read_text(encoding="utf-8")
        self.assertIsInstance(G.plan(register, release), int)


class Health(BaseHTTPRequestHandler):
    body = b"{}"

    def do_GET(self):  # noqa: N802
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(type(self).body)

    def log_message(self, *args):
        pass


class Verify(unittest.TestCase):
    def serve(self, body: dict | bytes) -> str:
        Health.body = body if isinstance(body, bytes) else json.dumps(body).encode()
        server = HTTPServer(("127.0.0.1", 0), Health)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{server.server_port}/health"

    def test_the_server_announcing_mains_generation_passes(self):
        url = self.serve({"status": "ok", "restore_generation": 2})
        self.assertEqual(G.verify(REGISTER, G.announced_generation(url)), 2)

    def test_a_different_generation_fails(self):
        url = self.serve({"status": "ok", "restore_generation": 1})
        with self.assertRaisesRegex(G.Refused, "announces restore generation 1, the register on main 2"):
            G.verify(REGISTER, G.announced_generation(url))

    def test_no_generation_or_no_server_fails(self):
        for body in ({"status": "ok"}, {"restore_generation": "2"}, b"not json"):
            with self.subTest(body=body):
                with self.assertRaises(G.Refused):
                    G.announced_generation(self.serve(body))
        with self.assertRaises(G.Refused):
            G.announced_generation("http://127.0.0.1:9/health", timeout=1)
        with self.assertRaisesRegex(G.Refused, "not an http"):
            G.announced_generation("file:///etc/hostname")

    def test_the_command_line_exit_codes(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            register, release = Path(tmp, "r.json"), Path(tmp, "release.json")
            register.write_text(REGISTER)
            release.write_text(SUPPORTS)
            self.assertEqual(G.main(["plan", "--register", str(register), "--release", str(release)]), 0)
            self.assertEqual(G.main(["plan", "--register", str(register), "--release", str(Path(tmp, "none"))]), 2)
            url = self.serve({"status": "ok", "restore_generation": 1})
            self.assertEqual(G.main(["verify", "--register", str(register), "--health-url", url]), 1)


if __name__ == "__main__":
    unittest.main()
