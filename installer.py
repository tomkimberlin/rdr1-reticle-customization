"""Offline Steam library installer for the native Display sliders. No network or profile access."""

import argparse
import contextlib
import fcntl
import hashlib
import json
import os
import re
import shutil
import stat
import sys
import tempfile
from pathlib import Path

APP = "2668510"
BUILD = "16471194"
TITLE = "Red Dead Redemption"
STATE = ".rdr-reticle-native-2668510-r6"
EXE = "cc27983d9b9183ad32bf9f12d234a3b76ced27d32cce054279895d65e765b2c5"
RUNTIME = "0e6b2a49ee27c8ff074747e045281082881477257d071f35e88dd5812cf4674f"
STOCK = {
    "game/content.rpf": "6a01b88d2b1eb1dc589ccf9676b3e3a90e9799315cfe69a9b001dfc6fea8432b",
    "game/strings_d11generic.rpf": "a79e4daf5a84e0da61816180f36e1329ddebdd209a6e5aeddf304cb39eb62815",
    "game/flash.rpf": "04caa1e9349c0f139bb05ca4e4f2d5d90652daddeb35ffaba87fb1bdbe2ed15e",
    "RedHook.ini": None,
    "RedHook.dll": None,
    "ReticleSettings.red": None,
    "winmm.dll": None,
}
PREVIOUS = {
    "game/content.rpf": "6a01b88d2b1eb1dc589ccf9676b3e3a90e9799315cfe69a9b001dfc6fea8432b",
    "game/strings_d11generic.rpf": "a79e4daf5a84e0da61816180f36e1329ddebdd209a6e5aeddf304cb39eb62815",
    "game/flash.rpf": "8c4b8ce4b9e1e48a6049d6dc5c730147bb83fc4770c6f67e537e1b64227147be",
    "RedHook.ini": "b378f3d7b7b7ca370a287be3824c7034b03b739bbe86223d0f51de3d870c2e48",
    "RedHook.dll": "8d6cacac1a8a9f56767a144ed30337137e0bfff959fffe289b35be9e84b97cdb",
    "ReticleSettings.red": "4c6ab45a2fc9a5b6e174af312a2709e128e548e7a89940653b659551c52228db",
    "winmm.dll": "f62b965b3cc94d01571c7859c8ee6f2363f083d277588eb8beafdf6657ed5819",
}
NATIVE = {
    "game/content.rpf": "1058de164460cb4ca9493fbe7c7356e6c373dc122a93d25deda75399ce29d3d3",
    "game/strings_d11generic.rpf": "6847aab22b7b704b23834eef384ae37433db77929436c5ebe516711feaab5c53",
    "game/flash.rpf": "8c4b8ce4b9e1e48a6049d6dc5c730147bb83fc4770c6f67e537e1b64227147be",
    "RedHook.ini": "b378f3d7b7b7ca370a287be3824c7034b03b739bbe86223d0f51de3d870c2e48",
    "RedHook.dll": "8d6cacac1a8a9f56767a144ed30337137e0bfff959fffe289b35be9e84b97cdb",
    "ReticleSettings.red": "7fc9a24661d2be4df50afb9d047a2d32881ffcfb11354ffb6208d6dcf2eb9307",
    "winmm.dll": "f62b965b3cc94d01571c7859c8ee6f2363f083d277588eb8beafdf6657ed5819",
}
ORIGINS = {"stock": STOCK, "previous": PREVIOUS}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def plain_dir(p):
    need(p.resolve() == p and p.is_dir(), "Expected a real directory: " + p.name)


def digest(p):
    need(p.resolve() == p and not p.is_symlink(), "Redirected path: " + p.name)
    if not p.exists():
        return None
    st = p.stat()
    need(
        stat.S_ISREG(st.st_mode) and st.st_nlink == 1,
        "Expected one regular file: " + p.name,
    )
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()


