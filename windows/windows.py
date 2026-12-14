"""Prepare original resources locally with Magic RDR. Never share the generated files."""
import argparse
import hashlib
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

BASE = Path(__file__).resolve().parent
if sys.platform != "win32" or not sys.flags.isolated or not __debug__:
    sys.exit("Use a normal Windows Python with -I, without -O.")
sys.path.insert(0, str(BASE))
import installer as core
import windows_platform as win

MOD = ("rdr1-reticle-customization-v1.2.0.zip", "8b159f705fea1cfcdd719a8ad76909d636905d27b9340551eb2c458a66232055")
EDITOR = ("MagicRDR_v1.3.10.zip", "d66af304a94282b22a475a5f9aabc67e8d6bd5a4263ba895502124e31a3083ea")
REDHOOK = ("RedHook.v0.8.zip", core.RUNTIME)
WHEELS = {
    11: ("c7/a7/2241e710c32cac8ff301fb7b682d37a8cc9fdf909c15c605d5108217a4eb", "22edd4515816488af7e003d3e721d594a32432b11ee2fa3f5b97ad3e60a352e9"),
    12: ("64/ad/2984cd6fcb24fedfe84e6180c775b4021d4dc3fec2b046aeb648211ee09d", "9e8bab3f46895deceff6f1476d06023c691ba4915d3b40f593a93af30621212a"),
    13: ("54/b8/28fe13779bc242a9b34a3014eb46c4d5ff475ca2c68dcf9e1959f4b60693", "48e60b83d172f2f47223d906937d8a82e59c03cee79edea749e2cd90cb679f9d"),
    14: ("d2/44/bccca4a906866d880cb4adb0b5e7c1c3e40bf20a217138563f76a4b9455c", "df8111f0f6c215fd9adc7dca90249d72a6e01d34b190f0ee0f49d04cdab23e8e"),
}
LIMIT = 16 * 1024 * 1024


def verified(stream, pin):
    name, wanted = pin
    data = stream.read(LIMIT + 1)
    core.need(len(data) <= LIMIT and hashlib.sha256(data).hexdigest() == wanted,
              f"Wrong SHA-256 for {name}. Get the original release ZIP.")
    return zipfile.ZipFile(io.BytesIO(data))


def download_path(folder, pin):
    path = folder / pin[0]
    core.check_links(path)
    core.need(path.is_file(), f"Missing {pin[0]} in {folder}")
    return path


def check_download(folder, pin):
    # Only preflight uses this stream. Extraction re-verifies an immutable
    # in-memory copy so changes between check and install cannot slip through.
    with download_path(folder, pin).open("rb") as stream:
        core.need(os.fstat(stream.fileno()).st_size <= LIMIT
                  and hashlib.file_digest(stream, "sha256").hexdigest() == pin[1],
                  f"Wrong SHA-256 for {pin[0]}. Get the original release ZIP.")
        with zipfile.ZipFile(stream):
            pass


def local(folder, pin):
    with download_path(folder, pin).open("rb") as stream:
        return verified(stream, pin)


def check_tools():
    import sysconfig
    v = sys.version_info
    core.need(sys.implementation.name == "cpython" and v.major == 3
              and v.minor in WHEELS and sysconfig.get_platform() == "win-amd64"
              and not sysconfig.get_config_var("Py_GIL_DISABLED"),
              "Use standard 64-bit Windows CPython 3.11 to 3.14.")
    core.need(win.powershell().is_file(), "Windows PowerShell x86 is required.")


def dependencies(work):
    abi = "cp3" + str(sys.version_info.minor)
    filename = f"zstandard-0.26.0-{abi}-{abi}-win_amd64.whl"
    directory, sha = WHEELS[sys.version_info.minor]
    url = f"https://files.pythonhosted.org/packages/{directory}/{filename}"
    with urllib.request.urlopen(url, timeout=45) as stream:
        with verified(stream, (filename, sha)) as wheel:
            wheel.extractall(work / "vendor")


