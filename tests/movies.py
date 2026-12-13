"""Run generated HUD/list events with synthetic input. Optional stock styling program."""

import sys
from itertools import product
from pathlib import Path
from time import perf_counter

base = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(base / "build" / name) for name in ("src", "hud")]
import live
import preview
from hud_edit import locate
from movie_vm import Program

WHITE, BLUE, RED = 0xE0E0E0, 0x2040EE, 0xC01010
SWATCHES = (WHITE, 0xFFCE34, 0x9CFB4E, 0x35EFFF, 0xFF68DE)
TEXT = ["Reticle Style", "Reticle Color", "Reticle Size", "Reticle Opacity", "Reticle Outline", "Thickness", "Classic Gap"]
COLORS = ["Default", "Gold", "Lime", "Cyan", "Pink"]


def globals_for(movie):
    return {
        "_global": {"col_white": WHITE, "col_blue": BLUE, "col_red": RED},
        "this": movie,
    }


def choices():
    return product(range(2), range(5), range(50, 251, 10), range(0, 101, 5), range(4), range(2))


def variant(style, width, outline, gap=2):
    return (0 if not style else (2, 4, 6, 8)[width] + 8*gap) + (1 - outline)


def hud(action, retail=None):
    before = Program(live.before_retail(), 2)
    event = Program(action, 2)

    def send(cfg, size=100, opacity=100, style=0, color=0, width=0, outline=1, gap=2):
        cfg["rrState"] = size * 65536 + variant(style, width, outline, gap) * 640 + color * 128 + opacity

    def tick():
        cfg["refresh"] = False
        assert not before.run(scope)[0]
        return event.run(scope)

    if retail is not None:
        start, end, pool = locate(retail)
        stock = Program(retail, pool, start, end)

    def load(dot, parent, cfg, target):
        cfg["TargetType"] = target
        cfg["refresh"] = True
        before.run(scope)
        cfg["refresh"] = False
        if retail is not None:
            stock.run(scope)
        else:
            dot["frame"] = 2 if target == 2 else 1
            dot["_alpha"] = 25 if target == 0 else 100
            parent["tint"] = [WHITE, WHITE, BLUE, RED][target]

    # A canceled change before the first visible frame must never
    # publish uninitialized values or alter cold stock geometry.
    dot = {"frame": 1, "_xscale": 100, "_yscale": 100, "_alpha": 100}
    scope = globals_for({"reticles": {"retdot": dot, "tint": WHITE}})
    cfg = scope["_global"]["Reticle"] = {"visibility": 0, "TargetType": 1, "valueb": 0}
    tick()
    send(cfg, 150, 65, 1, 3)
    cfg["refresh"] = True
    before.run(scope)
    event.run(scope)
    send(cfg)
    cfg.update(refresh=True, visibility=1)
    assert not before.run(scope)[0] and not event.run(scope)[0]
    assert dot == {"frame": 1, "_xscale": 100, "_yscale": 100, "_alpha": 100}
    max_cost = 0
    elapsed = perf_counter()
    for style, color, size, opacity, width, outline in choices():
        cfg = {"visibility": 1, "valueb": 0, "TargetType": 1}
        dot = {"_xscale": 100, "_yscale": 100, "_alpha": 100, "frame": 1}
        parent = {
            "retdot": dot,
            "_x": 640.5,
            "_y": 359.5,
            "tint": WHITE,
            "reticles": {"_alpha": 0},
        }
        scope = globals_for({"reticles": parent, "dead_locks": {"marks": [1, 2, 3]}})
        scope["_global"]["Reticle"] = cfg
        writes, _ = event.run(scope)
        assert all(obj is cfg for obj, _, _ in writes)
        assert cfg["rrState"] == live.STOCK and not tick()[0]
        send(cfg, size, opacity, style, color, width, outline)
        slot = variant(style, width, outline)
        for target in (0, 1, 3, 2, 1):
            load(dot, parent, cfg, target)
            writes, cost = event.run(scope)
            max_cost = max(cost, max_cost)
            assert all(
                obj is cfg
                or obj is dot
                or (obj is parent and key == "tint" and target in (0, 1))
                for obj, key, _ in writes
            )
            assert (parent["_x"], parent["_y"]) == (640.5, 359.5)
            assert dot["frame"] == (2 if target == 2 else 2 + slot if slot else 1)
            assert (
                parent["tint"] == [SWATCHES[color], SWATCHES[color], BLUE, RED][target]
            )
            assert dot["_xscale"] == dot["_yscale"] == (100 if target == 2 else size)
            assert dot["_alpha"] == (
                100 if target == 2 else opacity / (4 if target == 0 else 1)
            )
            assert scope["this"]["dead_locks"] == {"marks": [1, 2, 3]}
            assert parent["reticles"] == {"_alpha": 0}
            if target in (2, 3):
                assert not any(k == "tint" for _, k, _ in writes)
            # Repeat the tick without stock refresh: no frame, tint,
            # geometry, alpha or bookkeeping writes, even on a Classic.
            assert not tick()[0]
            # A repeat of the same stock paint must still get our choices.
            load(dot, parent, cfg, target)
            event.run(scope)
            assert dot["frame"] == (2 if target == 2 else 2 + slot if slot else 1)
            assert (
                parent["tint"] == [SWATCHES[color], SWATCHES[color], BLUE, RED][target]
            )

        # Reset on a tick with no retail refresh. The old frame/tint may persist.
        send(cfg)
        event.run(scope)
        assert cfg["rrLast"] == live.STOCK and not event.run(scope)[0]
        assert dot["frame"] == 1 and parent["tint"] == WHITE
        assert dot["_alpha"] == dot["_xscale"] == dot["_yscale"] == 100
    print(
        "HUD 35280 settings x 5 transitions, max",
        max_cost,
        "steps,",
        round(perf_counter() - elapsed, 3),
        "s host test",
    )
    if retail is not None:
        stock.coverage("Actual preceding styling block")
    for target in (0, 1, 3, 2):
        load(dot, parent, cfg, target)
        send(cfg, 250, 5, 1, 2)
        event.run(scope)
        send(cfg)
        event.run(scope)
        assert dot["frame"] == (2 if target == 2 else 1)
        assert dot["_alpha"] == (25 if target == 0 else 100)
        assert dot["_xscale"] == dot["_yscale"] == 100
        assert parent["tint"] == [WHITE, WHITE, BLUE, RED][target]
    for target in (0, 1):
        load(dot, parent, cfg, target)
        send(cfg, 150, 25, 1, 3)
        event.run(scope)
        cfg["valueb"] = True
        load(dot, parent, cfg, target)
        event.run(scope)
        assert parent["tint"] == WHITE
        send(cfg)
        cfg["valueb"] = False
        cfg["visibility"] = False
        assert not event.run(scope)[0]
        cfg.update(visibility=True, TargetType=99)
        assert not event.run(scope)[0]
        cfg["TargetType"] = target
        cfg["refresh"] = True
        before.run(scope)
        cfg["refresh"] = False
        event.run(scope)
        assert (
            dot["_alpha"] == (25 if not target else 100) and cfg["rrLast"] == live.STOCK
        )
    # Late dot construction is retried without needing a second publish.
    send(cfg, 160, 65, 1, 3)
    parent.pop("retdot")
    assert not tick()[0]
    parent["retdot"] = dot
    tick()
    assert dot["frame"] == 20 and parent["tint"] == SWATCHES[3]
    assert not tick()[0]
    for gap, width, outline in product(range(11), range(4), range(2)):
        send(cfg, 150, 65, 1, 3, width, outline, gap)
        for target in (1, 3, 2, 1):
            load(dot, parent, cfg, target)
            event.run(scope)
            assert dot["frame"] == (2 if target == 2 else 2 + variant(1,width,outline,gap))
            assert parent["tint"] == [WHITE,SWATCHES[3],BLUE,RED][target]
    before.coverage("Stock refresh observer")
    event.coverage("HUD extension")


