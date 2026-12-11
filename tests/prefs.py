"""Exercise the production parser and writer via the POSIX filesystem adapter."""

import os
import subprocess
import tempfile
from pathlib import Path

base = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    exe = root / "settings"
    p = root / "settings.ini"
    subprocess.run(
        [
            "clang",
            "-std=c17",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-fsanitize=address,undefined",
            str(base / "tests/prefs.c"),
            "-o",
            str(exe),
        ],
        check=True,
    )

    def run(action, x, y, fault=None, code=0):
        env = {k: v for k, v in os.environ.items() if not k.startswith("RETICLE_TEST_")}
        if fault:
            env["RETICLE_TEST_" + fault] = "1"
        r = subprocess.run([str(exe), action, str(x), str(y)], cwd=root, env=env)
        if r.returncode != code:
            raise AssertionError((action, x, y, fault, r.returncode))

    run("read", 100, 100)
    for sep in (b"\n", b"\r\n"):
        for end in (b"", sep):
            p.write_bytes(sep.join([b"[Reticle]", b"Size=150", b"Opacity=100"]) + end)
            run("read", 150, 100)
    for size, op in [(50, 0), (250, 100), (180, 55), (100, 100), (150, 100)]:
        run("save", size, op)
        run("read", size, op)
    good = p.read_bytes()
    for fault in ["FAIL_RENAME", "FAIL_FLUSH", "SHORT"]:
        run("save", 210, 35, fault, 1)
        run("read", 150, 100)
        assert p.read_bytes() == good and not list(root.glob("settings.tmp*"))
    neighbor = root / "untouched"
    neighbor.write_bytes(b"preserve me")
    for i in range(9):
        (root / f"settings.tmp{i}").symlink_to(neighbor)
    run("save", 160, 75)
    run("read", 160, 75)
    assert neighbor.read_bytes() == b"preserve me" and not p.is_symlink()
    (root / "settings.tmp9").write_text("another writer")
    run("save", 240, 5, code=1)
    run("read", 160, 75)
    assert (root / "settings.tmp9").read_text() == "another writer"
    bad = [
        b"[Reticle]Size=150Opacity=75",
        b"\0",
        good[:-1] + b"junk",
        good + b"\0",
        good * 2,
        b"9" * 256,
    ]
    for a, b in [
        ("4294967446", "4294967371"),
        ("150", "4294967371"),
        ("149", "35"),
        ("260", "20"),
        ("50", "101"),
        ("180", "-5"),
        ("220", "39"),
        ("1" * 60, "50"),
        ("", "0"),
        ("0500", "40"),
        ("-100", "20"),
    ]:
        bad.append(f"[Reticle]\nSize={a}\nOpacity={b}\n".encode())
    for data in bad:
        p.write_bytes(data)
        run("read", 100, 100)
    print(
        "PASS settings in separate processes, LF/CRLF migration, endpoints, reset,",
        len(bad),
        "invalid inputs, 3 I/O faults, occupied scratch slots, stale links",
    )
