"""Paired transaction benchmarks on synthetic regular files. Never pass a Steam path.

python3 -IB tests/bench_install.py BASELINE_TREE CANDIDATE_TREE 3 > results.jsonl
POSIX host. Both installer modules use the host filesystem adapter. No live game,
external editor, downloads, archive build or platform process scans in this timing.
"""
import collections
import hashlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

# Byte lengths from the verified release stage, plus a synthetic host executable.
LENGTHS = [21523696, 99702752, 207938240, 1081, 1688064, 26112, 231936]
TARGETS = ["game/content.rpf", "game/strings_d11generic.rpf", "game/flash.rpf",
           "RedHook.ini", "RedHook.dll", "ReticleSettings.red", "winmm.dll"]


def fixture(root):
    apps = root / "steamapps"
    game = apps / "common/Red Dead Redemption"
    stage = apps / ".rdr-build-12345678/stage"

    def put(path, size, index):
        path.parent.mkdir(parents=True, exist_ok=True)
        chunk = hashlib.shake_256(bytes([index])).digest(min(size, 262144))
        h = hashlib.sha256()
        with path.open("xb") as f:
            while size:
                data = chunk[:size]
                h.update(data)
                f.write(data)
                size -= len(data)
        return h.hexdigest()

    exe = put(game / "RDR.exe", 32 << 20, 30)
    (apps / "appmanifest_2668510.acf").write_text(
        '"appid" "2668510"\n"buildid" "16471194"\n"StateFlags" "4"\n'
        '"installdir" "Red Dead Redemption"\n')
    stock, mod = {}, {}
    for i, (key, size) in enumerate(zip(TARGETS, LENGTHS)):
        mod[key] = put(stage / key, size, i)
        old = size - (212992 if i == 2 else 0)
        stock[key] = put(game / key, old, 10+i) if i < 3 else None
    return exe, stock, mod


def worker(path, root, action):
    sys.path.insert(0, path)
    import installer as m
    m.EXE, m.STOCK, m.NATIVE = json.load(sys.stdin)
    apps = root / "steamapps"
    stage = apps / ".rdr-build-12345678/stage"
    game = apps / "common" / m.TITLE
    counts = collections.Counter()
    original = Path.open

    class Meter:
        def __init__(self, stream):
            self.stream = stream

        def __getattr__(self, name):
            return getattr(self.stream, name)

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            self.stream.close()

        def read(self, *args):
            data = self.stream.read(*args)
            counts["read"] += len(data)
            return data

        def readinto(self, buffer):
            n = self.stream.readinto(buffer)
            counts["read"] += n
            return n

        def write(self, data):
            n = self.stream.write(data)
            counts["written"] += n
            return n

    def measured(p, mode="r", *args, **kwargs):
        stream = original(p, mode, *args, **kwargs)
        return Meter(stream) if "b" in mode else stream

    with patch.object(m, "idle", lambda: None), patch.object(Path, "open", measured):
        start = time.perf_counter()
        cpu = time.process_time()
        if action in ("fresh", "reinstall"):
            result = m.operate("install", apps, stage)
        elif action == "repeat":
            # Both launchers return from status when already installed.
            result = m.operate("status", apps)
        else:
            result = m.operate("uninstall", apps)
        seconds = time.perf_counter() - start
        cpu = time.process_time() - cpu
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    assert result.startswith("stock" if action == "remove" else "native preview")
    assert m.snapshot(game) == (m.STOCK if action == "remove" else m.NATIVE)
    state = apps / m.STATE
    saved = sum(p.stat().st_size for p in state.rglob("*") if p.is_file())
    print(json.dumps(dict(action=action, wall=seconds, cpu=cpu,
                          rss=rss if sys.platform=="darwin" else rss*1024,
                          backups=saved, read=counts["read"], written=counts["written"])))


def bench(trees, pairs):
    for index in range(pairs):
        for variant in ("proton", "windows"):
            results = {}
            for side in ([0, 1] if index % 2 == 0 else [1, 0]):
                path = trees[side].resolve()
                if variant == "windows":
                    path /= "windows"
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp).resolve()
                    data = json.dumps(fixture(root))
                    for action in ("fresh", "repeat", "remove", "reinstall"):
                        row = json.loads(subprocess.check_output(
                            [sys.executable, "-IB", __file__, "--worker", path, root, action],
                            input=data, text=True))
                        row.update(pair=index, installer=variant, side=side)
                        print(json.dumps(row), flush=True)
                        results[side, action] = row
            for action in ("fresh", "repeat", "remove", "reinstall"):
                before, after = results[0, action], results[1, action]
                assert before["written"] == after["written"], action
                assert before["backups"] == after["backups"], action
                assert after["read"] <= before["read"], action


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(sys.argv[2], Path(sys.argv[3]), sys.argv[4])
    else:
        bench([Path(s) for s in sys.argv[1:3]], int(sys.argv[3]))
