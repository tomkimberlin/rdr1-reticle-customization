# Verification and limits

## Windows setup v1.3.0

On Windows 11 x64, the [Windows installer](../windows/WINDOWS.md) built all seven targets from Steam build 16471194 and the three documented downloads. A repeat install left the target hashes, write times and backup journal unchanged.

Steam Play opened Display. Moving down from Show Waypoint showed Dot at Reticle Style. Switching to Classic drew four arms before Classic Gap was in view. Moving back to Show Waypoint hid the preview, and returning to Reticle Style brought it back. All seven controls were visible after scrolling. Switching back to Dot disabled both Classic-only rows.

Uninstall restored all three original archive hashes and removed all four add-ons. Stock Play returned to the title screen. The post-uninstall check ended there. No save was loaded. The installer preserved the profile and reticle preferences. The game updated a profile data file during both launches. All three XML settings files stayed byte-identical.

This covers the menu under normal online Steam Play. Offline Mode and extended gameplay are unverified.

## Proton v1.2.0

On Steam build 16471194 under Proton, a cold title-screen visit to **Settings → Display** showed no preview on Show Waypoint. Focusing Reticle Style immediately displayed the landscape and Classic crosshair while Classic Gap was still offscreen. Returning to Show Waypoint hid the preview. The [4K capture](https://raw.githubusercontent.com/tomkimberlin/rdr1-reticle-customization/v1.2.0/docs/first-focus.png) matches a 324-pixel outline and 180-pixel fill at the tested settings. The same check rejects an earlier frame that showed only the landscape.

Two source builds produced the tested plug-in. The four menu and HUD movies regenerated from original resources matched the tested movies byte for byte. The local builder and the Windows editor used for the in-game check lay out the Flash archive differently. Their entire 207,927,296-byte resource regions matched. The installer accepts only the local builder’s layout.

Offline tests exercised 35,280 settings combinations across the seven focused controls, 154 navigation cases, preference migration and recovery after interrupted writes. Disposable installation checks used a verified local stage with the existing archive layout. The external reader step was not repeated from scratch for this release.
