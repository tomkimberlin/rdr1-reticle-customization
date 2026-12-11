# Red Dead Redemption 1 Reticle Customization

Make the aiming dot easier to see, or soften it so it covers less of your target. Open **Pause → Options → Display** and adjust **Reticle Size** and **Reticle Opacity** with the game’s own sliders.

[Download v1.0.0](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/download/v1.0.0/rdr1-reticle-sliders-v1.0.0.zip) · [Install on Linux](INSTALL.md) · [Build from source](BUILD.md)

![The two native sliders between Help Text Scale and Show Map](docs/display.png)

## How big should the dot be?

If you often lose sight of the dot, try **150% size and 100% opacity**. That’s the middle of the size bar and the far right of the opacity bar. These crops show the same spot at 3840 × 2160 with both dots at full opacity.

| Stock · 100% | Enlarged · 150% |
| --- | --- |
| ![Original aiming dot over water](docs/size-100.png) | ![Larger aiming dot over water](docs/size-150.png) |

Both controls use the game’s own menu. You can also reach them from **Settings → Display** before loading a save. Use the D-pad or arrow keys, then back out as usual. The game still decides when to show the dot and which color to use. Scope lines and Dead Eye marks keep their original size.

* **Size** runs from 50% to 250% in 10-point steps. Five steps right from the left edge gives you stock size.
* **Opacity** runs from 0% to 100% in 5-point steps. At zero, the dot disappears.
* **Restore Defaults** while either reticle row is selected asks for confirmation and returns just these two controls to 100%. That’s also the starting point on a fresh install.

## Install and remove

This release targets the Steam PC edition, **app 2668510, build 16471194**. Start with a clean installation and close the game and Rockstar Games Launcher. The [setup guide](INSTALL.md) links the exact RedHook v0.8 and Magic RDR downloads and gives the commands to run. The installer builds three modified archives from your copy of the game and keeps backups in your Steam library.

On SteamOS without pip, use the [Python 3.14 instructions](docs/steamos.md) for the dependency step. If your Steam launch options are empty, set this game’s launch option to `WINEDLLOVERRIDES="winmm=n,b" %command%`. Keep any previous options so you can restore them.

Use the [status check](INSTALL.md#check-the-installation) on GitHub. Copying the entire “Check or remove” block from the v1.0.0 ZIP uninstalls the mod. To [remove the mod](INSTALL.md#uninstall), run the separate uninstall command and restore your previous launch options. Your choices stay in `ReticleSettings/settings.ini` in the game folder. The installer leaves saves alone.

## Compatibility

Tested in English story mode on a Steam Machine running SteamOS 3.10.1 and Proton 11.0-3 at 1080p (1920 × 1080) and 4K (3840 × 2160). The installer checks the build and file hashes. Other builds, other mods that replace these files, Windows, Steam Deck and Undead Nightmare are outside the tested configuration.

[Credits and terms of use](NOTICE.md) · [Test notes](docs/testing.md)
