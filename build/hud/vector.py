"""Build small vector symbols in verified, unreferenced FUI space.

Inputs are the four pinned, owner-local movies. Preserve their resource
original virtual offsets, action programs and all texture bytes.
"""

import math
import re
import struct
from struct import pack, pack_into, unpack_from

BASE = 0x50000000


def ref(offset):
    return BASE + offset


def arms(outline, thickness, gap=2):
    # One unit is a twentieth of a stage pixel. At 4K / 150% the old
    # eight-unit margin rasterized to two pixels at each end but only
    # one along the sides. Align the two fills to the same sample grid.
    # Both layers translate together. Keep the four outlined arms apart.
    a, b = (36.25, 137) if outline else (46.25, 127)
    # Normal is already one pixel at 1080p / 100%. Grow symmetrically
    # from that minimum. Heavy needs extra clearance between adjacent
    # arm outlines. Keep the outer ends fixed at every width.
    if thickness == 2:
        a = 47.375 if outline else 57.125
    elif thickness == 3:
        # Snap both caps to the narrower stroke's sample grid.
        a, b = (39, 134.5) if outline else (48.5, 124.75)
    w = ((9.625, 19.375), (20.625, 30.375), (34, 43.625), (4.875, 14.5))[thickness][outline]
    shift = (gap - 2) * ((8, 2.5, 1.5, 10)[thickness] if gap < 2 else 10)
    a += shift
    b += shift
    for x, y, r, s in ((a, -w, b, w), (-b, -w, -a, w), (-w, a, w, b), (-w, -b, w, -a)):
        yield from ((x, y), (r, y), (x, s), (r, y), (x, s), (r, s))


