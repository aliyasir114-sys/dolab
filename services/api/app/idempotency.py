"""Writes a client may safely send again (plan 4.8.2, "إعادة إرسال الكتابة"; step D3, notice #100).

A write carrying an Idempotency-Key header (a UUID the client makes for that one change) is done
once. The key, a hash of the request and the answer are saved in the write's own transaction, so
there is never a write without its key or a key without its write. The same key again:
- with the same request: the saved answer, without doing the write a second time;
- with a different request: 422 idempotency_key_reused.

The check runs after the user's row is locked (app.sync), so two copies of one request sent at
once take turns: the second finds the first's answer. A key is kept 24 hours; the user's expired
keys are removed with their next keyed write, and every key goes with the account.
"""
import hashlib
import json
import re
from datetime import timedelta

from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from . import clock
from .models import IdempotencyKey, as_utc

HEADER = "Idempotency-Key"
KEY = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
KEEP = timedelta(hours=24)


def key_from(request: Request) -> str | None:
    """The request's key, or None. 400 if it is not a lowercase UUID."""
    value = request.headers.get(HEADER)
    if value is None:
        return None
    if not KEY.fullmatch(value):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, {"code": "bad_idempotency_key"})
    return value


def digest(request: Request, payload: bytes) -> str:
    """What was asked: the method, the path and the body (canonical JSON, or a file's bytes)."""
    h = hashlib.sha256()
    for part in (request.method.encode(), b"\0", request.url.path.encode(), b"\0", payload):
        h.update(part)
    return h.hexdigest()


def json_payload(body: BaseModel) -> bytes:
    return json.dumps(body.model_dump(mode="json", exclude_unset=True), sort_keys=True, separators=(",", ":")).encode()


def replay(db: Session, user_id: str, key: str | None, request_hash: str) -> JSONResponse | None:
    """The saved answer for this key, or None to go on with the write. The caller holds the
    user's row lock. 422 if the key was used for another request."""
    if key is None:
        return None
    saved = db.scalar(select(IdempotencyKey).where(IdempotencyKey.user_id == user_id, IdempotencyKey.key == key))
    if saved is None or as_utc(saved.created_at) < clock.now() - KEEP:
        return None
    if saved.request_hash != request_hash:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, {"code": "idempotency_key_reused"})
    return JSONResponse(json.loads(saved.response_body), status_code=saved.status_code,
                        headers={"Idempotent-Replayed": "true"})


def remember(db: Session, user_id: str, key: str | None, request_hash: str, status_code: int,
             answer: BaseModel) -> None:
    """Save the answer with the write (call before its commit). Also drops the user's expired keys,
    this one included if it had expired. Not committed."""
    if key is None:
        return
    db.execute(delete(IdempotencyKey).where(
        IdempotencyKey.user_id == user_id,
        (IdempotencyKey.created_at < clock.now() - KEEP) | (IdempotencyKey.key == key)))
    db.add(IdempotencyKey(user_id=user_id, key=key, request_hash=request_hash, status_code=status_code,
                          response_body=json.dumps(answer.model_dump(mode="json")), created_at=clock.now()))
