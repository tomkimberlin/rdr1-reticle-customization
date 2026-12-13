"""Compose the built-in reticle only when the stock event paints or a choice changes."""

from struct import pack

from hud_edit import Assembler, long

# An index of zero delegates tint to the game. Frame and swatch are shared
# with the live sample. The C plug-in publishes the index, never an RGB.
PALETTE = (
    ("Default", 0),
    ("Gold", 0xFFCE34),
    ("Lime", 0x9CFB4E),
    ("Cyan", 0x35EFFF),
    ("Pink", 0xFF68DE),
)
STOCK = (100 << 16) | 100


def finish(a):
    names = (
        pack("<H", len(a.pool)) + b"\0".join(s.encode("ascii") for s in a.pool) + b"\0"
    )
    return b"\x01\0" + long(0x88, names) + a.result() + b"\0"


def reticle(a):
    a.push("_global")
    a.emit(0x1C)
    a.push("Reticle")
    a.emit(0x4E)
    a.store(1)


def before_retail():
    # The original action clears refresh before the extension runs. Remember
    # a pending repaint only for the last applied state. The requested
    # state may change and be canceled while the movie is hidden, before
    # its values have ever been decoded. Changes are detected separately.
    a = Assembler(["_global", "Reticle", "refresh", "rrLast", "rrPaint"])
    reticle(a)
    a.push((1,), "refresh")
    a.emit(0x4E, 0x12)
    a.jump("end", True)
    a.push((1,), "rrLast")
    a.emit(0x4E)
    a.push(STOCK)
    a.emit(0x49)
    a.jump("end", True)
    a.push((1,), "rrPaint", 1)
    a.emit(0x4F)
    a.label("end")
    return finish(a)


def code():
    a = Assembler(
        [
            "_global",
            "Reticle",
            "rrState",
            "rrLast",
            "rrPaint",
            "rrSize",
            "rrOpacity",
            "rrStyle",
            "rrColor",
            "rrTintDirty",
            "visibility",
            "valueb",
            "rrFrameDirty",
            "col_white",
            "gotoAndStop",
            "assignColor",
            "rrSizeDirty",
            "rrAlphaDirty",
            "TargetType",
            "this",
            "reticles",
            "retdot",
            "_xscale",
            "_yscale",
            "_alpha",
        ]
    )
    state, cfg, parent, dot = (0,), (1,), (2,), (3,)

    def field(n):
        a.push(cfg, n)
        a.emit(0x4E)

    def setfield(n, v):
        a.push(cfg, n, v)
        a.emit(0x4F)

    def eq(name, n, destination):
        field(name)
        if n == 0 and name.startswith("rr"):
            a.emit(0x12)
        else:
            a.push(n)
            a.emit(0x49)
        a.jump(destination, True)

    reticle(a)
    field("rrState")
    a.store(0)
    a.push(state)
    a.jump("ready", True)
    # FLASH_SET_INT needs an existing movie property. Initialize without
    # writing to the game's symbols, even on an initial refresh tick.
    setfield("rrState", STOCK)
    setfield("rrLast", STOCK)
    setfield("rrPaint", 0)
    a.jump("end")
    a.label("ready")
    field("rrPaint")
    a.jump("paint", True)
    eq("rrLast", state, "end")
    a.label("paint")
    field("visibility")
    a.emit(0x12)
    a.jump("end", True)
    for target in (0, 1, 2, 3):
        eq("TargetType", target, "known")
    a.jump("end")
    a.label("known")
    a.push("this")
    a.emit(0x1C)
    a.push("reticles")
    a.emit(0x4E)
    a.store(2)
    a.push(parent, "retdot")
    a.emit(0x4E)
    a.store(3)
    a.push(dot)
    a.emit(0x12)
    a.jump("end", True)
    setfield("rrPaint", 0)
    eq("rrLast", state, "style")
    # Decode the same positive integer as settings.h with operations used
    # by the stock movie. No bitwise operations or multi-field publication.
    setfield("rrLast", state)
    for name, divisor in (("rrSize", 65536), ("rrStyle", 640), ("rrColor", 128)):
        a.push(cfg, name, state, divisor)
        a.emit(0x0D, 0x18, 0x4F)
        a.push(state)
        field(name)
        a.push(divisor)
        a.emit(0x0C, 0x0B)
        a.store(0)
    setfield("rrOpacity", state)
    a.label("style")
    eq("TargetType", 2, "protected")
    eq("rrStyle", 0, "dot")
    setfield("rrFrameDirty", 1)
    field("rrStyle")
    a.push(2)
    a.emit(0x47)
    a.jump("select")
    a.label("dot")
    eq("rrFrameDirty", 0, "color")
    setfield("rrFrameDirty", 0)
    a.push(1)
    a.label("select")
    a.push(1, dot, "gotoAndStop")
    a.emit(0x52, 0x17)
    a.label("color")
    # Never recolor the protected or hostile feedback or secondary symbol.
    eq("TargetType", 3, "size")
    field("valueb")
    a.jump("clearTint", True)
    eq("rrColor", 0, "clearTint")
    setfield("rrTintDirty", 1)
    for i, (name, _) in enumerate(PALETTE[1:-1], 1):
        eq("rrColor", i, name)
    for name, rgb in reversed(PALETTE[1:]):
        a.label(name)
        a.push(rgb)
        a.jump("tint")
    a.label("clearTint")
    eq("rrTintDirty", 0, "size")
    setfield("rrTintDirty", 0)
    a.push("_global")
    a.emit(0x1C)
    a.push("col_white")
    a.emit(0x4E)
    a.label("tint")
    a.push(parent, 2, "_global")
    a.emit(0x1C)
    a.push("assignColor")
    a.emit(0x52, 0x17)

    def scale(reset):
        for axis in ("_xscale", "_yscale"):
            a.push(dot, axis)
            if reset:
                a.push(100)
            else:
                field("rrSize")
            a.emit(0x4F)
        setfield("rrSizeDirty", int(not reset))

    a.label("size")
    eq("rrSize", 100, "size100")
    scale(False)
    a.jump("opacity")
    a.label("size100")
    eq("rrSizeDirty", 0, "opacity")
    scale(True)
    a.label("opacity")
    eq("rrOpacity", 100, "opacity100")
    setfield("rrAlphaDirty", 1)
    a.jump("writeAlpha")
    a.label("opacity100")
    eq("rrAlphaDirty", 0, "end")
    setfield("rrAlphaDirty", 0)
    a.label("writeAlpha")
    a.push(dot, "_alpha")
    field("rrOpacity")
    eq("TargetType", 0, "quiet")
    a.jump("apply")
    a.label("quiet")
    a.push(4)
    a.emit(0x0D)
    a.label("apply")
    a.emit(0x4F)
    a.jump("end")
    a.label("protected")
    # The stock event has just selected the protected symbol and its
    # color and alpha. Only our scale could have survived that repaint.
    eq("rrSizeDirty", 0, "end")
    scale(True)
    a.label("end")
    return finish(a)
