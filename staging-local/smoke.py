"""End-to-end check of the local staging (notice #129). Runs inside the staging network, from the
API image (boto3 and Pillow are there):

    docker compose -f staging-local/docker-compose.yml --profile check run --rm smoke

What it proves, against the real containers and the strict staging settings:
  S1  the API answers, in UTC, with the deploy gate's restore generation
  S2  a reset email reaches Mailpit (text and HTML, Arabic, the code in both), and its code works
  S3  a photo upload lands in MinIO encrypted (SSE)
  S4  deleting the item writes a signed ledger entry under COMPLIANCE lock, and leaves the photo
      as an old version only (versioning on), for the 25-day rule to remove
  S5  the photo bucket's lifecycle is exactly ops/storage/photos-lifecycle.json
  S6  B8 locally: not even the administrator can delete a ledger entry
  S7  the API's storage identity cannot read or delete the ledger, or touch another bucket
Prints one line per check, exit 1 on the first failure.
"""
import io
import json
import os
import re
import secrets
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError
from PIL import Image

API = "http://api:8000"
MAILPIT = "http://mailpit:8025"
PHOTOS, LEDGER = "dolab-staging-photos", "dolab-staging-ledger"


def ok(label: str) -> None:
    print(f"ok  {label}", flush=True)


def fail(label: str) -> None:
    print(f"FAIL {label}", flush=True)
    sys.exit(1)


def check(condition: bool, label: str) -> None:
    ok(label) if condition else fail(label)


