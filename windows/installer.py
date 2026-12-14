"""Offline Steam library installer for the native Display sliders. No network or profile access."""

from concurrent.futures import ThreadPoolExecutor
import argparse
import contextlib
import hashlib
import json
import os
import re
import secrets
import shutil
import stat
import sys
import tempfile
from pathlib import Path

if sys.platform == "win32":
    import windows_platform as win
else:
    import fcntl

APP = "2668510"
BUILD = "16471194"
TITLE = "Red Dead Redemption"
STATE = ".rdr-reticle-native-2668510-aiming-preview"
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
NATIVE = {
    "game/content.rpf": "79de256f4acf8c7f0f8aa2c64b5fc60b62c38992d8e1e50459ae260a25112dfa",
    "game/strings_d11generic.rpf": "9cfe60ae86871821125a2d1fca27808bfe5eebc1e529f9418d6150e0ba59628e",
    "game/flash.rpf": "195b0ab2b6848d51b1464e5d56f0ab9410f403f8c5a1b11293abc38d8660776b",
    "RedHook.ini": "b378f3d7b7b7ca370a287be3824c7034b03b739bbe86223d0f51de3d870c2e48",
    "RedHook.dll": "8d6cacac1a8a9f56767a144ed30337137e0bfff959fffe289b35be9e84b97cdb",
    "ReticleSettings.red": "98f3e3e9f6f59dbb4f23837c4d441c722aa369a38f61887a188be5cd986dba95",
    "winmm.dll": "f62b965b3cc94d01571c7859c8ee6f2363f083d277588eb8beafdf6657ed5819",
}


if sys.platform == "win32":
    # The verified editor produces different containers for identical resources.
    NATIVE["game/flash.rpf"] = "361c089d63d2fe2f5c436bd72acac540a674b356d7a4acf18c1cf53044712d57"
    NATIVE["game/strings_d11generic.rpf"] = "dfa6f4f76013abc2244f68087c138d6c468461bc9366e6cec55fd7fab5d3d915"


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def check_links(p):
    if sys.platform == "win32":
        for component in (p, *p.parents):
            try:
                attributes = component.lstat().st_file_attributes
            except FileNotFoundError:
                continue
            need(not attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT, "Redirected path: " + component.name)


def plain_dir(p):
    check_links(p)
    need(p.resolve() == p and p.is_dir(), "Expected a real directory: " + p.name)


def file_info(p):
    check_links(p)
    need(p.resolve() == p and not p.is_symlink(), "Redirected path: " + p.name)
    if not p.exists():
        return None
    st = p.stat()
    need(
        stat.S_ISREG(st.st_mode) and st.st_nlink == 1,
        "Expected one regular file: " + p.name,
    )
    return st


def digest(p):
    if file_info(p) is None:
        return None
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


if sys.platform == "win32":
    replace = win.commit

    def rename(src, dst):
        win.commit(src, dst, replace=False)
else:
    replace, rename = os.replace, os.rename


