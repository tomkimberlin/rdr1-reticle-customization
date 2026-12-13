"""A sample inside the native list, driven by the same native choices and meters.

Do not use a HUD, gameplay script, hotkey or global menu preference for this.
A passive, non-interactive child stays beside the controls. The movie creates
the regular slots, meters, highlights and input targets exactly as before.
"""

from struct import pack, pack_into

from hud_edit import Assembler
from labels import joaat
from live import PALETTE, finish
from menu import METER_KEYS, OPTIONS, COLOR, LABELS, OPACITY, SIZE, STYLE, OUTLINE, THICKNESS, GAP
from landscape import landscape
from vector import VARIANTS, LIST_EXTRA, Movie, ref

ROWS = (STYLE, COLOR, SIZE, OPACITY, OUTLINE, THICKNESS, GAP)


def before_columns():
    # All retail options have two painted columns. Keep the two extended
    # mod rows at two when the native list measures its column widths.
    # Do not touch rows that do not carry the mod's exact labels and shape.
    a = Assembler(["_global", "menu", "elements", "text", "numVisibleListItems",
                   LABELS["ReticleSection"], LABELS[STYLE]])
    menu, index, row = (0,), (1,), (2,)
    a.push("_global")
    a.emit(0x1C)
    a.push("menu")
    a.emit(0x4E)
    a.store(0)
    a.push(menu)
    a.emit(0x12)
    a.jump("done", True)
    # Decode each option in its own field. An unknown label stays
    # undefined and cannot impersonate a selected zero. Build the table
    # once per sample object, even if it appears after the first refresh.
    sample = (3,)
    a.push("this")
    a.emit(0x1C)
    a.push("rrSample")
    a.emit(0x4E)
    a.store(3)
    a.push(sample)
    a.emit(0x12)
    a.jump("start", True)
    a.push(sample, "rrMapped")
    a.emit(0x4E)
    a.jump("start", True)
    for n, name in enumerate(ROWS):
        a.push(sample, "rrK" + str(n), "rrT" if name in OPTIONS else "rrN")
        a.emit(0x4F)
    for choices in OPTIONS.values():
        for token in choices:
            a.push(sample, "rrT" + token, token)
            a.emit(0x4F)
    for j, key in enumerate(METER_KEYS):
        a.push(sample, "rrN" + LABELS[key], j * 5)
        a.emit(0x4F)
    a.push(sample, "rrMapped", 1)
    a.emit(0x4F)
    a.label("start")
    a.push(0)
    a.store(1)
    a.label("next")
    a.push(index, menu, "numVisibleListItems")
    a.emit(0x4E, 0x48, 0x12)
    a.jump("done", True)
    a.push(index, 14)
    a.emit(0x48, 0x12)
    a.jump("done", True)
    a.push(menu, "elements")
    a.emit(0x4E)
    a.push(index)
    a.emit(0x4E)
    a.store(2)
    a.push(row)
    a.emit(0x12)
    a.jump("skip", True)
    a.push(row, "numVisibleListItems")
    a.emit(0x4E)
    a.push(6)
    a.emit(0x49, 0x12)
    a.jump("skip", True)
    for label in ("ReticleSection", STYLE):
        a.push(row, "elements")
        a.emit(0x4E)
        a.push(0)
        a.emit(0x4E)
        a.push("text")
        a.emit(0x4E)
        a.push(LABELS[label])
        a.emit(0x49)
        a.jump("own", True)
    a.jump("skip")
    a.label("own")
    a.push(row, "numVisibleListItems", 2)
    a.emit(0x4F)
    a.label("skip")
    a.push(index, 1)
    a.emit(0x47)
    a.store(1)
    a.jump("next")
    a.label("done")
    return finish(a)


