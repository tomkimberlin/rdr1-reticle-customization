"""Use only the project's resource transforms and the editor's standard exports."""
import sys, struct
from pathlib import Path

def transform(work, source, output):
    import zstandard as z
    import menu, labels, pc_strings, stage
    from preview import preview
    from event import event
    from vector import EXTRA, LIST_EXTRA
    from frames import padded_hud
    with source.open("rb") as stream:
        options = bytearray(source.stat().st_size)
        if stream.readinto(options) != len(options) or stream.read(1):
            raise ValueError("Stock menu size changed")
    if stage.digest(options) != "6a01b88d2b1eb1dc589ccf9676b3e3a90e9799315cfe69a9b001dfc6fea8432b":
        raise ValueError("Unsupported stock menu")
    frame = slice(205384, 205384 + 6252)
    xml = z.ZstdDecompressor().decompress(options[frame])
    options[frame] = stage.exact_frame(menu.patch(xml), 6252)
    if stage.digest(options) != "79de256f4acf8c7f0f8aa2c64b5fc60b62c38992d8e1e50459ae260a25112dfa":
        raise ValueError("Menu result mismatch")
    output.write_bytes(options)
    del options
    print("Verified v1.2.0 content")
    changed = work / "changed"
    changed.mkdir()
    for name in ("global", "interface"):
        table = name + "_win32.strtbl"
        (changed / table).write_bytes(pc_strings.patch((work / "strings" / table).read_bytes()))
        name += "-en.wst"
        raw = (work / "strings" / name).read_bytes()
        text = z.ZstdDecompressor().decompress(raw[12:], max_output_size=16<<20)
        (changed / name).write_bytes(raw[:12] + z.ZstdCompressor(level=19).compress(labels.patch(text)))
    for name in ("mp_hud.wsf", "mp_hud_z.wsf", "list.wsf", "list_z.wsf"):
        raw = (work / "flash" / name).read_bytes()
        original = z.ZstdDecompressor().decompress(raw[12:], max_output_size=16<<20)
        flags = struct.unpack_from("<I", raw, 8)[0]
        unit = 256 << ((flags >> 11) & 15)
        if name.startswith("list"):
            extra, physical = LIST_EXTRA, 0xD000
            payload = preview(original)[0]
            packed = stage.exact_frame(payload, len(raw) + 8192 - 12)
        else:
            extra, physical = EXTRA, 0x800000
            payload = event(original)[0]
            packed = padded_hud(z.ZstdCompressor(level=3), payload, len(raw) + 98304 - 12)
        if (raw[:4] != b"RSC\x05" or extra % unit or len(original) != (flags & 2047) * unit + physical
                or len(payload) != len(original) + extra
                or z.ZstdDecompressor().decompress(packed, max_output_size=16<<20) != payload):
            raise ValueError("Movie verification failed")
        (changed / name).write_bytes(raw[:8] + struct.pack("<I", flags + extra // unit) + packed)
    print("Prepared four movies and four string resources.")

if __name__ == "__main__":
    d = Path(sys.argv[1])
    base = d / "rdr1-reticle-customization" / "build"
    sys.path[:0] = [str(d / "vendor"), str(base / "src"), str(base / "hud")]
    transform(d, Path(sys.argv[2]), d / "stage/game/content.rpf")
