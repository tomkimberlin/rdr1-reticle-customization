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
TEXT = ["Reticle Style", "Reticle Color", "Reticle Size", "Reticle Opacity"]
COLORS = ["Default", "Gold", "Lime", "Cyan", "Pink"]


def globals_for(movie):
    return {
        "_global": {"col_white": WHITE, "col_blue": BLUE, "col_red": RED},
        "this": movie,
    }


def choices():
    return product(range(2), range(5), range(50, 251, 10), range(0, 101, 5))


def hud(action, retail=None):
    before = Program(live.before_retail(), 2)
    event = Program(action, 2)

    def send(cfg, size=100, opacity=100, style=0, color=0):
        cfg["rrState"] = size * 65536 + style * 4096 + color * 256 + opacity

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
    for style, color, size, opacity in choices():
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
        send(cfg, size, opacity, style, color)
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
            assert dot["frame"] == (2 if target == 2 else 3 if style else 1)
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
            assert dot["frame"] == (2 if target == 2 else 3 if style else 1)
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
        "HUD 4410 settings x 5 transitions, max",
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
    assert dot["frame"] == 3 and parent["tint"] == SWATCHES[3]
    assert not tick()[0]
    before.coverage("Stock refresh observer")
    event.coverage("HUD extension")


def display(action):
    program = Program(action, 2)
    sample = {"_alpha": 0}
    root = {"rrSample": sample}
    scope = globals_for(root)
    elements = {}
    menu = scope["_global"]["menu"] = {
        "focus": 1,
        "visibility": 1,
        "elements": elements,
    }
    missing = globals_for({})
    missing["_global"]["menu"] = menu
    assert not program.run(missing)[0]
    raw = []

    def layout(first, top=0):
        menu["numVisibleListItems"] = cap
        elements.clear()
        root.clear()
        root["rrSample"] = sample
        for j in range(max(cap, first + 4)):
            name = TEXT[j - first] if first <= j < first + 4 else "Subtitle Scale"
            elements[j] = {
                "elements": {0: {"text": name}, 1: {"progressbar": {"value": 0}}}
            }
            if not top <= j < cap:
                continue
            root[j] = {
                0: {"slot": {"text": name}},
                "_x": 10,
                "_y": 35 * j,
                "meter": {"_x": 530, "_y": 0},
            }
        raw[:] = [
            elements[i]["elements"][1]["progressbar"] for i in range(first, first + 4)
        ]

    cap = 12
    elapsed = perf_counter()
    max_cost = 0
    for first in (5,):
        layout(first)
        for style, color, size, opacity in choices():
            for v, bar in zip(
                (100 * style, 25 * color, (size - 50) // 2, opacity), raw
            ):
                bar["value"] = v
            for focus in range(first, first + 4):
                menu["currentSelection"] = focus
                writes, cost = program.run(scope)
                max_cost = max(max_cost, cost)
                assert all(
                    obj is sample
                    or any(obj is root[j][0]["slot"] for j in range(first, first + 4))
                    for obj, _, _ in writes
                )
                assert (
                    sample["frame"] == style + 1 and sample["tint"] == SWATCHES[color]
                )
                assert (
                    sample["_alpha"] == opacity
                    and sample["_xscale"] == sample["_yscale"] == 2 * size
                )
                assert sample["_x"] == 386 and sample["_y"] == first * 36 + 122
                values = (
                    ["Dot", "Classic"][style],
                    COLORS[color],
                    str(size) + "%",
                    str(opacity) + "%",
                )
                for i, value in enumerate(values):
                    assert root[i + first][0]["slot"]["text"] == TEXT[i] + "   " + value
                assert root[0][0]["slot"]["text"] == "Subtitle Scale"
                if style == 1 and color == 3 and size == 150 and opacity == 65:
                    assert not program.run(scope)[0]
    print(
        "List 4410 settings x 4 focused rows, max",
        max_cost,
        "steps,",
        round(perf_counter() - elapsed, 3),
        "s host test",
    )
    # Live 12-row list, including Brightness on entry, the unfocused
    # category list and Show Waypoint after scrolling all the way down.
    for first in (5, 4, 3, 2, 1, 2, 3, 4, 5):
        layout(first)
        assert 12 not in root
        for v, bar in zip((100, 75, 75, 50), raw):
            bar["value"] = v
        menu["focus"] = 0
        menu["currentSelection"] = 0 if first == 5 else 11
        program.run(scope)
        assert sample["frame"] == 2 and sample["tint"] == SWATCHES[3]
        assert sample["_xscale"] == 400 and sample["_alpha"] == 50
        assert sample["_y"] == 36 * first + 122
        assert not program.run(scope)[0]
    layout(20)  # unrelated list with no reticle entry in the viewport
    program.run(scope)
    assert sample["_alpha"] == 0
    menu["focus"] = 1
    # Viewport edges, including the previous regression with no slot 14.
    # Repaint from a blank sample to exclude cached unseen preferences.
    cap = 14
    for first in (2, 8, 10, 11, 12, 13):
        layout(first)
        for v, bar in zip((100, 75, 50.505, 65.505), raw):
            bar["value"] = v
        for focus in range(first, min(first + 4, 14)):
            sample.clear()
            menu["currentSelection"] = focus
            program.run(scope)
            assert sample["frame"] == 2 and sample["tint"] == SWATCHES[3]
            assert sample["_alpha"] == 65 and sample["_xscale"] == 300
            assert not program.run(scope)[0]
            for n, text in enumerate(("Classic", "Cyan", "150%", "65%")):
                if n + first < 14:
                    assert root[n + first][0]["slot"]["text"] == TEXT[n] + "   " + text
            root[focus][0]["slot"]["text"] = TEXT[focus - first]
            program.run(scope)
            assert root[focus][0]["slot"]["text"] != TEXT[focus - first]
            root[focus]["_y"] += 5
            program.run(scope)
            assert sample["_y"] == 36 * first + 122
            menu["numVisibleListItems"] = 0
            program.run(scope)
            assert not sample["_alpha"]
            menu["numVisibleListItems"] = 14
        if first < 11:
            layout(first, first + 1)
            for v, bar in zip((100, 75, 50, 100), raw):
                bar["value"] = v
            menu["currentSelection"] = first + 1
            program.run(scope)
            assert sample["_alpha"] == 100 and sample["tint"] == SWATCHES[3]
    print("14-slot viewport: clipped siblings, late paint, motion and focus verified")
    for first in (2, 8, 10):
        layout(first)
        menu["currentSelection"] = first
        for v, bar in zip((0, 0, 50.000028, 99.99998), raw):
            bar["value"] = v
        program.run(scope)
        assert sample["_xscale"] == 300 and sample["_alpha"] == 100
        menu["visibility"] = 0
        program.run(scope)
        assert sample["_alpha"] == 0
        assert not program.run(scope)[0]
        menu["visibility"] = 1
        program.run(scope)
        assert sample["_alpha"] == 100
        for idx, invalid in [
            (0, 50),
            (1, 40),
            (2, -2),
            (2, 102),
            (3, -1),
            (3, 999),
            (2, 50.52),
            (3, 99.48),
            (2, -0.01),
            (3, 100.01),
            (3, float("nan")),
            (2, float("inf")),
        ]:
            old = raw[idx]["value"]
            raw[idx]["value"] = invalid
            program.run(scope)
            assert sample["_alpha"] == 0
            raw[idx]["value"] = old
        for i in range(4):
            old = raw[i].pop("value")
            program.run(scope)
            assert not sample["_alpha"]
            raw[i]["value"] = old
            slot = root[first + i][0].pop("slot")
            program.run(scope)
            assert sample["_alpha"] == 100
            root[first + i][0]["slot"] = slot
            label = elements[first + i]["elements"][0]
            old = label["text"]
            label["text"] = "Subtitle Scale"
            program.run(scope)
            assert not sample["_alpha"]
            label["text"] = old
        for current in (0, -1, 13):
            menu["currentSelection"] = current
            menu["focus"] = 0
            program.run(scope)
            assert sample["_alpha"] == 100
        root[0].pop("meter")
        program.run(scope)
        assert sample["_alpha"] == 100
    layout(5)
    menu["currentSelection"] = 7
    for n in range(21):
        for drift in (-0.52, -0.505, -0.0005, 0, 0.0005, 0.505, 0.52):
            for i in (2, 3):
                raw[2]["value"], raw[3]["value"] = 50, 100
                raw[i]["value"] = v = n * 5 + drift
                program.run(scope)
                if -0.001 <= v <= 100.001 and abs(drift) < 0.51:
                    assert sample["_xscale"] == 2 * (50 + n * 10 if i == 2 else 150)
                    assert sample["_alpha"] == (5 * n if i == 3 else 100)
                else:
                    assert sample["_alpha"] == 0
    program.coverage("List extension")


if __name__ == "__main__":
    hud(live.code())
    display(preview.code())