def code():
    pool = [
        "_global",
        "this",
        "menu",
        "rrSample", "rrScene", "Thin", "rrUnit",
        "visibility",
        "elements",
        "progressbar",
        "value",
        "text",
        "slot", "attachMovie", "text_item_L", "textColor",
        "_x",
        "_y",
        "_alpha",
        "_xscale",
        "_yscale",
        "gotoAndStop",
        "assignColor",
        "col_white",
        "rrReady",
        "numVisibleListItems",
        "rrBase", "rrReadY", "rrRead", "rrTry", "focus", "currentSelection",
        "rrShown",
        "rrRaw", "rrK",
        "rrName",
        "rrValue",
        "rrFrame",
        "rrTint",
        "rrValue0",
        "rrValue1",
        "rrValue2",
        "rrValue3", "rrValue4", "rrValue5", "rrValue6",
        "On", "Off", "Normal", "Bold", "Heavy", "Classic only",
        "%",
        "Dot",
        "Classic",
        *(LABELS[k] for k in ROWS),
        *(k for k, _ in PALETTE),
    ]
    a = Assembler(pool)
    menu, sample, i, base = (1,), (2,), (3,), (0,)

    def start_loop(tag):
        a.push(0)
        a.store(3)
        a.label(tag)

    def if_meter(dest):
        for row in (2, 3, 6):
            a.push(i, row)
            a.emit(0x49)
            a.jump(dest, True)

    def mirror():
        # Four passive fields follow each original pair of painted cells.
        # The Style row carries 0..3, the heading carries 4..7.
        # Read a selected label, never an invisible slider's render state.
        a.push(sample, sample, "rrK", i)
        a.emit(0x47, 0x4E)
        get(menu, "elements")
        a.push(base, i, 4)
        a.emit(0x0D, 0x18, 0x0B, 0x4E)
        member("elements")
        a.push(i, 2)
        a.emit(0x47)
        a.push(i, 4)
        a.emit(0x0D, 0x18)
        a.push(4)
        a.emit(0x0C, 0x0B, 0x4E)
        member("text")
        a.emit(0x47, 0x4E)

    def raw(tag, store=False):
        # Never consume the unpopulated rows below the native viewport.
        a.push(base, i)
        a.emit(0x47)
        get(menu, "numVisibleListItems")
        a.emit(0x48)
        a.jump(tag + "Native", True)
        if store:
            key("rrRaw")
        mirror()
        a.jump(tag + "Ready")
        a.label(tag + "Native")
        get(menu, "elements")
        index(i)
        member("elements", 0, "text")
        cell("rrName")
        a.emit(0x49)
        require()
        if store:
            key("rrRaw")
        get(menu, "elements")
        index(i)
        member("elements", 1)
        if_meter(tag + "Bar")
        member("text")
        a.jump(tag + "Ready")
        a.label(tag + "Bar")
        member("progressbar", "value")
        a.label(tag + "Ready")

    def next_row(tag):
        a.push(i, 1)
        a.emit(0x47)
        a.store(3)
        a.push(i, len(ROWS))
        a.emit(0x48)
        a.jump(tag, True)

    def key(prefix):
        a.push(sample, prefix, i)
        a.emit(0x47)

    def cell(prefix):
        key(prefix)
        a.emit(0x4E)

    def var(name):
        a.push(name)
        a.emit(0x1C)

    def member(*keys):
        for k in keys:
            a.push(k)
            a.emit(0x4E)

    # Keep the destination and first lookup in a single Push action.
    # The list event, including its string pool, must fit one 4 KiB block.
    def get(obj, first, *keys, dest=()):
        a.push(*dest, obj, first)
        a.emit(0x4E)
        member(*keys)

    def require():
        a.emit(0x12)
        a.jump("hide", True)

    def index(i):
        a.push(base, i)
        a.emit(0x47, 0x4E)

    def compare(k, v, dest):
        get(sample, k)
        a.push(v)
        a.emit(0x49)
        a.jump(dest, True)

    # Use only the four AVM1 scratch registers outside functions.
    # The per-frame action only writes to its own movie children.
    var("_global")
    member("menu")
    a.store(1)
    var("this")
    member("rrSample")
    a.store(2)
    a.push(sample)
    a.emit(0x12)
    a.jump("done", True)
    def scene():
        var("this")
        member("rrScene")

    scene()
    a.emit(0x12)
    a.jump("done", True)
    get(menu, "visibility")
    require()
    get(menu, "focus")
    require()
    # Derive the section from the current viewport. Its
    # first reticle row is now in slots 11 through 5. Its heading and
    # Style stay on screen throughout the scroll to the final Gap row.
    get(menu, "numVisibleListItems")
    a.push(10)
    a.emit(0x67)
    require()
    # A streamed list may have a blank prefix. Test row presence,
    # never the truth value of a localized string or header caption.
    # Reticle row names are checked explicitly below.
    get(menu, "elements", 0)
    require()
    start_loop("scan")
    get(menu, "elements")
    member(i, "elements", 0, "text")
    a.push(LABELS[STYLE])
    a.emit(0x49)
    a.jump("read", True)
    a.push(i, 1)
    a.emit(0x47)
    a.store(3)
    a.push(i)
    get(menu, "numVisibleListItems")
    a.emit(0x48)
    a.jump("scan", True)
    a.jump("hide")
    a.label("read")
    a.push(i)
    a.store(0)
    # The native highlight is a viewport-relative slot. Exclude the
    # heading, stock rows, and selections outside this viewport.
    get(menu, "currentSelection")
    a.push(base, 1)
    a.emit(0x0B, 0x67)
    require()
    get(menu, "currentSelection")
    a.push(base, len(ROWS))
    a.emit(0x47, 0x48)
    require()
    get(menu, "currentSelection")
    get(menu, "numVisibleListItems")
    a.emit(0x48)
    require()
    # One control might arrive before its neighbor. Another can still
    # reflect the preceding frame. Check the overlap before mixing them.
    # A complete native viewport is independent of the passive cells.
    a.push(base, len(ROWS))
    a.emit(0x47)
    get(menu, "numVisibleListItems")
    a.emit(0x67, 0x12)
    a.jump("paired", True)
    get(menu, "elements")
    a.push(base, 1)
    a.emit(0x0B, 0x4E)
    member("elements", 5, "text")
    a.push("On")
    a.emit(0x49)
    require()
    start_loop("align")
    a.push(base, i)
    a.emit(0x47)
    get(menu, "numVisibleListItems")
    a.emit(0x48, 0x12)
    a.jump("paired", True)
    get(menu, "elements")
    index(i)
    member("elements", 1)
    if_meter("alignBar")
    member("text")
    a.jump("compareMirror")
    a.label("alignBar")
    member("progressbar", "value")
    # A native slider can be a fraction of one percent off its grid point.
    a.push(0.5)
    a.emit(0x47, 0x18)
    a.label("compareMirror")
    mirror()
    a.emit(0x49)
    require()
    a.push(i, 1)
    a.emit(0x47)
    a.store(3)
    a.jump("align")
    a.label("paired")
    get(sample, "rrShown")
    a.push(1)
    a.emit(0x49, 0x12)
    a.jump("identify", True)
    get(sample, "rrBase")
    a.push(base)
    a.emit(0x49, 0x12)
    a.jump("identify", True)
    start_loop("check")
    raw("check")
    cell("rrRaw")
    a.emit(0x49, 0x12)
    a.jump("identify", True)
    next_row("check")
    get(sample, "_alpha")
    a.jump("opacityOK", True)
    get(sample, "rrValue3")
    a.jump("labels", True)
    a.label("opacityOK")
    scene()
    member("rrReady")
    a.jump("readouts", True)
    a.jump("labels")
    a.label("identify")
    a.push(sample, "rrBase", base)
    a.emit(0x4F)
    for n, label in enumerate(ROWS):
        a.push(sample, "rrName" + str(n), LABELS[label])
        a.emit(0x4F)
    start_loop("readMeters")
    raw("read", store=True)
    a.emit(0x4F)
    if_meter("quantity")
    key("rrValue")
    cell("rrRaw")
    a.emit(0x4F)
    a.jump("next")
    a.label("quantity")
    # Same five-point grid and endpoints as meter_step. Reject missing,
    # non-finite, off-grid and out-of-range values before using a caption.
    cell("rrRaw")
    a.push(-1)
    a.emit(0x67)
    require()
    cell("rrRaw")
    a.push(-0.001)
    a.emit(0x48, 0x12)
    require()
    cell("rrRaw")
    a.push(100.001)
    a.emit(0x67, 0x12)
    require()
    a.push(sample, "rrUnit", 5)
    a.emit(0x4F)
    a.push(i, 6)
    a.emit(0x49, 0x12)
    a.jump("grid", True)
    a.push(sample, "rrUnit", 10)
    a.emit(0x4F)
    a.label("grid")
    key("rrValue")
    cell("rrRaw")
    get(sample, "rrUnit")
    a.emit(0x0D)
    a.push(0.5)
    a.emit(0x47, 0x18)
    get(sample, "rrUnit")
    a.emit(0x0C, 0x4F)
    for x, y in [("rrRaw", "rrValue"), ("rrValue", "rrRaw")]:
        cell(x)
        cell(y)
        a.emit(0x0B)
        a.push(0.51)
        a.emit(0x48)
        require()
    a.label("next")
    next_row("readMeters")
    # Percentage normalization is identical to the native callbacks.
    get(sample, "rrValue2", dest=(sample, "rrValue2"))
    a.push(2)
    a.emit(0x0C)
    a.push(50)
    a.emit(0x47, 0x4F)
    # Native UIOption supplies the same selected text the game paints.
    # Reject a transient mixed selection. Style is always present.
    compare("rrValue4", "Off", "off")
    compare("rrValue4", "On", "on")
    a.jump("hide")
    for flag, frame in [("off", 2), ("on", 1)]:
        a.label(flag)
        a.push(frame)
        a.store(3)
        a.jump("shape")
    a.label("shape")
    compare("rrValue5", "Classic only", "dot")
    compare("rrValue0", "Classic", "classic")
    a.jump("hide")
    a.label("dot")
    compare("rrValue0", "Dot", "locked")
    a.jump("hide")
    a.label("locked")
    a.push(sample, "rrValue6", "Classic only")
    a.emit(0x4F)
    a.jump("select")
    a.label("classic")
    a.push(i)
    get(sample, "rrValue6")
    a.push(10)
    a.emit(0x0D)
    a.push(8)
    a.emit(0x0C, 0x47)
    a.store(3)
    widths = ("Normal", "Bold", "Heavy", "Thin")
    for label in widths:
        compare("rrValue5", label, label)
    a.jump("hide")
    for n, label in enumerate(widths):
        a.label(label)
        a.push(i, 2 + 2 * n)
        a.emit(0x47)
        a.store(3)
        a.jump("select")
    a.label("select")
    compare("rrFrame", i, "palette")
    a.push(sample, "rrFrame", i)
    a.emit(0x4F)
    a.push(i, 1, sample, "gotoAndStop")
    a.emit(0x52, 0x17)
    a.label("palette")
    for n, (name, _) in enumerate(PALETTE):
        compare("rrValue1", name, name)
    a.jump("hide")
    for name, rgb in PALETTE:
        a.label(name)
        if rgb:
            a.push(rgb)
        else:
            var("_global")
            member("col_white")
        a.jump("paint")
    a.label("paint")
    # Color transforms survive a frame change on this one child.
    get(sample, "rrValue1")
    get(sample, "rrTint")
    a.emit(0x49)
    a.jump("unchanged", True)
    get(sample, "rrValue1", dest=(sample, "rrTint"))
    a.emit(0x4F)
    a.push(sample, 2)
    var("_global")
    a.push("assignColor")
    a.emit(0x52, 0x17)

    a.jump("labels")
    a.label("unchanged")
    a.emit(0x17)
    a.label("labels")
    # Reuse the list register during placement, after reading every row.
    panel = (1,)
    scene()
    a.store(1)
    a.push(panel, "rrReady", 1)
    a.emit(0x4F)
    a.push(sample, "rrShown", 1)
    a.emit(0x4F)
    # Native PC heading center, seven rows at a 35-unit pitch. A shared
    # origin keeps the fixed still and the actual-size reticle concentric.
    # Measured native transform on this PC list: (344+x,36+y)*H/720
    # minus one pixel. Even whole units keep both 1.5x and 3x on-grid.
    # The heading center lies between the two columns at x=362.83.
    a.push(sample, "_x", 362)
    a.emit(0x4F)
    # Anchor the panel between Style and the last visible slot. Half
    # the 35-unit pitch rounded to an even step keeps both resolutions
    # pixel-aligned, clears the heading and ends at the original y=392.
    a.push(sample, "_y", base, 18)
    a.emit(0x0C)
    a.push(302)
    a.emit(0x47, 0x4F)
    for axis in ("_x", "_y"):
        get(sample, axis, dest=(panel, axis))
        a.emit(0x4F)
    a.push(panel, "_alpha", 100)
    a.emit(0x4F)
    for prop, name in (
        ("_xscale", "rrValue2"),
        ("_yscale", "rrValue2"),
        ("_alpha", "rrValue3"),
    ):
        get(sample, name, dest=(sample, prop))
        a.emit(0x4F)
    # Native text_item_L origins start at y=60 and advance by 35.
    # The visible section heading adds five units. Subtract the actual
    # snapped scene origin so text follows the rows, not the sample grid.
    a.push(sample, "rrReadY", base, 35)
    a.emit(0x0C)
    a.push(65)
    a.emit(0x47)
    get(sample, "_y")
    a.emit(0x0B, 0x4F)
    # Limit missing-symbol retries independently. A successful field can
    # arrive with its text child delayed. Never attach a second copy.
    for n in (2, 3, 6):
        a.push(panel, "rrTry" + str(n), 4)
        a.emit(0x4F)

    # The same code serves the three numeric fields. Use the free registers
    # for the field and text while walking 2 -> 3 -> 6. Invisible rows
    # cannot leave their readouts behind on an older instance.
    a.label("readouts")
    field, caption = (0,), (1,)
    def dynamic(name):
        a.push(name, i)
        a.emit(0x47)
    def scene_item(name):
        scene()
        dynamic(name)
        a.emit(0x4E)
    def read_y(dest=()):
        get(sample, "rrReadY", dest=dest)
        a.push(i, 35)
        a.emit(0x0C, 0x47)
    a.push(2)
    a.store(3)
    a.label("readOne")
    scene_item("rrRead")
    a.store(0)
    get(sample, "rrBase")
    a.push(i)
    a.emit(0x47)
    a.push(12)
    a.emit(0x48)
    a.jump("visible", True)
    a.push(field)
    a.emit(0x12)
    a.jump("advance", True)
    get(field, "_alpha")
    a.emit(0x12)
    a.jump("advance", True)
    a.push(field, "_alpha", 0)
    a.emit(0x4F)
    a.jump("advance")
    a.label("visible")
    a.push(field)
    a.jump("attached", True)
    scene_item("rrTry")
    a.emit(0x12)
    a.jump("advance", True)
    a.push(i, 1)
    a.emit(0x47)
    dynamic("rrRead")
    a.push("text_item_L", 3)
    scene()
    a.push("attachMovie")
    a.emit(0x52, 0x17)
    scene_item("rrRead")
    a.store(0)
    a.push(field)
    a.jump("attached", True)
    scene()
    dynamic("rrTry")
    scene_item("rrTry")
    a.push(1)
    a.emit(0x0B, 0x4F)
    a.jump("advance")
    a.label("attached")
    get(field, "slot")
    a.emit(0x12)
    a.jump("advance", True)
    cell("rrValue")
    a.push(i, 6)
    a.emit(0x49, 0x12)
    a.jump("percent", True)
    compare("rrValue6", "Classic only", "caption")
    a.label("percent")
    a.push("%")
    a.emit(0x47)
    a.label("caption")
    a.store(1)
    get(field, "_alpha")
    a.emit(0x12)
    a.jump("paintField", True)
    get(field, "_y")
    read_y()
    a.emit(0x49, 0x12)
    a.jump("paintField", True)
    get(field, "slot", "text")
    a.push(caption)
    a.emit(0x49)
    a.jump("advance", True)
    a.label("paintField")
    read_y(dest=(field, "_y"))
    a.emit(0x4F)
    for attr, value in [("_x", -210), ("_alpha", 75)]:
        a.push(field, attr, value)
        a.emit(0x4F)
    get(field, "slot")
    a.push("textColor")
    var("_global")
    member("col_white")
    a.emit(0x4F)
    get(field, "slot")
    a.push("text", caption)
    a.emit(0x4F)
    a.label("advance")
    a.push(i, 6)
    a.emit(0x49)
    a.jump("done", True)
    a.push(i, 2)
    a.emit(0x49)
    a.jump("third", True)
    a.push(6)
    a.store(3)
    a.jump("readOne")
    a.label("third")
    a.push(3)
    a.store(3)
    a.jump("readOne")
    a.label("hide")
    compare("rrShown", -1, "hideScene")
    a.push(sample, "rrShown", -1)
    a.emit(0x4F)
    a.push(sample, "_alpha", 0)
    a.emit(0x4F)
    a.label("hideScene")
    # A replacement still can have default opacity while the sample
    # is already hidden. Never reveal it outside a complete list.
    scene()
    member("_alpha")
    a.push(0)
    a.emit(0x49)
    a.jump("done", True)
    scene()
    a.push("_alpha", 0)
    a.emit(0x4F)
    a.label("done")
    return finish(a)


