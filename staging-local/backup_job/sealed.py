"""The encrypted stream of a trial backup (notice #184; docs/superpowers/specs/
2026-12-22-trial-backup-design.md).

A passphrase and a salt give an X25519 key pair (scrypt). The computer keeps only the public
half, which can make a backup and cannot open one, so the daily run needs no passphrase.

    file   = MAGIC, header length (4 bytes), header (JSON: v, created, salt, ephemeral), chunks
    key    = HKDF-SHA256(X25519(ephemeral, public), salt = ephemeral + public)
    chunk  = AES-256-GCM of up to 1 MiB; nonce = 11-byte counter + 1 for the last chunk, else 0;
             the header's SHA-256 is authenticated with every chunk

So a changed, cut, reordered or extended file is refused (the construction age uses). The public
key is deliberately NOT in the file: someone who can write to the backup folder could otherwise
make a file of their own that opens with Ali's passphrase.
"""
from __future__ import annotations

import base64
import hashlib
import json
import struct
import unicodedata
from typing import BinaryIO

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

MAGIC = b"DOLAB-BACKUP-1\n"
CHUNK = 1024 * 1024
TAG = 16
MAX_HEADER = 4096
MIN_PASSPHRASE = 12


class SealedError(RuntimeError):
    """The file is not a backup, is damaged, or does not open with this passphrase."""


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _private(passphrase: str, salt: bytes) -> X25519PrivateKey:
    # About 128 MB and a fraction of a second: slow for whoever tries many passphrases.
    # NFC: the same Arabic letters may arrive as different characters from another keyboard.
    text = unicodedata.normalize("NFC", passphrase).encode("utf-8")
    seed = Scrypt(salt=salt, length=32, n=2**17, r=8, p=1).derive(text)
    return X25519PrivateKey.from_private_bytes(seed)


def public_key(passphrase: str, salt: bytes) -> bytes:
    if len(passphrase) < MIN_PASSPHRASE:
        raise SealedError(f"use a passphrase of {MIN_PASSPHRASE} characters or more")
    return _private(passphrase, salt).public_key().public_bytes_raw()


def _file_key(shared: bytes, ephemeral: bytes, public: bytes) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=ephemeral + public,
                info=b"dolab-trial-backup-v1").derive(shared)


def _nonce(counter: int, last: bool) -> bytes:
    return counter.to_bytes(11, "big") + (b"\x01" if last else b"\x00")


class Writer:
    """File-like: write() any amount, then close(). The file is incomplete until close()."""

    def __init__(self, raw: BinaryIO, public: bytes, salt: bytes, created: str) -> None:
        ephemeral = X25519PrivateKey.generate()
        ephemeral_public = ephemeral.public_key().public_bytes_raw()
        shared = ephemeral.exchange(X25519PublicKey.from_public_bytes(public))
        self.file_key = _file_key(shared, ephemeral_public, public)
        header = json.dumps({"v": 1, "created": created, "salt": _b64(salt), "ephemeral": _b64(ephemeral_public)},
                            sort_keys=True).encode("ascii")
        self._raw, self._aead = raw, AESGCM(self.file_key)
        self._about = hashlib.sha256(header).digest()
        self._buffer, self._counter, self._closed = bytearray(), 0, False
        raw.write(MAGIC + struct.pack(">I", len(header)) + header)

    def _chunk(self, data: bytes, last: bool) -> None:
        self._raw.write(self._aead.encrypt(_nonce(self._counter, last), data, self._about))
        self._counter += 1

    def write(self, data: bytes) -> int:
        if self._closed:
            raise ValueError("the backup is closed")
        self._buffer += data
        # One byte more than a chunk has to be waiting: the last chunk is written by close().
        while len(self._buffer) > CHUNK:
            self._chunk(bytes(self._buffer[:CHUNK]), last=False)
            del self._buffer[:CHUNK]
        return len(data)

    def flush(self) -> None:
        pass

    def close(self) -> None:
        if not self._closed:
            self._closed = True
            self._chunk(bytes(self._buffer), last=True)


def _read_header(raw: BinaryIO) -> tuple[dict, bytes]:
    if raw.read(len(MAGIC)) != MAGIC:
        raise SealedError("this is not a DOLAB backup file")
    length = raw.read(4)
    size = struct.unpack(">I", length)[0] if len(length) == 4 else MAX_HEADER + 1
    if size > MAX_HEADER:
        raise SealedError("the backup file is damaged (header)")
    data = raw.read(size)
    try:
        header = json.loads(data)
        if len(data) != size or header["v"] != 1 or not isinstance(header["created"], str) or \
                len(base64.b64decode(header["salt"], validate=True)) != 16 or \
                len(base64.b64decode(header["ephemeral"], validate=True)) != 32:
            raise ValueError
    except (ValueError, KeyError, TypeError):
        raise SealedError("the backup file is damaged (header)") from None
    return header, data


def read_header(raw: BinaryIO) -> dict:
    """The clear part: when it was made. Not proof of anything until the file is opened."""
    return _read_header(raw)[0]


class Reader:
    """File-like: every byte it returns has been authenticated. The end is an error if it is not
    the real end."""

    def __init__(self, raw: BinaryIO, *, passphrase: str | None = None, file_key: bytes | None = None) -> None:
        header, data = _read_header(raw)
        self.created: str = header["created"]
        if file_key is None:
            if passphrase is None:
                raise ValueError("a passphrase or a file key is needed")
            ephemeral = base64.b64decode(header["ephemeral"])
            private = _private(passphrase, base64.b64decode(header["salt"]))
            try:
                shared = private.exchange(X25519PublicKey.from_public_bytes(ephemeral))
            except ValueError:
                raise SealedError("the backup file is damaged (header)") from None
            file_key = _file_key(shared, ephemeral, private.public_key().public_bytes_raw())
        self._raw, self._aead = raw, AESGCM(file_key)
        self._about = hashlib.sha256(data).digest()
        self._counter, self._ready, self._at, self._ended = 0, b"", 0, False
        self._next = self._block()

    def _block(self) -> bytes:
        want, parts = CHUNK + TAG, []
        while want:  # a folder on a network may return less than asked
            part = self._raw.read(want)
            if not part:
                break
            parts.append(part)
            want -= len(part)
        return b"".join(parts)

    def _advance(self) -> None:
        block, self._next = self._next, self._block()
        last = not self._next
        try:
            self._ready = self._aead.decrypt(_nonce(self._counter, last), block, self._about)
        except (InvalidTag, ValueError):
            raise SealedError("wrong passphrase, or the backup file is damaged" if self._counter == 0
                              else "the backup file is damaged or incomplete") from None
        self._at, self._ended = 0, last
        self._counter += 1

    def read(self, size: int = -1) -> bytes:
        parts, left = [], float("inf") if size is None or size < 0 else size
        while left > 0:
            if self._at >= len(self._ready):
                if self._ended:
                    break
                self._advance()
                continue
            part = self._ready[self._at:self._at + int(min(left, CHUNK))]
            self._at += len(part)
            left -= len(part)
            parts.append(part)
        return b"".join(parts)
