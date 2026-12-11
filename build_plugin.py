"""Compile into a new private folder from an external, pinned RedHook import library."""

import argparse
import hashlib
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LIB = "fd1542917e5383a403faa25951c0ca027e42aabc64e2766edd672a1b8d8bd4ee"


def build(cc, lib, out):
    if out.exists() or out.is_symlink():
        raise FileExistsError("Choose a new output directory")
    if hashlib.sha256(lib.read_bytes()).hexdigest() != LIB:
        raise ValueError("Unsupported RedHook import library")
    with tempfile.TemporaryDirectory(dir=out.parent) as directory:
        d = Path(directory) / "plugin"
        d.mkdir(mode=0o700)
        subprocess.run(
            [
                cc,
                "-std=c17",
                "-Os",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-shared",
                "-Wl,--no-insert-timestamp",
                "-Wl,-Map," + str(d / "plugin.map"),
                "-s",
                str(ROOT / "src/plugin.c"),
                str(lib),
                "-lbcrypt",
                "-o",
                str(d / "ReticleSettings.red"),
            ],
            check=True,
        )
        print(
            "Plug-in SHA-256",
            hashlib.sha256((d / "ReticleSettings.red").read_bytes()).hexdigest(),
        )
        if out.exists() or out.is_symlink():
            raise FileExistsError("Output path became occupied")
        os.rename(d, out)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("compiler")
    a.add_argument("library", type=Path)
    a.add_argument("new_output", type=Path)
    q = a.parse_args()
    build(q.compiler, q.library, q.new_output)
