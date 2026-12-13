# Install on Steam for Linux

Use the single-player Steam edition of Red Dead Redemption, app 2668510, build 16471194, on Linux with Proton. The installer does not run on native Windows. Keep a separate backup of your saves, preferences and existing launch options.

## Prepare the tools

Check these requirements **before removing an existing installation**. You need the same working owner-local reader environment as v1.1.1, the original [RedHook.v0.8.zip](https://github.com/K3rhos/RedHookSDK/releases/download/v0.8/RedHook.v0.8.zip) and a clean copy of the mod’s two v1.1.1 build helpers. The update does not include an archive reader, game files or a loader. Use only tools and game files you are authorized to use. If the reader environment is unavailable, stop here.

1. Download [rdr1-reticle-customization-v1.2.0.zip](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/download/v1.2.0/rdr1-reticle-customization-v1.2.0.zip) and [SHA256SUMS](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/download/v1.2.0/SHA256SUMS) into an empty folder. The GitHub source archives require [compiling the plug-in](BUILD.md) first.
2. Place the [original v1.1.1 ZIP](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/download/v1.1.1/rdr1-reticle-customization-v1.1.1.zip) in that folder as well. It is used only for two unchanged project helpers. Leave your old installation, original mod folder and backups separate. Open a terminal in the download folder and run this check. It creates a new folder and stops if one already exists.

```sh
(
set -eu
sha256sum -c SHA256SUMS
printf '%s  %s\n' '81994b1eab9b156b379f1c457c500ed21bceb1bb11ba565932571b05af55430d' 'rdr1-reticle-customization-v1.1.1.zip' | sha256sum -c -
mkdir reticle-1.2.0
unzip -q rdr1-reticle-customization-v1.2.0.zip -d reticle-1.2.0
unzip -q rdr1-reticle-customization-v1.1.1.zip 'rdr1-reticle-customization/build/tools/*.py' -d reticle-1.2.0
cd reticle-1.2.0/rdr1-reticle-customization
sha256sum -c SHA256SUMS
sha256sum -c TOOLCHAIN.sha256
)
```

Stop if any check fails. Keep the verified folder for status, removal and recovery.

## Upgrade

Close the game and Rockstar Games Launcher. **For v1.1.0 or v1.1.1**, use [the matching uninstall command](https://github.com/tomkimberlin/rdr1-reticle-customization/blob/v1.1.1/INSTALL.md#uninstall) in the old folder. Confirm its status reads **stock**. Keep `ReticleSettings/aiming.ini` and the original backups. The four existing choices carry over. Outline defaults to On, Thickness to Normal and Classic Gap to 20%.

**Upgrading from v1.0.0?** Close the game and launcher. Use the [v1.0.0 uninstall command](https://github.com/tomkimberlin/rdr1-reticle-customization/blob/0f9f8e1fb8357245bfe0c95468cbb8e5cfdc6334/INSTALL.md#uninstall) from your old release folder first. Keep `ReticleSettings/settings.ini` and the existing Proton option if it matches step 4. The new mod reads your old size and opacity until you save a new choice in `ReticleSettings/aiming.ini`. If the old installer cannot restore stock files, stop and check its original backup.

## Install

3. With the game and launcher closed, open a terminal inside `reticle-1.2.0/rdr1-reticle-customization`. Use Python 3.11 or newer with pip and venv. [SteamOS with Python 3.14 and no pip](docs/steamos.md) has separate instructions for this step. Adjust the default library and prerequisite paths below to point to your real local files. The Steam directory must contain `appmanifest_2668510.acf`. Leave the runtime ZIP intact.

```sh
(
set -eu
APPS="$(realpath -e "$HOME/.local/share/Steam/steamapps")"
RUNTIME="$(realpath -e "$HOME/Downloads/RedHook.v0.8.zip")"
READER="$(realpath -e "$HOME/Downloads/Magic-RDR")"
sha256sum -c SHA256SUMS
sha256sum -c TOOLCHAIN.sha256
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python setup.py "$APPS" "$RUNTIME" "$READER"
)
```

The installer checks the game and all seven locally prepared files. It keeps originals in `.rdr-reticle-native-2668510-aiming-preview` inside steamapps. Keep that folder for removal. Never share game files or backups. Stop if setup reports an error.

4. In Steam → Red Dead Redemption → Properties → General, save any existing launch options. If the field is empty enter the following. Keep the same line if already set. Resolve any conflict with other loaders or launch options first.

```text
WINEDLLOVERRIDES="winmm=n,b" %command%
```

5. Launch normally through Steam. Open **Settings → Display** at the title screen. Move down from Show Waypoint to **Reticle Style**. The landscape and reticle should appear together unless opacity is zero. Classic Gap is farther down. If controls are unresponsive, close the game, check the launch option and [check the installation](#check-the-installation).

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

## Return to v1.1.1

Use this only to switch back to [v1.1.1](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/tag/v1.1.1). Normal with Outline On and the original 20% gap saves in v1.1.1 format. Other choices add fields that v1.1.1 cannot read. Skipping conversion in that case makes the older plug-in load defaults.

First uninstall this build and verify stock files. Keep the game and launcher closed. From **this build’s folder**, run the following command before installing v1.1.1.

```sh
APPS="$(realpath "$HOME/.local/share/Steam/steamapps")" &&
python3 installer.py downgrade-prefs "$APPS"
```

It keeps size, opacity, style and color. If conversion is needed it saves your exact six- or seven-field file in the installer backup folder under `prefs-<backup ID>/aiming.ini` and prints its SHA-256 backup ID. Keep the ID and folder. If the command is interrupted, run it again. If it already completed, the ID is also in the folder name. Install v1.1.1 with that release’s own tools.

To recover the additional choices later, uninstall v1.1.1, verify stock files and return to this build’s folder. Replace the placeholder with the saved ID.

```sh
APPS="$(realpath "$HOME/.local/share/Steam/steamapps")" &&
python3 installer.py restore-prefs "$APPS" --backup "YOUR_BACKUP_ID"
```

Restore stops if the common settings changed. To keep your newer edits, skip restore and select thickness, outline and gap again after installing the new build.

## Recover an interrupted installation

If the status check reports **incomplete**, keep the game and launcher closed. Recovery restores the files from before installation. It also removes a working mod if run on a complete install.

```sh
APPS="$(realpath "$HOME/.local/share/Steam/steamapps")" &&
python3 installer.py recover "$APPS"
```

Check the status again and restore your previous launch options before playing without the mod.

### If recovery cannot verify a partial copy

Keep the game closed and preserve the hidden backup and build folders in steamapps. Use these tools from a clean copy of the matching installer folder. New installations record the source build folder before writing each file. Recovery checks the installation, backups, temporary file identity and contents before removing a partial copy.

If an interrupted v1.2.0 installation needs its original build folder, use the steps below. For v1.1.0 or v1.1.1 use the [matching recovery guide](https://github.com/tomkimberlin/rdr1-reticle-customization/blob/v1.1.1/INSTALL.md#recover-an-interrupted-installation). Find the exact `.rdr-build-…/stage` directory created by that installation under steamapps. It contains `game`, `ReticleSettings.red` and the loader files. Set `STAGE` to its full, real path. Do not guess if there is more than one possible folder. Check it first.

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
