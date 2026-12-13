# RDR1 Reticle Customization

Choose a dot or an open crosshair in **Red Dead Redemption (RDR1)**. Change its color, size and outline in **Settings → Display** and see the result before loading a save.

[Quick start](#quick-start) · [Windows](INSTALL.md#windows) · [Ask an agent](#ask-an-agent-to-install-it) · [Uninstall](INSTALL.md#uninstall)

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

[Download v1.2.0](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/tag/v1.2.0) · [Upgrade](INSTALL.md#upgrade) · [Check installation](INSTALL.md#check-the-installation) · [Uninstall](INSTALL.md#uninstall) · [Roll back](INSTALL.md#return-to-v111)

| Platform | Where to start |
| --- | --- |
| Linux with Proton | [Check prerequisites and install](INSTALL.md#before-you-download). The preview was tested under Proton. [What was verified](docs/verification.md) |
| SteamOS / Steam Deck | Use Desktop Mode. [Prepare the same files](INSTALL.md#before-you-download), then use the [no-pip guide](docs/steamos.md) if you have standard Python 3.14 without pip. |
| Windows | [Check Windows support](INSTALL.md#windows). v1.2.0 has no native Windows installer or verified manual install. |

**Check this first.** Making the menu changes requires an existing working Magic RDR reader setup. If you don’t have one, stop before removing your current mod. The download contains the plug-in and installer. It cannot supply the reader or your game files.

### Ask an agent to install it

Copy this into an agent with local file access. It can check compatibility and follow the same steps.

```text
Help me install RDR1 Reticle Customization from
https://github.com/tomkimberlin/rdr1-reticle-customization.
Identify my OS and my own Steam install, app and build.
Verify the latest official release and its downloads against
the published checksums. Follow “Install or upgrade” on that
release page. Check prerequisites before changing anything.
If you can’t verify them, leave any working install intact.
Use only verified official downloads and my own local files.
Stop on Windows, missing tools, conflicting mods, bad hashes,
an active game or launcher, or any unsupported setup.
Never request secrets, bypass protections or upload game files.
Back up existing files and settings first. Leave saves and
cloud sync alone. Ask before changing existing launch options.
Follow the guide, verify status and backups, then tell me
what changed, what remains untested and how to uninstall.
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
