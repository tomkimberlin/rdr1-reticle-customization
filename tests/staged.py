"""Read-only owner-local checks. Arguments are the original backup folder,
installed fixture root and local reader directory. Requires an isolated copy.
"""

import struct
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root), *(str(root / "build" / d) for d in ("src", "tools", "hud"))]
from resources import check_menu, check_movie
from archive import Rpf, use_magic_rdr
from labels import joaat, read
from pc_strings import unpack

import installer

if not __debug__:
    raise RuntimeError("Tests require assertions")
stock, fixture, reader = [Path(name).resolve(strict=True) for name in sys.argv[1:]]
use_magic_rdr(reader)
game = fixture / "game"
assert installer.snapshot(fixture) == installer.NATIVE


def pair(name, changed):
    base = Rpf(stock / name, expected=installer.STOCK["game/" + name])
    candidate = Rpf(game / name)
    assert base.entries.keys() == candidate.entries.keys()
    actual = set()
    for p in base.entries:
        if base.raw(p) != candidate.raw(p):
            actual.add(p)
    assert set(changed) == actual, (name, len(actual), actual - set(changed))
    print(
        "Identical unmodified members",
        name,
        len(base.entries) - len(actual),
        "changed",
        len(actual),
    )
    return base, candidate


option = "content/ui/pausemenu/options.sc.xml"
a, b = pair("content.rpf", [option])
ids, options = check_menu(a.extract(option), b.extract(option))
del a, b
keys = {
    joaat(k): v
    for k, v in zip(
        ids + ["ReticleSection", "ReticleConfirmText"],
        [
            "Reticle Style",
            "Reticle Color",
            "Reticle Size",
            "Reticle Opacity",
            "Reticle Outline",
            "Thickness",
            "Classic Gap",
            "Aiming Reticle",
            "Restore all aiming reticle settings?",
        ],
    )
}
keys.update({joaat("RROpt"+value.replace(" ","")): value
             for choices in options.values() for value in choices})
names = [
    "strings/" + x + y
    for x in ["interface", "global"]
    for y in ["_win32.strtbl", "-en.wst"]
]
a, b = pair("strings_d11generic.rpf", names)
for f in names:
    if f.endswith(".wst"):
        initial = read(a.extract(f))[0]
        assert read(b.extract(f))[0] == initial | {
            k: v.encode() for k, v in keys.items()
        }
    else:
        p, q = [unpack(r.raw(f)) for r in (a, b)]
        assert len(p[2]) == len(q[2]) and p[0] == q[0]
        for x, y in zip(p[2], q[2]):
            extra = {}
            saved = []
            for rec in q[3][y]:
                k = int.from_bytes(rec[:4], "little")
                if k not in keys:
                    saved.append(rec)
                else:
                    extra[k] = rec[14:-10].decode("utf-16le").rstrip("\0")
            assert saved == p[3][x] and extra == keys
        print(
            "Verified added labels and preserved original entries across",
            len(q[2]),
            "tables",
            f,
        )
del a, b
names = ["flash/efigs/" + k + ".wsf" for k in ("mp_hud", "mp_hud_z", "list", "list_z")]
a, b = pair("flash.rpf", names)
actions, meshes = {}, {}
for name in names:
    before, after = a.extract(name), b.extract(name)
    headers = []
    for archive in (a, b):
        header = archive.raw(name)[:12]
        assert header[8:12] == struct.pack("<I", archive.entries[name][3])
        headers.append(header)
    check_movie(name, before, after, *headers, actions, meshes)
print(
    "Identical reticle mesh in all four movies. Both movie variants contain identical extension programs."
)
