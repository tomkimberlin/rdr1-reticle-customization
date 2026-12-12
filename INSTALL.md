# Install on Steam for Linux

The bundled installer is for Linux with Proton only. Native Windows is untested. Use the single-player Steam edition of Red Dead Redemption, app 2668510, build 16471194. Close the game and Rockstar Games Launcher before installation or removal. Start with an unmodified copy. Keep a separate backup of your saves and any custom launch options.

**Already using v1.1.0?** The v1.1.1 tools use the same plug-in, archives and preferences. If the game works, keep playing. Extract the new tools in their own folder for future status checks, recovery or removal.

**Upgrading from v1.0.0?** Close the game and launcher. Use the [v1.0.0 uninstall command](https://github.com/tomkimberlin/rdr1-reticle-customization/blob/0f9f8e1fb8357245bfe0c95468cbb8e5cfdc6334/INSTALL.md#uninstall) from your old release folder first. Keep `ReticleSettings/settings.ini` and the existing Proton option if it matches step 4. The new mod reads your old size and opacity until you save a new choice in `ReticleSettings/aiming.ini`. If the old installer cannot restore stock files, stop and check its original backup.

1. Download and extract [rdr1-reticle-customization-v1.1.1.zip](https://github.com/tomkimberlin/rdr1-reticle-customization/releases). The GitHub source archives require [compiling the plug-in](BUILD.md) first.
2. Download [RedHook.v0.8.zip](https://github.com/K3rhos/RedHookSDK/releases/download/v0.8/RedHook.v0.8.zip) to Downloads. Leave it zipped. Get the [Magic RDR source](https://github.com/Foxxyyy/Magic-RDR/archive/bc2b939b5f53de81450391fe834d2e35f97a982a.zip) and extract the directory as `~/Downloads/Magic-RDR`. It should contain `Magic_RDR/Application/AppGlobals.cs`. The builder reads archive-format data from this copy. It does not launch the editor.
3. Open a terminal in the extracted release folder. The commands below use Steam’s default library. If the game is on another drive, replace `$HOME/.local/share/Steam/steamapps` in each command block with the folder containing `appmanifest_2668510.acf`.

Use Python 3.11 or newer with pip and venv. For [SteamOS with Python 3.14 and no pip](docs/steamos.md), follow the linked instructions instead of running this block.

```sh
(
set -eu
APPS="$(realpath "$HOME/.local/share/Steam/steamapps")"
sha256sum -c SHA256SUMS
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python setup.py "$APPS" "$HOME/Downloads/RedHook.v0.8.zip" "$HOME/Downloads/Magic-RDR"
)
```

If any check fails, stop here. If you see a checksum mismatch, extract a fresh release ZIP into an empty folder. The installer verifies the exact input files and generates the modified archives locally. It keeps the original files in `.rdr-reticle-native-2668510-aiming-preview` inside steamapps. Keep this folder for removal. Never upload it or your modified archives.

4. In Steam → Red Dead Redemption → Properties → General, save any existing launch options first. If the field is empty enter the following. If you already use a loader or other options, resolve compatibility before proceeding.

```text
WINEDLLOVERRIDES="winmm=n,b" %command%
```

5. Launch normally through Steam. Open Settings → Display at the title screen or Pause → Options → Display in a game. Find **Aiming Reticle** below Kill Effect. New installations start with Dot, Default, 100% size and 100% opacity. If the labels appear without working sliders, close the game, check your launch option and [check the installation](#check-the-installation).

## Check the installation

Run this from the extracted release folder. It checks the files and backups without changing them.

```sh
APPS="$(realpath "$HOME/.local/share/Steam/steamapps")" &&
python3 installer.py status "$APPS"
```

* **native preview (backups verified)** means all seven mod files match and the original backup is intact.
* **stock** means the original game files are in place.
* **incomplete** means you should [recover the original files](#recover-an-interrupted-installation) before launching.

If Steam updated the game or another mod changed a tracked file, keep the backup and check the installed build. The installer refuses to overwrite unfamiliar files.

## Uninstall

Close the game and Rockstar Games Launcher. Run this from the extracted release folder only when you want to remove the mod.

```sh
APPS="$(realpath "$HOME/.local/share/Steam/steamapps")" &&
python3 installer.py uninstall "$APPS"
```

After removal succeeds, restore your exact previous Steam launch options. Your reticle preferences and recovery folder stay in place.

## Recover an interrupted installation

If the status check reports **incomplete**, keep the game and launcher closed. Recovery restores the files from before installation. It also removes a working mod if run on a complete install.

```sh
APPS="$(realpath "$HOME/.local/share/Steam/steamapps")" &&
python3 installer.py recover "$APPS"
```

Check the status again and restore your previous launch options before playing without the mod.

### If recovery cannot verify a partial copy

Keep the game closed and preserve the hidden backup and build folders in steamapps. Use these tools from a fresh v1.1.1 release folder. New installations record the source build folder before writing each file. Recovery checks the installation, backups, temporary file identity and contents before removing a partial copy.

An interrupted v1.1.0 installation may require the original build folder. Find the exact `.rdr-build-…/stage` directory created by that installation under steamapps. It contains `game`, `ReticleSettings.red` and the loader files. Set `STAGE` to its full, real path. Do not guess if there is more than one possible folder. Check it first.

```sh
APPS="$(realpath "$HOME/.local/share/Steam/steamapps")" &&
python3 installer.py status "$APPS" --stage "${STAGE:?Set the original stage path}"
```

Only if status reports **incomplete** and you want to return the game to stock, run this in the same terminal.

```sh
python3 installer.py recover "${APPS:?Set the steamapps path}" --stage "${STAGE:?Set the original stage path}"
```

Check status again. The tools check all seven staged files against the release hashes before trusting a partial installation copy. If a required source is missing, the temporary file cannot be identified, or any hash differs, stop. Keep the files intact for inspection. Never remove a pending file, edit the journal or point recovery at another installation.

## Library paths and Steam reinstalls

Use the real steamapps directory, as in the commands above. The plug-in requires its full Windows path through `ReticleSettings.red` to be shorter than 195 UTF-16 code units. The installer estimates this using Proton’s Z: drive. A different drive mapping can change the actual length. If the path is too long, choose a shorter Steam library location. A shortcut or symlink does not shorten the resolved path.

Before moving or reinstalling, close the game and launcher, [uninstall the mod](#uninstall) in its original library and verify **stock**. Preserve the backup folder outside steamapps before reusing the library for a fresh installation. Let Steam move the game and check the new location before installing again.

If you already moved or reinstalled and see **Backup belongs to another installation**, confirm the library path. The journal checks the original game directory’s filesystem identity. A new directory can have the same name and different contents. Keep the old folder and its backup together. If the original installation still exists, run status there first. Otherwise preserve both copies and use a separate clean Steam library with the supported build, or get help identifying the files before making changes. Never transplant a backup or change its directory identifier.
