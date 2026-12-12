"""A sample inside the native list, driven by the same four live meters.

Do not use a HUD, gameplay script, hotkey or global menu preference for this.
A passive, non-interactive child stays beside the four controls. The movie creates
the regular slots, meters, highlights and input targets exactly as before.
"""

from struct import pack, pack_into

from hud_edit import Assembler
from labels import joaat
from live import PALETTE, finish
from menu import COLOR, LABELS, OPACITY, SIZE, STYLE
from vector import Movie, arms, disc, ref

ROWS = (STYLE, COLOR, SIZE, OPACITY)


def code():
    pool = [
        "_global",
        "this",
        "menu",
        "rrSample",
        "visibility",
        "elements",
        "progressbar",
        "value",
        "text",
        "slot",
        "_x",
        "_y",
        "_alpha",
        "_xscale",
        "_yscale",
        "gotoAndStop",
        "assignColor",
        "col_white",
        "width",
        "numVisibleListItems",
        "rrBase",
        "rrShown",
        "rrRaw",
        "rrName",
        "rrValue",
        "rrCaption",
        "rrFrame",
        "rrTint",
        "rrValue0",
        "rrValue1",
        "rrValue2",
        "rrValue3",
        "   ",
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

    def next_row(tag):
        a.push(i, 1)
        a.emit(0x47)
        a.store(3)
        a.push(i, 4)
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

    def get(obj, *keys):
        a.push(obj)
        member(*keys)

    def require():
        a.emit(0x12)
        a.jump("hide", True)

    def index(i):
        a.push(base, i)
        a.emit(0x47, 0x4E)

    def caption(i):
        var("this")
        index(i)
        member(0, "slot")

    def visible(skip):
        a.push(base, i)
        a.emit(0x47)
        get(menu, "numVisibleListItems")
        a.emit(0x48, 0x12)
        a.jump(skip, True)
        caption(i)
        a.emit(0x12)
        a.jump(skip, True)

    def compare(k, v, dest):
        get(sample, k)
        a.push(v)
        a.emit(0x49)
        a.jump(dest, True)

    # Use only the four AVM1 scratch registers outside functions.
    # No global properties are assigned.
    var("_global")
    member("menu")
    a.store(1)
    var("this")
    member("rrSample")
    a.store(2)
    a.push(sample)
    a.emit(0x12)
    a.jump("done", True)
    get(menu, "visibility")
    require()
    # Search the backing list independently of the highlighted item. Its
    # first reticle row moves from index 5 to 1 on the 12-row PC list.
    get(menu, "numVisibleListItems")
    a.push(10)
    a.emit(0x67)
    require()
    get(sample, "rrShown")
    a.push(1)
    a.emit(0x49, 0x12)
    a.jump("identify", True)
    get(sample, "rrBase")
    a.store(0)
    start_loop("check")
    get(menu, "elements")
    index(i)
    member("elements", 0, "text")
    cell("rrName")
    a.emit(0x49, 0x12)
    a.jump("identify", True)
    get(menu, "elements")
    index(i)
    member("elements", 1, "progressbar", "value")
    cell("rrRaw")
    a.emit(0x49, 0x12)
    a.jump("identify", True)
    visible("skipCheck")
    caption(i)
    member("text")
    cell("rrCaption")
    a.emit(0x49, 0x12)
    a.jump("identify", True)
    a.label("skipCheck")
    next_row("check")
    a.jump("done")
    a.label("identify")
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
    a.push(sample, "rrBase", base)
    a.emit(0x4F)
    for n, label in enumerate(ROWS):
        a.push(sample, "rrName" + str(n), LABELS[label])
        a.emit(0x4F)
    start_loop("readMeters")
    get(menu, "elements")
    index(i)
    member("elements", 0, "text")
    cell("rrName")
    a.emit(0x49)
    require()
    key("rrRaw")
    get(menu, "elements")
    index(i)
    member("elements", 1, "progressbar", "value")
    a.emit(0x4F)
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
    key("rrValue")
    cell("rrRaw")
    a.push(5)
    a.emit(0x0D)
    a.push(0.5)
    a.emit(0x47, 0x18)
    a.push(5)
    a.emit(0x0C, 0x4F)
    for x, y in [("rrRaw", "rrValue"), ("rrValue", "rrRaw")]:
        cell(x)
        cell(y)
        a.emit(0x0B)
        a.push(0.51)
        a.emit(0x48)
        require()
    next_row("readMeters")
    # Percentage normalization is identical to the native callbacks.
    a.push(sample, "rrValue2")
    get(sample, "rrValue2")
    a.push(2)
    a.emit(0x0C)
    a.push(50)
    a.emit(0x47, 0x4F)
    compare("rrValue0", 0, "dot")
    compare("rrValue0", 100, "classic")
    a.jump("hide")
    for name, label, frame in [("dot", "Dot", 1), ("classic", "Classic", 2)]:
        a.label(name)
        a.push(sample, "rrValue0", label)
        a.emit(0x4F)
        compare("rrFrame", frame, "palette")
        a.push(sample, "rrFrame", frame)
        a.emit(0x4F)
        a.push(frame, 1, sample, "gotoAndStop")
        a.emit(0x52, 0x17)
        a.jump("palette")
    a.label("palette")
    for n, (name, _) in enumerate(PALETTE):
        compare("rrValue1", n * 25, name)
    a.jump("hide")
    for name, rgb in PALETTE:
        a.label(name)
        a.push(sample, "rrValue1", name)
        a.emit(0x4F)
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
    a.push(sample, "rrTint")
    get(sample, "rrValue1")
    a.emit(0x4F)
    a.push(sample, 2)
    var("_global")
    a.push("assignColor")
    a.emit(0x52, 0x17)

    a.jump("labels")
    a.label("unchanged")
    a.emit(0x17)
    a.label("labels")
    # Keep the original font, slot and focus paint. Never relayout or
    # change the backing model. Reapply only if the stock paint changed it.
    start_loop("captions")
    visible("skipCaption")
    key("rrCaption")
    cell("rrName")
    a.push("   ")
    a.emit(0x47)
    cell("rrValue")
    a.emit(0x47)
    a.push(i, 2)
    a.emit(0x48)
    a.jump("noPercent", True)
    a.push("%")
    a.emit(0x47)
    a.label("noPercent")
    a.emit(0x4F)
    caption(i)
    member("text")
    cell("rrCaption")
    a.emit(0x49)
    a.jump("skipCaption", True)
    caption(i)
    a.push("width", 335)
    a.emit(0x4F)
    caption(i)
    a.push("text")
    cell("rrCaption")
    a.emit(0x4F)
    a.label("skipCaption")
    next_row("captions")
    a.push(sample, "rrShown", 1)
    a.emit(0x4F)
    # Stage units relative to the native menu origin. Center the enlarged
    # sample in the open column between the labels and the stock meters.
    a.push(sample, "_x", 386)
    a.emit(0x4F)
    a.push(sample, "_y", base, 36)
    a.emit(0x0C)
    a.push(122)
    a.emit(0x47, 0x4F)
    for prop, name in (
        ("_xscale", "rrValue2"),
        ("_yscale", "rrValue2"),
        ("_alpha", "rrValue3"),
    ):
        a.push(sample, prop)
        get(sample, name)
        if name == "rrValue2":
            a.push(2)
            a.emit(0x0C)
        a.emit(0x4F)
    a.jump("done")
    a.label("hide")
    compare("rrShown", -1, "done")
    a.push(sample, "rrShown", -1)
    a.emit(0x4F)
    a.push(sample, "_alpha", 0)
    a.emit(0x4F)
    a.label("done")
    return finish(a)


def preview(data):
    if len(data) != 0x79000:
        raise ValueError("Unknown list layout")
    m = Movie(data, 0x6B000, 0x6C000, 0, 84, 20)
    m.reserve(0x6AC10, 0x6B000, 0xCD)
    program = 0x3FD10
    action = code()
    at = m.place(action)
    owner = m.attach(program, at)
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
    dot, cross = m.vector(disc), m.vector(arms)
    first = m.pointer(m.pointer(m.symbol(16, 2) + 12) + 4)
    if m.integer(m.pointer(first + 16)) or m.integer(first + 20) != 1:
        raise ValueError("Unexpected placement transform")
    frames = m.stopped(second, 84, depth=4, initial=first)
    frames += m.stopped(second, 85, depth=4)
    sample = clip(frames)
    # Native clip translations add to the placement transform.
    child = bytearray(data[cmd : cmd + 68])
    pack_into("<IIIIH", child, 8, 0, 0, ref(m.place(pack("<hh", 0, 0))), 330, 86)
    pack_into("<5I", child, 48, 0, 0, 0, ref(m.place(b"rrSample\0")), joaat("rrSample"))
    menu = clip(pack("<II", 0, ref(m.place(child))))
    m.extend([dot, cross, sample, menu], 2)
    pack_into("<H", m.data, cmd + 24, 87)
    return bytes(m.data), (at, at + len(action), owner)
