"""Extend only the built-in dot's timeline. Preserve stock events and frames."""

from struct import pack_into

from hud_edit import locate
from live import before_retail, code
from vector import Movie, arms, ref


def event(data):
    _, _, frame = locate(data)
    if frame == 0x28002 and len(data) == 0x86C000:
        m = Movie(data, 0x6B5B0, 0x6C000, 0xCD, 513, 357)
    elif len(data) == 0x870000:
        m = Movie(data, 0x6F000, 0x70000, 0, 513, 357)
    else:
        raise ValueError("Unsupported HUD layout")
    clip = m.symbol(186, 2)
    source = m.pointer(clip + 12)
    if m.word(clip + 16) != 2 or [
        m.word(m.pointer(source + i) + 24) for i in (4, 12)
    ] != [183, 185]:
        raise ValueError("Reticle frames changed")
    action = code()
    at = m.place(action)
    owner = m.attach(frame - 2, at, m.place(before_retail()))
    cross = m.vector(arms)
    frames = data[source : source + 16] + m.stopped(m.pointer(source + 12), m.count)
    pack_into("<IH", m.data, clip + 12, ref(m.place(frames)), 3)
    m.extend([cross], 1)
    return bytes(m.data), (at, at + len(action), owner)