def sync(p):
    if sys.platform == "win32":
        # Files are flushed at write time. Windows commits use write-through moves.
        return
    fd = os.open(p, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def idle():
    if sys.platform == "win32":
        return win.idle()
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
    text = p.read_text(encoding="utf-8-sig")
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


def check_plugin_path(game):
    # init_paths in src/plugin.c rejects n >= MAX_PATH - 65. Proton may
    # map a library to a different drive, so this is a Z: path estimate.
    module = "Z:" + str(game / "ReticleSettings.red").replace("/", "\\")
    if sys.platform == "win32":
        module = str(game / "ReticleSettings.red")
    length = len(module.encode("utf-16-le", "surrogatepass")) // 2
    need(
        length < 195,
        f"Plug-in path too long ({length} UTF-16 units, maximum 194). "
        "Use a shorter Steam library path. Uninstall before moving an installed mod.",
    )


def safe_game(apps, game, check_exe=True):
    plain_dir(apps)
    plain_dir(game)
    plain_dir(game / "game")
    manifest(apps)
    if check_exe:
        need(digest(game / "RDR.exe") == EXE, "Unsupported executable")
    side = game / "ReticleSettings"
    check_links(side)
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


def digests(paths):
    # Only batch independent reads. Never cache a result across transactions.
    with ThreadPoolExecutor(max_workers=3) as pool:
        return dict(zip(paths, pool.map(digest, paths.values())))


def snapshot(game):
    return digests({n: game / n for n in NATIVE})


def verified_stage(stage):
    need(stage is not None, "Install requires a locally prepared stage")
    plain_dir(stage)
    plain_dir(stage / "game")
    actual = snapshot(stage)
    for n, h in NATIVE.items():
        need(actual[n] == h, "Candidate mismatch: " + n)


class HashingReader:
    """Verify the bytes actually copied into the private scratch file."""

    def __init__(self, stream):
        self.stream = stream
        self.sha = hashlib.sha256()

    def read(self, size):
        data = self.stream.read(size)
        self.sha.update(data)
        return data


def copy_verified(src, dst, wanted, mode, record=None):
    identity = file_info(src)
    need(identity is not None, "Source missing: " + src.name)
    created = None
    try:
        with src.open("rb") as a, dst.open("xb") as b:
            created = os.fstat(b.fileno())
            if record:
                record(created, wanted)
            opened = os.fstat(a.fileno())
            need(os.path.samestat(identity, opened) and opened.st_nlink == 1, "Source replaced")
            reader = HashingReader(a)
            shutil.copyfileobj(reader, b, 262144)
            need(reader.sha.hexdigest() == wanted, "Source changed: " + src.name)
            if sys.platform != "win32":
                os.fchmod(b.fileno(), mode)
            b.flush()
            os.fsync(b.fileno())
        need(
            digest(dst) == wanted and os.path.samestat(created, dst.lstat()),
            "Copy verification failed",
        )
        return created
    except BaseException:
        # A reported write failure must not prevent rollback of earlier
        # files. Only remove our own exclusively opened, still named inode.
        if (
            created is not None
            and dst.exists()
            and os.path.samestat(created, dst.lstat())
        ):
            dst.unlink()
        raise


def checkpoint(state, game):
    # Nothing in the installation is changed before the before-images and
    # their journal have become visible together on the same filesystem.
    with tempfile.TemporaryDirectory(
        prefix=".reticle-backup-", dir=state.parent
    ) as tmp:
        d = Path(tmp)
        for n, h in STOCK.items():
            if h and h != NATIVE[n]:
                copy_verified(
                    game / n,
                    d / Path(n).name,
                    h,
                    stat.S_IMODE((game / n).stat().st_mode) & 0o777,
                )
        record = {
            "kind": STATE,
            "origin": "stock",
            "had_directory": (game / "ReticleSettings").is_dir(),
            "location": game.stat().st_ino,
            "pending": secrets.token_hex(16),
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
        rename(d, state)
        sync(state.parent)


def journal(state, game):
    plain_dir(state)
    f = state / "original.json"
    need(digest(f) and f.stat().st_size < 1024, "Missing or malformed backup journal")
    j = json.loads(f.read_text())
    need(
        j.get("kind") == STATE
        and j.get("origin") == "stock"
        and type(j.get("had_directory")) is bool
        and type(j.get("location")) is int,
        "Invalid backup journal",
    )
    need(
        j["location"] == game.stat().st_ino,
        "Backup belongs to another installation. If Steam moved or reinstalled "
        "the game, preserve both folders and see INSTALL.md before proceeding.",
    )
    before = STOCK
    originals = {n: state / Path(n).name for n, h in before.items() if h and h != NATIVE[n]}
    for n, actual in digests(originals).items():
        need(actual == before[n], "Damaged original: " + n)
    return j, before


BUILD_NAME = re.compile(r"\.rdr-build-[a-z0-9_]{8}")


def record_copy(state, j, stage, created, wanted):
    # Bind the exclusive scratch inode and intended digest before streaming.
    # Remember only a setup-owned sibling name, never an arbitrary source path.
    receipt = {"inode": created.st_ino, "sha256": wanted}
    if (
        stage is not None
        and stage.parent.parent == state.parent
        and stage.name == "stage"
        and BUILD_NAME.fullmatch(stage.parent.name)
    ):
        receipt["build"] = stage.parent.name
    ledger = state / "original.json"
    updated = dict(j, copy=receipt)
    with tempfile.TemporaryDirectory(dir=state) as tmp:
        path = Path(tmp) / "journal"
        with path.open("x") as f:
            json.dump(updated, f, sort_keys=True)
            f.flush()
            os.fsync(f.fileno())
        need(
            digest(ledger) and json.loads(ledger.read_text()) == j,
            "Backup journal changed",
        )
        replace(path, ledger)
        j.update(updated)
        sync(state)


def check_scratch(pending, j, now, stage, identity, received):
    # Changes commit in order. Removal and rollback walk the order backwards.
    order = list(NATIVE)
    count = sum(now[n] == NATIVE[n] for n in order)
    need(
        all(now[n] == NATIVE[n] for n in order[:count]),
        "Unexpected installation order. Preserve the scratch file.",
    )
    previous = order[count - 1] if count else None
    following = order[count] if count < len(order) else None
    old, new = STOCK.get(previous), NATIVE.get(following)
    # v1.1.0 recorded only the random scratch name. Legacy partial installs
    # require an explicit, fully verified --stage for the prefix comparison.
    receipt = j.get("copy", {})
    if "copy" in j:
        need(
            isinstance(receipt, dict)
            and type(receipt.get("inode")) is int
            and receipt["inode"] == identity.st_ino
            and isinstance(receipt.get("sha256"), str)
            and receipt["sha256"] in (old, new),
            "Scratch identity or operation mismatch. Preserve it for inspection.",
        )
        if receipt["sha256"] == old:
            new = None
        else:
            old = None
    if received in (old, new):
        return

    def matches(src, expected):
        size = identity.st_size
        if size >= src.stat().st_size or (not size and not receipt):
            return False
        h = hashlib.sha256()
        with src.open("rb") as f:
            while size:
                part = f.read(min(size, 1048576))
                need(part, "Source truncated during recovery")
                h.update(part)
                size -= len(part)
        return h.hexdigest() == received and digest(src) == expected

    if old and matches(pending.parent / Path(previous).name, old):
        return
    if new:
        if stage is None:
            build = receipt.get("build")
            need(
                isinstance(build, str) and BUILD_NAME.fullmatch(build),
                "Cannot verify partial copy. Preserve it and supply the original "
                "stage with --stage as described in INSTALL.md.",
            )
            stage = pending.parent.parent / build / "stage"
            need(
                stage.is_dir(),
                "Missing interrupted build. Preserve the backup and "
                "see INSTALL.md for --stage recovery.",
            )
        verified_stage(stage)
        if matches(stage / following, new):
            return
    raise ValueError("Unknown scratch content. Preserve it for inspection.")


def change(src, dst, old, new, pending, record):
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
    # One journal-owned scratch name. Keep it beside the backups, never
    # orphan a large archive inside the game directory. On abrupt exit
    # the next recovery checks its identity and hash before removing it.
    need(
        pending.parent.stat().st_dev == dst.parent.stat().st_dev,
        "The rollback folder and game must share a filesystem",
    )
    created = copy_verified(src, pending, new, mode, record)
    try:
        need(digest(dst) == old, "Concurrent file modification")
        idle()
        need(digest(dst) == old, "Destination changed before commit")
        need(
            digest(pending) == new and os.path.samestat(created, pending.lstat()),
            "Scratch file changed before commit",
        )
        replace(pending, dst)
        sync(dst.parent)
        sync(pending.parent)
    finally:
        if digest(pending) == new and os.path.samestat(created, pending.lstat()):
            pending.unlink()
    need(digest(dst) == new, "Destination verification failed: " + dst.name)


# Only convert the bounded, ordered files generated by this plug-in. Keep
# the four common fields byte-for-byte, including the original line endings.
CHOICES = re.compile(
    rb"(\[Reticle\]\r?\nSize=(?:[5-9]0|1[0-9]0|2[0-5]0)\r?\n"
    rb"Opacity=(?:[05]|[1-9][05]|100)\r?\nStyle=[01]\r?\nColor=[0-4](?:\r?\n|\Z))"
    rb"(?:Thickness=[0123]\r?\nOutline=[01](?:\r?\nGap=(?:[0-9]|10))?(?:\r?\n)?)?"
)


def convert_prefs(state, side, restore):
    current = side / "aiming.ini"
    if side.exists():
        need(
            all(
                p.name == current.name or p.name.casefold() != current.name
                for p in side.iterdir()
            ),
            "Ambiguous preferences filename",
        )
    if not current.exists() and restore is None:
        return "No aiming.ini to convert"
    need(current.stat().st_size < 127, "Unexpected preferences size")
    old = digest(current)
    key = restore or old
    saved = state / ("prefs-" + key) / "aiming.ini"
    source = saved if restore else current
    need(digest(source) == key, "Missing or damaged preferences backup")
    need(source.stat().st_size < 127, "Unexpected backup size")
    full = source.read_bytes()
    need(hashlib.sha256(full).hexdigest() == key, "Preferences changed")
    match = CHOICES.fullmatch(full)
    need(match, "Unrecognized preferences, left unchanged")
    common = match[1]
    if full == common or (restore and old == key):
        return "Preferences already compatible, unchanged"
    if restore:
        need(current.read_bytes() == common, "Newer edits found, left unchanged")
    with tempfile.TemporaryDirectory(dir=state, prefix=".prefs-") as tmp:
        work = Path(tmp)
        if not restore:
            if not saved.parent.exists() and not saved.parent.is_symlink():
                original = work / "original"
                original.mkdir()
                copy_verified(current, original / current.name, old, 0o600)
                sync(original)
                rename(original, saved.parent)
                sync(state)
            need(digest(saved) == key, "Conflicting preferences backup")
        new = full if restore else common
        target = hashlib.sha256(new).hexdigest()
        temp = work / current.name
        with temp.open("xb") as f:
            f.write(new)
            f.flush()
            os.fsync(f.fileno())
        idle()
        need(
            digest(temp) == target and digest(current) == old and digest(saved) == key,
            "Preferences changed during conversion",
        )
        replace(temp, current)
        sync(side)
        need(digest(current) == target, "Preferences verification failed")
    return (
        "Original preferences restored"
        if restore
        else "v1.1 preferences ready. Backup ID " + key
    )


ACTIONS = (
    "status",
    "install",
    "uninstall",
    "recover",
    "downgrade-prefs",
    "restore-prefs",
)


def operate(action, apps, stage=None, backup=None):
    need(action in ACTIONS, "Invalid action")
    prefs = action in ("downgrade-prefs", "restore-prefs")
    if action == "restore-prefs":
        need(
            backup and re.fullmatch(r"[0-9a-f]{64}", backup),
            "Supply --backup with the backup ID",
        )
    else:
        need(backup is None, "--backup is only for restore-prefs")
    apps = apps.absolute()
    if stage is not None:
        stage = stage.absolute()
    game = apps / "common" / TITLE
    state = apps / STATE
    side = game / "ReticleSettings"
    plain_dir(apps)
    plain_dir(game)
    with contextlib.ExitStack() as stack:
        if sys.platform == "win32":
            stack.enter_context(win.exclusive(game))
        else:
            fd = os.open(game, os.O_RDONLY | os.O_DIRECTORY)
            stack.callback(os.close, fd)
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        safe_game(apps, game)
        if action == "install":
            check_plugin_path(game)
        if action != "status":
            idle()
        now = snapshot(game)
        check_links(state)
        if not state.exists() and not state.is_symlink():
            need(
                now == STOCK,
                "Expected stock files. Remove any existing mod with its own installer first.",
            )
            need(not prefs, "Missing original installation backup")
            if action != "install":
                return "stock (no native installation to remove)"
            verified_stage(stage)
            checkpoint(state, game)
        j, before = journal(state, game)
        for n, h in now.items():
            need(h in (before[n], NATIVE[n]), "Independent modification: " + n)
        token = j.get("pending")
        need(
            isinstance(token, str) and re.fullmatch(r"[0-9a-f]{32}", token),
            "Missing or malformed temporary file identity",
        )
        pending = state / ("pending-" + token)
        leftover = digest(pending)
        if leftover:
            identity = pending.lstat()
            check_scratch(pending, j, now, stage, identity, leftover)
        if prefs:
            need(
                not leftover and now == STOCK and stage is None,
                "Uninstall and verify stock files before preference conversion",
            )
            return convert_prefs(state, side, backup)
        if action == "status":
            if leftover:
                return "incomplete, run recover before launching"
            if now == before:
                return j["origin"] + " (originals retained)"
            if now == NATIVE and side.is_dir():
                check_plugin_path(game)
                return "native preview (backups verified)"
            return "incomplete, run recover before launching"
        if leftover:
            idle()
            need(
                journal(state, game)[0] == j and snapshot(game) == now,
                "Backup or installation changed during recovery",
            )
            need(
                digest(pending) == leftover
                and os.path.samestat(identity, pending.lstat()),
                "Scratch file changed during recovery",
            )
            pending.unlink()
            sync(state)
        installing = action == "install"
        if installing:
            verified_stage(stage)
            if not side.exists():
                side.mkdir(mode=0o700)
                sync(game)
        goal = NATIVE if installing else before
        order = list(NATIVE) if installing else list(reversed(NATIVE))

        def record(created, wanted):
            record_copy(state, j, stage, created, wanted)

        def transfer(n, old, new):
            idle()
            safe_game(apps, game, False)
            src = stage / n if new == NATIVE[n] else state / Path(n).name
            change(src, game / n, old, new, pending, record)

        tried = []
        verified = None
        try:
            for n in order:
                if now[n] == goal[n]:
                    continue
                tried.append(n)
                transfer(n, now[n], goal[n])
            safe_game(apps, game)
            need(snapshot(game) == goal, "Final hash verification failed")
            verified = goal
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
                # No target writes since the final check on success. Recheck after any failure.
                and (verified if verified is not None else snapshot(game)) == before
            ):
                side.rmdir()
                sync(game)
        return (
            "native preview files verified"
            if installing
            else j["origin"] + " files restored and verified"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=ACTIONS)
    parser.add_argument("steamapps", type=Path)
    parser.add_argument("--stage", type=Path)
    parser.add_argument("--backup", help="Preferences backup ID for restore-prefs")
    args = parser.parse_args()
    try:
        print(operate(args.action, args.steamapps, args.stage, args.backup))
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        RuntimeError,
    ) as exc:
        sys.exit("Stopped. Keep the game closed until status is verified. " + str(exc))
