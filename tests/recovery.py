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
    value = s.encode("ascii")
    return value * 512 if s.endswith(".rpf") else value


def source(apps):
    return apps / ".rdr-build-1a2b3c4d" / "stage"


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

    if index < 0:
        copy_bytes = m.shutil.copyfileobj
        streams = 0

        def stop_mid_copy(src, dst, limit):
            global streams
            if Path(dst.name).name.startswith("pending-"):
                streams += 1
                if streams == 2:
                    dst.write(src.read(8192))
                    dst.flush()
                    os.fsync(dst.fileno())
                    os._exit(88)
            copy_bytes(src, dst, limit)

        m.shutil.copyfileobj = stop_mid_copy
    if index == 0:
        copy = m.copy_verified

        def interrupt(src, dst, *rest):
            copy(src, dst, *rest)
            if dst.name.startswith("pending-"):
                os._exit(88)

        m.copy_verified = interrupt
    m.change = crash
    m.operate(act, apps, source(apps) if act == "install" else None)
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


# Count UTF-16 code units, including the two-character Proton drive prefix.
suffix = "/ReticleSettings.red"
ok = Path("/" + "a" * (194 - 3 - len(suffix)))
m.check_plugin_path(ok)
reject(lambda: m.check_plugin_path(Path(str(ok) + "b")))
reject(lambda: m.check_plugin_path(Path(str(ok)[:-1] + "\U0001f3ae")))

before = m.STOCK


