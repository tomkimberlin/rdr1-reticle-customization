"""Verify local v1.2.0 ZIPs and run the unmodified release installer for Linux."""

import argparse
import hashlib
import io
import os
import platform
import subprocess
import sys
import sysconfig
import tempfile
import urllib.request
import zipfile
from pathlib import Path

NAME = "rdr1-reticle-customization"
MOD = (NAME + "-v1.2.0.zip", "8b159f705fea1cfcdd719a8ad76909d636905d27b9340551eb2c458a66232055")
TOOLS = (NAME + "-v1.1.1.zip", "81994b1eab9b156b379f1c457c500ed21bceb1bb11ba565932571b05af55430d")
LOADER = ("RedHook.v0.8.zip", "0e6b2a49ee27c8ff074747e045281082881477257d071f35e88dd5812cf4674f")
LIMIT = 16 * 1024 * 1024

# Only install needs these wheels. Pin the same versions as requirements.txt.
WHEELS = {
    "crypto": (
        "7f/7d/a74530a42baf534d774141062292abc6781c1ab93dc5bcabb0c8c977ab9a/pycryptodome-4.7.0-cp39-abi3-manylinux2014_x86_64.manylinux_2_17_x86_64.whl",
        "54148a0ff83d0996fcff857f7889c8b33f7d702d96eab10ec2bc503875297f4b",
    ),
    11: (
        "1f/cb/44c204803612660ff02c46b30d06932cd5a9d6b359a4394212800a3978ca/zstandard-0.26.0-cp311-cp311-manylinux2014_x86_64.manylinux_2_17_x86_64.whl",
        "419d5f49c3953c9b2989b2bfc105db06e7f0537546384ef0b8be158f5b24adf4",
    ),
    12: (
        "53/6e/4cc1b4236b8bd6c73b0145541459bce47dffe090ef71050bf26e07dab298/zstandard-0.26.0-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.whl",
        "9ee8f2c780ebbb80bc8e801f27a75d47a9472a278fc2135cca7cec4656e53b34",
    ),
    13: (
        "ed/7b/9b38d63008808d7745531bb43633f2310bcfc19c4693b57743f5461f864b/zstandard-0.26.0-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.whl",
        "11a4300b83d33dc531e33f2680750ed336af385c0b8a28152aa8b05cdfd92e82",
    ),
    14: (
        "45/7c/eb029d95cf2df1d01061f804632916072a159d5ad7cdc9749fa8b12cb87a/zstandard-0.26.0-cp314-cp314-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl",
        "a09cc4fdc5551e8bd28a560f74f294ec484b42c2d26de9dd14c9ae5782ab207c",
    ),
}


def library(home, chosen):
    roots = [chosen] if chosen else [
        home / p / "steamapps" for p in (
            ".local/share/Steam", ".steam/steam", ".var/app/com.valvesoftware.Steam/data/Steam"
        )
    ]
    found = {p.resolve() for p in roots if (p / "appmanifest_2668510.acf").is_file()}
    if len(found) != 1:
        raise ValueError("Expected one RDR1 library. Specify --steamapps /path/to/steamapps.")
    return found.pop()


def verified(stream, name, expected):
    data = stream.read(LIMIT + 1)
    if len(data) > LIMIT or hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("Wrong SHA-256 for " + name)
    return data


def local(folder, pin):
    name, digest = pin
    path = folder / name
    if path.is_symlink() or not path.is_file():
        raise ValueError("Place the original " + name + " beside this script.")
    with path.open("rb") as stream:
        return verified(stream, name, digest)


def dependencies(work, minor):
    for key in ("crypto", minor):
        path, digest = WHEELS[key]
        url = "https://files.pythonhosted.org/packages/" + path
        with urllib.request.urlopen(url, timeout=30) as stream:
            data = verified(stream, Path(path).name, digest)
        with zipfile.ZipFile(io.BytesIO(data)) as wheel:
            wheel.extractall(work / "deps")


def run(work, script, *args):
    # Use only the verified kit and temporary wheels. Never run a shell.
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env.update(PYTHONNOUSERSITE="1", PYTHONPATH=str(work / "deps"))
    result = subprocess.run(
        [sys.executable, "-B", "-S", script, *args], cwd=work / NAME,
        env=env, stdout=subprocess.PIPE, text=True, check=True,
    )
    print(result.stdout.strip())
    return result.stdout.strip()


def execute(action, folder, apps, reader):
    print("Steam library:", apps, flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        if os.pathsep in str(work):
            raise ValueError("Choose a temporary directory without a colon.")
        # Extract only from bytes that passed the pinned digest, never reopen a path.
        with zipfile.ZipFile(io.BytesIO(local(folder, MOD))) as kit:
            kit.extractall(work)
        if action in ("status", "uninstall"):
            run(work, "installer.py", action, apps)
            return
        status = run(work, "installer.py", "status", apps)
        if status == "native preview (backups verified)":
            return
        if not status.startswith("stock "):
            raise ValueError("Check INSTALL.md for recovery before installing.")
        if not reader or not (reader / "Magic_RDR/Application/AppGlobals.cs").is_file():
            raise ValueError("Use --reader with your existing authorized reader directory.")
        reader = reader.resolve()
        with zipfile.ZipFile(io.BytesIO(local(folder, TOOLS))) as tools:
            for name in ("archive.py", "build_resources.py"):
                tools.extract(NAME + "/build/tools/" + name, work)
        runtime = work / LOADER[0]
        runtime.write_bytes(local(folder, LOADER))
        if action == "check":
            print("ZIPs and stock files verified. Reader contents, active processes and runtime not tested.")
            return
        print("Downloading two pinned Python wheels from PyPI for this install.", flush=True)
        dependencies(work, sys.version_info.minor)
        run(work, "setup.py", apps, runtime, reader)
        if run(work, "installer.py", "status", apps) != "native preview (backups verified)":
            raise ValueError("Check INSTALL.md for recovery. Keep the game closed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "install", "status", "uninstall"))
    parser.add_argument("--steamapps", type=Path)
    parser.add_argument("--reader", type=Path)
    args = parser.parse_args()
    if sys.platform != "linux" or sys.version_info < (3, 11):
        parser.error("Linux with Proton and Python 3.11+ required. No native Windows install.")
    if args.action in ("install", "check") and (
        sys.implementation.name != "cpython" or sys.version_info.minor not in WHEELS
        or sysconfig.get_config_var("Py_GIL_DISABLED") or platform.machine() != "x86_64"
        or platform.libc_ver()[0] != "glibc"
    ):
        parser.error("Use standard CPython 3.11–3.14 on x86-64 glibc Linux.")
    apps = library(Path.home(), args.steamapps)
    execute(args.action, Path(__file__).resolve().parent, apps, args.reader)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, subprocess.CalledProcessError) as e:
        sys.exit("Stopped. " + str(e))
