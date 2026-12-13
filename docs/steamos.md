# SteamOS with Python 3.14 and no pip

Use this in place of step 3 of the [install guide](../INSTALL.md) on x86-64 SteamOS with standard CPython 3.14. Complete steps 1 and 2 and the applicable upgrade instructions first. Open a terminal in the extracted release directory. Adjust the steamapps path if the game lives on another drive.

The commands fetch two pinned Linux wheels from PyPI, verify each download and unpack them into a temporary directory. They leave the system Python and SteamOS filesystem protection alone. The setup program runs locally. Stop if any check fails.

```bash
(
set -eu
python3 -c 'import platform, sys, sysconfig; assert platform.machine() == "x86_64" and sys.implementation.name == "cpython" and sys.version_info[:2] == (3, 14) and not sysconfig.get_config_var("Py_GIL_DISABLED")'
APPS="$(realpath "$HOME/.local/share/Steam/steamapps")"
sha256sum -c SHA256SUMS
sha256sum -c TOOLCHAIN.sha256
deps="$(mktemp -d)"
trap 'rm -rf -- "$deps"' EXIT
curl --fail --location --output "$deps/pycryptodome.whl" 'https://files.pythonhosted.org/packages/7f/7d/a74530a42baf534d774141062292abc6781c1ab93dc5bcabb0c8c977ab9a/pycryptodome-4.7.0-cp39-abi3-manylinux2014_x86_64.manylinux_2_17_x86_64.whl'
printf '%s  %s\n' '54148a0ff83d0996fcff857f7889c8b33f7d702d96eab10ec2bc503875297f4b' "$deps/pycryptodome.whl" | sha256sum -c -
python3 -m zipfile -e "$deps/pycryptodome.whl" "$deps/packages"
curl --fail --location --output "$deps/zstandard.whl" 'https://files.pythonhosted.org/packages/45/7c/eb029d95cf2df1d01061f804632916072a159d5ad7cdc9749fa8b12cb87a/zstandard-0.26.0-cp314-cp314-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl'
printf '%s  %s\n' 'a09cc4fdc5551e8bd28a560f74f294ec484b42c2d26de9dd14c9ae5782ab207c' "$deps/zstandard.whl" | sha256sum -c -
python3 -m zipfile -e "$deps/zstandard.whl" "$deps/packages"
PYTHONPATH="$deps/packages" python3 setup.py "$APPS" "$(realpath -e "$HOME/Downloads/RedHook.v0.8.zip")" "$(realpath -e "$HOME/Downloads/Magic-RDR")"
)
```

Continue with [step 4](../INSTALL.md). The [status check](../INSTALL.md#check-the-installation) and [uninstall command](../INSTALL.md#uninstall) work in a fresh terminal from the extracted release folder.
