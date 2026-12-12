"""Locate the unchanged stock styling block and assemble the separate dot event."""

import re
import struct

from avmread import listing


def long(op, data):
    return bytes([op]) + struct.pack("<H", len(data)) + data


class Assembler:
    def __init__(self, pool):
        self.pool = pool
        self.buf = bytearray()
        self.labels = {}
        self.jumps = []

    def emit(self, *ops):
        self.buf.extend(ops)

    def push(self, *values):
        args = bytearray()
        for v in values:
            if isinstance(v, tuple):
                args.extend((4, v[0]))
            elif isinstance(v, float):
                # PC FUI only uses word-swapped doubles for decimal operands.
                words = struct.pack("<d", v)
                args.extend(b"\x06" + words[4:] + words[:4])
            elif isinstance(v, int):
                args.extend(b"\x07" + struct.pack("<i", v))
            elif v in self.pool:
                i = self.pool.index(v)
                args.extend(
                    bytes((8, i)) if i < 256 else b"\x09" + struct.pack("<H", i)
                )
            else:
                args.extend(b"\x00" + v.encode("ascii") + b"\x00")
        self.buf.extend(long(0x96, args))

    def label(self, key):
        self.labels[key] = len(self.buf)

    def jump(self, to, conditional=False):
        self.buf.extend(long(0x9D if conditional else 0x99, b"\0\0"))
        self.jumps.append((len(self.buf), to))

    def store(self, reg):
        self.buf.extend(long(0x87, bytes([reg])))
        self.emit(0x17)

    def result(self):
        for end, tag in self.jumps:
            struct.pack_into("<h", self.buf, end - 2, self.labels[tag] - end)
        return bytes(self.buf)


def locate(data):
    candidates = []
    for match in re.finditer(b"\x01\x00\x88", data):
        p = match.start() + 2
        length = int.from_bytes(data[p + 1 : p + 3], "little")
        strings = data[p + 5 : p + 3 + length]
        if all(
            key + b"\0" in strings
            for key in (
                b"retdot",
                b"TargetType",
                b"assignColor",
                b"col_blue",
                b"col_red",
                b"col_white",
            )
        ):
            candidates.append(p)
    if len(candidates) != 1:
        raise ValueError("Unsupported HUD action pool")
    (p,) = candidates
    rows = list(listing(data, p))
    _pool = rows[0][3][2:-1].decode("latin1").split("\0")
    candidates = [
        i
        for i, (o, op, args, v, e) in enumerate(rows)
        if args == ["TargetType"]
        and rows[i + 2][2] == [3]
        and rows[i - 2][2] == ["Reticle"]
    ]
    assert len(candidates) == 1
    first = candidates[0] - 4
    assert rows[first][2] == ["_global"]
    start = rows[first][0]
    last = next(
        i
        for i in range(first, len(rows))
        if rows[i][2] == ["_alpha", 25] and rows[i - 2][2] == ["retdot"]
    )
    assert rows[last + 1][1] == 0x4F
    end = rows[last + 1][4]
    section = rows[first : last + 2]
    assert [a for o, op, a, v, e in section if a and a[0] == "_alpha"] == [
        ["_alpha", 100]
    ] * 3 + [["_alpha", 25]]
    assert [
        a
        for o, op, a, v, e in section
        if a in (["col_blue"], ["col_red"], ["col_white"])
    ] == [["col_red"], ["col_blue"], ["col_white"], ["col_white"]]
    assert [
        a for o, op, a, v, e in section if a in ([1, 1, "this"], [2, 1, "this"])
    ] == [[1, 1, "this"], [2, 1, "this"], [1, 1, "this"], [1, 1, "this"]]
    for o, op, a, v, e in rows:
        if op in (0x99, 0x9D) and not start <= o < end:
            dest = e + struct.unpack("<h", v)[0]
            assert not start < dest < end
    return start, end, p