def editor(work, kind, source, export, destination=None):
    args = [win.powershell(), "-NoProfile", "-NonInteractive", "-File", BASE / "editor.ps1",
            "-Editor", work / "editor", "-InputFile", source, "-Kind", kind, "-OutDir", export, "-TargetsOnly"]
    if destination:
        args.extend(["-Replacements", work / "changed", "-Destination", destination])
    # Inheriting a PowerShell 7 module path can hide the built-in Windows cmdlets.
    env = {k: v for k, v in os.environ.items() if k.upper() != "PSMODULEPATH"}
    subprocess.run(args, cwd=work, env=env, stdin=subprocess.DEVNULL, shell=False,
                   check=True, timeout=180, creationflags=subprocess.CREATE_NO_WINDOW)


def prepare(game, folder, work):
    stage = work / "stage"
    (stage / "game").mkdir(parents=True)
    with local(folder, EDITOR) as editor_zip:
        editor_zip.extractall(work / "editor")
    with local(folder, MOD) as release:
        for entry in release.namelist():
            if entry.startswith(("rdr1-reticle-customization/build/src/",
                                 "rdr1-reticle-customization/build/hud/")) and entry.endswith(".py"):
                release.extract(entry, work)
        (stage / "ReticleSettings.red").write_bytes(release.read("rdr1-reticle-customization/ReticleSettings.red"))
    with local(folder, REDHOOK) as runtime:
        for name in ("RedHook.ini", "winmm.dll", "RedHook.dll"):
            data = runtime.read(name)
            if name.endswith(".ini"):
                data = data.replace(b"SkipIntroLogos=true", b"SkipIntroLogos=false")
                data = data.replace(b"InternalConsole=true", b"InternalConsole=false")
            (stage / name).write_bytes(data)
    dependencies(work)
    archives = {"flash": "flash.rpf", "strings": "strings_d11generic.rpf"}
    for kind, name in archives.items():
        editor(work, kind, game / "game" / name, work / kind)
    # Release the native zstandard module before removing its temporary folder.
    subprocess.run([sys.executable, "-IB", BASE / "resources_windows.py", work,
                    game / "game/content.rpf"], check=True, timeout=180, cwd=work)
    for kind, name in archives.items():
        target = stage / "game" / name
        editor(work, kind, game / "game" / name, work / ("before-" + kind), target)
        core.need(core.digest(target) == core.NATIVE["game/" + name], "Unexpected editor result: " + name)
    core.verified_stage(stage)
    return stage


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "status", "install", "uninstall", "recover"))
    parser.add_argument("--steamapps", type=Path)
    parser.add_argument("--downloads", type=Path, default=BASE)
    args = parser.parse_args()
    apps = (args.steamapps or win.library()).absolute()
    game = apps / "common" / core.TITLE
    print("Steam library:", apps)
    if args.action in ("uninstall", "recover", "status"):
        print(core.operate(args.action, apps))
        return
    core.idle()
    core.check_plugin_path(game)
    status = core.operate("status", apps)
    print(status)
    if status.startswith("native preview"):
        return
    core.need(status.startswith("stock"), "Recover the original installation before continuing.")
    check_tools()
    for pin in (MOD, EDITOR, REDHOOK):
        check_download(args.downloads, pin)
        print("Verified", pin[0])
    core.need(shutil.disk_usage(apps).free >= 2 * 1024**3, "Make 2 GiB available on the game drive.")
    if args.action == "check":
        print("Preflight passed. Editor operation and the in-game menu still need testing.")
        return
    with tempfile.TemporaryDirectory(dir=apps, prefix=".rdr-build-") as temp:
        stage = prepare(game, args.downloads, Path(temp))
        print(core.operate("install", apps, stage))
        print(core.operate("status", apps))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, ImportError, subprocess.SubprocessError,
            zipfile.BadZipFile, KeyError, AssertionError) as exc:
        sys.exit("Stopped. Check status before launching. " + str(exc))
