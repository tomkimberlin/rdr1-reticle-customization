"""Read-only owner-local checks. Arguments are the original backup folder,
installed fixture root and local reader directory. Requires an isolated copy.
"""

import re
import struct
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root), *(str(root / "build" / d) for d in ("src", "tools", "hud"))]
import preview
from archive import Rpf, use_magic_rdr
from hud_edit import locate
from labels import joaat, read
from live import before_retail, code
from movies import display, hud
from pc_strings import unpack

import installer

if not __debug__:
    raise RuntimeError("Tests require assertions")
stock, fixture, reader = [Path(name).resolve(strict=True) for name in sys.argv[1:]]
use_magic_rdr(reader)
game = fixture / "game"
assert installer.snapshot(fixture) == installer.NATIVE


def borders(layers, size, height):
    # Measured origin is on a sample center. No boundary lies exactly on
    # a sample at these scales. Measure each edge independently.
    scale = height * size / 1440000
    extents = []
    for layer in layers:
        box = layer[:6]
        xs, ys = zip(*box)
        assert set(box) == {(x, y) for x in (min(xs), max(xs))
                            for y in (min(ys), max(ys))}
        assert min(xs) > max(ys) > 0 and min(ys) == -max(ys)
        assert set(layer) == {
            (u, v) for x, y in box for u, v in ((x, y), (-y, x), (-x, -y), (y, -x))
        }
        extents.append([int(q * scale) for q in (min(xs), max(xs), max(ys))])
    (l, r, w), (a, b, t) = extents
    return a - l, r - b, w - t


def outline(layers):
    for height, expected in ((1080, [1, 1, 1, 2]), (2160, [1, 2, 3, 4]),
                             (4320, [3, 4, 6, 7])):
        # 2x magnified preview at 1080p and 4K maps to 2160 and 4320.
        for size, pixels in zip((100, 150, 200, 250), expected):
            edges = borders(layers, size, height)
            assert edges == (pixels,) * 3, (height, size, edges)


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


def shape(node):
    return (
        node.tag,
        sorted(node.attrib.items()),
        (node.text or "").strip(),
        (node.tail or "").strip(),
        [shape(n) for n in node],
    )


u, v = [ET.fromstring(d.extract(option)) for d in (a, b)]


def findone(x, n):
    r = x.findall('.//*[@id="' + n + '"]')
    assert len(r) == 1
    return r[0]


lst = findone(v, "OptionsList_Display")
old = findone(u, "OptionsList_Display")
ids = ["DisplayOption_Reticle" + k for k in ("Style", "Color", "Size", "Opacity")]
idx = [i for i, node in enumerate(lst) if any(c.get("id") in ids for c in node)]
assert idx == list(range(idx[0], idx[0] + 4))
hud_header = lst[idx[-1] + 1]
assert hud_header.find("UIHeader").get("text") == "ReticleHudSection"
assert hud_header.get("allowInput") == "false"
assert any(t.get("id") == "DisplayOption_Subtitles" for t in lst[idx[-1] + 2].iter())
header = lst[idx[0] - 1]
assert header.find("UIHeader").get("text") == "ReticleSection"
assert header.get("allowInput") == "false" and header.find("UIOption") is not None
assert lst.get("MaxHeight") == "12" and lst.get("SubHeaders") == "true"
assert any(t.get("id") == "DisplayOption_MPKillEffect" for t in lst[idx[0] - 2].iter())
# Both the full XML and the PC subset must keep the four meters in every
# viewport. The corresponding native files are checked below.
for hidden in [
    set(),
    {"DisplayOption_FPS", "DisplayOption_AntiAliasingPS4", "DisplayOption_MPBlips"},
]:
    rows = [
        e for e in lst.findall("UIList") if not any(x.get("id") in hidden for x in e)
    ]
    for limit in (12, 14):
        for top in range(len(rows) - limit + 1):
            view = rows[top : top + limit]
            assert all(lst[j] in view for j in idx)
