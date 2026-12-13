"""Check the native menu and both pairs of local, decoded movie resources."""

import hashlib
import re
import struct
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root), *(str(root / "build" / d) for d in ("src", "hud"))]
import installer
import preview
from hud_edit import locate
from labels import joaat
from live import before_retail, code
from movies import display, hud
from scroll import replay


def captured_masks(meshes):
    # 39x39 masks of the mod's black and pink pixels only. SHA-256 of
    # row-major bytes 0 other, 1 black, 2 pink. Classic Normal at 4K,
    # 50% size and 100% opacity. Captured on the previous build, where
    # its half-pixel Y phase changed 50 pixels at maximum gap.
    def digest(gap, yphase):
        mask = bytearray(39*39)
        for color, layer in enumerate(meshes[2+8*gap], 1):
            for start in range(0,24,6):
                x,y = zip(*layer[start:start+6])
                for j in range(-19,20):
                    if min(y)*.075 <= j-yphase < max(y)*.075:
                        for i in range(-19,20):
                            if min(x)*.075 <= i < max(x)*.075:
                                mask[(j+19)*39+i+19] = color
        return hashlib.sha256(mask).hexdigest()

    for gap, actual in (
        (0, "6a0822533b51302e4ff3fa4a81785e25f74aa2777b19b02027a3fe8145c9d970"),
        (2, "7ba497bbdf6c00549fa60bf5b3ee701e7ffdbf4596b1cd642714b8f1d48579e0"),
        (9, "472aa1904d98164b5a3e2dc0f7876df92bbe4f27652a9f52aa7ee0eb5b5b3ca7"),
        (10,"9096b34dda72f051d389d9d3f6ff0a921193e9fe521f8cbd455d3e2aaef40554"),
    ):
        assert digest(gap,.5) == actual
    assert digest(10,0) == "838fa6765d4641c20b687f5aa81be9b4d83fb5042dd9ed2f6d73c604b4ddad83"
    print("Projected geometry matches captured 4K menu and HUD mask digests at their measured phases")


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


def outline(layers, thin):
    for height, expected in ((1080, [1, 1, 1, 2]), (2160, [1, 2, 3, 4]),
                             (4320, [3, 4, 6, 7])):
        # The 4320 case stress-tests rounding above the target resolutions.
        for size, pixels in zip((100, 150, 200, 250), expected):
            edges = borders(layers, size, height)
            if thin and height * size == 216000:
                pixels = 2
            assert edges == (pixels,) * 3, (height, size, edges)


