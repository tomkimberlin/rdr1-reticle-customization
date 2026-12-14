# RDR1 Reticle Customization

Choose a dot or an open crosshair in **Red Dead Redemption (RDR1)**. Change its color, size and outline in **Settings → Display** and see the result before loading a save.

[Download v1.3.2](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/tag/v1.3.2) · [Quick start](#quick-start) · [Windows](windows/WINDOWS.md) · [Linux / SteamOS](INSTALL.md) · [Ask an agent](#ask-an-agent-to-install-it)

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

Choose one **[v1.3.2 download](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/tag/v1.3.2)** and check it against [SHA256SUMS](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/download/v1.3.2/SHA256SUMS). If the mod already works, keep it installed. This update speeds up setup and leaves the in-game mod unchanged. [What was tested](docs/verification.md)

| Platform | Download | Instructions |
| --- | --- | --- |
| Windows 11 x64 | [Windows ZIP](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/download/v1.3.2/rdr1-reticle-windows-v1.3.2.zip) | [Install](windows/WINDOWS.md) · [Uninstall](windows/WINDOWS.md#uninstall) |
| Linux with Proton | [Linux / SteamOS ZIP](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/download/v1.3.2/rdr1-reticle-linux-steamos-v1.3.2.zip) | [Install](INSTALL.md) · [Uninstall](INSTALL.md#uninstall) |
| SteamOS / Steam Deck | [Linux / SteamOS ZIP](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/download/v1.3.2/rdr1-reticle-linux-steamos-v1.3.2.zip) | [Desktop Mode](INSTALL.md) · [No pip](docs/steamos.md) · [Uninstall](INSTALL.md#uninstall) |

**Windows** includes the mod ZIP. Leave it zipped beside `windows.py`, add Magic RDR and RedHook as described in the guide, then run `python -IB windows.py check`. No Steam launch option is needed.

**Linux and SteamOS** require an existing working Magic RDR reader setup. Check that before changing anything. [Upgrade](INSTALL.md#upgrade) · [Status](INSTALL.md#check-the-installation) · [Rollback](INSTALL.md#return-to-v111) · [Package history and test coverage](docs/verification.md)

### Ask an agent to install it

```text
Help me install RDR1 Reticle Customization v1.3.2 from
https://github.com/tomkimberlin/rdr1-reticle-customization/releases/tag/v1.3.2.
Confirm my OS, owned Steam build 16471194 and idle game and launcher.
Use the release guide for my platform and only its named downloads.
Verify SHA256SUMS, dependencies and backups before any changes.
Keep a working install intact. Preserve saves and cloud sync.
Back up settings and existing files. Ask before changing launch options.
Stop on missing prerequisites, conflicts, blocked tools or mismatches.
Never request secrets, weaken security or upload game files.
Run the documented checks, install only if supported, verify status
and explain what changed, what remains untested and how to uninstall.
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
