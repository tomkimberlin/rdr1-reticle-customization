"""Append native PC interface keys while preserving all retail language records."""

import struct

from labels import joaat
from menu import LABELS


def unpack(data):
    def u(p):
        return struct.unpack_from("<I", data, p)[0]

    n = u(0)
    positions = struct.unpack_from("<" + "I" * n, data, 4)
    version, count = struct.unpack_from("<II", data, 4 + 4 * n)
    p = 12 + 4 * n
    keys = []
    for _ in range(count):
        nbytes = u(p)
        key = data[p + 4 : p + 4 + nbytes]
        assert data[p + 4 + nbytes] == 0
        keys.append(key)
        p += 5 + nbytes
    assert p == min(positions)
    bypos = {}
    unique = sorted(set(positions))
    for i, pos in enumerate(unique):
        count = u(pos)
        p = pos + 4
        entries = []
        for _ in range(count):
            size = 24 + u(p + 10) * 2
            entries.append(data[p : p + size])
            p += size
        assert p == (unique[i + 1] if i + 1 < len(unique) else len(data))
        bypos[pos] = entries
    return version, keys, positions, bypos


def patch(data):
    v, keys, positions, langs = unpack(data)
    newkeys = [k.encode("ascii") for k in LABELS]
    assert not set(newkeys) & set(keys)
    out = bytearray(struct.pack("<I", len(positions)) + bytes(4 * len(positions)))
    out += struct.pack("<II", v, len(keys) + len(newkeys))
    ordered = sorted(keys + newkeys, key=bytes.lower)
    assert keys == sorted(keys, key=bytes.lower)
    for k in ordered:
        out += struct.pack("<I", len(k)) + k + b"\0"

    def bucket(entry):
        return int.from_bytes(entry[:4], "little") % 101

    added = []
    for key, title in LABELS.items():
        payload = (title + "\0").encode("utf-16le")
        added.append(
            struct.pack("<I6BI", joaat(key), 1, 0, 0, 0, 0, 0, len(payload) // 2)
            + payload
            + struct.pack("<ffBB", 1, 1, 0, 0)
        )
    newpos = {}
    for offset, entries in langs.items():
        assert entries == sorted(entries, key=bucket)
        assert not {e[:4] for e in added} & {e[:4] for e in entries}
        newpos[offset] = len(out)
        out += struct.pack("<I", len(entries) + len(added))
        for entry in sorted(list(reversed(added)) + entries, key=bucket):
            out += entry
    for i, old in enumerate(positions):
        struct.pack_into("<I", out, 4 + 4 * i, newpos[old])
    _, newnames, newpositions, rebuilt = unpack(bytes(out))
    assert newnames == ordered
    addhash = {e[:4] for e in added}
    for o, p in zip(positions, newpositions):
        assert [e for e in rebuilt[p] if e[:4] not in addhash] == langs[o]
        assert all(e in rebuilt[p] for e in added)
    return bytes(out)
