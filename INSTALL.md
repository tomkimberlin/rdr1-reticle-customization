# Install on Linux or SteamOS (v1.3.2)

**On Windows?** Follow the [Windows setup and uninstall guide](windows/WINDOWS.md).

[Linux and SteamOS](#before-you-download) · [Windows](#windows) · [Upgrade](#upgrade) · [Status](#check-the-installation) · [Uninstall](#uninstall) · [Rollback](#return-to-v111) · [Recovery](#recover-an-interrupted-installation)

## Before you download

Already running the working Proton mod? No reinstall is needed. [v1.3.2](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/tag/v1.3.2) reduces file reads during setup. The in-game mod is unchanged. [Test coverage](docs/verification.md)

This guide covers the single-player Steam edition on **Linux with Proton**. On SteamOS, switch to Desktop Mode and use Konsole.

1. In Steam, open **Red Dead Redemption → Properties → Updates** and check the build ID. Only **16471194** is supported. To locate the library, choose **Installed Files → Browse**. From the game folder, go up twice to `steamapps`. Look for `appmanifest_2668510.acf`.
2. **Check the reader first.** v1.3.2 needs the existing local [Magic RDR](https://github.com/Foxxyyy/Magic-RDR) source folder used by the v1.1.1 builder. The Windows editor executable alone won’t work. If you don't already have a working, authorized reader setup, **stop here**. There is no verified fresh reader setup in this guide. Never enter credentials or use a stranger’s modified game files.
3. Check `python3 --version` for Python 3.11 or newer. You’ll need `unzip`, `sha256sum`, pip and venv. Standard x86-64 SteamOS with Python 3.14 has a [no-pip option](docs/steamos.md).
4. Close the game and Rockstar Games Launcher. Back up saves, preferences and existing launch options separately. If another loader or mod changes the same files, resolve that conflict first. Keep the original installer and backups if upgrading.

[What was tested](docs/verification.md) covers the Proton menu and the separate offline installation checks.

## Ask an agent

> Install RDR1 Reticle Customization v1.3.2 from https://github.com/tomkimberlin/rdr1-reticle-customization/releases/tag/v1.3.2 using the Linux / SteamOS guide. Verify my own Steam build, idle game and launcher, existing authorized reader, checksums, dependencies and backups first. Leave working installs, saves, settings and cloud sync intact. Ask before launch option changes. Stop on missing or conflicting files. Never request secrets, disable protections or share game files. Verify status and show me how to uninstall.

## Windows

Use the [Windows v1.3.2 installer](windows/WINDOWS.md). Its package includes the mod. Skip the Proton commands and launch option below.

## Prepare the tools

**Linux and SteamOS only from here on.**

Save [SHA256SUMS](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/download/v1.3.2/SHA256SUMS) and these three ZIPs together in a new folder outside the game. Leave them zipped. Use the named release downloads instead of GitHub’s **Source code** links.

| Download | Why you need it |
| --- | --- |
| [Reticle Customization v1.3.2](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/download/v1.3.2/rdr1-reticle-linux-steamos-v1.3.2.zip) | The plug-in, installer and recovery tools |
| [Archived build tools](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/download/v1.1.1/rdr1-reticle-customization-v1.1.1.zip) | Only two pinned Python helpers are extracted from this older ZIP. Do not run its installer. |
| [RedHook v0.8](https://github.com/K3rhos/RedHookSDK/releases/download/v0.8/RedHook.v0.8.zip) | The separate loader used by the plug-in |

Open a terminal in that folder. This block verifies the three downloads, extracts only the mod and its two helpers, then checks the extracted files. It leaves the game untouched. The release checksum file lists both platform packages. Only the Linux / SteamOS entry is needed here.

```sh
(
set -eu
grep -F '  rdr1-reticle-linux-steamos-v1.3.2.zip' SHA256SUMS | sha256sum -c -
sha256sum -c - <<'HASHES'
81994b1eab9b156b379f1c457c500ed21bceb1bb11ba565932571b05af55430d  rdr1-reticle-customization-v1.1.1.zip
0e6b2a49ee27c8ff074747e045281082881477257d071f35e88dd5812cf4674f  RedHook.v0.8.zip
HASHES
mkdir reticle-1.3.2
unzip -q rdr1-reticle-linux-steamos-v1.3.2.zip -d reticle-1.3.2
unzip -q rdr1-reticle-customization-v1.1.1.zip 'rdr1-reticle-customization/build/tools/*.py' -d reticle-1.3.2
cd reticle-1.3.2/rdr1-reticle-customization
sha256sum -c SHA256SUMS
sha256sum -c TOOLCHAIN.sha256
)
```

**Stop on any error.** If the output folder already exists, keep it and use a fresh download folder. Keep the verified folder for removal and recovery. For a first install, skip to [Install](#install).

## Upgrade

Close the game and Rockstar Games Launcher. **For v1.1.0 or v1.1.1**, use [the matching uninstall command](https://github.com/tomkimberlin/rdr1-reticle-customization/blob/v1.1.1/INSTALL.md#uninstall) in the old folder. Confirm its status reads **stock**. Keep `ReticleSettings/aiming.ini` and the original backups. The four existing choices carry over. Outline defaults to On, Thickness to Normal and Classic Gap to 20%.

**Upgrading from v1.0.0?** Close the game and launcher. Use the [v1.0.0 uninstall command](https://github.com/tomkimberlin/rdr1-reticle-customization/blob/0f9f8e1fb8357245bfe0c95468cbb8e5cfdc6334/INSTALL.md#uninstall) from your old release folder first. Keep `ReticleSettings/settings.ini` and the existing Proton option if it matches [Launch](#launch). The new mod reads your old size and opacity until you save a new choice in `ReticleSettings/aiming.ini`. If the old installer cannot restore stock files, stop and check its original backup.

## Install

Stay in the folder with the three ZIPs. The commands assume Steam’s default library and an existing reader in `~/Downloads/Magic-RDR`. Edit the **APPS** and **READER** paths if yours differ. Keep the quotation marks around paths with spaces.

**SteamOS without pip** — use [these steps](docs/steamos.md) instead of this block, then continue with [Launch](#launch).

**Linux or SteamOS with pip** — this creates a local Python environment, installs two pinned dependencies from PyPI and runs setup. No administrator access is needed.

```sh
(
set -eu
APPS="$(realpath -e "$HOME/.local/share/Steam/steamapps")"
READER="$(realpath -e "$HOME/Downloads/Magic-RDR")"
RUNTIME="$(realpath -e RedHook.v0.8.zip)"
cd reticle-1.3.2/rdr1-reticle-customization
python3 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: -r requirements.txt
.venv/bin/python setup.py "$APPS" "$RUNTIME" "$READER"
python3 installer.py status "$APPS"
)
```

Look for **native preview (backups verified)**. Keep the original file backups in `.rdr-reticle-native-2668510-aiming-preview` under `steamapps`. If setup stops, [check status](#check-the-installation) before trying again.

## Launch

In Steam → Red Dead Redemption → Properties → General, save your existing launch options. If the field is empty, paste this line to load RedHook through Proton. Leave an identical line in place. If the field contains something else, stop and check compatibility before replacing anything.

```text
WINEDLLOVERRIDES="winmm=n,b" %command%
```

Press **Play**. Open **Settings → Display** at the title screen. Move down from Show Waypoint to **Reticle Style**. The preview should show the reticle unless opacity is zero. No save is needed.

## Check the installation

For every command below, open a terminal inside `reticle-1.3.2/rdr1-reticle-customization` and adjust the Steam library path if needed. Status and removal need only Python. The status command checks files and backups without changing them.

```sh
APPS="$(realpath "$HOME/.local/share/Steam/steamapps")" &&
python3 installer.py status "$APPS"
```

* **native preview (backups verified)** means all seven mod files match and the original backup is intact.
* **stock** means the original game files are in place.
* **incomplete** means you should [recover the original files](#recover-an-interrupted-installation) before launching.

Never share generated game files or your backups. If Steam updated the game or another mod changed a tracked file, keep the backup and check the installed build. The installer refuses to overwrite unfamiliar files.

## Uninstall

Close the game and Rockstar Games Launcher. Run this from the extracted release folder only when you want to remove the mod.

```sh
APPS="$(realpath "$HOME/.local/share/Steam/steamapps")" &&
python3 installer.py uninstall "$APPS"
```

After removal succeeds, [check status](#check-the-installation) for **stock** and restore your exact previous Steam launch options. Your reticle preferences and recovery folder stay in place.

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

If an interrupted v1.3.2, v1.3.1 or v1.2.0 installation needs its original build folder, use the steps below. For v1.1.0 or v1.1.1 use the [matching recovery guide](https://github.com/tomkimberlin/rdr1-reticle-customization/blob/v1.1.1/INSTALL.md#recover-an-interrupted-installation). Find the exact `.rdr-build-…/stage` directory created by that installation under steamapps. It contains `game`, `ReticleSettings.red` and the loader files. Set `STAGE` to its full, real path. Do not guess if there is more than one possible folder. Check it first.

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
