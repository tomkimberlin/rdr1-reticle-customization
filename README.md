# RDR1 Reticle Customization

Choose a dot or an open crosshair in **Red Dead Redemption (RDR1)**. Change its color, size and outline in **Settings → Display** and see the result before loading a save.

[Quick start](#quick-start) · [Windows](windows/WINDOWS.md) · [Linux / SteamOS](INSTALL.md) · [Ask an agent](#ask-an-agent-to-install-it)

<p align="center">
  <img src="docs/preview-dot.png" width="32%" alt="Outlined dot on the desert ridge">
  <img src="docs/preview-classic.png" width="32%" alt="Classic with an open center">
  <img src="docs/preview-gold.png" width="32%" alt="Classic in gold with a black outline">
</p>

**Dot · Classic · Gold Classic** — matching crops from the in-game preview at 120% size with Outline on.

[![Aiming Reticle with Classic, Default color, 120% size, 100% opacity, Outline on, Normal thickness and 10% gap](docs/preview-controls.png)](docs/preview-controls.png)

[Zoom in on all seven settings](docs/preview-controls.png) · [See Dot with the Classic-only rows disabled](docs/preview-dot-controls.png) · [View the first row in Display](docs/first-focus.png)

## Quick start

**Single-player Steam edition · App 2668510 · Build 16471194**

| Platform | Start here | Remove |
| --- | --- | --- |
| Windows 11 x64 | [Windows guide](windows/WINDOWS.md) · [Download v1.3.0 setup](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/tag/v1.3.0) | [Windows uninstall](windows/WINDOWS.md#uninstall) |
| Linux with Proton | [Check prerequisites](INSTALL.md#before-you-download) · [Download v1.2.0](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/tag/v1.2.0) | [Proton uninstall](INSTALL.md#uninstall) |
| SteamOS / Steam Deck | Switch to Desktop Mode. Follow the [Proton guide](INSTALL.md#before-you-download) or its [no-pip option](docs/steamos.md). | [Proton uninstall](INSTALL.md#uninstall) |

**Windows** uses the same v1.2.0 mod. Extract the setup ZIP, leave the three downloads in the [guide](windows/WINDOWS.md#install-or-upgrade) zipped beside `windows.py`, then run `python -IB windows.py check` before installing. No Steam launch option is needed.

**Linux and SteamOS** still require an existing working Magic RDR reader setup. Check that first and keep any working installation intact if a prerequisite is missing. [Upgrade](INSTALL.md#upgrade) · [Status](INSTALL.md#check-the-installation) · [Rollback](INSTALL.md#return-to-v111) · [Test coverage](docs/verification.md)

### Ask an agent to install it

```text
Help me install RDR1 Reticle Customization from
https://github.com/tomkimberlin/rdr1-reticle-customization.
Check my OS, owned Steam copy, build and idle game first.
Follow the README's platform guide and matching official release.
Verify checksums, prerequisites and backups before any changes.
Preserve saves, settings, cloud sync and existing launch options.
Stop on conflicts or missing tools. Leave a working install intact.
Never request secrets, weaken security or upload game files.
Run the documented checks, install only if supported, verify status
and tell me what changed, what wasn't tested and how to uninstall.
```

## In the game

Open **Settings → Display** from the title screen or **Pause → Options → Display** in a game. Move down from Show Waypoint to **Reticle Style** to see the preview. Use left and right to adjust the highlighted setting. The preview disappears when you leave **Aiming Reticle**.

| Control | Choices | Default |
|---|---|---|
| Reticle Style | Dot or Classic, a four-arm crosshair with an open center | Dot |
| Reticle Color | Default, Gold, Lime, Cyan or Pink | Default |
| Reticle Size | 50% to 250% in steps of 10 | 100% |
| Reticle Opacity | 0% to 100% in steps of 5 | 100% |
| Reticle Outline | Off or On for either style | On |
| Thickness | Thin, Normal, Bold or Heavy for Classic | Normal |
| Classic Gap | 0% to 100% in steps of 10 | 20% |

With Dot, the last two rows read **Classic only**. Switch back to Classic to recover both choices. Gap changes the space between the arms without closing the center. At 1080p, try 150% size if Thin and Normal look identical.

At 0% opacity the ordinary reticle disappears. **Back** saves changes. **Restore Defaults** on a reticle row asks before resetting all seven controls.

<details>
<summary>How the preview compares with gameplay</summary>

The preview uses the same size percentage as the HUD. The outlined dot is a vector approximation of the game texture. The plain dot and the Classic crosshair use the same shapes in both views. Game feedback takes priority over custom colors. Secondary symbols and targeting behavior stay unchanged.

</details>

[Build and tests](BUILD.md) · [Verification and limits](docs/verification.md) · [Credits](NOTICE.md)
