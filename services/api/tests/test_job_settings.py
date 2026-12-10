import importlib.util
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from app.config import load_settings, require_api_process


def orphan_environment():
    return {
        "DOLAB_ENV": "staging",
        "DOLAB_PROCESS_ROLE": "orphans",
        "DOLAB_DATABASE_URL": "postgresql+psycopg://dolab_app:pw@postgres/dolab",
        "DOLAB_STORAGE": "s3",
        "DOLAB_S3_BUCKET": "photos",
        "DOLAB_S3_ENDPOINT_URL": "https://minio:9000",
        "DOLAB_RESTORE_GENERATION": "1",
    }


class JobSettingsTests(unittest.TestCase):
    def test_scheduled_orphan_environment_imports_job_without_signing_secrets(self):
        scheduler_path = Path(__file__).resolve().parents[3] / "staging-local" / "scheduler.py"
        spec = importlib.util.spec_from_file_location("staging_scheduler", scheduler_path)
        scheduler = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(scheduler)
        env = {
            **orphan_environment(),
            "PATH": os.environ.get("PATH", ""),
            "AWS_ACCESS_KEY_ID": "placeholder",
            "AWS_SECRET_ACCESS_KEY": "placeholder",
            "DOLAB_JWT_SECRET": "not-a-real-secret",
            "DOLAB_LEDGER_SIGNING_KEY": "not-a-real-secret",
        }
        with patch.dict(os.environ, env, clear=True):
            child_env = scheduler.job_env("orphans")
        # Windows needs SystemRoot to start Python and load system DLLs.
        if "SystemRoot" in os.environ:
            child_env["SystemRoot"] = os.environ["SystemRoot"]
        result = subprocess.run(
            [sys.executable, "-c", "from app.jobs import orphans; from app.config import settings; "
             "assert settings.process_role == 'orphans' and not settings.jwt_secret "
             "and not settings.ledger_signing_key"],
            cwd=Path(__file__).resolve().parents[1],
            env=child_env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_orphans_settings_are_strict_without_api_or_ledger_secrets(self):
        with patch.dict(os.environ, orphan_environment(), clear=True):
            settings = load_settings()

        self.assertEqual(settings.environment, "staging")
        self.assertEqual(settings.process_role, "orphans")
        self.assertEqual(settings.database_url, orphan_environment()["DOLAB_DATABASE_URL"])
        self.assertEqual(settings.storage, "s3")
        self.assertEqual(settings.jwt_secret, "")
        self.assertEqual(settings.ledger_signing_key, "")
        self.assertEqual(settings.ledger_key_id, "")

    def test_orphans_role_cannot_start_the_api(self):
        with patch.dict(os.environ, orphan_environment(), clear=True):
            settings = load_settings()

        with self.assertRaisesRegex(RuntimeError, "cannot start the API"):
            require_api_process(settings)

    def test_api_entrypoint_rejects_orphan_process_role(self):
        env = {key: value for key, value in os.environ.items()
               if not key.startswith("DOLAB_") and key not in {
                   "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_CA_BUNDLE",
               }}
        env.update(orphan_environment())
        result = subprocess.run(
            [sys.executable, "-c", "import app.main"],
            cwd=Path(__file__).resolve().parents[1],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DOLAB_PROCESS_ROLE=orphans cannot start the API", result.stderr)

    def test_orphans_role_still_requires_postgres_and_https_storage(self):
        for key, value in (
            ("DOLAB_DATABASE_URL", "sqlite:///local.db"),
            ("DOLAB_S3_ENDPOINT_URL", "http://minio:9000"),
        ):
            with self.subTest(key=key):
                environment = orphan_environment()
                environment[key] = value
                with patch.dict(os.environ, environment, clear=True):
                    with self.assertRaises(RuntimeError):
                        load_settings()

    def test_orphans_role_refuses_api_signing_secrets(self):
        for key in ("DOLAB_JWT_SECRET", "DOLAB_LEDGER_SIGNING_KEY"):
            with self.subTest(key=key):
                environment = orphan_environment()
                environment[key] = "not-a-real-secret"
                with patch.dict(os.environ, environment, clear=True):
                    with self.assertRaisesRegex(RuntimeError, "must not be set"):
                        load_settings()


if __name__ == "__main__":
    unittest.main()
