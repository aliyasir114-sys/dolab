"""What a trial backup holds, inside the encrypted stream (sealed.py): a tar stream of

    database.dump      pg_dump, custom format, taken first
    env                staging-local/.env
    photos/<key>       every current photo file
    ledger/<name>      the deletion ledger, listed only after the last photo was read
    manifest.json      last: the facts, and the size and SHA-256 of every file before it

The order matters: a deletion made while the backup runs is in the ledger, so a restore applies
it. A photo file that was listed and is then gone is accepted only if its owner has a deletion in
that ledger; otherwise something is wrong and the backup fails.
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import tarfile
from pathlib import Path
from typing import BinaryIO, Protocol

FORMAT = 1
BLOCK = 1024 * 1024
FIXED = ("database.dump", "env")
_PART = r"[A-Za-z0-9][A-Za-z0-9._-]*"
_NAME = re.compile(rf"(database\.dump|env|(photos|ledger)(/{_PART})+)")


class BackupError(RuntimeError):
    """The backup could not be made, or its contents are not what they should be."""


class Store(Protocol):
    def names(self) -> list[str]: ...

    def open(self, name: str) -> tuple[int, BinaryIO] | None:
        """Its size and a stream, or None if it does not exist (any more)."""


class _Hashing:
    """Passes reads through and keeps their hash and length."""

    def __init__(self, raw: BinaryIO) -> None:
        self.raw, self.hash, self.size = raw, hashlib.sha256(), 0

    def read(self, size: int = -1) -> bytes:
        data = self.raw.read(size)
        self.hash.update(data)
        self.size += len(data)
        return data

    def facts(self) -> dict:
        return {"size": self.size, "sha256": self.hash.hexdigest()}


def _check_name(name: str) -> None:
    if not _NAME.fullmatch(name):
        raise BackupError(f"unexpected name in the backup: {name[:100]!r}")


def create(out: BinaryIO, *, dump: Path, photos: Store, ledger: Store, env: bytes, facts: dict) -> dict:
    files: dict[str, dict] = {}
    counts = {"photos": 0, "ledger": 0}
    missing: list[str] = []
    owners: set[str] = set()  # users with a deletion in the ledger

    with tarfile.open(fileobj=out, mode="w|", bufsize=BLOCK, format=tarfile.PAX_FORMAT) as tar:
        def add(name: str, size: int, raw: BinaryIO) -> None:
            _check_name(name)
            info = tarfile.TarInfo(name)
            info.size = size
            source = _Hashing(raw)
            try:
                tar.addfile(info, source)
            except OSError as error:
                raise BackupError(f"could not copy {name}: {type(error).__name__}: {error}") from error
            files[name] = source.facts()

        with dump.open("rb") as raw:
            add("database.dump", dump.stat().st_size, raw)
        add("env", len(env), io.BytesIO(env))
        for key in photos.names():
            found = photos.open(key)
            if found is None:
                missing.append(key)
                continue
            add(f"photos/{key}", *found)
            counts["photos"] += 1
        for name in ledger.names():
            found = ledger.open(name)
            if found is None:
                raise BackupError("a ledger entry vanished while it was read")  # they are locked for 30 days
            body = found[1].read()
            try:
                owners.add(json.loads(body)["user_id"])
            except (ValueError, KeyError, TypeError):
                pass  # an invalid entry: copied as it is, and the restore reports it
            add(f"ledger/{name}", len(body), io.BytesIO(body))
            counts["ledger"] += 1
        unexplained = [key for key in missing if key.split("/")[0] not in owners]
        if unexplained:
            raise BackupError(f"{len(unexplained)} photo file(s) vanished with no deletion in the ledger")
        manifest = {"format": FORMAT, **facts, "counts": counts, "files": files}
        raw_manifest = json.dumps(manifest).encode("utf-8")
        info = tarfile.TarInfo("manifest.json")
        info.size = len(raw_manifest)
        tar.addfile(info, io.BytesIO(raw_manifest))
    return manifest


def read(stream: BinaryIO, target: Path | None) -> dict:
    """Check every file against the manifest and return it. With a target folder, write the files
    there as well; nothing in it may be used unless this returns."""
    seen: dict[str, dict] = {}
    manifest = None
    try:
        with tarfile.open(fileobj=stream, mode="r|", bufsize=BLOCK) as tar:
            for member in tar:
                if manifest is not None:
                    raise BackupError("the backup goes on after its manifest")
                if not member.isreg():
                    raise BackupError("the backup holds something that is not a file")
                source = _Hashing(tar.extractfile(member))
                if member.name == "manifest.json":
                    manifest = json.loads(source.read())
                    continue
                _check_name(member.name)
                if member.name in seen:
                    raise BackupError(f"{member.name} is in the backup twice")
                if target is None:
                    while source.read(BLOCK):
                        pass
                else:
                    path = target / member.name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with path.open("wb") as copy:
                        while block := source.read(BLOCK):
                            copy.write(block)
                seen[member.name] = source.facts()
        while stream.read(BLOCK):  # to the authenticated end of the file
            pass
    except (tarfile.TarError, json.JSONDecodeError, UnicodeDecodeError) as error:
        raise BackupError(f"the backup's contents are damaged ({type(error).__name__})") from error
    if not isinstance(manifest, dict):
        raise BackupError("the backup has no manifest: it is incomplete")
    if manifest.get("format") != FORMAT:
        raise BackupError("this backup was made by another version of DOLAB: update first (git pull)")
    if manifest.get("files") != seen or any(name not in seen for name in FIXED):
        raise BackupError("the backup's contents do not match its manifest")
    return manifest
