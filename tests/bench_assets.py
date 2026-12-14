"""Pair two trusted trees on synthetic asset processing. Needs zstandard 0.26.0.

python3 -IB tests/bench_assets.py BASELINE_TREE CANDIDATE_TREE 5 > assets.jsonl
No game, editor, downloads or private inputs. Extract only the production loops
that can be measured independently without invoking platform or archive readers.
"""
import ast
import hashlib
import io
import json
import os
from pathlib import Path
import random
import resource
import subprocess
import sys
import tempfile
import textwrap
import time
from types import SimpleNamespace
import zipfile


def snippet(path, start, end, args, tail=""):
    text = path.read_text()
    i = text.index(start)
    body = textwrap.dedent(text[text.rindex("\n", 0, i)+1:text.index(end, i)])
    ns = {}
    exec("def test(" + args + "):\n" + textwrap.indent(body + tail, "    "), ns)
    return ns["test"]


def preflight(root, tmp):
    path = root / "windows/windows.py"
    ns = dict(zipfile=zipfile, hashlib=hashlib, LIMIT=16 << 20)
    ns.update(os=os, io=io)

    def need(ok, msg):
        if not ok:
            raise ValueError(msg)

    ns["core"] = SimpleNamespace(need=need, check_links=lambda _: None)
    tree = ast.parse(path.read_text())
    tree.body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and
                 n.name in {"verified", "download_path", "local", "check_download"}]
    exec(compile(tree, str(path), "exec"), ns)
    z = tmp / "editor.zip"
    with zipfile.ZipFile(z, "w") as f, f.open("test", "w") as stream:
        for _ in range(219):
            stream.write(b"X"*65536)
    with z.open("rb") as f:
        h = hashlib.file_digest(f, "sha256").hexdigest()

    def check(pin):
        if "check_download" in ns:
            ns["check_download"](tmp, pin)
        else:
            with ns["local"](tmp, pin):
                pass

    def verify():
        pin = (z.name, h)
        with ns["local"](tmp, pin) as package:
            assert package.namelist() == ["test"]
        for size in (128, (16 << 20) + 1):
            with z.open("wb") as f:
                f.truncate(size)
            for fn in (check, lambda pin: ns["local"](tmp, pin)):
                try:
                    fn(pin)
                except ValueError:
                    continue
                raise AssertionError("Accepted damaged input")
        return h

    return lambda: check((z.name, h)), verify


def make(root, tmp, action):
    output = tmp / "result"
    if action in ("archive", "spread"):
        write = snippet(root / "prepare.py", "last = f.tell()", "    finally:", "f,r,edits")
        r = SimpleNamespace(data=b"x"*207725248)
        positions = (1, 3, 4, 5) if action == "archive" else (40, 80, 120, 160)
        edits = {i << 20: (4096, b"y"*(4096 + n))
                 for i, n in zip(positions, (98304, 98304, 8192, 8192))}

        def run():
            with output.open("xb") as f:
                f.write(r.data[:4096])
                write(f, r, edits)

        def verify():
            assert output.stat().st_size == 207938240
            with output.open("rb") as f:
                return hashlib.file_digest(f, "sha256").hexdigest()

        return run, verify
    if action == "menu":
        source = tmp / "options"
        with source.open("wb") as f:
            f.truncate(21523696)
        p = root / "windows/resources_windows.py"
        start = 'with source.open(' if 'with source.open(' in p.read_text() else 'options = bytearray('
        result = []
        # Return the mutable buffer, as required by the actual transform.
        read = snippet(p, start, "    if stage.digest(options)", "source", "return options")
        return lambda: result.append(read(source)), lambda: hashlib.sha256(result[0]).hexdigest()
    if action == "preflight":
        return preflight(root, tmp)
    sys.path[:0] = [str(root / "build" / name) for name in ("src", "hud")]
    import stage
    import zstandard as z
    from frames import padded_hud
    rng = random.Random(222)
    results = []
    if action == "hud":
        decoded = rng.randbytes(100000) + b"a"*(8 << 20) + b"\xcd"*120000
        codec = z.ZstdCompressor(level=3)
        budget = 180000

        def run():
            results.append(padded_hud(codec, decoded, budget))
    else:
        decoded = rng.randbytes(61000) + b"\0"*(610304-61000)

        def run():
            for budget in (68459, 71869):
                results.append(stage.exact_frame(decoded, budget))

    def verify():
        for value in results:
            reader = z.ZstdDecompressor().decompressobj()
            assert reader.decompress(value) == decoded and reader.eof and not reader.unused_data
        if action == "list":
            try:
                stage.exact_frame(decoded, 100)
            except ValueError:
                pass
            else:
                raise AssertionError("Accepted impossible budget")
        return hashlib.sha256(b"".join(results)).hexdigest()

    return run, verify


def worker(root, action):
    with tempfile.TemporaryDirectory() as tmp:
        run, verify = make(root, Path(tmp), action)
        t, c = time.perf_counter(), time.process_time()
        run()
        wall, cpu = time.perf_counter()-t, time.process_time()-c
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        print(json.dumps(dict(wall=wall, cpu=cpu, rss=peak if sys.platform == "darwin" else peak*1024,
                              sha256=verify())))


if __name__ == "__main__":
    if sys.argv[1] == "--worker":
        worker(Path(sys.argv[2]).resolve(), sys.argv[3])
    else:
        for i in range(int(sys.argv[3])):
            for name in ("archive", "spread", "menu", "preflight", "list", "hud"):
                hashes = set()
                for side in ([1, 0] if i % 2 else [0, 1]):
                    row = json.loads(subprocess.check_output(
                        [sys.executable, "-IB", __file__, "--worker", sys.argv[1+side], name]))
                    hashes.add(row["sha256"])
                    print(json.dumps(dict(row, pair=i, side=side, action=name)), flush=True)
                assert len(hashes) == 1, name
