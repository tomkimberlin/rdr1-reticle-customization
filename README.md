# Red Dead Redemption 1 Reticle Customization

Keep the original dot or switch to a thin, open crosshair. Adjust its color, size and opacity in Red Dead Redemption’s own Display menu. The preview updates as you move each slider, so you can check visibility before loading a save.

[Download v1.1.0](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/download/v1.1.0/rdr1-reticle-customization-v1.1.0.zip) · [Install or upgrade](INSTALL.md) · [Uninstall](INSTALL.md#uninstall)

**Compatibility** — Single-player Steam build 16471194 on Linux with Proton. Tested at 1920 × 1080 and 3840 × 2160. Other builds and native Windows are unverified. The installer requires the original game files and builds the modified archives on your machine.

![Title screen Display menu showing Classic in Cyan at 150% size and 100% opacity, with a live crosshair sample beside the four sliders](https://raw.githubusercontent.com/tomkimberlin/rdr1-reticle-customization/v1.1.0/docs/aiming-reticle.png)

## Customize your reticle

Open **Pause → Options → Display** or the title screen’s **Settings → Display**. The Aiming Reticle group sits between Kill Effect and the HUD options. Use the usual directional controls to move and adjust. A magnified preview beside the sliders shows all four choices from the moment Display opens. The color also has a written name.

| Control | Choices | Default |
|---|---|---|
| Reticle Style | Dot or Classic, a thin four-arm crosshair with an open center | Dot |
| Reticle Color | Default, Gold, Lime, Cyan or Pink | Default |
| Reticle Size | 50% to 250% in steps of 10 | 100% |
| Reticle Opacity | 0% to 100% in steps of 5 | 100% |

At 0% opacity the ordinary reticle is invisible. **Restore Defaults** while a reticle row is focused asks for confirmation before resetting all four controls. Back commits changes. Existing v1 settings carry forward with Dot and Default.

Gameplay keeps the original dot texture and uses the original reticle position and visibility for Classic. The menu uses a small vector approximation of the dot. The Classic mesh is shared between the HUD and the sample. Custom colors apply to neutral aim only, yielding to game feedback and secondary symbols. The protected-character symbol keeps its own shape, scale and opacity. There are no aiming or targeting adjustments.

[Installation and rollback](INSTALL.md) · [Build and checks](BUILD.md) · [Credits](NOTICE.md)

[Test results and limits](docs/candidate.md) include measurements for outline thickness, color feedback and frame times. At small sizes some screens may lose a pixel of outline.