def disc(outline):
    # The outlined gameplay dot always uses the original texture.
    r, d = (42, 30) if outline else (30, 21)
    ring = [(r, 0), (d, d), (0, r), (-d, d), (-r, 0), (-d, -d), (0, -r), (d, -d)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        yield from ((0, 0), a, b)


def mesh(shape, outlined, gap=2):
    result = bytearray()
    limit = 0
    for i, layer in enumerate((True, False) if outlined else (False,)):
        points = list(disc(layer) if shape == 0 else arms(layer, shape - 1, gap))
        limit = max(limit, max(abs(v) for xy in points for v in xy))
        result += pack("<4I", 5, 0, 4, 2) if i else pack("<4I", 4, 1, 4, 0)
        result += pack("<II", 7, len(points))
        for xy in points:
            result += pack("<ff", *xy)
    return result + bytes(4), math.ceil(limit)


# Add a single 16 KiB virtual region before the unchanged physical textures.
# Never split an object across a 4 KiB boundary.
EXTRA = 0x18000
LIST_EXTRA = 0x1C000
VARIANTS = 2 + 11 * 8


class Movie:
    def __init__(self, data, end, count, shapes, extra=EXTRA):
        self.data = bytearray(data)
        self.root = self.pointer(44)
        self.directory = self.pointer(self.root + 24)
        self.count = self.word(self.root + 50)
        self.shapes = self.word(self.root + 52)
        if (self.count, self.shapes) != (count, shapes):
            raise ValueError("Unexpected FUI dictionary")
        self.limit = end
        self.references = {
            v - BASE
            for (v,) in struct.iter_unpack("<I", data[:end])
            if BASE <= v < BASE + end
        }
        self.blocks = []
        self.data[end:end] = bytes(extra)
        for start in range(end, end + extra, 4096):
            self.reserve(start, start + 4096, 0)

    def reserve(self, start, end, fill):
        if (
            start >> 12 != (end - 1) >> 12
            or self.data[start:end] != bytes([fill]) * (end - start)
            or any(start <= p < end for p in self.references)
        ):
            raise ValueError("Occupied movie storage")
        self.blocks.append([start, end])

    def place(self, payload):
        for block in self.blocks:
            p = (block[0] + 15) & ~15
            if p + len(payload) <= block[1]:
                self.data[p : p + len(payload)] = payload
                block[0] = p + len(payload)
                return p
        raise ValueError(("Movie storage exhausted", self.blocks, len(payload)))

    def word(self, o):
        return unpack_from("<H", self.data, o)[0]

    def integer(self, o):
        return unpack_from("<I", self.data, o)[0]

    def pointer(self, o):
        p = self.integer(o) - BASE
        if not 0 < p < len(self.data):
            raise ValueError("Expected a virtual pointer")
        return p

    def only(self, target):
        refs = [
            m.start()
            for m in re.finditer(
                re.escape(pack("<I", ref(target))), self.data[: self.limit]
            )
            if not m.start() % 4
        ]
        if len(refs) != 1:
            raise ValueError("Ambiguous event owner")
        return refs[0]

    def symbol(self, index, kind):
        p = self.pointer(self.directory + index * 4)
        if index >= self.count or self.data[p + 8] != kind:
            raise ValueError("Unexpected character type")
        return p

    def variants(self, menu=False):
        return [self.vector(i) for i in range(0 if menu else 1, VARIANTS)]

    def vector(self, index):
        outlined = index % 2 == 0
        gap, width = divmod(index // 2 - 1, 4)
        geometry, r = mesh(0 if index < 2 else width + 1, outlined, gap)
        colors = (0xFF000000, 0xFFFFFFFF) if outlined else (0xFFFFFFFF,)
        return self.shape(colors, geometry, (-r, -r, r, r))

    def shape(self, colors, geometry, bounds):
        template = self.symbol(6 if self.count == 84 else 511, 1)
        shape = self.data[template : template + 48]
        fills = b"".join(
            pack("<II6fII", 0, rgb, 1, 0, 0, 1, 0, 0, 0, 0)
            for rgb in colors
        )
        pack_into(
            "<5I4i",
            shape,
            12,
            ref(self.place(fills)),
            ref(self.place(b"\xcd" * 16)),
            ref(self.place(geometry)),
            len(geometry) // 4,
            len(colors),
            *bounds,
        )
        return self.place(shape)

    def extend(self, symbols, vectors):
        new = b"".join(pack("<I", ref(p)) for p in symbols)
        end = self.directory + 4 * self.count
        directory = self.place(self.data[self.directory : end] + new)
        pack_into("<I", self.data, self.root + 24, ref(directory))
        pack_into(
            "<HH",
            self.data,
            self.root + 50,
            self.count + len(symbols),
            self.shapes + vectors,
        )

    def attach(self, frame, address, before=None):
        records = self.only(frame) - 16
        owner = self.only(records)
        a, _, b, c, _, d = unpack_from("<6I", self.data, records)
        if (a, b, c, d, self.integer(owner + 4)) != (1, 0, 2, 0, 2):
            raise ValueError("Changed stock event sequence")
        actions = self.data[records : records + 24]
        if before is not None:
            actions[12:12] = pack("<III", 2, ref(before), 0)
        actions += pack("<III", 2, ref(address), 0)
        table = self.place(actions)
        pack_into("<II", self.data, owner, ref(table), len(actions) // 12)
        return owner

    def stopped(self, source, index, depth=1, initial=None):
        # Copy a one-placement frame and its native stop command. The copied
        # list owns both links. Only the immutable stop action is shared.
        end = self.pointer(source + 12)
        if (
            self.data[source + 4]
            or self.integer(source + 8)
            or self.integer(source + 20) != depth
            or self.data[end + 4] != 3
            or self.integer(end + 12)
            or self.integer(self.pointer(end + 16)) != 0x00070001
        ):
            raise ValueError("Unsupported timeline")
        template = source if initial is None else initial
        cmd = self.place(self.data[template : template + 48])
        stop = self.place(self.data[end : end + 20])
        pack_into("<I", self.data, cmd + 12, ref(stop))
        pack_into("<IH", self.data, cmd + 20, 1, index)
        pack_into("<I", self.data, stop + 8, ref(cmd))
        return pack("<II", 0, ref(cmd))
