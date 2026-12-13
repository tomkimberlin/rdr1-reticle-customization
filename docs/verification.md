# v1.2.0 verification and limits

On Steam build 16471194 under Proton, a cold title-screen visit to **Settings → Display** showed no preview on Show Waypoint. Focusing Reticle Style immediately displayed the landscape and Classic crosshair while Classic Gap was still offscreen. Returning to Show Waypoint hid the preview. The [4K capture](https://raw.githubusercontent.com/tomkimberlin/rdr1-reticle-customization/v1.2.0/docs/first-focus.png) matches a 324-pixel outline and 180-pixel fill at the tested settings. The same check rejects an earlier frame that showed only the landscape.

Two source builds produced the tested plug-in. The four menu and HUD movies regenerated from original resources matched the tested movies byte for byte. The local builder and the Windows editor used for the in-game check lay out the Flash archive differently. Their entire 207,927,296-byte resource regions matched. The installer accepts only the local builder’s layout.

Offline tests exercised 35,280 settings combinations across the seven focused controls, 154 navigation cases, preference migration and recovery after interrupted writes. Disposable installation checks used a verified local stage with the existing archive layout. The external reader step was not repeated from scratch for this release.

The installer targets Linux with Proton. Native Windows and extended gameplay stability remain unverified.
