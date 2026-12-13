"""Check the first focused Classic sample against the measured 4K foreground.

Pass an optional lossless 3840 x 2160 screenshot to check the actual pixels.
This calibration uses Classic, Default, 120%, 100% opacity, Outline On,
Normal thickness and 10% gap at the top of the Display list.
"""

import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "build/hud"))
from vector import arms


def foreground(layers):
    # Coordinates relative to the 4K sample center. Each arm consists of
    # two triangles sharing a diagonal. No edge passes through a pixel center.
    mask = bytearray(61 * 61)
    for value, layer in enumerate(layers, 1):
        assert len(layer) == 24
        for start in range(0, 24, 6):
            xs, ys = zip(*layer[start:start + 6])
            for y in range(-30, 31):
                if min(ys) * .18 <= y < max(ys) * .18:
                    for x in range(-30, 31):
                        if min(xs) * .18 <= x < max(xs) * .18:
                            mask[(y + 30) * 61 + x + 30] = value
    assert (mask.count(1), mask.count(2)) == (324, 180)
    assert hashlib.sha256(mask).hexdigest() == (
        "c31bb3f831e1672733abfc8c7fdc88b42dd019d100d37b83f89d273e2b9c84c2"
    )
    return mask


def check_frame(path, mask):
    from PIL import Image

    with Image.open(path) as image:
        assert image.format == "PNG" and image.size == (3840, 2160)
        panel = image.crop((1770, 1410, 2466, 1806)).convert("RGB")
    # The measured neutral fill in this capture is gray after color processing.
    matches = sum(
        panel.getpixel((347 + i % 61 - 30, 197 + i // 61 - 30))
        == ((0, 0, 0) if value == 1 else (146, 146, 146))
        for i, value in enumerate(mask) if value
    )
    assert matches == 504, f"Only {matches}/504 foreground pixels matched"
    assert hashlib.sha256(panel.tobytes()).hexdigest() == (
        "1f68660a5edda47e02bea8ea69da78c62bb7d53ece6961cf6e985fd29f44a48a"
    )
    print("4K preview matches all 504 foreground pixels and the full panel")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) not in (1, 2):
        raise SystemExit("Use python3 tests/first_focus.py [screenshot.png]")
    mask = foreground([list(arms(layer, 0, 1)) for layer in (True, False)])
    print("Classic 4K geometry matches 324 outline pixels and 180 fill pixels")
    if len(sys.argv) == 2:
        check_frame(sys.argv[1], mask)