def sync(p):
    fd = os.open(p, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def idle():
    if sys.platform == "darwin":
        # The supported game runs via Proton on Linux. The macOS path is for offline copies.
        import subprocess

        names = subprocess.check_output(["ps", "-axo", "comm="], text=True).splitlines()
        names = [Path(s.strip()).name.lower() for s in names]
    else:
        need(
            sys.platform.startswith("linux") and Path("/proc/self/comm").is_file(),
            "Linux procfs is required",
        )
        names = []
        for p in Path("/proc").glob("[0-9]*"):
            try:
                if p.stat().st_uid == os.getuid():
                    names.append(
                        (p / "comm").read_text(errors="replace").strip().lower()
                    )
            except (FileNotFoundError, ProcessLookupError):
                continue
    need(
        not set(names)
        & {
            "rdr.exe",
            "playrdr.exe",
            "rdrmessage.exe",
            "launcher.exe",
            "rockstarservice",
            "launcherpatcher",
        },
        "Game or launcher is active",
    )


def manifest(apps):
    p = apps / ("appmanifest_" + APP + ".acf")
    need(
        digest(p) is not None and p.stat().st_size < 4 * 1024 * 1024,
        "Missing or oversized app manifest",
    )
    text = p.read_text()
    for k, v in [
        ("appid", APP),
        ("buildid", BUILD),
        ("installdir", TITLE),
        ("StateFlags", "4"),
    ]:
        need(
            re.findall(r'(?im)^\s*"' + k + r'"\s+"([^"]+)"\s*$', text) == [v],
            "Unexpected Steam " + k,
        )


def safe_game(apps, game, check_exe=True):
    plain_dir(apps)
    plain_dir(game)
    plain_dir(game / "game")
    manifest(apps)
    if check_exe:
        need(digest(game / "RDR.exe") == EXE, "Unsupported executable")
    side = game / "ReticleSettings"
    if side.exists() or side.is_symlink():
        plain_dir(side)
        for p in side.iterdir():
            need(
                not p.is_symlink() and p.is_file() and p.stat().st_nlink == 1,
                "Unsafe preferences entry",
            )
            need(
                p.name.lower() not in ("qa.flag", "qa.log"), "QA tracing files present"
            )
    for parent in [game, game / "game"]:
        reserved = {Path(k).name for k in NATIVE if game / Path(k).parent == parent}
        if parent == game:
            reserved.update(["ReticleSettings", "RDR.exe"])
        for p in parent.iterdir():
            key = p.name.casefold()
            if key in {n.casefold() for n in reserved}:
                need(p.name in reserved, "Conflicting filename case")
            if parent == game and p.name not in reserved:
                need(
                    not key.endswith((".red", ".asi"))
                    and key
                    not in ("version.dll", "dinput8.dll", "dsound.dll", "dxgi.dll"),
                    "Foreign loader or plug-in present",
                )


def snapshot(game):
    return {n: digest(game / n) for n in NATIVE}


def origin(s):
    for label, values in ORIGINS.items():
        if s == values:
            return label
    raise ValueError("Unrecognized or mixed installation without an original backup")


def verified_stage(stage):
    need(stage is not None, "Install requires a locally prepared stage")
    plain_dir(stage)
    for n, h in NATIVE.items():
        need(digest(stage / n) == h, "Candidate mismatch: " + n)


def copy_verified(src, dst, wanted, mode):
    need(digest(src) == wanted, "Source changed: " + src.name)
    with src.open("rb") as a, dst.open("xb") as b:
        shutil.copyfileobj(a, b, 1048576)
        os.fchmod(b.fileno(), mode)
        b.flush()
        os.fsync(b.fileno())
    need(digest(dst) == wanted, "Copy verification failed")


def checkpoint(state, game, label):
    # Nothing in the installation is changed before the before-images and
    # their journal have become visible together on the same filesystem.
    with tempfile.TemporaryDirectory(
        prefix=".reticle-backup-", dir=state.parent
    ) as tmp:
        d = Path(tmp) / "complete"
        d.mkdir(mode=0o700)
        initial = ORIGINS[label]
        for n, h in initial.items():
            if h and h != NATIVE[n]:
                copy_verified(
                    game / n,
                    d / Path(n).name,
                    h,
                    stat.S_IMODE((game / n).stat().st_mode) & 0o777,
                )
        record = {
            "kind": STATE,
            "origin": label,
            "had_directory": (game / "ReticleSettings").is_dir(),
            "location": game.stat().st_ino,
        }
        with (d / "original.json").open("x") as f:
            json.dump(record, f, sort_keys=True)
            f.flush()
            os.fsync(f.fileno())
        sync(d)
        need(
            not state.exists() and not state.is_symlink(),
            "Backup path already occupied",
        )
        os.rename(d, state)
        sync(state.parent)


def journal(state, game):
    plain_dir(state)
    f = state / "original.json"
    need(digest(f) and f.stat().st_size < 1024, "Missing or malformed backup journal")
    j = json.loads(f.read_text())
    need(
        j.get("kind") == STATE
        and j.get("origin") in ORIGINS
        and type(j.get("had_directory")) is bool
        and j.get("location") == game.stat().st_ino,
        "Backup belongs to another installation",
    )
    before = ORIGINS[j["origin"]]
    for n, h in before.items():
        if h and h != NATIVE[n]:
            need(digest(state / Path(n).name) == h, "Damaged original: " + n)
    return j, before


def change(src, dst, old, new):
    need(digest(dst) == old, "Destination changed independently: " + dst.name)
    if new is None:
        idle()
        need(digest(dst) == old, "Concurrent modification before removal")
        dst.unlink()
        sync(dst.parent)
        return
    mode = (
        stat.S_IMODE(src.stat().st_mode) & 0o777
        if old is None
        else stat.S_IMODE(dst.stat().st_mode) & 0o777
    )
    with tempfile.TemporaryDirectory(dir=dst.parent, prefix=".reticle-stage-") as tmp:
        temp = Path(tmp) / "new"
        copy_verified(src, temp, new, mode)
        need(digest(dst) == old, "Concurrent file modification")
        idle()
        need(digest(dst) == old, "Destination changed before commit")
        os.replace(temp, dst)
        sync(dst.parent)
    need(digest(dst) == new, "Destination verification failed: " + dst.name)


def operate(action, apps, stage=None):
    need(action in ("status", "install", "uninstall", "recover"), "Invalid action")
    apps = apps.absolute()
    if stage is not None:
        stage = stage.absolute()
    game = apps / "common" / TITLE
    state = apps / STATE
    side = game / "ReticleSettings"
    plain_dir(apps)
    plain_dir(game)
    with contextlib.ExitStack() as stack:
        fd = os.open(game, os.O_RDONLY | os.O_DIRECTORY)
        stack.callback(os.close, fd)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        safe_game(apps, game)
        if action != "status":
            idle()
        now = snapshot(game)
        if not state.exists() and not state.is_symlink():
            label = origin(now)
            if action != "install":
                return label + " (no native installation to remove)"
            verified_stage(stage)
            checkpoint(state, game, label)
        j, before = journal(state, game)
        for n, h in now.items():
            need(h in (before[n], NATIVE[n]), "Independent modification: " + n)
        if action == "status":
            if now == before:
                return j["origin"] + " (originals retained)"
            if now == NATIVE and side.is_dir():
                return "native r6 (backups verified)"
            return "incomplete, run recover before launching"
        installing = action == "install"
        if installing:
            verified_stage(stage)
            if not side.exists():
                side.mkdir(mode=0o700)
                sync(game)
        goal = NATIVE if installing else before
        order = list(NATIVE) if installing else list(reversed(NATIVE))

        def transfer(n, old, new):
            idle()
            safe_game(apps, game, False)
            src = stage / n if new == NATIVE[n] else state / Path(n).name
            change(src, game / n, old, new)

        tried = []
        try:
            for n in order:
                if now[n] == goal[n]:
                    continue
                tried.append(n)
                transfer(n, now[n], goal[n])
            safe_game(apps, game)
            need(snapshot(game) == goal, "Final hash verification failed")
        except BaseException:
            if installing:
                for n in reversed(tried):
                    current = digest(game / n)
                    if current == now[n]:
                        continue
                    need(current == goal[n], "Independent change during rollback")
                    transfer(n, current, now[n])
            raise
        finally:
            if (
                not j["had_directory"]
                and side.is_dir()
                and not side.is_symlink()
                and not any(side.iterdir())
                and snapshot(game) == before
            ):
                side.rmdir()
                sync(game)
        return (
            "native r6 files verified"
            if installing
            else j["origin"] + " files restored and verified"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["status", "install", "uninstall", "recover"])
    parser.add_argument("steamapps", type=Path)
    parser.add_argument("--stage", type=Path)
    args = parser.parse_args()
    try:
        print(operate(args.action, args.steamapps, args.stage))
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        RuntimeError,
    ) as exc:
        sys.exit("Stopped. Keep the game closed until status is verified. " + str(exc))
