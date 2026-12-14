# Verification and limits

## v1.3.2 installer update

Both installers hash files while copying and verify the result independently. Windows setup skips the full editor inventory. The Linux builder avoids copying large unchanged sections into extra buffers. The plug-in, preview code, seven target hashes per platform and backup format match [v1.3.1](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/tag/v1.3.1).

[Paired benchmarks](https://github.com/tomkimberlin/rdr1-reticle-customization/blob/v1.3.2/docs/performance.md) used synthetic files on macOS. Both installer modules passed installation, repeat, removal and recovery checks, including 72 abrupt process exits in total. The editor directory test used mock entries. This update has not had a fresh native Windows or Proton game test. The live checks below apply to earlier versions.

## v1.3.1 package history

Both downloads use the same plug-in (SHA-256 `98f3e3e9f6f59dbb4f23837c4d441c722aa369a38f61887a188be5cd986dba95`). The packaging update adds no gameplay changes. No new game session was used to test it.

- **Windows** keeps the five [v1.3.0 setup scripts](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/tag/v1.3.0) byte for byte. The installer checks the original [v1.2.0 mod ZIP](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/tag/v1.2.0) by name and hash. That ZIP now comes inside the Windows download. Its older instructions describe the original release.
- **Linux / SteamOS** keeps the [v1.2.0 Proton installer and mod](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/tag/v1.2.0) unchanged. The guide still uses two checksum-pinned [v1.1.1 build helpers](https://github.com/tomkimberlin/rdr1-reticle-customization/releases/tag/v1.1.1) and a working local reader.

The tests below describe the original components. They do not establish a fresh Linux reader installation.

## Windows setup v1.3.0

On Windows 11 x64, the [Windows installer](https://github.com/tomkimberlin/rdr1-reticle-customization/blob/v1.3.0/windows/WINDOWS.md) built all seven targets from Steam build 16471194 and the three documented downloads. A repeat install left the target hashes, write times and backup journal unchanged.

Steam Play opened Display. Moving down from Show Waypoint showed Dot at Reticle Style. Switching to Classic drew four arms before Classic Gap was in view. Moving back to Show Waypoint hid the preview, and returning to Reticle Style brought it back. All seven controls were visible after scrolling. Switching back to Dot disabled both Classic-only rows.

Uninstall restored all three original archive hashes and removed all four add-ons. Stock Play returned to the title screen. The post-uninstall check ended there. No save was loaded. The installer preserved the profile and reticle preferences. The game updated a profile data file during both launches. All three XML settings files stayed byte-identical.

This covers the menu under normal online Steam Play. Offline Mode and extended gameplay are unverified.

## Proton v1.2.0

On Steam build 16471194 under Proton, a cold title-screen visit to **Settings → Display** showed no preview on Show Waypoint. Focusing Reticle Style immediately displayed the landscape and Classic crosshair while Classic Gap was still offscreen. Returning to Show Waypoint hid the preview. The [4K capture](https://raw.githubusercontent.com/tomkimberlin/rdr1-reticle-customization/v1.2.0/docs/first-focus.png) matches a 324-pixel outline and 180-pixel fill at the tested settings. The same check rejects an earlier frame that showed only the landscape.

Two source builds produced the tested plug-in. The four menu and HUD movies regenerated from original resources matched the tested movies byte for byte. The local builder and the Windows editor used for the in-game check lay out the Flash archive differently. Their entire 207,927,296-byte resource regions matched. The installer accepts only the local builder’s layout.

Offline tests exercised 35,280 settings combinations across the seven focused controls, 154 navigation cases, preference migration and recovery after interrupted writes. Disposable installation checks used a verified local stage with the existing archive layout. The external reader step was not repeated from scratch for this release.
