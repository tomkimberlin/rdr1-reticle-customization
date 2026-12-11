"""Build and verify an isolated local menu and both native PC string catalogs."""

import argparse
import hashlib
import os
import struct
import sys
import tempfile
from pathlib import Path

if not __debug__:
    raise RuntimeError("Build verification requires Python without -O")
a = argparse.ArgumentParser(description=__doc__)
a.add_argument("content", type=Path)
a.add_argument("strings", type=Path)
a.add_argument("local_reader", type=Path, help="Local Magic-RDR checkout")
a.add_argument("plugin", type=Path, help="Verified, separately built plug-in")
a.add_argument("output", type=Path, help="New private staging folder")
args = a.parse_args()
destdir = args.output.absolute()
if destdir.exists() or destdir.is_symlink():
    raise FileExistsError("Output must be new")
src = args.strings.resolve(strict=True)
reader = args.local_reader.resolve(strict=True)
plugin = args.plugin.read_bytes()
from lab import FILES

if hashlib.sha256(plugin).hexdigest() != FILES["ReticleSettings.red"][1]:
    raise ValueError("Unsupported plug-in build")
scratch = tempfile.TemporaryDirectory(dir=destdir.parent)
stage_dir = Path(scratch.name) / "stage"
stage_dir.mkdir(mode=0o700)
home = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(home / "src"))
import labels
import menu
import pc_strings
import stage
import zstandard

stock = args.content
data = bytearray(stock.read_bytes())
key, offset, size, _, _ = stage.TARGETS["content.rpf"][1][0]
if stage.digest(data) != stage.TARGETS["content.rpf"][0]:
    raise ValueError("Unsupported content archive")
if stage.digest(src.read_bytes()) != stage.TARGETS["strings_d11generic.rpf"][0]:
    raise ValueError("Unsupported strings archive")
original = zstandard.ZstdDecompressor().decompress(data[offset : offset + size])
xml = menu.patch(original)
data[offset : offset + size] = stage.exact_frame(xml, size)
(stage_dir / "content.rpf").write_bytes(data)
from archive import Rpf, crypt, use_magic_rdr

use_magic_rdr(reader)

assert stage.digest(src.read_bytes()) == stage.TARGETS["strings_d11generic.rpf"][0]
r = Rpf(src)
edits = []
for name in ("strings/global_win32.strtbl", "strings/interface_win32.strtbl"):
    i, o, n, f, g = r.entries[name]
    assert f == n and len(r.raw(name)) == n
    fresh = pc_strings.patch(r.raw(name))
    edits.append((o, n, fresh, name, i))
for name in ("strings/global-en.wst", "strings/interface-en.wst"):
    i, o, n, f, g = r.entries[name]
    raw = r.raw(name)
    assert raw[:3] == b"RSC" and raw[12:16] == bytes.fromhex("28b52ffd")
    decoded = labels.patch(r.extract(name))
    fresh = raw[:12] + zstandard.ZstdCompressor(level=19).compress(decoded)
    edits.append((o, n, fresh, name, i))
edits.sort()
toc = bytearray(r.toc)
for i, (_, length, encoded, flags, _) in enumerate(r.rows):
    if encoded >> 31:
        continue
    pos = (encoded & (0x7FFFFF00 if flags >> 31 else 0x7FFFFFFF)) * 8
    delta = sum(
        ((len(new) - n + 2047) // 2048) * 2048
        for o, n, new, name, j in edits
        if o < pos
    )
    struct.pack_into(">I", toc, i * 20 + 8, encoded + delta // 8)
    for o, n, new, name, j in edits:
        if i == j:
            struct.pack_into(">I", toc, i * 20 + 4, (length & 0xF0000000) | len(new))
            if name.endswith(".strtbl"):
                struct.pack_into(">I", toc, i * 20 + 12, len(new))
head = bytearray(r.data[:16])
growth = sum(((len(new) - n + 2047) // 2048) * 2048 for o, n, new, name, j in edits)
struct.pack_into(">I", head, 8, int.from_bytes(head[8:12], "big") + growth // 8)
out = head + crypt(bytes(toc), True)
pos = len(out)
for o, n, new, name, j in edits:
    out += (
        r.data[pos:o]
        + new
        + bytes(((len(new) - n + 2047) // 2048) * 2048 + n - len(new))
    )
    pos = o + n
out += r.data[pos:]
dest = stage_dir / "strings_d11generic.rpf"
dest.write_bytes(out)
rr = Rpf(dest)
for name in r.entries:
    assert rr.raw(name) == next(
        (new for o, n, new, k, j in edits if k == name), r.raw(name)
    )
print(
    "Re-opened both archives; all other string members identical. Preserved every old language record and verified each new key in both PC tables."
)
(stage_dir / "ReticleSettings.red").write_bytes(plugin)
for rel, (_, h) in FILES.items():
    if stage.digest((stage_dir / Path(rel).name).read_bytes()) != h:
        raise ValueError("Final stage mismatch: " + rel)
if destdir.exists() or destdir.is_symlink():
    raise FileExistsError("Output became occupied")
os.rename(stage_dir, destdir)
scratch.cleanup()
print("Verified both archives and plug-in before creating the private stage.")
