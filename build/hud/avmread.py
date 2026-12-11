import struct


def actions(data, pos):
    while True:
        start = pos
        op = data[pos]
        pos += 1
        v = b""
        if op >= 128:
            size = struct.unpack_from("<H", data, pos)[0]
            pos += 2
            v = data[pos : pos + size]
            pos += size
        yield start, op, v, pos
        if not op:
            return


def pushed(v, pool):
    vals = []
    i = 0
    while i < len(v):
        t = v[i]
        i += 1
        if t == 8:
            vals.append(pool[v[i]])
            i += 1
        elif t == 9:
            vals.append(pool[int.from_bytes(v[i : i + 2], "little")])
            i += 2
        elif t == 7:
            vals.append(int.from_bytes(v[i : i + 4], "little", signed=True))
            i += 4
        elif t == 1:
            vals.append(struct.unpack_from("<f", v, i)[0])
            i += 4
        elif t == 6:
            vals.append(struct.unpack("<d", v[i + 4 : i + 8] + v[i : i + 4])[0])
            i += 8
        elif t == 5:
            vals.append(bool(v[i]))
            i += 1
        elif t in (2, 3):
            vals.append(None)
        elif t == 0:
            end = v.index(0, i)
            vals.append(v[i:end].decode())
            i = end + 1
        elif t == 4:
            vals.append("reg" + str(v[i]))
            i += 1
        else:
            raise RuntimeError(t)
    return vals


def listing(data, offset):
    pool = None
    for off, op, v, end in actions(data, offset):
        if op == 0x88:
            pool = v[2:-1].decode("latin1").split("\0")
        yield off, op, pushed(v, pool) if op == 0x96 else [], v, end
