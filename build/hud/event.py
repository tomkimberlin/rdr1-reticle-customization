"""Attach an additional HUD event. Keep both shipped action lists unchanged."""

import re
import struct

from hud_edit import locate


def event(data):
    first, last, frame = locate(data)
    root = 0x50000000
    ptr = lambda n: struct.pack("<I", root + n)

    def only(pattern, search):
        found = [
            m.start()
            for m in re.finditer(re.escape(pattern), search)
            if m.start() % 4 == 0
        ]
        if len(found) != 1:
            raise ValueError(("unexpected FUI reference count", found))
        return found[0]

    frame_ref = only(ptr(frame - 2), data[:0x70000])
    records = frame_ref - 16
    assert struct.unpack_from("<6I", data, records)[::3] == (1, 2)
    assert (
        data[records + 8 : records + 12]
        == data[records + 20 : records + 24]
        == bytes(4)
    )
    owner = only(ptr(records), data[:0x70000])
    assert struct.unpack_from("<I", data, owner + 4)[0] == 2
    from live import code

    bytecode = code()
    bloblen = 48 + len(bytecode)
    limit = 0x6C000 if frame == 0x28002 else 0x6F000
    pointers = {
        v - root
        for (v,) in struct.iter_unpack("<I", data[:limit])
        if root <= v < root + limit
    }
    start = next(
        (
            i
            for m in re.finditer(b"\xcd{900,}", data[:limit])
            for i in range((m.start() + 15) & ~15, m.end() - bloblen + 1, 16)
            if not any(i <= p < i + bloblen for p in pointers)
        ),
        None,
    )
    if start is None:
        raise ValueError("No unreferenced space")
    out = bytearray(data)
    out[start : start + 24] = data[records : records + 24]
    struct.pack_into("<III", out, start + 24, 2, root + start + 48, 0)
    out[start + 48 : start + bloblen] = bytecode
    struct.pack_into("<II", out, owner, root + start, 3)
    assert out[frame - 2 : frame + 32] == data[frame - 2 : frame + 32]
    return bytes(out), (start, start + bloblen, owner)
