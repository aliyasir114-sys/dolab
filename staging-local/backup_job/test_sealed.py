"""The encrypted stream: what goes in comes out, and any change to the file is refused."""
import io
import os
import unittest
from unittest.mock import patch

import sealed

PASS = "a long backup passphrase"
SALT = bytes(range(16))
CREATED = "2026-12-22T03:33:00Z"


def seal(data: bytes, public: bytes) -> tuple[bytes, bytes]:
    out = io.BytesIO()
    writer = sealed.Writer(out, public, SALT, CREATED)
    writer.write(data)
    writer.close()
    return out.getvalue(), writer.file_key


def unseal(blob: bytes, **how) -> bytes:
    return sealed.Reader(io.BytesIO(blob), **how).read()


class SealedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.public = sealed.public_key(PASS, SALT)
        cls.data = os.urandom(3 * sealed.CHUNK + 7)
        cls.blob, cls.key = seal(cls.data, cls.public)
        cls.body = len(cls.blob) - (len(cls.data) + 4 * sealed.TAG)

    def refused(self, blob: bytes, **how):
        with self.assertRaises(sealed.SealedError):
            unseal(blob, **(how or {"file_key": self.key}))

    def test_round_trip_at_the_edges_of_a_chunk(self):
        for size in (0, 1, sealed.CHUNK - 1, sealed.CHUNK, sealed.CHUNK + 1, 2 * sealed.CHUNK):
            data = os.urandom(size)
            blob, key = seal(data, self.public)
            self.assertEqual(unseal(blob, file_key=key), data, size)

    def test_opens_with_the_passphrase(self):
        self.assertEqual(unseal(self.blob, passphrase=PASS), self.data)

    def test_the_wrong_passphrase(self):
        with self.assertRaisesRegex(sealed.SealedError, "passphrase"):
            unseal(self.blob, passphrase=PASS + "x")

    def test_a_changed_byte_anywhere(self):
        spots = [len(sealed.MAGIC) + 6, self.body - 3]
        spots += [self.body + n * (sealed.CHUNK + sealed.TAG) + 5 for n in range(4)] + [len(self.blob) - 1]
        for spot in spots:
            changed = bytearray(self.blob)
            changed[spot] ^= 1
            self.refused(bytes(changed))

    def test_cut_short_even_at_the_edge_of_a_chunk(self):
        step = sealed.CHUNK + sealed.TAG
        for end in (self.body, self.body + step, self.body + 2 * step, len(self.blob) - 1, 5):
            self.refused(self.blob[:end])

    def test_swapped_chunks(self):
        step, start = sealed.CHUNK + sealed.TAG, self.body
        first, second = self.blob[start:start + step], self.blob[start + step:start + 2 * step]
        self.refused(self.blob[:start] + second + first + self.blob[start + 2 * step:])

    def test_bytes_after_the_end(self):
        self.refused(self.blob + b"x")
        self.refused(self.blob + self.blob[self.body:])

    def test_not_a_backup_and_absurd_header(self):
        self.refused(b"hello")
        self.refused(b"")
        self.refused(sealed.MAGIC + b"\xff\xff\xff\xff" + b"{}")
        self.refused(sealed.MAGIC + b"\x00\x00\x00\x02{}")

    def test_the_public_key_is_not_in_the_file(self):
        # Whoever can write to a synced folder must not be able to make a file that opens.
        header = self.blob[:self.body]
        self.assertNotIn(self.public, header)
        self.assertNotIn(self.public.hex().encode(), header)
        self.assertEqual(sorted(sealed.read_header(io.BytesIO(self.blob))), ["created", "ephemeral", "salt", "v"])

    def test_short_passphrase(self):
        with self.assertRaises(sealed.SealedError):
            sealed.public_key("elevenchars", SALT)

    def test_the_same_words_typed_on_another_keyboard(self):
        # "آ" is one character on some keyboards and two (alef, then madda) on others.
        self.assertEqual(sealed.public_key("\u0622\u0645\u0646 كلمة مرور", SALT),
                         sealed.public_key("\u0627\u0653\u0645\u0646 كلمة مرور", SALT))

    def test_write_after_close(self):
        writer = sealed.Writer(io.BytesIO(), self.public, SALT, CREATED)
        writer.close()
        with self.assertRaises(ValueError):
            writer.write(b"x")


if __name__ == "__main__":
    unittest.main()
