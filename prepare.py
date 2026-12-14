"""Build an owner-local, offline, verified installation stage. Never write to the source game."""

import argparse
import os
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from installer import (
    NATIVE,
    RUNTIME,
    STOCK,
    digest,
    need,
    plain_dir,
    verified_stage,
)

BASE = Path(__file__).resolve().parent


def build_hud(original, out, reader):
    sys.path.insert(0, str(BASE / "build/hud"))
    sys.path.insert(0, str(BASE / "build/src"))
    import zstandard
    from stage import exact_frame
    from preview import preview
    from event import event
    from vector import EXTRA, LIST_EXTRA
    from frames import padded_hud

    sys.path.insert(0, str(BASE / "build/tools"))
    old = Path.cwd()
    try:
        from archive import Rpf, crypt, use_magic_rdr

        use_magic_rdr(reader)
        r = Rpf(original, expected=STOCK["game/flash.rpf"])
        toc = bytearray(r.toc)
        edits = {}
        codec = zstandard.ZstdCompressor(level=3)
        for movie in ("mp_hud", "mp_hud_z", "list", "list_z"):
            key = "flash/efigs/" + movie + ".wsf"
            idx, pos, size, flags, _ = r.entries[key]
            original_data = r.extract(key)
            extra = LIST_EXTRA if movie.startswith("list") else EXTRA
            if movie.startswith("list"):
                payload = preview(original_data)[0]
                target = size + 8192
                compressed = exact_frame(payload, target - 12)
            else:
                payload = event(original_data)[0]
                target = size + 98304
                compressed = padded_hud(codec, payload, target - 12)
            check = zstandard.ZstdDecompressor().decompressobj()
            need(
                len(original_data) + extra == len(payload)
                and check.decompress(compressed) == payload
                and check.eof
                and not check.unused_data,
                "Movie verification failed",
            )
            prefix = r.raw(key)[:12]
            # These RSC05 resources encode virtual size in units of
            # 256 << exponent. Preserve the physical allocation and version.
            unit = 256 << ((flags >> 11) & 15)
            physical = 0xD000 if movie.startswith("list") else 0x800000
            need(prefix[:4] == b"RSC\x05" and struct.unpack_from("<I", prefix, 8)[0] == flags
                 and (flags & 0x7ff) * unit + physical == len(original_data)
                 and extra % unit == 0, "Unsupported movie page layout")
            updated = flags + extra // unit
            struct.pack_into(">I", toc, 20 * idx + 12, updated)
            new = prefix[:8] + struct.pack("<I", updated) + compressed
            need(len(new) == target, "Frame size mismatch")
            edits[pos] = (size, new)
        for i, (_, length, loc, flags, _) in enumerate(r.rows):
            if loc >> 31:
                continue
            pos = (loc & (0x7FFFFF00 if flags >> 31 else 0x7FFFFFFF)) * 8
            shift = sum(len(new) - n for o, (n, new) in edits.items() if o < pos)
            struct.pack_into(">I", toc, 20 * i + 8, loc + shift // 8)
            if pos in edits:
                struct.pack_into(
                    ">I", toc, 20 * i + 4, (length & 0xF0000000) | len(edits[pos][1])
                )
        header = bytearray(r.data[:16])
        growth = sum(len(new) - n for n, new in edits.values())
        struct.pack_into(
            ">I", header, 8, int.from_bytes(header[8:12], "big") + growth // 8
        )
        with out.open("xb") as f:
            f.write(header)
            f.write(crypt(bytes(toc), True))
            last = f.tell()
            data = memoryview(r.data)
            for pos, (size, new) in sorted(edits.items()):
                f.write(data[last:pos])
                f.write(new)
                last = pos + size
            f.write(data[last:])
    finally:
        os.chdir(old)


def prepare(game, reader, plugin, runtime, out):
    if not __debug__:
        raise ValueError("Use Python with assertions enabled")
    game, reader, plugin, runtime, out = [
        p.absolute() for p in (game, reader, plugin, runtime, out)
    ]
    plain_dir(game)
    plain_dir(game / "game")
    plain_dir(reader)
    plain_dir(out.parent)
    need(
        not out.exists() and not out.is_symlink() and not out.is_relative_to(game),
        "Choose a new work directory outside the game",
    )
    need(digest(runtime) == RUNTIME, "Expected the original RedHook v0.8 ZIP")
    need(
        digest(plugin) == NATIVE["ReticleSettings.red"],
        "Wrong Aiming Reticle candidate binary",
    )
    need(
        (reader / "Magic_RDR/Application/AppGlobals.cs").is_file(),
        "Choose the Magic-RDR source directory",
    )
    for n in ("game/content.rpf", "game/strings_d11generic.rpf"):
        need(digest(game / n) == STOCK[n], "Wrong original archive: " + n)
    flash = "game/flash.rpf"
    existing = digest(game / flash)
    need(existing == STOCK[flash], "Unsupported HUD")
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "stage"
        stage.mkdir(mode=0o700)
        subprocess.run(
            [
                sys.executable,
                "-B",
                str(BASE / "build/tools/build_resources.py"),
                str(game / "game/content.rpf"),
                str(game / "game/strings_d11generic.rpf"),
                str(reader),
                str(plugin),
                str(stage / "game"),
            ],
            check=True,
        )
        (stage / "game/ReticleSettings.red").rename(stage / "ReticleSettings.red")
        build_hud(game / flash, stage / flash, reader)
        with zipfile.ZipFile(runtime) as z:
            for name in ("winmm.dll", "RedHook.dll", "RedHook.ini"):
                b = z.read(name)
                if name.endswith(".ini"):
                    b = b.replace(
                        b"SkipIntroLogos=true", b"SkipIntroLogos=false"
                    ).replace(b"InternalConsole=true", b"InternalConsole=false")
                (stage / name).write_bytes(b)
        verified_stage(stage)
        need(not out.exists() and not out.is_symlink(), "Output directory is occupied")
        os.rename(stage, out)
    print("All seven local payloads verified. Keep this generated directory private.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("source_game", "magic_rdr", "plugin", "runtime_zip", "new_stage"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    prepare(
        args.source_game, args.magic_rdr, args.plugin, args.runtime_zip, args.new_stage
    )
