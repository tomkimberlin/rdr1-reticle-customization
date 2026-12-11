# Install on Steam for Linux

For the single-player Steam edition of Red Dead Redemption, app 2668510, build 16471194. Close the game and Rockstar Games Launcher before installation or removal. Start with an unmodified copy. Keep a separate backup of your saves and any custom launch options.

1. Download and extract [rdr1-reticle-sliders-v1.0.0.zip](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/tag/v1.0.0). Keep this page open. The guide inside the ZIP groups the status check and uninstall command together. Copying both removes the mod. The GitHub source archives require [compiling the plug-in](BUILD.md) first.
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

If any check fails, stop here. If you see a checksum mismatch, extract a fresh release ZIP into an empty folder. The installer verifies the exact input files and generates the modified archives locally. It keeps the original files in `.rdr-reticle-native-2668510-r6` inside steamapps. Keep this folder for removal. Never upload it or your modified archives.

4. In Steam → Red Dead Redemption → Properties → General, save any existing launch options first. If the field is empty enter the following. If you already use a loader or other options, resolve compatibility before proceeding.

```text
WINEDLLOVERRIDES="winmm=n,b" %command%
```

5. Launch normally through Steam. Open Settings → Display at the title screen or Pause → Options → Display in a game. The two sliders are below Help Text Scale. New installations start at 100% for both. If the labels appear without working sliders, close the game, check your launch option and [check the installation](#check-the-installation).

## Check the installation

Run this from the extracted release folder. It checks the files and backups without changing them.

```sh
APPS="$(realpath "$HOME/.local/share/Steam/steamapps")" &&
python3 installer.py status "$APPS"
```

* **native r6 (backups verified)** means the mod is installed.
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
