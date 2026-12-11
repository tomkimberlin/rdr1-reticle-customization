"""FUI frame event for the built-in dot. No geometry or alpha writes at cold stock."""

import struct

from hud_edit import Assembler, long


def code():
    pool = [
        "_global",
        "Reticle",
        "rrMode",
        "rrSize",
        "rrOpacity",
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
    a = Assembler(pool)

    def base():
        a.push("_global")
        a.emit(0x1C)
        a.push("Reticle")
        a.emit(0x4E)

    def field(n):
        base()
        a.push(n)
        a.emit(0x4E)

    def setfield(n, v):
        base()
        a.push(n, v)
        a.emit(0x4F)

    def dot():
        a.push("this")
        a.emit(0x1C)
        a.push("reticles")
        a.emit(0x4E)
        a.push("retdot")
        a.emit(0x4E)

    def put(n, emit):
        dot()
        a.push(n)
        emit()
        a.emit(0x4F)

    def eq(name, n, destination):
        field(name)
        a.push(n)
        a.emit(0x49)
        a.jump(destination, True)

    eq("rrMode", 17391, "active")
    eq("rrMode", 17390, "end")
    eq("rrMode", 17392, "reset")
    # The engine exposes previously created numeric properties to FLASH_SET_INT.
    for k, v in [
        ("rrSize", 100),
        ("rrOpacity", 100),
        ("rrSizeDirty", 0),
        ("rrAlphaDirty", 0),
        ("rrMode", 17390),
    ]:
        setfield(k, v)
    a.jump("end")
    a.label("active")
    eq("TargetType", 2, "special")
    for target in (0, 1, 3):
        eq("TargetType", target, "size")
    a.jump("end")
    a.label("size")
    eq("rrSize", 100, "size100")
    for axis in ("_xscale", "_yscale"):
        put(axis, lambda: field("rrSize"))
    setfield("rrSizeDirty", 1)
    a.jump("opacity")
    a.label("size100")
    eq("rrSizeDirty", 0, "opacity")
    for axis in ("_xscale", "_yscale"):
        put(axis, lambda: a.push(100))
    setfield("rrSizeDirty", 0)
    a.label("opacity")
    eq("rrOpacity", 100, "opacity100")
    a.jump("writeAlpha")
    a.label("opacity100")
    eq("rrAlphaDirty", 0, "end")
    a.label("writeAlpha")
    eq("TargetType", 0, "quiet")
    put("_alpha", lambda: field("rrOpacity"))
    a.jump("alphaDone")
    a.label("quiet")

    def quarter():
        field("rrOpacity")
        a.push(4)
        a.emit(0x0D)

    put("_alpha", quarter)
    a.label("alphaDone")
    eq("rrOpacity", 100, "clearAlpha")
    setfield("rrAlphaDirty", 1)
    a.jump("end")
    a.label("clearAlpha")
    setfield("rrAlphaDirty", 0)
    a.jump("end")
    a.label("special")
    eq("rrSizeDirty", 0, "specialAlpha")
    for axis in ("_xscale", "_yscale"):
        put(axis, lambda: a.push(100))
    setfield("rrSizeDirty", 0)
    a.label("specialAlpha")
    eq("rrAlphaDirty", 0, "end")
    put("_alpha", lambda: a.push(100))
    setfield("rrAlphaDirty", 0)
    a.jump("end")
    a.label("reset")
    eq("rrSizeDirty", 0, "resetAlpha")
    for axis in ("_xscale", "_yscale"):
        put(axis, lambda: a.push(100))
    setfield("rrSizeDirty", 0)
    a.label("resetAlpha")
    eq("rrAlphaDirty", 0, "complete")
    eq("TargetType", 0, "resetQuiet")
    for target in (1, 2, 3):
        eq("TargetType", target, "resetFull")
    a.jump("end")
    a.label("resetQuiet")
    put("_alpha", lambda: a.push(25))
    a.jump("clear")
    a.label("resetFull")
    put("_alpha", lambda: a.push(100))
    a.label("clear")
    setfield("rrAlphaDirty", 0)
    a.label("complete")
    setfield("rrMode", 17390)
    a.label("end")
    a.emit(0)
    return (
        b"\x01\0"
        + long(
            0x88,
            struct.pack("<H", len(pool)) + b"\0".join(s.encode() for s in pool) + b"\0",
        )
        + a.result()
    )
