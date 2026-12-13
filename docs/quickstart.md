# Review the v1.2.0 setup helper

This is a **draft** for standard CPython 3.11–3.14 on x86-64 Linux with glibc. [Use the released guide](../INSTALL.md) for the current version. Windows is unsupported.

1. Read [Before you download](../INSTALL.md#before-you-download). You still need an existing authorized reader setup. Back up your preferences, saves and launch options and close the game and launcher.
2. Put the reviewed `quickstart.py` beside the [three official ZIPs](../INSTALL.md#prepare-the-tools) in a fresh folder. Leave them zipped. Open a terminal there.
3. Replace the example reader path with your own and check the printed Steam library path. If the game is in another library, add `--steamapps "/your/library/steamapps"` to every command.

```sh
python3 -I quickstart.py check --reader "$HOME/Downloads/Magic-RDR"
```

The check runs offline. It verifies the downloads and stock files and checks the reader directory layout. It cannot tell whether the reader works. A matching installation only needs the v1.2.0 ZIP. For any other mod, follow [Upgrade](../INSTALL.md#upgrade) first. Stop on errors.

4. To install, run the next command. It downloads two pinned Python wheels from PyPI, verifies their hashes and unpacks them in a temporary folder. The original v1.2.0 installer creates the backups and checks all seven files. No pip or system installation is needed.

```sh
python3 -I quickstart.py install --reader "$HOME/Downloads/Magic-RDR"
```

5. Look for **native preview (backups verified)**. Follow [Launch](../INSTALL.md#launch) for Proton. The helper leaves Steam options alone.

Keep the script and v1.2.0 ZIP. Check status offline with `python3 -I quickstart.py status`. To remove the mod, close the game and launcher and run `python3 -I quickstart.py uninstall`. Check status for **stock** and restore your previous launch options. For interrupted writes, keep all backups and follow [Recovery](../INSTALL.md#recover-an-interrupted-installation) using the matching extracted release.

## Review checks

Run `python3 -IB tests/quickstart.py` with Python 3.11+ on Linux or macOS. The tests use synthetic ZIPs, game files and reader output with the existing installation transaction code. They do not start Steam. A clean Linux run with an authorized reader and an in-game check are still needed before release.
