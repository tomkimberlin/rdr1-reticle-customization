# RDR1 Reticle Customization v1.3.2 for Windows

**Steam build 16471194 only.** This installer builds the menu on your PC from your own Red Dead Redemption files. Already have a working install? Keep it. This update changes how setup reads and verifies files. The in-game mod is unchanged. You don't need a compiler or an existing reader setup.

## Before you start

1. In Steam, check **Properties > Updates** for the build ID. Launch the stock game once. Quit the game and Rockstar Games Launcher, then wait for Steam to show **Play**.
2. Keep a separate backup of your saves, settings and any existing mods. For a new install, start from stock. Stop if another loader or mod uses the same files. Leave Steam launch options and cloud settings alone.
3. Use [64-bit Python 3.12](https://www.python.org/downloads/windows/) and Windows PowerShell with its built-in x86 version. Allow at least 2 GiB free on the game drive. Keep your normal account and security settings. Stop if Windows blocks a script or access to the game folder.

## Install or upgrade

Download the [Windows setup ZIP and SHA256SUMS](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/tag/v1.3.2) into a new folder outside the game. Open PowerShell there. Check the ZIP first.

```powershell
Get-FileHash .\rdr1-reticle-windows-v1.3.2.zip -Algorithm SHA256
```

If it matches the release checksum, extract just the setup ZIP.

```powershell
Expand-Archive .\rdr1-reticle-windows-v1.3.2.zip -DestinationPath .\Reticle
Set-Location .\Reticle
```

The setup folder already contains `rdr1-reticle-customization-v1.2.0.zip`. **Leave it zipped and keep its name.** The Windows installer checks the original file by name and checksum. A message saying `Verified v1.2.0 content` is expected. Use this guide for Windows.

Save just these two additional downloads beside `windows.py`. Keep their original names and **leave all three ZIPs intact**.

| Download | Used for |
| --- | --- |
| [Magic RDR 1.3.10](https://github.com/Foxxyyy/Magic-RDR/releases/download/v1.3.10/MagicRDR_v1.3.10.zip) | Local editor |
| [RedHook v0.8](https://github.com/K3rhos/RedHookSDK/releases/download/v0.8/RedHook.v0.8.zip) | Plug-in loader |

Run this check first. It won't change the game.

```powershell
python -IB windows.py check
```

Use your Python 3.12 executable in place of `python` if needed. If the game is in another Steam library, append `--steamapps "D:\SteamLibrary\steamapps"` to **every** command that runs `windows.py`, using the actual path. From **Installed Files > Browse**, go up two folders to find it.

- **Preflight passed** means the stock files and three ZIPs matched. Check the printed library, then run the command below. Install downloads a checksum-verified Zstandard 0.26.0 wheel from PyPI for temporary use. It verifies all seven outputs before applying them.
- **native preview (backups verified)** means you're already installed. Skip to Play.
- For a different result, stop. Never replace unknown files to force a match.

```powershell
python -IB windows.py install
```

Wait for **native preview (backups verified)**. Keep this folder and the original backups in `steamapps\.rdr-reticle-native-2668510-aiming-preview`. Choose **Steam > Play > Settings > Display**. Move down once from Show Waypoint. A dot or crosshair should appear on the landscape at Reticle Style unless opacity is zero.

## Uninstall

Close the game and launcher. Wait for Steam to show **Play**. In the same Reticle folder run these commands one at a time.

```powershell
python -IB windows.py uninstall
python -IB windows.py status
```

Expect **stock (originals retained)**. The installer restores the original three archives and removes the four add-ons. Your reticle preferences and original backups stay on disk.

If interrupted, check `status` before launching. If it reports **incomplete**, keep all temporary folders and backups, run `python -IB windows.py recover`, then check `status` again. If anything is missing or doesn't match, stop. Don't edit the journal or use another player's files.

## Ask an agent

> Install RDR1 Reticle Customization v1.3.2 from https://github.com/tomkimberlin/rdr1-reticle-customization/releases/tag/v1.3.2 using its Windows guide. Keep the included mod ZIP intact. Confirm my OS, owned Steam build and idle game. Verify the setup checksum and all required downloads. Preserve saves, settings, launch options and backups. Run check first. Stop on a mismatch, blocked tool, conflicting mod or missing prerequisite. Never request secrets, upload game files or weaken security. Verify status and backups and explain how to uninstall.

## Test scope

The v1.3.2 installer passed synthetic setup, repeat, removal and recovery checks. The editor test used simulated directory entries. This version has not had a fresh Windows game test.

The [previous installer and plug-in](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/tag/v1.3.1) were tested as separate downloads on Windows 11 x64 with CPython 3.12.14, PowerShell extraction and normal online Steam Play. The test covered installation from stock, a repeat install, Dot and Classic previews on first focus, all seven controls, uninstall, stock file hashes and a stock relaunch to the title. No save was loaded. The live test used a local setup ZIP and the full Python executable path. Browser download handling, Offline Mode and other builds are unverified.