def call(method: str, path: str, body=None, token: str | None = None, files: tuple | None = None):
    headers = {}
    data = None
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if files:
        boundary = uuid.uuid4().hex
        name, content, kind = files
        data = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{name}\"\r\n"
                f"Content-Type: {kind}\r\n\r\n").encode() + content + f"\r\n--{boundary}--\r\n".encode()
        headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
    elif body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(API + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read()
            return response.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode(errors="replace")


def s3(user: str, secret: str):
    return boto3.client("s3", endpoint_url="https://minio:9000", region_name="us-east-1",
                        aws_access_key_id=user, aws_secret_access_key=secret,
                        config=Config(retries={"max_attempts": 1}))


def denied(fn, *args, **kwargs) -> bool:
    try:
        fn(*args, **kwargs)
    except ClientError as error:
        return error.response["Error"]["Code"] in ("AccessDenied", "ObjectLocked", "InvalidRequest")
    return False


def main() -> None:
    admin = s3("dolab-admin", os.environ["MINIO_ROOT_PASSWORD"])
    api_identity = s3("dolab-api", os.environ["S3_API_SECRET"])

    # S1
    status, health = call("GET", "/health")
    check(status == 200 and health["restore_generation"] == int(os.environ["DOLAB_RESTORE_GENERATION"]),
          f"S1 /health answers with the deploy gate's restore generation ({health})")
    check(time.strftime("%Z") == "UTC", "S1 this container runs in UTC")

    # S2
    email = f"smoke-{secrets.token_hex(4)}@example.com"
    status, user = call("POST", "/v1/auth/register", {"email": email, "password": "first-password-1", "locale": "ar"})
    check(status == 201, f"S2 sign-up ({status})")
    check(call("POST", "/v1/auth/password/forgot", {"email": email})[0] == 202, "S2 forgot password answers 202")
    message = None
    for _ in range(30):
        with urllib.request.urlopen(f"{MAILPIT}/api/v1/search?query=" + urllib.request.quote(f"to:{email}"), timeout=10) as r:
            found = json.loads(r.read())["messages"]
        if found:
            with urllib.request.urlopen(f"{MAILPIT}/api/v1/message/{found[0]['ID']}", timeout=10) as r:
                message = json.loads(r.read())
            break
        time.sleep(1)
    check(message is not None, "S2 the reset email reached Mailpit")
    check(message["Subject"] == "رمز إعادة تعيين كلمة مرور دولاب", "S2 Arabic subject")
    check(message["From"]["Address"] == "no-reply@dolab.local", "S2 sender")
    code = re.search(r"^([A-Za-z0-9_-]{30,})$", message["Text"], re.MULTILINE).group(1)
    html = message["HTML"]
    check('<html lang="ar" dir="rtl">' in html and code in html.replace("<wbr>", ""), "S2 HTML part, Arabic, with the code")
    check("http://localhost:3000/ar/reset-password" in html and code not in re.findall(r'href="([^"]+)"', html)[0],
          "S2 the link opens the reset page and does not carry the code")
    status, _ = call("POST", "/v1/auth/password/reset", {"token": code, "new_password": "second-password-2"})
    check(status == 204, f"S2 the emailed code resets the password ({status})")
    status, tokens = call("POST", "/v1/auth/login", {"email": email, "password": "second-password-2"})
    check(status == 200, "S2 sign-in with the new password")
    token = tokens["access_token"]

    # S3
    status, item = call("POST", "/v1/items", {"name": "Smoke shirt", "category": "shirt"}, token=token)
    check(status == 201, "S3 item created")
    buffer = io.BytesIO()
    Image.new("RGB", (800, 600), (30, 30, 30)).save(buffer, "JPEG")
    status, photo = call("POST", f"/v1/items/{item['id']}/photos", token=token, files=("p.jpg", buffer.getvalue(), "image/jpeg"))
    check(status == 201, f"S3 photo uploaded ({status})")
    prefix = f"{user['id']}/"
    keys = [o["Key"] for o in admin.list_objects_v2(Bucket=PHOTOS, Prefix=prefix).get("Contents", [])]
    check(len(keys) == 2, f"S3 original and thumbnail in MinIO ({len(keys)})")
    check(all(admin.head_object(Bucket=PHOTOS, Key=k).get("ServerSideEncryption") == "AES256" for k in keys),
          "S3 both encrypted at rest (SSE-S3)")

    # S4
    before = {o["Key"] for o in admin.list_objects_v2(Bucket=LEDGER).get("Contents", [])}
    check(call("DELETE", f"/v1/items/{item['id']}", token=token)[0] == 204, "S4 item deleted")
    versions = admin.list_object_versions(Bucket=PHOTOS, Prefix=prefix)
    current = [v for v in versions.get("Versions", []) if v["IsLatest"]]
    old = [v for v in versions.get("Versions", []) if not v["IsLatest"]]
    markers = [m for m in versions.get("DeleteMarkers", []) if m["IsLatest"]]
    check(not current and len(old) == 2 and len(markers) == 2,
          "S4 the photo files are gone; two old versions remain for the 25-day rule")
    entries = sorted({o["Key"] for o in admin.list_objects_v2(Bucket=LEDGER).get("Contents", [])} - before)
    check(len(entries) == 1, f"S4 one new ledger entry ({entries})")
    entry = json.loads(admin.get_object(Bucket=LEDGER, Key=entries[0])["Body"].read())
    check(entry["entity_type"] == "item" and entry["entity_id"] == item["id"] and entry["key_id"] == "local-1",
          "S4 the entry names the item, signed with this staging's key")
    retention = admin.get_object_retention(Bucket=LEDGER, Key=entries[0])["Retention"]
    days = (retention["RetainUntilDate"].timestamp() - time.time()) / 86400
    check(retention["Mode"] == "COMPLIANCE" and 29 < days <= 30, f"S4 the entry is locked in COMPLIANCE mode for 30 days ({days:.2f})")

    # S5
    expected = json.load(open("/ops-storage/photos-lifecycle.json"))["Rules"]
    actual = admin.get_bucket_lifecycle_configuration(Bucket=PHOTOS)["Rules"]
    # The whole rule, as in the file (review #137). One documented exception: MinIO drops
    # AbortIncompleteMultipartUpload (docs/ops/staging-local.md); it may be missing here, never
    # different. AWS is checked against the file in full.
    want = dict(expected[0])
    if "AbortIncompleteMultipartUpload" not in actual[0]:
        want.pop("AbortIncompleteMultipartUpload", None)
    check(len(expected) == 1 and len(actual) == 1 and actual[0] == want,
          f"S5 lifecycle read back from the bucket equals ops/storage/photos-lifecycle.json: "
          f"{json.dumps(actual[0], default=str, sort_keys=True)}")
    check(actual[0]["NoncurrentVersionExpiration"] == {"NoncurrentDays": 25}
          and actual[0]["Expiration"] == {"ExpiredObjectDeleteMarker": True},
          "S5 old versions expire after 25 days, and expired delete markers are removed")
    check(admin.get_bucket_versioning(Bucket=PHOTOS).get("Status") == "Enabled", "S5 photo versions kept")
    for bucket in (PHOTOS, LEDGER):
        rule = admin.get_bucket_encryption(Bucket=bucket)["ServerSideEncryptionConfiguration"]["Rules"][0]
        check(rule["ApplyServerSideEncryptionByDefault"]["SSEAlgorithm"] == "AES256", f"S5 {bucket} encrypted by default")

    # S6
    version_id = admin.head_object(Bucket=LEDGER, Key=entries[0])["VersionId"]
    check(denied(admin.delete_object, Bucket=LEDGER, Key=entries[0], VersionId=version_id),
          "S6 B8 locally: the administrator cannot delete a ledger entry")
    check(denied(admin.put_object_retention, Bucket=LEDGER, Key=entries[0], VersionId=version_id,
                 Retention={"Mode": "COMPLIANCE", "RetainUntilDate": datetime.now(timezone.utc) + timedelta(days=1)}),
          "S6 nor shorten its lock")
    check(admin.head_object(Bucket=LEDGER, Key=entries[0])["VersionId"] == version_id, "S6 the entry is still there")

    # S7
    check(denied(api_identity.get_object, Bucket=LEDGER, Key=entries[0]), "S7 the API cannot read the ledger")
    check(denied(api_identity.list_objects_v2, Bucket=LEDGER), "S7 nor list it")
    check(denied(api_identity.delete_object, Bucket=LEDGER, Key=entries[0]), "S7 nor delete from it")
    check(denied(api_identity.put_bucket_lifecycle_configuration, Bucket=PHOTOS,
                 LifecycleConfiguration={"Rules": []}), "S7 nor change the photo bucket's rules")
    print("local staging: every check passed")


if __name__ == "__main__":
    main()