calls = set(
    re.findall(r'add\(layer, "(Reticle\w+)",', (root / "src/bridge.h").read_text())
)
wired = set(re.findall(r"OptionsLayer\.(Reticle\w+)\(\)", b.extract(option).decode()))
assert calls == wired and len(calls) == 9
for i, name, step in zip(idx, ids, ["1.0", "0.25", "0.05", "0.05"]):
    action = name.split("_")[1] + "Changed"
    bar = findone(v, name)
    assert bar.tag == "UIProgressBar" and bar.get("increment") == step
    assert [bar.get(x) for x in ("minimum", "maximum", "sendValue")] == [
        "0.0",
        "1.0",
        "true",
    ]
    assert bar.find("onchanged").get("expr") == "OptionsLayer." + action + "()"
    assert bar.find("onfocused").get("expr") == "OptionsLayer.ReticleFocus()"
    assert lst[i].find("UILabel").get("text") == name
    assert any(
        "ReticleCommit" in n.get("expr", "") for n in lst[i].findall("onunfocused")
    )
    assert any(
        t.get("expr") == "focus(" + name + ")" for t in lst[i].findall("onfocused")
    )
    assert len(list(bar.iter("onchanged"))) == 1
confirm = findone(v, "ReticleConfirmDefaults")
for accept, key in [(True, "ACCEPT"), (False, "CANCEL")]:
    btn = next(e for e in confirm.iter("UIButton") if key in e.get("icon"))
    assert (
        any("ReticleRestoreDefaults" in c.get("expr", "") for c in btn.iter("action"))
        == accept
    )
    assert any(
        "Exit(ReticleConfirmDefaults)" == c.get("expr") for c in btn.iter("action")
    )
for j, n in list(enumerate(lst)):
    if j in idx or "Reticle" in n.get("expr", ""):
        lst.remove(n)
lst.remove(header)
lst.remove(hud_header)
for k in ["MaxHeight", "SubHeaders"]:
    del lst.attrib[k]
for n in ["ReticleDisplay_Prompts", "ReticleConfirmDefaults"]:
    e = findone(v, n)
    next(t for t in v.iter() if e in list(t)).remove(e)
