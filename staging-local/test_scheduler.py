"""Unit tests for the local staging scheduler's process boundaries."""
import os
import unittest
from unittest.mock import patch

import scheduler


class JobEnvironmentTests(unittest.TestCase):
    def test_orphans_receives_only_its_database_and_photo_storage_settings(self):
        source = {
            "TZ": "UTC",
            "PATH": "/usr/bin",
            "HOME": "/tmp",
            "DOLAB_ENV": "staging",
            "DOLAB_PROCESS_ROLE": "orphans",
            "DOLAB_RESTORE_GENERATION": "1",
            "AWS_CA_BUNDLE": "/certs/ca.crt",
            "DOLAB_S3_ENDPOINT_URL": "https://minio:9000",
            "DOLAB_DATABASE_URL": "postgresql+psycopg://dolab_app:pw@postgres/dolab",
            "DOLAB_STORAGE": "s3",
            "DOLAB_S3_BUCKET": "photos",
            "DOLAB_S3_REGION": "us-east-1",
            "DOLAB_S3_ENCRYPTION": "AES256",
            "AWS_ACCESS_KEY_ID": "dolab-api",
            "AWS_SECRET_ACCESS_KEY": "photo-secret",
            "DOLAB_JWT_SECRET": "jwt-secret",
            "DOLAB_LEDGER_SIGNING_KEY": "ledger-secret",
            "DOLAB_LEDGER_BUCKET": "ledger",
            "DOLAB_SMTP_PASSWORD": "smtp-secret",
        }
        expected = {
            "TZ", "PATH", "HOME", "DOLAB_ENV", "DOLAB_PROCESS_ROLE",
            "DOLAB_RESTORE_GENERATION", "AWS_CA_BUNDLE", "DOLAB_S3_ENDPOINT_URL",
            "DOLAB_DATABASE_URL", "DOLAB_STORAGE", "DOLAB_S3_BUCKET",
            "DOLAB_S3_REGION", "DOLAB_S3_ENCRYPTION", "AWS_ACCESS_KEY_ID",
            "AWS_SECRET_ACCESS_KEY",
        }

        with patch.dict(os.environ, source, clear=True):
            child_env = scheduler.job_env("orphans")

        self.assertEqual(set(child_env), expected)
        self.assertEqual(child_env["DOLAB_DATABASE_URL"], source["DOLAB_DATABASE_URL"])
        self.assertEqual(child_env["AWS_SECRET_ACCESS_KEY"], source["AWS_SECRET_ACCESS_KEY"])
        self.assertTrue(set(scheduler.FORBIDDEN).isdisjoint(child_env))
        self.assertNotIn("DOLAB_LEDGER_BUCKET", child_env)
        self.assertNotIn("DOLAB_SMTP_PASSWORD", child_env)

    def test_both_scheduler_sets_refuse_api_secrets(self):
        for schedule in scheduler.SETS:
            for secret in scheduler.FORBIDDEN:
                with self.subTest(schedule=schedule, secret=secret):
                    with patch.dict(os.environ, {secret: "not-a-real-secret"}, clear=True):
                        with self.assertRaises(SystemExit):
                            scheduler.check_set(schedule)


if __name__ == "__main__":
    unittest.main()