def check_menu(original, updated):
    def shape(node):
        return (
            node.tag,
            sorted(node.attrib.items()),
            (node.text or "").strip(),
            (node.tail or "").strip(),
            [shape(n) for n in node],
        )


    u, v = ET.fromstring(original), ET.fromstring(updated)


    def findone(x, n):
        r = x.findall('.//*[@id="' + n + '"]')
        assert len(r) == 1
        return r[0]


    replay(v)
    lst = findone(v, "OptionsList_Display")
    old = findone(u, "OptionsList_Display")
    ids = ["DisplayOption_Reticle" + k for k in ("Style", "Color", "Size", "Opacity", "Outline", "Thickness", "Gap")]
    idx = [i for i, node in enumerate(lst) if any(c.get("id") in ids for c in node)]
    assert idx == list(range(idx[0], idx[0] + 7))
    assert idx[-1] == len(lst) - 1
    header = lst[idx[0] - 1]
    assert header.find("UIHeader").get("text") == "ReticleSection"
    assert header.get("allowInput") == "false" and header.find("UIOption") is not None
    assert lst.get("MaxHeight") == "12" and lst.get("SubHeaders") == "true"
    assert any(t.get("id") == "DisplayOption_Show_Route" for t in lst[idx[0] - 2].iter())
    assert [shape(t) for t in lst.findall("UIList")[:-8]] == [shape(t) for t in old.findall("UIList")]
    graphics = findone(u, "OptionsList_Graphics")
    reference = next(row for row in graphics.findall("UIList")
                     if row.find('UIHeader[@text="OptionsTab_Graphics"]') is not None)
    assert all(lst.get(k) == graphics.get(k) for k in ("SubHeaders", "MaxHeight"))
    # The native heading and the first choice each have four passive fields.
    # They must follow both painted cells and can never receive input.
    fields = list(lst[idx[0]])[-4:] + list(header)[-4:]
    assert [x.get("id") for x in fields] == [f"RRPreview{i}" for i in range(7)] + ["RRPreviewReady"]
    assert len([x for x in v.iter() if x.get("id", "").startswith("RRPreview")]) == 8
    assert len(header) == 6 and lst[idx[0]][-5].get("id") == ids[0]
    for i, node in enumerate(fields):
        assert findone(v, node.get("id")) is node
        assert node.tag == "UIOption" and node.get("allowInput") == "false"
        assert all(x.tag == "UILabel" and len(x) == 0 and set(x.attrib) == {"text"} for x in node)
        if i in (2, 3, 6):
            expected = list(preview.METER_KEYS[::2 if i == 6 else 1])
        elif i == 7:
            expected = ["RROptOff", "RROptOn"]
        else:
            expected = [x.get("text") for x in findone(v, ids[i]).findall("UILabel")]
        assert [x.get("text") for x in node] == expected
        assert len(node) == (2, 5, 21, 21, 2, 5, 11, 2)[i]
    header_copy = ET.fromstring(ET.tostring(header))
    del header_copy[-4:]
    header_copy.find("UIHeader").set("text", "OptionsTab_Graphics")
    assert shape(header_copy) == shape(reference)
    # Check all possible console-row masks and both viewport bounds.
    conditional = ["DisplayOption_FPS", "DisplayOption_AntiAliasingPS4", "DisplayOption_MPBlips"]
    for mask in range(8):
        hidden = {key for i,key in enumerate(conditional) if mask & (1<<i)}
        rows = [
            e for e in lst.findall("UIList") if not any(x.get("id") in hidden for x in e)
        ]
        for limit in (12, 14):
            for top in range(len(rows) - limit + 1):
                view = rows[top : top + limit]
                visible = sum(lst[j] in view for j in idx)
                assert visible == max(0, top + limit - (len(rows) - 7))
                if mask == 7 and limit == 12:
                    assert visible == top + 1 and header in view
                # Check the actual label -> focus -> control graph for every
                # visible position, including every original Display setting.
                for row in view:
                    if row is header:
                        continue
                    label = row.find("UILabel").get("text")
                    target = label + "PS4" if label == "DisplayOption_AntiAliasing" else label
                    focus = [e.get("expr") for e in row.findall("onfocused")
                             if e.get("expr").startswith("focus(")]
                    assert focus == [f"focus({target})"]
                    assert findone(v, target) in list(row)
                    if target in ids:
                        assert row.find("UILabel").get("id") == target + "Label"
    calls = set(
        re.findall(r'add\(layer, "(Reticle\w+)",', (root / "src/bridge.h").read_text())
    )
    wired = set(re.findall(r"OptionsLayer\.(Reticle\w+)\(\)", updated.decode()))
    assert calls == wired and len(calls) == 24
    assert re.findall(r"Expected SHA-256 is `([0-9a-f]{64})`", (root/"BUILD.md").read_text()) == [
        installer.NATIVE["ReticleSettings.red"]
    ]
    options = {ids[0]: ("Dot","Classic"), ids[1]: ("Default","Gold","Lime","Cyan","Pink"),
               ids[4]: ("Off","On"), ids[5]: ("Thin","Normal","Bold","Heavy","Classic only")}
    for i, name in zip(idx, ids):
        action = name.split("_")[1] + "Changed"
        bar = findone(v, name)
        if name in options:
            assert bar.tag == "UIOption" and bar.get("allowWrap") == "true"
            assert [e.get("text") for e in bar.findall("UILabel")] == [
                "RROpt"+value.replace(" ","") for value in options[name]]
        else:
            step = "0.1" if name == ids[6] else "0.05"
            assert bar.tag == "UIProgressBar" and bar.get("increment") == step
            assert [bar.get(x) for x in ("minimum", "maximum", "sendValue")] == ["0.0","1.0","true"]
        assert bar.find("onchanged").get("expr") == "OptionsLayer." + action + "()"
        assert [e.get("expr") for e in lst[i].findall("onfocused")][-2:] == [
            "OptionsLayer."+name.split("_")[1]+"Focused()", f"focus({name})"]
        assert lst[i].find("UILabel").get("text") == name
        assert any(
            "ReticleCommit" in n.get("expr", "") for n in lst[i].findall("onunfocused")
        )
        assert any(
            t.get("expr") == "focus(" + name + ")" for t in lst[i].findall("onfocused")
        )
        assert len(list(bar.iter("onchanged"))) == 1
    # Verify event ownership and ordering in the extracted installed SCXML.
    def events(node, tag):
        return [e.get("expr") for e in node.findall(tag)]


    closed = "OptionsLayer.ReticleDisplayClosed()"
    assert events(lst,"onfocused")==["OptionsLayer.ReticleDisplayOpened()"]
    assert events(lst,"onshow")[0]=="OptionsLayer.ReticleDisplayShown()"
    assert events(lst,"onhide")[0]==closed
    strip=findone(v, "ReticleDisplay_Prompts")
    reset=next(e for e in strip.iter("transition") if e.get("event")=="@KEYBINDINGS.RESTORE*RELEASED")
    assert events(reset,"action")==["OptionsLayer.ReticleResetRequest()","Enter(ReticleConfirmDefaults)"]
    confirm = findone(v, "ReticleConfirmDefaults")
    assert events(confirm,"onactivate")==["OptionsLayer.ReticleResetDialog()"]
    for event in ("ondeactivate","onhide"):
        assert events(confirm,event)==["OptionsLayer.ReticleResetCancel()"]
    for accept, key in [(True, "ACCEPT"), (False, "CANCEL")]:
        btn = next(e for e in confirm.iter("UIButton") if key in e.get("icon"))
        sequence = ["ReticleResetYes", "ReticleRestoreDefaults"] if accept else ["ReticleResetCancel"]
        tr = btn.find("transition")
        assert tr.get("event") == "@UI." + ("ACCEPT" if accept else "CANCEL") + "*RELEASED"
        assert events(tr, "action") == ["OptionsLayer."+name+"()" for name in sequence]+["Exit(ReticleConfirmDefaults)", "OptionsLayer.ReticleResetReturn()"]
    for parent, tag, before in [
        (lst.find("transition"), "action", "unfocus(OptionsList_Display)"),
        (findone(v, "OptionsLayer"), "ondeactivate", "Exit(Options_Header)"),
    ]:
        sequence = events(parent,tag)
        assert sequence.count(closed)==1 and sequence.index(closed)+1==sequence.index(before)
        parent.remove(parent.findall(tag)[sequence.index(closed)])
    for j, n in list(enumerate(lst)):
        if j in idx or "Reticle" in n.get("expr", ""):
            lst.remove(n)
    lst.remove(header)
    for k in ["MaxHeight", "SubHeaders"]:
        del lst.attrib[k]
    for n in ["ReticleDisplay_Prompts", "ReticleConfirmDefaults"]:
        e = findone(v, n)
        next(t for t in v.iter() if e in list(t)).remove(e)
    home = "SetSelection(OptionsList_Display,0)"
    tab = findone(v, "OptionsTab_Display")
    for parent, after, tag in [(tab,"show(OptionsList_Display)","onfocused"),
                                (lst.find("transition"),"unfocus(OptionsList_Display)","action")]:
        actions = parent.findall(tag)
        expr = [e.get("expr") for e in actions]
        assert expr.count(home)==1 and expr.index(home)==expr.index(after)+(-1 if tag=="onfocused" else 1)
        parent.remove(actions[expr.index(home)])
    assert shape(u) == shape(v)
    print(
        "Native list, labels, all 24 registered commands, confirmation paths, unchanged original XML tree PASS"
    )

    return ids, options