def exercise(with_preferences):
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp).resolve()
        apps = base / "steamapps"
        game = apps / "common" / m.TITLE
        state = apps / m.STATE
        stage = source(apps)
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
        alias = base / "alias"
        alias.symlink_to(apps, target_is_directory=True)
        reject(lambda: m.operate("install", alias, stage))
        assert not state.exists()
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
            *(game / n for n in m.NATIVE),
            *(stage / n for n in m.NATIVE),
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
        moved = game.with_name("original-install")
        game.rename(moved)
        m.shutil.copytree(moved, game)
        reject(undo)
        assert m.snapshot(game) == m.NATIVE and m.snapshot(moved) == m.NATIVE
        game.rename(game.with_name("copy"))
        moved.rename(game)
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

            def io(*args, n=n, change=change):
                nonlocal hits
                hits += 1
                change(*args)
                if hits == n:
                    raise OSError("post-commit failure")

            with patch.object(m, "change", side_effect=io):
                reject(install)
            verify()
        real_copy = m.shutil.copyfileobj
        copies = 0

        # Source and destination checks must each catch corruption independently.
        def alter_source(a, b, limit):
            path = Path(b.name)
            if path.name.startswith("pending-"):
                with open(a.stream.name, "r+b") as f:
                    f.write(b"?")
            real_copy(a, b, limit)

        def alter_scratch(a, b, limit):
            real_copy(a, b, limit)
            if Path(b.name).name.startswith("pending-"):
                b.seek(0)
                b.write(b"?")

        for fault in (alter_source, alter_scratch):
            with patch.object(m.shutil, "copyfileobj", side_effect=fault):
                reject(install)
            for name in m.NATIVE:
                (source(apps) / name).write_bytes(blob("native" + name))
            verify()
            assert not list(state.glob("pending-*"))

        def fail_copy(a, b, limit):
            nonlocal copies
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
            for n in range(-1, changed + 1):
                if act == "uninstall":
                    install()
                res = subprocess.run(
                    [sys.executable, "-B", __file__, str(kit), str(apps), act, str(n)],
                    check=False,
                )
                assert res.returncode == 88, (act, n)
                if n <= 0:
                    assert m.operate("status", apps).startswith("incomplete")
                    (pending,) = state.glob("pending-*")
                if n == -1:
                    original = pending.read_bytes()
                    assert len(original) == 8192
                    interrupted = m.snapshot(game)
                    # Swapped inode with identical bytes and corrupt same-inode
                    # data must both fail before touching a single game file.
                    keep = state / "kept"
                    pending.rename(keep)
                    pending.write_bytes(original)
                    reject(undo)
                    assert pending.read_bytes() == keep.read_bytes() == original
                    pending.unlink()
                    keep.rename(pending)
                    wrong = original[:-1] + bytes([original[-1] ^ 1])
                    pending.write_bytes(wrong)
                    reject(undo)
                    assert pending.read_bytes() == wrong
                    pending.write_bytes(original)
                    journal = state / "original.json"
                    ledger = journal.read_bytes()
                    info = json.loads(ledger)
                    if act == "install":
                        info["copy"]["build"] = "../other"
                        journal.write_text(json.dumps(info))
                        reject(undo)
                        if with_preferences:
                            # The old ledger needs a verified reference stage.
                            del info["copy"]
                            journal.write_text(json.dumps(info))
                            reject(undo)
                        else:
                            journal.write_bytes(ledger)
                    assert (
                        m.snapshot(game) == interrupted
                        and pending.read_bytes() == original
                    )
                    other = state / "pending-unrelated"
                    other.write_bytes(b"leave alone")
                    if with_preferences and act == "install":
                        m.operate("recover", apps, stage)
                    else:
                        m.operate("uninstall", apps)
                    assert other.read_bytes() == b"leave alone"
                    other.unlink()
                else:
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

        def downgrade():
            return m.operate("downgrade-prefs", apps)

        if not with_preferences:
            assert "No aiming.ini" in downgrade()
        else:
            assert "unchanged" in downgrade()
            full = new_bytes + b"Thickness=2\nOutline=0\nGap=9\n"
            key = hashlib.sha256(full).hexdigest()
            backup = state / ("prefs-" + key) / "aiming.ini"

            def restore():
                return m.operate("restore-prefs", apps, backup=key)

            reject(lambda: m.operate("restore-prefs", apps, backup="../unsafe"))
            modern.write_bytes(full)
            install()
            reject(downgrade)
            undo()
            assert modern.read_bytes() == full and not backup.exists()
            for bad in (
                full + b"extra",
                full[:-2],
                full.replace(b"150", b"151"),
                full.replace(b"Outline=0", b"Outline=2"),
                full.replace(b"Gap=9", b"Gap=11"),
                full[:-1] + b"\r",
            ):
                modern.write_bytes(bad)
                reject(downgrade)
                assert modern.read_bytes() == bad
            modern.write_bytes(full)
            with patch.object(m if hasattr(m, "replace") else m.os, "replace", side_effect=OSError):
                reject(downgrade)
            assert modern.read_bytes() == backup.read_bytes() == full
            backup.write_bytes(b"foreign")
            reject(downgrade)
            assert backup.read_bytes() == b"foreign" and modern.read_bytes() == full
            backup.write_bytes(full)
            assert key in downgrade()
            assert modern.read_bytes() == new_bytes and backup.read_bytes() == full
            assert "unchanged" in downgrade()
            edited = new_bytes.replace(b"150", b"250")
            modern.write_bytes(edited)
            reject(restore)
            assert modern.read_bytes() == edited
            modern.write_bytes(new_bytes)
            backup.write_bytes(full + b"damage")
            reject(restore)
            assert modern.read_bytes() == new_bytes
            backup.write_bytes(full)
            with patch.object(m if hasattr(m, "replace") else m.os, "replace", side_effect=OSError):
                reject(restore)
            assert modern.read_bytes() == new_bytes
            restore()
            assert modern.read_bytes() == backup.read_bytes() == full
            assert "unchanged" in restore()
            downgrade()
            print(
                "PASS v1.1 conversion, exact restore, repeat, malformed, conflicting backup, changed settings and interrupted replace"
            )
        verify()
        print(
            "PASS",
            "existing preferences" if with_preferences else "clean",
            changed,
            "post-commit I/O faults and",
            2 * (changed + 2),
            "abrupt child exits. All restored. Conflicting states, locked/busy library, redirects, damaged backups, modified files, changed app, build and state all rejected.",
        )


exercise(False)
exercise(True)
