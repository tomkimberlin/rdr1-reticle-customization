"""Pinned native menu inputs and the exact-length compression primitive."""

import hashlib
import struct

import labels
import menu
import zstandard as zstd

TARGETS = {
    "content.rpf": (
        "6a01b88d2b1eb1dc589ccf9676b3e3a90e9799315cfe69a9b001dfc6fea8432b",
        [("content/ui/pausemenu/options.sc.xml", 205384, 6252, 0, menu.patch)],
    ),
    "strings_d11generic.rpf": (
        "a79e4daf5a84e0da61816180f36e1329ddebdd209a6e5aeddf304cb39eb62815",
        [
            ("strings/global-en.wst", 27774976, 246941, 12, labels.patch),
            ("strings/interface-en.wst", 51449856, 55507, 12, labels.patch),
        ],
    ),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def exact_frame(decoded, budget):
    """One standard Zstd frame with unchanged packed and unpacked lengths."""
    codec = zstd.ZstdCompressor(level=19, write_checksum=False, write_content_size=True)

    def blocks(n):
        frame = bytearray(codec.compress(decoded[: len(decoded) - n] if n else decoded))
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
        body = blocks(n)
        missing = budget - (len(header) + len(body) + 3 + n)
        if missing < 0 and n == 0:
            raise ValueError("Compressed member exceeds stock budget")
        if -16 <= missing <= 96:
            break
        n = max(0, min(131072, len(decoded) - 256, n + int(missing * 0.86)))
    for end in sorted(
        range(max(0, n - 300), min(131072, len(decoded) - 256, n + 600) + 1),
        key=lambda k: abs(k - n),
    ):
        body = blocks(end)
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