def check_movie(name, before, after, original, current, actions, meshes):
    is_menu = "list" in name
    growth = 0x1C000 if is_menu else 0x18000
    assert len(after) == len(before) + growth
    def virtual(header):
        flags = struct.unpack_from("<I", header, 8)[0]
        return (flags & 2047) << (8 + ((flags >> 11) & 15))

    ceiling = virtual(current)
    assert ceiling == virtual(original) + growth
    assert before[virtual(original):] == after[ceiling:]
    assert original[:8] == current[:8]
    assert int.from_bytes(original[8:12], "little") >> 11 == int.from_bytes(current[8:12], "little") >> 11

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

    def vector(i, outlined):
        k = symbol(i, 1)
        data = offset(k + 20)
        assert u32(k + 28) == 1 + outlined
        colors = [0xFF000000,0xFFFFFFFF] if outlined else [0xFFFFFFFF]
        assert [u32(offset(k + 12) + 4 + 40*j) for j in range(len(colors))] == colors
        g = after[data : data + u32(k + 24) * 4]
        # Assert positive area, centered bounds, and the two equal-length fills
        # by decoding the output without using the mesh writer.
        p = 0
        layers = []
        for fill in ((4, 1, 4, 0), (5, 0, 4, 2))[:len(colors)]:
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
        radius = int(max(x for x, y in layers[0]) + 0.5)
        assert struct.unpack_from("<4i", after, k + 32) == (
            -radius,
            -radius,
            radius,
            radius,
        )
        return layers

    movie = offset(44)
    directory = offset(movie + 24)
    count, shapes = (179, 112) if is_menu else (602, 446)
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
        # Use exactly the linkage and text child path of the native readout.
        instructions = [args for _,_,args,_,_ in listing(before,init)]
        assert ["slot_menu","text_item_L"] in instructions
        assert [274,"VRAM","reg1","slot_menu"] in instructions
        assert [3,"reg2","attachMovie"] in instructions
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
    assert u32(owner + 4) == 4 and u32(owner + 4, before) == 2
    assert before[records : records + 12] == after[added : added + 12]
    pre = preview.before_columns() if is_menu else before_retail()
    assert u32(added + 12) == 2 and u32(added + 20) == 0
    assert after[offset(added + 16) : offset(added + 16) + len(pre)] == pre
    assert after.count(pre) == 1
    added += 12
    assert before[records + 12 : records + 24] == after[added + 12 : added + 24]
    assert u32(added + 24) == 2 and u32(added + 32) == 0
    at = offset(added + 28)
    target = preview.code() if is_menu else code()
    emitted = after[at : at + len(target)]
    assert target == emitted and after.count(target) == 1
    assert actions.setdefault(is_menu, emitted) == emitted
    if is_menu:
        assert u16(owner - 28, before) == 82 and u16(owner - 28) == 178
        def pair_commands(index, back_id, depth):
            back = command(symbol(index, 2), 0)
            front = offset(back + 12)
            assert not u32(back + 8) and offset(front + 8) == back and not u32(front + 12)
            for j, cmd in enumerate((back, front)):
                assert u16(cmd + 24) == back_id + j and u32(cmd + 20) == depth + j
                assert u32(offset(cmd + 16)) == 0
            return back, front
        sky, child = pair_commands(178, 176, 329)
        assert u32(sky + 64) == joaat("rrScene")
        assert u32(child + 64) == joaat("rrSample")
        pair_commands(176, 174, 1)
        for k in (174, 175):
            obj = symbol(k, 1)
            assert struct.unpack_from("<4i", after, obj + 32) == (-2320,-1320,2320,1320)
            length = u32(obj + 24) * 4
            assert length <= 4096
            colors = u32(obj + 28)
            assert 0 < colors <= 32
            at = offset(obj + 20)
            end = at + length
            for j in range(1, colors + 1):
                fill = offset(obj + 12) + (j - 1) * 40
                assert u32(fill) == 0 and u32(fill + 4) >> 24 == 255
                ops = (4, 1, 4, 0) if j == 1 else (5, 0, 4, 2) if j == 2 else (4, j)
                assert struct.unpack_from(f"<{len(ops)}I", after, at) == ops
                at += 4 * len(ops)
                count = u32(at + 4)
                assert u32(at) == 7 and count > 0 and count % 3 == 0
                at += 8
                for _ in range(count // 3):
                    x, y, u, v, r, t = struct.unpack_from("<6f", after, at)
                    assert max(abs(x), abs(u), abs(r)) <= 2320
                    assert max(abs(y), abs(v), abs(t)) <= 1320
                    assert (u-x)*(t-y) != (r-x)*(v-y)
                    at += 24
            assert at + 4 == end and u32(at) == 0
        # The engine adds action coordinates to the placement transform.
        assert u32(offset(child + 16)) == 0
        # Native PC list decimal constants are pushed as word-swapped
        # doubles. The host interpreter alone also accepts float32.
        from hud_edit import long

        for number in (-0.001, 100.001, 0.5, 0.51):
            encoded = struct.pack("<d", number)
            assert long(0x96, b"\x06" + encoded[4:] + encoded[:4]) in emitted
        assert after[offset(child + 60) : offset(child + 60) + 9] == b"rrSample\0"
        assert not any(u32(child + x) for x in (12, 48, 52, 56))
        sample = symbol(177, 2)
        assert [stop(command(sample, i)) for i in range(90)] == list(range(84,174))
        assert u32(offset(command(sample, 0) + 16)) == 0
    else:
        clip = symbol(186, 2)
        assert [stop(command(clip, i)) for i in range(91)] == [183, 185, *range(513,602)]
        start, old_start = offset(clip + 12), offset(clip + 12, before)
        assert after[start : start + 16] == before[old_start : old_start + 16]
    for variant in range(0 if is_menu else 1, 90):
        layers = vector((84 if is_menu else 512) + variant, variant % 2 == 0)
        assert meshes.setdefault(variant, layers) == layers
        if variant % 2:
            if variant > 1 or is_menu:
                assert meshes[variant-1][-1] == layers[0]
        elif 18 <= variant <= 24:
            outline(layers, variant == 24)
    for level in [1080, 2160, 4320]:
        for size in range(50,251,10):
            widths = []
            for variant in (18,20,22):
                layers = meshes[variant]
                assert min(borders(layers,size,level)) >= 0
                scale = level*size/1440000
                widths.append(2*int(layers[-1][2][1]*scale)+1)
            narrow = meshes[24]
            assert min(borders(narrow, size, level)) >= 0
            thin = 2 * int(narrow[-1][2][1] * scale) + 1
            assert 1 <= thin <= widths[0]
            if level == 2160 and size in (100, 150):
                assert thin < widths[0]
            assert 1 <= widths[0] <= widths[1] <= widths[2]
            if level >= 2160 or size >= 80:
                assert widths[0] < widths[1] < widths[2], (level, size, widths)
            if level == 1080 and size == 100:
                assert widths == [1, 3, 5]
            for width in range(4):
                # Translation preserves arm dimensions, center and clearance.
                previous = -1
                for gap in range(11):
                    idx = 2 + width*2 + gap*8
                    layers = meshes[idx]
                    assert min(borders(layers,size,level)) >= 0
                    x0, y0 = layers[0][0]
                    x1 = layers[0][1][0]
                    assert x0 > abs(y0) and x1*scale < 66 * level/720
                    assert int(x0*scale) >= previous
                    previous = int(x0*scale)
                    for layer, baseline in zip(layers, meshes[18+width*2]):
                        assert layer[1][0]-layer[0][0] == baseline[1][0]-baseline[0][0]
                        assert layer[0][1] == baseline[0][1]
                assert previous > int(meshes[2+width*2][0][0][0]*scale)
    assert meshes[18][0][0] == (36.25,-19.375)
    assert meshes[18][1][0] == (46.25,-9.625)
    print(name, "original event chain, textures, symbols and new frames verified")
    if name.endswith("/mp_hud.wsf"):
        hud(emitted, before)
    if name.endswith("/list.wsf"):
        from first_focus import foreground
        foreground(meshes[10])
        captured_masks(meshes)
        display(emitted)
