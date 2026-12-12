"""Small RPF6 reader for the three hash-verified archives. Metadata stays local."""

import hashlib
import io
import re
import struct
from pathlib import Path

import zstandard as z
from Crypto.Cipher import AES


def use_magic_rdr(directory):
    """Only read format data from the separately installed editor. Never execute it."""
    global key
    path = directory / "Magic_RDR/Application/AppGlobals.cs"
    if not path.is_file() or path.is_symlink() or path.stat().st_size > 100000:
        raise ValueError("Select the Magic-RDR source directory")
    data = path.read_bytes().replace(b"\r\n", b"\n")
    if (
        hashlib.sha256(data).hexdigest()
        != "2368354f5422358b038c5aa7476ba957d863d830515a21c5f2a4238d6d52260b"
    ):
        raise ValueError("Use the documented Magic-RDR revision")
    key_source = data.decode("utf-8").split("byte[] EncryptionKey")[1].split("};")[0]
    key = bytes.fromhex("".join(re.findall(r"0x([0-9a-fA-F]{2})", key_source)))


def crypt(data, en=False):
    cipher = AES.new(key, AES.MODE_ECB)
    n = len(data) & ~15
    block = data[:n]
    for _ in range(16):
        block = (cipher.encrypt if en else cipher.decrypt)(block)
    return block + data[n:]


def hashname(s):
    h = 0
    for c in s.lower():
        h = ((h + c) * 1025) & 0xFFFFFFFF
        h ^= h >> 6
    h = (h * 9) & 0xFFFFFFFF
    return ((h ^ (h >> 11)) * 32769) & 0xFFFFFFFF


class Rpf:
    def __init__(self, p, expected=None):
        self.data = Path(p).read_bytes()
        if expected and hashlib.sha256(self.data).hexdigest() != expected:
            raise ValueError("Unsupported source archive: " + Path(p).name)
        magic, n, debug, flag = struct.unpack_from(">4sIII", self.data)
        assert magic == b"RPF6" and flag == 0xFFFFFFFD
        self.toc = crypt(self.data[16 : 16 + ((n * 20 + 15) & ~15)])
        dbg = crypt(self.data[debug * 8 :])
        names = {
            hashname(s): s.decode("utf8", "replace")
            for s in dbg[n * 8 :].split(b"\0")
            if s
        }
        self.rows = list(struct.iter_unpack(">IIIII", self.toc[: n * 20]))
        self.entries = {}

        def walk(i, path):
            h, sz, off, f, g = self.rows[i]
            if i:
                path += ("/" if path else "") + names.get(h, f"{h:08x}")
            if off >> 31:
                first = off & 0x7FFFFFFF
                for j in range(first, first + (f & 0xFFFFFFF)):
                    walk(j, path)
            else:
                pos = (off & (0x7FFFFF00 if f >> 31 else 0x7FFFFFFF)) * 8
                self.entries[path] = (i, pos, sz & 0xFFFFFFF, f, g)

        walk(0, "")

    def raw(self, name):
        i, pos, size, f, g = self.entries[name]
        return self.data[pos : pos + size]

    def extract(self, name):
        b = self.raw(name)
        if b[:3] == b"RSC":
            b = b[16 if b[3] & 128 else 12 :]
        if b.startswith(b"\x28\xb5\x2f\xfd"):
            return z.ZstdDecompressor().stream_reader(io.BytesIO(b)).read()
        return b
