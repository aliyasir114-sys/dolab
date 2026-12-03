"""The restore reader on MinIO (notice #83, request R; L12): the read-only ledger identity made in CI
with ops/ledger-reader-policy.json. MinIO only (the CI MinIO job); the database is a fake here, the
PostgreSQL side is in test_pg_restore.py."""
import os
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from app import ledger, restore as RS
from app.jobs import reconcile as R
from tests.test_reconcile_minio import BUCKET, READER_KEY, client
from tests.test_restore import FakeDb, KEYS, SIGNER

pytestmark = pytest.mark.skipif(not READER_KEY, reason="needs MinIO with the read-only ledger user (CI)")

T = datetime.now(timezone.utc) - timedelta(hours=1)


@pytest.fixture
def reader():
    return client(READER_KEY, os.environ["DOLAB_TEST_LEDGER_READER_SECRET"])


def put(*entries):
    admin = client()
    for e in entries:
        admin.put_object(Bucket=BUCKET, Key=e.object_name, Body=e.to_json())


def make(entity_type="item", at=None):
    user = str(uuid.uuid4())
    entity = user if entity_type == "profile" else str(uuid.uuid4())
    return ledger.make_entry(SIGNER, "test-1", entity_type, entity, user, at or datetime.now(timezone.utc),
                             environment="test", version=2 if entity_type == "profile" else 1)


def test_the_restore_reads_the_bucket_with_the_read_only_identity_and_applies(reader):
    item, profile = make(), make("profile")
    put(item, profile)
    db = FakeDb(item, profile)
    report = RS.run(R.S3LedgerReader(BUCKET, reader), db, KEYS, T)
    assert not report.read_failed and report.applied["deleted"] >= 2
    assert ("item", item.entity_id) not in db.present and ("profile", profile.entity_id) not in db.present


def test_l12_an_unreachable_container_stops_the_restore_before_any_change(reader):
    item = make()
    put(item)
    db = FakeDb(item)
    report = RS.run(R.S3LedgerReader("dolab-ci-no-such-bucket", reader), db, KEYS, T)
    assert report.read_failed and RS.exit_code(report) == 2
    assert db.calls == [] and ("item", item.entity_id) in db.present


def test_l12_an_unreadable_object_stops_the_restore_before_any_change(reader):
    broken = make()
    put(broken)

    class Vanishing(R.S3LedgerReader):
        def get(self, name):
            if name == broken.object_name:
                raise ConnectionError("reset")
            return super().get(name)

    db = FakeDb(broken)
    report = RS.run(Vanishing(BUCKET, reader), db, KEYS, T)
    assert report.read_failed and db.calls == []