assert shape(u) == shape(v)
print(
    "Native list, labels, all nine callbacks, confirmation paths, unchanged original XML tree PASS"
)
del a, b
keys = {
    joaat(k): v
    for k, v in zip(
        ids + ["ReticleSection", "ReticleConfirmText", "ReticleHudSection"],
        [
            "Reticle Style",
            "Reticle Color",
            "Reticle Size",
            "Reticle Opacity",
            "Aiming Reticle",
            "Restore all aiming reticle settings?",
            "HUD",
        ],
    )
}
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
    is_menu = "list" in name
    assert len(before) == len(after)
    ceiling = 0x6C000 if is_menu else len(before) - 0x800000
    assert before[ceiling:] == after[ceiling:]

    def ptr(n):
        return struct.pack("<I", 0x50000000 + n)

    def u32(o, x=after):
        return struct.unpack_from("<I", x, o)[0]

    def u16(o, x=after):
        return struct.unpack_from("<H", x, o)[0]

    def offset(o, x=after):
        val = u32(o, x) - 0x50000000
        assert 0 < val < ceiling
        return val

    def symbol(i, kind):
        assert i < u16(movie + 50)
        obj = offset(directory + i * 4)
        assert after[obj + 8] == kind
        return obj

    def command(clip, i):
        f = offset(clip + 12) + i * 8
        assert u16(clip + 16) > i and u32(f) == 0
        return offset(f + 4)

    def stop(cmd):
        end = offset(cmd + 12)
        assert u32(cmd + 8) == 0 and u32(cmd + 20) == 1
        assert after[end + 4] == 3 and offset(end + 8) == cmd and not u32(end + 12)
        assert u32(offset(end + 16)) == 0x00070001
        return u16(cmd + 24)

    def vector(i):
        k = symbol(i, 1)
        data = offset(k + 20)
        assert u32(k + 28) == 2
        assert [u32(offset(k + 12) + j) for j in (4, 44)] == [0xFF000000, 0xFFFFFFFF]
        g = after[data : data + u32(k + 24) * 4]
        # Assert positive area, centered bounds, and the two equal-length fills
        # by decoding the output without using the mesh writer.
        p = 0
        layers = []
        for fill in ((4, 1, 4, 0), (5, 0, 4, 2)):
            assert struct.unpack_from("<6I", g, p) == (*fill, 7, 24)
            p += 24
            xy = list(struct.iter_unpack("<2f", g[p : p + 192]))
            p += 192
            for j in range(0, len(xy), 3):
                (x, y), (z, t), (r, q) = xy[j : j + 3]
                assert (x - z) * (y - q) != (x - r) * (y - t)
            assert set(xy) == {(-x, -y) for x, y in xy}
            layers.append(xy)
        assert g[p:] == bytes(4)
        radius = max(x for x, y in layers[0])
        assert struct.unpack_from("<4i", after, k + 32) == (
            -radius,
            -radius,
            radius,
            radius,
        )
        return layers

    movie = offset(44)
    directory = offset(movie + 24)
    count, shapes = (88, 22) if is_menu else (514, 358)
    assert (u16(movie + 50), u16(movie + 52)) == (count, shapes)
    old = offset(movie + 24, before)
    for i in range(u16(movie + 50, before)):
        assert u32(directory + i * 4) == u32(old + i * 4, before)
    if is_menu:
        from avmread import listing

        # Read the stock list initializer, not our MaxHeight declaration.
        init = 0x40002
        assert any(
            args == ["enable_rows", 14] for _, _, args, _, _ in listing(before, init)
        )
        original = 0x3FD10
        # Meter, selection and label paths are from the unmodified list actions.
        for key in (
            "currentSelection",
            "numVisibleListItems",
            "progressbar",
            "meter_bar",
            "slot",
        ):
            assert key.encode() + b"\0" in before
    else:
        lo, hi, frame = locate(before)
        assert after[lo:hi] == before[lo:hi]
        original = frame - 2
    records = before.index(ptr(original)) - 16
    owner = before.index(ptr(records))
    added = offset(owner)
    assert u32(owner + 4) == (3 if is_menu else 4) and u32(owner + 4, before) == 2
    assert before[records : records + 12] == after[added : added + 12]
    if not is_menu:
        pre = before_retail()
        assert u32(added + 12) == 2 and u32(added + 20) == 0
        assert after[offset(added + 16) : offset(added + 16) + len(pre)] == pre
        added += 12
    assert before[records + 12 : records + 24] == after[added + 12 : added + 24]
    assert u32(added + 24) == 2 and u32(added + 32) == 0
    at = offset(added + 28)
    target = preview.code() if is_menu else code()
    emitted = after[at : at + len(target)]
    assert target == emitted and after.count(target) == 1
    assert actions.setdefault(is_menu, emitted) == emitted
    if is_menu:
        assert u16(owner - 28, before) == 82 and u16(owner - 28) == 87
        child = command(symbol(87, 2), 0)
        assert u16(child + 24) == 86 and u32(child + 64) == joaat("rrSample")
        # The engine adds action coordinates to the placement transform.
        assert u32(offset(child + 16)) == 0
        # Native PC list decimal constants are pushed as word-swapped
        # doubles. The host interpreter alone also accepts float32.
        from hud_edit import long

        for number in (-0.001, 100.001, 0.5, 0.51):
            encoded = struct.pack("<d", number)
            assert long(0x96, b"\x06" + encoded[4:] + encoded[:4]) in emitted
        assert after[offset(child + 60) : offset(child + 60) + 9] == b"rrSample\0"
        assert not any(u32(child + x) for x in (8, 12, 48, 52, 56))
        sample = symbol(86, 2)
        assert [stop(command(sample, i)) for i in (0, 1)] == [84, 85]
        assert u32(offset(command(sample, 0) + 16)) == 0
        dot = vector(84)
        assert meshes.setdefault("dot", dot) == dot
        cross = vector(85)
    else:
        clip = symbol(186, 2)
        assert [stop(command(clip, i)) for i in (0, 1, 2)] == [183, 185, 513]
        start, old_start = offset(clip + 12), offset(clip + 12, before)
        assert after[start : start + 16] == before[old_start : old_start + 16]
        cross = vector(513)
    outline(cross)
    assert meshes.setdefault("classic", cross) == cross
    print(name, "original event chain, textures, symbols and new frames verified")
    if name.endswith("/mp_hud.wsf"):
        hud(emitted, before)
    if name.endswith("/list.wsf"):
        display(emitted)
print(
    "Identical reticle mesh in all four movies. Both movie variants contain identical extension programs."
)
