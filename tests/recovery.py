"""Fault and interruption tests. Production installer constants remain untouched on disk."""

import fcntl
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

kit = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(kit))
import installer as m


def blob(s):
    return s.encode("ascii")


def sha(s):
    return hashlib.sha256(blob(s)).hexdigest()


def synthetic():
    m.EXE = sha("executable")
    for k in m.NATIVE:
        if m.STOCK[k]:
            m.STOCK[k] = sha("stock" + k)
        m.NATIVE[k] = sha("native" + k)


synthetic()
if len(sys.argv) > 2:
    apps = Path(sys.argv[2])
    act = sys.argv[3]
    index = int(sys.argv[4])
    old = m.change
    count = 0

    def crash(*args):
        global count
        old(*args)
        count += 1
        if count == index:
            os._exit(88)

    if index == 0:
        copy = m.copy_verified

        def interrupt(src, dst, *rest):
            copy(src, dst, *rest)
            if dst.name.startswith("pending-"):
                os._exit(88)

        m.copy_verified = interrupt
    m.change = crash
    m.operate(act, apps, apps.parent / "stage" if act == "install" else None)
    raise AssertionError("Missing interruption")


def reject(fn):
    try:
        fn()
    except (OSError, ValueError):
        return
    raise AssertionError("Unexpected acceptance")


def make(p, b):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b)


before = m.STOCK
for with_preferences in (False, True):
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp).resolve()
        apps = base / "steamapps"
        game = apps / "common" / m.TITLE
        state = apps / m.STATE
        stage = base / "stage"
        manifest = apps / "appmanifest_2668510.acf"
        doc = b'"AppState"\n{\n"appid" "2668510"\n"StateFlags" "4"\n"buildid" "16471194"\n"installdir" "Red Dead Redemption"\n}\n'
        make(manifest, doc)
        make(game / "RDR.exe", b"executable")
        for k, h in before.items():
            nc = blob("native" + k)
            make(stage / k, nc)
            if h:
                make(game / k, blob("stock" + k))
        sentinel = apps / "compatdata/2668510/pfx/Profiles/synthetic-profile.bin"
        make(sentinel, b"never touch")
        pref = game / "ReticleSettings/settings.ini"
        modern = pref.with_name("aiming.ini")
        legacy_bytes = b"[Reticle]\nSize=150\nOpacity=100\n"
        new_bytes = legacy_bytes + b"Style=1\nColor=2\n"
        if with_preferences:
            make(pref, legacy_bytes)
            make(modern, new_bytes)

        def verify():
            assert (
                m.snapshot(game) == before and sentinel.read_bytes() == b"never touch"
            )
            if with_preferences:
                assert (
                    pref.read_bytes() == legacy_bytes
                    and modern.read_bytes() == new_bytes
                )
            else:
                assert not pref.parent.exists()

        def install():
            return m.operate("install", apps, stage)

        def undo():
            return m.operate("recover", apps)

        verify()
        for token in (b"16471194", b"2668510", b'"4"', b"Red Dead Redemption"):
            manifest.write_bytes(doc.replace(token, b"0"))
            reject(install)
            manifest.write_bytes(doc)
        manifest.write_bytes(doc + b'"appid" "2668510"')
        reject(install)
        manifest.write_bytes(doc)
        g = game / "game"
        b = game / "held"
        g.rename(b)
        g.symlink_to(b)
        reject(install)
        g.unlink()
        b.rename(g)
        for p in [
            game / "RDR.exe",
            *map(lambda n: game / n, m.NATIVE),
            *map(lambda n: stage / n, m.NATIVE),
        ]:
            backup = p.with_name("untouched-file")
            if p.exists():
                p.rename(backup)
            p.write_bytes(b"unexpected")
            reject(install)
            p.unlink()
            p.symlink_to(sentinel)
            reject(install)
            p.unlink()
            os.link(sentinel, p)
            reject(install)
            p.unlink()
            if backup.exists():
                backup.rename(p)
            verify()
        for n in ("foreign.red", "foreign.asi", "dinput8.dll", "dxgi.dll"):
            q = game / n
            q.write_bytes(b"conflict")
            reject(install)
            q.unlink()
        with patch.object(m, "idle", side_effect=ValueError("test busy")):
            reject(install)
        fd = os.open(game, os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            reject(install)
        finally:
            os.close(fd)
        assert not state.exists()
        state.symlink_to(base)
        reject(install)
        state.unlink()
        install()
        assert m.snapshot(game) == m.NATIVE
        for file in (
            state / "original.json",
            state / "content.rpf",
            game / "ReticleSettings.red",
        ):
            data = file.read_bytes()
            file.write_bytes(b"changed")
            reject(undo)
            assert file.read_bytes() == b"changed"
            file.write_bytes(data)
        undo()
        verify()
        changed = sum(before[k] != v for k, v in m.NATIVE.items())
        for n in range(1, changed + 1):
            change = m.change
            hits = 0

            def io(*args):
                global hits
                hits += 1
                change(*args)
                if hits == n:
                    raise OSError("post-commit failure")

            with patch.object(m, "change", side_effect=io):
                reject(install)
            verify()
        real_copy = m.shutil.copyfileobj
        copies = 0

        def fail_copy(a, b, limit):
            global copies
            copies += 1
            if copies == 3:
                b.write(b"partial")
                raise OSError("short transfer")
            real_copy(a, b, limit)

        with patch.object(m.shutil, "copyfileobj", side_effect=fail_copy):
            reject(install)
        verify()
        assert not list(state.glob("pending-*"))
        for act in ["install", "uninstall"]:
            for n in range(changed + 1):
                if act == "uninstall":
                    install()
                res = subprocess.run(
                    [sys.executable, "-B", __file__, str(kit), str(apps), act, str(n)]
                )
                assert res.returncode == 88, (act, n)
                if n == 0:
                    assert m.operate("status", apps).startswith("incomplete")
                    assert len(list(state.glob("pending-*"))) == 1
                undo()
                assert not list(state.glob("pending-*"))
                assert not list(game.rglob(".reticle-stage-*"))
                verify()
        pending = state / (
            "pending-" + json.loads((state / "original.json").read_text())["pending"]
        )
        pending.symlink_to(sentinel)
        reject(undo)
        pending.unlink()
        pending.write_bytes(b"unrelated")
        reject(undo)
        assert pending.read_bytes() == b"unrelated"
        pending.unlink()
        verify()
        print(
            "PASS",
            "existing preferences" if with_preferences else "clean",
            changed,
            "post-commit I/O faults and",
            2 * (changed + 1),
            "abrupt child exits. All restored. Conflicting states, locked/busy library, redirects, damaged backups, modified files, changed app, build and state all rejected.",
        )