def display(action):
    from copy import deepcopy
    program = Program(action, 2)
    setup = Program(preview.before_columns(), 2)
    sample, scene = {}, {}
    root = {"rrSample": sample, "rrScene": scene}
    scope = globals_for(root)
    elements = {}
    menu = scope["_global"]["menu"] = {
        "focus": 1, "visibility": 1, "elements": elements,
    }
    missing = globals_for({})
    missing["_global"]["menu"] = menu
    assert not program.run(missing)[0]
    slots = (2, 3, 6)
    names = ("Normal", "Bold", "Heavy", "Thin")
    def layout(first, cap=12):
        menu["numVisibleListItems"] = cap
        menu["currentSelection"] = first
        elements.clear()
        root.clear()
        root.update(rrSample=sample, rrScene=scene)
        for j in range(max(cap, first + 7)):
            n = j - first
            name = TEXT[n] if 0 <= n < 7 else "Subtitle Scale"
            label = {"text": name, "_xmlID": name + "Label"}
            value = {"_xmlID": name, "value": 0}
            bar = n in slots or not 0 <= n < 7
            col = {"progressbar": value} if bar else {"text": "Default"}
            elements[j] = {"elements": {0: label, 1: col}}
            if j < cap:
                root[j] = {0: {"slot": dict(label)}}
                if bar:
                    root[j]["meter"] = {"_xmlID": name}
                else:
                    root[j][1] = {"slot": {"text": "Native choice"}}

    def field(n):
        col = elements[first+n]["elements"][1]
        return col["progressbar"] if n in slots else col

    def set_values(style=0, color=0, size=100, opacity=100, width=0, outline=1, gap=2):
        values = (("Dot","Classic")[style], COLORS[color], (size-50)/2, opacity,
                  ("Off","On")[outline], names[width] if style else "Classic only", gap*10)
        for n, v in enumerate(values):
            if first + n >= 0:
                field(n)["value" if n in slots else "text"] = v

        # Simulate the same choices in the auxiliary cells. Cap the
        # rendered width before the stock renderer measures the two rows.
        if first >= 1 and first < menu["numVisibleListItems"]:
            elements[first-1]["elements"][0]["text"] = "Aiming Reticle"
            for j in range(8):
                row = elements[first - j // 4]
                row["numVisibleListItems"] = 6
                token = "On" if j == 7 else values[j]
                if j in slots:
                    token = preview.LABELS[preview.METER_KEYS[int(token // 5)]]
                row["elements"][2 + j % 4] = {"text": token, "progressbar": {"value": 0}}
            setup.run(scope)
            assert all(elements[j]["numVisibleListItems"] == 2 for j in (first-1, first))

    def label(n):
        return root[first+n][0]["slot"]

    def readout(n):
        return scene["rrRead"+str(n)]["slot"]

    first = 5
    layout(first)
    start = perf_counter()
    maximum = 0
    for style, color, size, opacity, width, outline in choices():
        # Rotate gaps across the Cartesian coverage of the original settings.
        gap = (size//10 + opacity//5 + width + color) % 11
        set_values(style, color, size, opacity, width, outline, gap)
        for focus in range(first, first + 7):
            menu["currentSelection"] = focus
            writes, cost = program.run(scope)
            maximum = max(maximum, cost)
            assert all(o is sample or o is scene or any(o is readout(n) or o is scene["rrRead"+str(n)]
                       for n in slots) for o, _, _ in writes)
            assert sample["frame"] == variant(style,width,outline,gap)+1
            assert sample["tint"] == SWATCHES[color] and sample["_alpha"] == opacity
            assert sample["_xscale"] == sample["_yscale"] == size
            assert (scene["_x"],scene["_y"],scene["_alpha"]) == (362,392,100)
            assert sample["_x"] == scene["_x"] and sample["_y"] == scene["_y"]
            for n, v in zip(slots,(str(size)+"%", str(opacity)+"%",
                                   str(gap*10)+"%" if style else "Classic only")):
                assert label(n)["text"] == TEXT[n] and readout(n)["text"] == v
            for n in (0,1,4,5):
                assert label(n)["text"] == TEXT[n]
                assert root[first+n][1]["slot"]["text"] == "Native choice"
            if focus != first:
                assert not writes
    print("List 35280 combinations x 7 focused controls, max", maximum, "steps,",
          round(perf_counter()-start,3), "s host test")
    # The backing model includes all seven settings before the last
    # physical slot is visible. Captions are private children, not masked
    # by native slots. Scroll up too, so a stale readout must disappear.
    scene.clear()
    for first in (*range(11,4,-1), *range(6,12)):
        layout(first)
        set_values(1,2,100,100,0,1,2)
        program.run(scope)
        for n in slots:
            field_clip = scene.get("rrRead"+str(n), {})
            if first + n >= 12:
                assert not field_clip.get("_alpha")
                continue
            assert field_clip["_alpha"] == 75
            top = scene["_y"] + field_clip["_y"] + 37
            assert top == 102 + 35*(first+n)
        assert not program.run(scope)[0]
        for style, width, gap in product(range(2), range(4), range(11)):
            set_values(style,3,50,65,width,1,gap)
            menu["focus"] = 0
            menu["currentSelection"] = 11
            program.run(scope)
            assert sample["_alpha"] == scene["_alpha"] == 0
            menu["focus"] = 1
            program.run(scope)
            assert sample["frame"] == variant(style,width,1,gap)+1
            assert sample["_xscale"] == 50 and sample["_alpha"] == 65
            assert scene["_y"] == sample["_y"] == 392 + (first-5)*18
            assert sample["_y"]%2 == sample["_x"]%2 == 0
            assert not program.run(scope)[0]
    # Recycle visible rows before and after the backing list scrolls.
    for first in range(5,12):
        for offset in (-1,1):
            if not 5 <= first+offset <= 11:
                continue
            layout(first+offset)
            stale = {j:root[j] for j in range(12)}
            layout(first)
            correct = {j:root[j] for j in range(12)}
            root.update(stale)
            before = deepcopy(stale)
            set_values(1,1,50,80,1,0,7)
            program.run(scope)
            assert before == stale
            set_values()
            program.run(scope)
            assert before == stale
            root.update(correct)
            program.run(scope)
            for n in slots:
                if first+n < 12:
                    assert readout(n)["text"] == ("Classic only" if n == 6 else "100%")
                    assert label(n)["text"] == TEXT[n]
                else:
                    assert not scene.get("rrRead"+str(n), {}).get("_alpha")
            assert not program.run(scope)[0]
    # Even absent or recycled labels cannot block private readouts on reset.
    for first,n,mask in product(range(5,12),slots,(1,2,3)):
        if first + n >= 12:
            continue
        layout(first)
        row = root[first+n]
        slot, meter = label(n), row["meter"]
        set_values(1,3,50,65,3,0,10)
        program.run(scope)
        lid, mid = slot["_xmlID"], meter["_xmlID"]
        if mask & 1:
            slot["_xmlID"] = "OtherLabel"
        if mask & 2:
            meter["_xmlID"] = "Other"
        for values in [(1,1,70,20,0,0,6),()]:
            set_values(*values)
            writes,_ = program.run(scope)
            assert all(obj is not slot and obj is not meter for obj,_,_ in writes)
        assert sample["_xscale"] == 100 and sample["frame"] == 1
        assert not program.run(scope)[0]
        slot["_xmlID"],meter["_xmlID"] = lid,mid
        writes,_ = program.run(scope)
        assert slot["text"] == TEXT[n]
        assert readout(n)["text"] == ("100%" if n!=6 else "Classic only")
        assert not writes
        assert not program.run(scope)[0]
    for first in (2,6,8,11,13):
        layout(first,14)
        set_values(1,3,150,65,1,1,6)
        for n in range(min(14-first,7)):
            sample.clear()
            setup.run(scope)
            menu["currentSelection"] = first+n
            program.run(scope)
            assert sample["frame"] == 53 and sample["_alpha"] == 65
            assert not program.run(scope)[0]
            label(n)["text"] = TEXT[n]
            program.run(scope)
            assert label(n)["text"] == TEXT[n]
            slot = root[first+n][0].pop("slot")
            program.run(scope)
            assert sample["_alpha"] == 65
            root[first+n][0]["slot"] = slot
    first = 2
    layout(first)
    set_values(1)
    for bad in ("OtherLabel",None):
        label(2)["_xmlID"] = bad
        program.run(scope)
        assert label(2)["text"] == TEXT[2]
    label(2)["_xmlID"] = TEXT[2]+"Label"
    label(2)["text"] = "Subtitle Scale"
    program.run(scope)
    assert label(2)["text"] == "Subtitle Scale"
    menu["visibility"] = 0
    program.run(scope)
    assert sample["_alpha"] == scene["_alpha"] == 0 and not program.run(scope)[0]
    scene.clear()
    scene["_alpha"] = 100
    program.run(scope)
    assert scene["_alpha"] == 0 and not program.run(scope)[0]
    menu["visibility"] = 1
    menu["numVisibleListItems"] = 0
    program.run(scope)
    assert sample["_alpha"] == 0
    first = 20
    layout(first)
    program.run(scope)
    assert sample["_alpha"] == 0
    first = 5
    layout(first)
    for n in range(7):
        set_values(1)
        key = "value" if n in slots else "text"
        invalid = [-2,102,50.52,-.01,100.01,float("nan"),float("inf")] if n in slots else ["Unknown"]
        if n == 6:
            invalid.append(5)
        if n == 5:
            invalid.append("Classic only")
        for v in invalid:
            field(n)[key] = v
            program.run(scope)
            assert not sample["_alpha"]
        field(n).pop(key)
        program.run(scope)
        assert not sample["_alpha"]
        set_values(1)
        label_data = elements[first+n]["elements"][0]
        label_data["text"] = "Other"
        program.run(scope)
        assert not sample["_alpha"]
        label_data["text"] = TEXT[n]
    for n in slots:
        for num in range(11 if n == 6 else 21):
            for drift in (-.52,-.505,-.0005,0,.0005,.505,.52):
                set_values(1)
                v = num * (10 if n==6 else 5) + drift
                field(n)["value"] = v
                program.run(scope)
                if -.001 <= v <= 100.001 and abs(drift)<.51:
                    assert sample["_xscale"] == (50+10*num if n==2 else 100)
                    assert sample["_alpha"] == (5*num if n==3 else 100)
                    assert sample["frame"] == (3+8*num if n==6 else 19)
                else:
                    assert sample["_alpha"] == 0
    # Copy the failed cold Pause view with Color at slot 6 and holes above.
    layout(5)
    set_values(1,4,50,100,0,1,10)
    program.run(scope)
    saved = {j:elements.pop(j) for j in range(5)}
    program.run(scope)
    assert not scene["_alpha"] and not sample["_alpha"]
    elements.update(saved)
    # The test VM used to accept Python string truth as a readiness flag.
    # A label must work by identity even when it has no numeric truth value.
    class Caption(str):
        def __bool__(self):
            raise AssertionError("Display text was used as a visibility flag")

    for first in (5, 8, 11, 5):
        layout(first)
        set_values(1,4,50,100,0,1,10)
        title = elements[0]["elements"][0]
        title["text"] = Caption("Brightness" if first == 5 else title["text"])
        program.run(scope)
        assert scene["_alpha"] == sample["_alpha"] == 100
        assert sample["frame"] == 83 and sample["_xscale"] == 50
        for n in slots:
            if first + n < 12:
                assert readout(n)["text"] == ("50%" if n == 2 else "100%")
            else:
                assert not scene.get("rrRead"+str(n), {}).get("_alpha")

    # The same sample can survive a new scene. Its text children can
    # also arrive independently without a model or selection change.
    scene.clear()
    program.run(scope)
    assert scene["_alpha"] == 100 and readout(2)["text"] == "50%"
    scene.clear()
    for n in slots:
        scene["rrRead" + str(n)] = {"_depth": n+1}
    program.run(scope)
    assert scene["_alpha"] == 100
    for n, delay in zip(slots, (1, 2, 30)):
        assert all(not program.run(scope)[0] for _ in range(delay-1))
        field_clip = scene["rrRead" + str(n)]
        field_clip["slot"] = {}
        writes, _ = program.run(scope)
        assert len(writes) == 5 and all(obj is field_clip or obj is readout(n) for obj, _, _ in writes)
    assert [readout(n)["text"] for n in slots] == ["50%", "100%", "100%"]
    assert not program.run(scope)[0]
    scene["rrRead6"]["slot"] = {}
    program.run(scope)
    assert readout(6)["text"] == "100%" and not program.run(scope)[0]
    # The exported symbol can fail to attach before the movie is ready.
    # Recover without moving focus, repainting native rows or requiring an edit.
    for missed in (1, 2, 3):
        scene.clear()
        scope["unlinked"] = True
        for _ in range(missed):
            program.run(scope)
        assert not any("rrRead"+str(n) in scene for n in slots)
        del scope["unlinked"]
        program.run(scope)
        assert [readout(n)["text"] for n in slots] == ["50%", "100%", "100%"]
        assert not program.run(scope)[0]
    for n in slots:
        key = "rrRead"+str(n)
        del scene[key]
        program.run(scope)
        txt = readout(n)["text"]
        scene[key] = {"slot": {"text": txt, "textColor": 0}, "_alpha": 0, "_x": 0, "_y": 0}
        writes, _ = program.run(scope)
        assert len(writes) == 5 and all(obj is scene[key] or obj is readout(n) for obj, _, _ in writes)
        assert (scene[key]["_alpha"],scene[key]["_x"],scene[key]["_y"]) == (75,-210,35*(first+n)+65-scene["_y"])
        assert readout(n) == {"text":txt, "textColor":scope["_global"]["col_white"]}
        assert not program.run(scope)[0]

    def method_count():
        return sum(n for pc,n in program.counts.items() if program.ops[pc][0] == 0x52)

    scene.clear()
    scope["unlinked"] = True
    for _ in range(4):
        program.run(scope)
    calls = method_count()
    assert scene["_alpha"] and all(not program.run(scope)[0] for _ in range(120))
    assert method_count() == calls
    assert all(label(n)["text"] == TEXT[n] for n in slots)
    del scope["unlinked"]
    set_values()
    program.run(scope)
    assert readout(6)["text"] == "Classic only"
    root.pop("rrScene")
    assert not program.run(scope)[0]
    print("All viewports, ID mismatches, reset recovery, clipping, transitions and bounds passed")
    # Deliberately remove every row outside the 12 painted slots.
    for first in range(11, 4, -1):
        layout(first)
        set_values(1, 2, 150, 35, 3, 0, 9)
        mirror = [elements[first-j//4]["elements"][j%4+2] for j in range(8)]
        for j in list(elements):
            if j >= 12:
                del elements[j]
        mirror[7]["text"] = "On"
        menu["currentSelection"] = first - 1
        program.run(scope)
        assert scene["_alpha"] == sample["_alpha"] == 0
        menu["currentSelection"] = 11
        before = deepcopy((menu,mirror))
        program.run(scope)
        assert sample["frame"] == variant(1,3,0,9)+1
        assert sample["tint"] == SWATCHES[2] and sample["_xscale"] == 150
        assert sample["_alpha"] == 35 and scene["_alpha"] == 100
        assert not program.run(scope)[0] and before == (menu,mirror)
        # A background-only sample is a failure when saved opacity is
        # positive. A late timeline reset must recover without scrolling.
        sample["_alpha"] = 0
        program.run(scope)
        assert sample["_alpha"] == 35 and scene["_alpha"] == 100
        assert not program.run(scope)[0] and before == (menu,mirror)
        if first > 5:
            for key, obj, bad in (("visibility",menu,0),("text",mirror[7],"Off")):
                good = obj[key]
                obj[key] = bad
                program.run(scope)
                assert scene["_alpha"] == sample["_alpha"] == 0
                program.run(scope)
                assert scene["_alpha"] == sample["_alpha"] == 0
                obj[key] = good
                program.run(scope)
                assert scene["_alpha"] == 100 and sample["_alpha"] == 35
                assert not program.run(scope)[0]
            for n in range(12-first):
                obj, key = mirror[n], "text"
                original = obj[key]
                obj[key] = "Stale"
                program.run(scope)
                assert scene["_alpha"] == sample["_alpha"] == 0
                obj[key] = original
                program.run(scope)
                assert scene["_alpha"] == 100 and sample["_alpha"] == 35
            mirror[6]["text"] = preview.LABELS[preview.METER_KEYS[14]]
            program.run(scope)
            assert sample["frame"] == variant(1,3,0,7)+1
            assert not program.run(scope)[0]
        for selection in (first-1, first-2, 12, 17, -1, None):
            menu["currentSelection"] = selection
            program.run(scope)
            assert scene["_alpha"] == sample["_alpha"] == 0
    # A newly created list has only 12 slots and no initialized sample.
    # Hidden choices expose text only, even for a slider on a later row.
    first = 11
    layout(first)
    sample.clear()
    scene.clear()
    set_values(1, 0, 120, 100, 0, 1, 1)
    for j in range(8):
        elements[first - j // 4]["elements"][2 + j % 4].pop("progressbar", None)
    for j in list(elements):
        if j >= 12:
            del elements[j]
    menu["currentSelection"] = 9
    program.run(scope)
    assert not scene.get("_alpha") and not sample.get("_alpha")
    menu["currentSelection"] = first
    program.run(scope)
    assert sample["frame"] == 11 and sample["tint"] == SWATCHES[0]
    assert sample["_alpha"] == scene["_alpha"] == 100
    assert sample["_xscale"] == sample["_yscale"] == 120
    assert (sample["_x"], sample["_y"]) == (scene["_x"], scene["_y"]) == (362, 500)
    menu["currentSelection"] = 9
    program.run(scope)
    assert scene["_alpha"] == sample["_alpha"] == 0
    print("First Classic frame before any scrolling and return to Show Waypoint passed")
    print("12-slot first focus and stale/partial binding tests passed")
    program.coverage("List extension")


if __name__ == "__main__":
    hud(live.code())
    display(preview.code())
