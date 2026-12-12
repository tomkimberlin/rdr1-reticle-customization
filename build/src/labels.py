"""Insert the English display labels into the native RSC6 WST hash table."""

import struct
from collections import defaultdict

from menu import LABELS


def joaat(key):
    h = 0
    for c in key.lower().encode("ascii"):
        h = ((h + c) * 1025) & 0xFFFFFFFF
        h ^= h >> 6
    h = h * 9 & 0xFFFFFFFF
    return (h ^ (h >> 11)) * 32769 & 0xFFFFFFFF


def read(buf):
    def u32(p):
        return struct.unpack_from("<I", buf, p)[0]

    def off(ptr):
        if ptr >> 28 != 5 or (ptr & 0xFFFFFFF) >= len(buf):
            raise ValueError("Invalid WST virtual address")
        return ptr & 0xFFFFFFF

    header = off(u32(8))
    slots = off(u32(header + 4))
    count = u32(header)
    if count != 101 or u32(header + 8) != count * 65537:
        raise ValueError("Unsupported WST bucket layout")
    values = {}
    pointers = defaultdict(list)
    busy = [(0, 20), (header, header + 16), (slots, slots + count * 4)]
    for bucket in range(count):
        node = u32(slots + bucket * 4)
        while node:
            n = off(node)
            k, data, node = struct.unpack_from("<III", buf, n)
            d = off(data)
            if k in values or k % count != bucket or u32(d) != k:
                raise ValueError("Invalid WST entry")
            s = off(u32(d + 4))
            end = buf.index(0, s)
            values[k] = bytes(buf[s:end])
            pointers[s].append(d + 4)
            busy.extend(((n, n + 12), (d, d + 8)))
    if len(values) != u32(header + 12):
        raise ValueError("WST count mismatch")
    return values, pointers, busy, header, slots


def patch(original):
    # Recheck the catalog after each insertion. There are several short
    # duplicates, but no contiguous hole large enough for the whole group.
    for key, label in LABELS.items():
        original = insert(original, joaat(key), label.encode("utf-8"))
    return original


def insert(original, key, label):
    buf = bytearray(original)
    old, pointers, busy, header, slots = read(buf)
    if key in old:
        raise ValueError("Reticle label collision")
    # Store our records inside a duplicate UTF-8 string's old space. Redirect
    # each prior reference to the identical sibling first. Exclude aliases,
    # overlapping structure data, page boundaries and the resource header.
    groups = defaultdict(list)
    extents = []
    for p in sorted(pointers):
        end = original.index(0, p) + 1
        groups[original[p:end]].append(p)
        extents.append((p, end))
    required = 20 + len(label) + 1 + 3  # Node, data, NUL, conservative alignment.
    options = sorted(
        (len(value), value, locs)
        for value, locs in groups.items()
        if len(value) >= required + 3 and len(locs) > 1
    )
    for _, value, locs in options:
        for start in locs:
            end = start + len(value)
            if start < 0x3000 or start // 4096 != (end - 1) // 4096:
                continue
            if any(a < end and z > start for a, z in busy):
                continue
            if any(a != start and a < end and z > start for a, z in extents):
                continue
            alternative = next(p for p in locs if p != start)
            break
        else:
            continue
        break
    else:
        raise ValueError("No verified duplicate storage")

    def put(offset, *values):
        struct.pack_into("<" + "I" * len(values), buf, offset, *values)

    def ptr(p):
        return 0x50000000 | p

    for field in pointers[start]:
        put(field, ptr(alternative))
    node = (start + 3) & ~3
    data = node + 12
    string = data + 8
    pos = string + len(label) + 1
    if pos > end:
        raise ValueError("WST allocation exceeded")
    slot = slots + 4 * (key % 101)
    previous = struct.unpack_from("<I", buf, slot)[0]
    put(node, key, ptr(data), previous)
    put(data, key, ptr(string))
    buf[string:pos] = label + b"\0"
    put(slot, ptr(node))
    put(header + 12, len(old) + 1)
    if read(buf)[0] != old | {key: label} or len(buf) != len(original):
        raise ValueError("String verification failed")
    return bytes(buf)