def preview(data):
    if len(data) != 0x79000:
        raise ValueError("Unknown list layout")
    m = Movie(data, 0x6C000, 84, 20, LIST_EXTRA)
    program = 0x3FD10
    action = code()
    at = m.place(action)
    owner = m.attach(program, at, before=m.place(before_columns()))
    cmd = owner - 52
    if (
        m.word(cmd + 24) != 82
        or m.integer(cmd + 64) != joaat("menu")
        or m.integer(cmd + 48) != 3
        or data[program : program + 3] != b"\x01\0\x88"
    ):
        raise ValueError("Not the stock menu instance")
    blank = m.symbol(82, 2)
    if m.word(blank + 16) != 1 or m.integer(m.pointer(blank + 12) + 4):
        raise ValueError("Unexpected list template")

    def clip(frames):
        obj = bytearray(data[blank : blank + 24])
        pack_into("<IH", obj, 12, ref(m.place(frames)), len(frames) // 8)
        return m.place(obj)

    # Clone a stopped command from this same movie. Its second frame is
    # a replacement at depth four. Use a new private depth-one timeline.
    second = m.pointer(m.pointer(m.symbol(40, 2) + 12) + 12)
    shapes = m.variants(menu=True)
    first = m.pointer(m.pointer(m.symbol(16, 2) + 12) + 4)
    if m.integer(m.pointer(first + 16)) or m.integer(first + 20) != 1:
        raise ValueError("Unexpected placement transform")
    def pair(back, front):
        # Native command lists have links in both directions.
        a, b = m.place(back), m.place(front)
        pack_into("<I", m.data, a + 12, ref(b))
        pack_into("<I", m.data, b + 8, ref(a))
        return clip(pack("<II", 0, ref(a)))

    def still(index, depth):
        obj = bytearray(data[first:first + 48])
        pack_into("<II", obj, 8, 0, 0)
        pack_into("<IH", obj, 20, depth, index)
        return obj

    def child(name, index, depth):
        obj = bytearray(data[cmd:cmd + 68])
        pack_into("<IIIIH", obj, 8, 0, 0, ref(m.place(pack("<hh", 0, 0))), depth, index)
        pack_into("<5I", obj, 48, 0, 0, 0, ref(m.place(name.encode() + b"\0")), joaat(name))
        return obj

    end = 84 + VARIANTS
    frames = m.stopped(second, 84, depth=4, initial=first)
    frames += b"".join(m.stopped(second, k, depth=4) for k in range(85, end))
    sample = clip(frames)
    shapes.extend(landscape(m))
    scene = pair(still(end, 1), still(end + 1, 2))
    menu = pair(child("rrScene", end + 2, 329), child("rrSample", end + 3, 330))
    m.extend([*shapes, scene, sample, menu], len(shapes))
    pack_into("<H", m.data, cmd + 24, end + 4)
    return bytes(m.data), (at, at + len(action), owner)
