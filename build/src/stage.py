"""Pinned native menu inputs and the exact-length compression primitive."""

import hashlib
import struct

import zstandard as zstd


def digest(data):
    return hashlib.sha256(data).hexdigest()


def exact_frame(decoded, budget):
    """One standard Zstd frame with unchanged packed and unpacked lengths."""
    # The two PC list movies compress better at level 18. Leave the
    # menu XML and all other resources on their original compressor.
    level = 18 if len(decoded) == 610304 and budget in (68459, 71869) else 19
    codec = zstd.ZstdCompressor(level=level, write_checksum=False, write_content_size=True)

    source = memoryview(decoded)

    def blocks(n):
        frame = bytearray(codec.compress(source[: len(source) - n]))
        pos = zstd.frame_header_size(frame)
        start = pos
        while True:
            tag = int.from_bytes(frame[pos : pos + 3], "little")
            if tag & 1:
                frame[pos] &= 254
                break
            pos += 3 + (1 if (tag >> 1) & 3 == 1 else tag >> 3)
        return frame[start:]

    header = b"\x28\xb5\x2f\xfd\xa0" + struct.pack("<I", len(decoded))
    # Use the unused space for a final raw block. A handful of standard empty
    # blocks can reconcile the remaining alignment with the exact retail size.
    n = 0
    for _ in range(9):
        trial, body = n, blocks(n)
        missing = budget - (len(header) + len(body) + 3 + n)
        if missing < 0 and n == 0:
            raise ValueError("Compressed member exceeds stock budget")
        if -16 <= missing <= 96:
            break
        n = max(0, min(131072, len(decoded) - 256, n + int(missing * 0.86)))
    last_body = body
    for end in sorted(
        range(max(0, n - 300), min(131072, len(decoded) - 256, n + 600) + 1),
        key=lambda k: abs(k - n),
    ):
        body = last_body if end == trial else blocks(end)
        free = budget - (len(header) + len(body) + 3 + end)
        if free < 0 or free % 3:
            continue
        result = (
            header
            + body
            + b"\0\0\0" * (free // 3)
            + (8 * end + 1).to_bytes(3, "little")
            + (decoded[-end:] if end else b"")
        )
        verify = zstd.ZstdDecompressor().decompressobj()
        if (
            verify.decompress(result) != decoded
            or not verify.eof
            or verify.unused_data
            or len(result) != budget
        ):
            raise ValueError("Single-frame validation failed")
        return result
    raise ValueError("No exact-size packing found")
