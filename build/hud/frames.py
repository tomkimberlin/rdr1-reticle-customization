"""Rebuild a standard Zstandard frame into the required packed length."""


def padded_hud(codec, decoded, budget):
    # Preserve a single standard frame at a fixed packed length across libzstd versions.
    run = len(decoded) - len(decoded.rstrip(b"\xcd"))
    prefix = memoryview(decoded)[:-run]
    frame = bytearray(codec.compress(prefix))
    desc = frame[4]
    assert not desc & 4 and not desc & 3
    first = 5 + int(not desc & 32) + (int(bool(desc & 32)), 2, 4, 8)[desc >> 6]
    off = first
    while True:
        tag = int.from_bytes(frame[off : off + 3], "little")
        if tag & 1:
            break
        off += 3 + (1 if (tag >> 1) & 3 == 1 else tag >> 3)
    frame[off] &= 254
    # Reuse the compressed blocks, with the stock 4 MiB window and unknown size.
    frame = b"\x28\xb5\x2f\xfd\x00\x60" + bytes(frame[first:])
    count = budget - len(frame) - 7
    if not (0 <= count <= 131072 and 0 < run - count <= 131072):
        raise ValueError("Unsupported compressor output length")
    raw = (count * 8).to_bytes(3, "little") + b"\xcd" * count
    rle = ((run - count) * 8 + 3).to_bytes(3, "little") + b"\xcd"
    return frame + raw + rle
