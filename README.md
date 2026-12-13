# RDR1 Reticle Customization

In Red Dead Redemption (RDR1), choose the original dot or an open crosshair and adjust it in the Display menu. A live preview shows the reticle against a desert ridge as soon as you reach **Reticle Style**.

[Download v1.2.0](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/download/v1.2.0/rdr1-reticle-customization-v1.2.0.zip) · [Install or upgrade](INSTALL.md) · [Uninstall](INSTALL.md#uninstall) · [Return to v1.1.1](INSTALL.md#return-to-v111)

**Linux with Proton · Single-player Steam build 16471194.** The update includes the x64 plug-in, source and local installer. Preparation needs the [v1.1.1 build tools](INSTALL.md#prepare-the-tools), an existing local reader environment and RedHook v0.8. Game files stay on your machine. Native Windows is untested and the installer requires Linux.

[![Display menu with Subtitles just below Kill Effect and a Classic crosshair visible on the first Aiming Reticle control](https://raw.githubusercontent.com/tomkimberlin/rdr1-reticle-customization/v1.2.0/docs/first-focus.png)](https://raw.githubusercontent.com/tomkimberlin/rdr1-reticle-customization/v1.2.0/docs/first-focus.png)

## Customize your reticle

Open **Settings → Display** at the title screen or **Pause → Options → Display** in a game. Subtitles follows Kill Effect. Scroll past Show Waypoint to **Aiming Reticle**, the last section. Move up or down between rows and left or right to change a value. The sample disappears when you leave the section.

| Control | Choices | Default |
|---|---|---|
| Reticle Style | Dot or Classic, a four-arm crosshair with an open center | Dot |
| Reticle Color | Default, Gold, Lime, Cyan or Pink | Default |
| Reticle Size | 50% to 250% in steps of 10 | 100% |
| Reticle Opacity | 0% to 100% in steps of 5 | 100% |
| Reticle Outline | Off or On for either style | On |
| Thickness | Thin, Normal, Bold or Heavy for Classic | Normal |
| Classic Gap | 0% to 100% in steps of 10 | 20% |

Switch to Classic to adjust the space between the four arms. **20%** matches the original spacing. Moving left brings the arms closer together, and moving right spreads them apart without changing their length or thickness. At the minimum, the arms still leave the center open. Nearby steps can look identical at small sizes.

With Dot selected, Thickness and Classic Gap read **Classic only**. They stay in place so focus does not jump. Both choices return when you switch back to Classic. Heavy leaves a little extra space around the center to keep the arms separate. At 1080p and 100% size, both Thin and Normal can land on a single pixel in gameplay. Try 150% size to see the difference. The preview uses the same size percentage as the HUD.

At 0% opacity the ordinary reticle is invisible. **Restore Defaults** on a reticle row asks for confirmation before resetting all seven controls. Back commits changes. Existing preferences carry forward.

Gameplay keeps the original outlined dot texture and uses the original reticle position and visibility for Classic. The menu uses a small vector approximation of the outlined dot. The plain dot is a vector circle in both views. The Classic mesh is shared between the HUD and the sample. Custom colors apply to neutral aim only, yielding to game feedback and secondary symbols. The protected-character symbol keeps its own shape, scale and opacity. There are no aiming or targeting adjustments.

[Build and tests](BUILD.md) · [Verification and limits](docs/verification.md) · [Credits](NOTICE.md)
