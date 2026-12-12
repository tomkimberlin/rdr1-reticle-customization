# What was tested in v1.1.0

## Classic outline check

On Steam build 16471194 with Proton, keyboard and controller input exercised the native Display rows in the title and pause menus. The 4K title and pause previews at 150% Classic Cyan matched byte for byte in a 200 × 200 RGB crop. A reticle-only reset returned to Dot, Default, 100% size and 100% opacity. The original seven saves, settings, launch option and installation matched their backups after exit.

For each bar, the three numbers give the inner cap, outer cap and long edge thicknesses in gameplay pixels. All four arms matched at each measured setting.

| Screen and size | Earlier build | Corrected build |
|---|---|---|
| 4K, 150% | 2 / 2 / 1 | 2 / 2 / 2 |
| 4K, 200% | Unmeasured | 3 / 3 / 3 |
| 1080p, 150% | Unmeasured | 1 / 1 / 1 |
| 1080p, 200% | 1 / 2 / 1 | 1 / 1 / 1 |

At 4K and 150% each 18 × 5 colored rectangle and the 17-pixel center gap stayed intact. At 1080p and 200% each outer cap gave one pixel to the fill. The crosshair and sample use the same static vector at different scales. Pixel rounding can still produce a one-pixel difference at intermediate sizes or omit parts of the outline at very small sizes.

The protected character showed a blue X. Scope lines appeared without Classic. The replay showed three simultaneous Dead Eye marks and advanced to the next objective. One 15-second capture per setting in the same 4K scene gave median / p95 frame times of 10.52 / 11.35 ms with Classic and 10.33 / 11.21 ms at the plug-in defaults. The camera shifted slightly. These short samples cannot isolate plug-in overhead.

## Earlier title checks before the outline change

On Steam build 16471194 with Proton at 3840×2160, ordinary Steam Play reached the title screen in 48 and 50 seconds. The first Display screenshots followed 5 and 6 seconds later. The preview appeared with Brightness focused on entry, stayed aligned with the reticle controls down to Show Waypoint and disappeared in Audio. The menu showed the four standard tracks, knobs, value labels and both headings.

- A 150% white dot became an open cyan crosshair. At 150%, 200% and 250% the crosshair measured 113, 151 and 189 pixels across in the menu. Its center moved by less than a pixel. The preview magnifies both shapes by 2× for readability.
- The opacity control dimmed the sample without changing its geometry and made it disappear at 0%. The complete choice of Classic, Cyan, 200% and 50% survived quitting and restarting the game.
- Directional keys and a virtual Xbox controller exercised all four controls. Back returned to the category list. Cancel preserved the selection. Confirming the reticle-specific reset restored Dot, Default, 100% and 100%. The original settings, save files, launch option and stable installation were verified after the test.
- Earlier experiments with 14 rows exited unexpectedly while scrolling. The tested menu uses the 12-row sectioned layout of Graphics. The list movie uses native double-precision decimal operands and a neutral initial placement transform. Retain those checks when modifying the compiler.

## Offline evidence

- The title timer and window-thread handoff are unchanged. Tests cover absent controls, late construction, missing Contrast, removal and replacement, focus repair, stale events, reentrant initialization, 3,600 idle polls and all six stock slider aliases. The earlier blank brackets occurred when a menu opened before gameplay initialized the bars.
- The section places four progress bars between Kill Effect and Subtitles, with a HUD heading above Subtitles. Every 14-slot viewport and every 12-slot fixture keeps all four meters in view. The nine native command names match the registered C handlers. Reversing the menu additions and the two list layout attributes gives the original XML tree. Both PC string catalogs keep all original records in 14 language tables each. Added labels and value names are English.
- The callbacks exercise 4,410 combinations. Test adapters cover change, commit, Back-related events, reopening and reset. The settings reader accepts a complete v1 file under ReticleSettings/settings.ini, falls back to stock on invalid input and writes changes atomically to ReticleSettings/aiming.ini. Returning to v1 reads the original file.
- The archive test inspects the new movie event chains, original frames and texture bytes. It runs the retail target styling block followed by the new event. Neutral, quiet, hostile, protected and return transitions are exercised with every setting. Extra cases cover hidden and unknown states, the secondary symbol and reset without a retail refresh. Frames and color application use method adapters. The tests exercise the code paths without claiming game-rendered colors.
- The preview reads all four meters without depending on the currently highlighted row. It skips missing caption slots, hides on invalid data and snaps meter readings to the callback grid. In the menu, the Dot is a vector approximation. Classic shares its mesh with the game HUD.
- The control resolver uses ten widget lookups per snapshot. Synthetic scheduling confirms zero cold-stock HUD publishes, 40 steady active refreshes per minute and retry on failed writes or a reloading movie. One integer publishes a complete choice. The movie observes retail refreshes and skips unchanged ticks. The title timer and the movie events still have a cost.
- Failure injection exercises all seven write boundaries, sixteen abrupt exits per fixture, occupied paths, unexpected files and broken backups. Both clean and existing-settings fixtures preserve their profile marker.

## Final cold launch and hostile feedback

A fresh 1920 × 1080 launch through Steam with HDR off retained Classic, Cyan, 150% size and 100% opacity from the previous session. All four tracks were visible on the title screen with Brightness selected. The sample measured 57 × 57 pixels.

In a mission replay with the game’s Casual gamepad setting, all 108 colored pixels of the ordinary crosshair changed from cyan (37, 231, 255) to red (127, 0, 0) on a hostile character. All 112 black pixels matched the neutral outline exactly. This comparison used a single resolution throughout. A previous mid-game resolution change clipped bright colors in the captures.

The live checks used an isolated game tree, read-only copies of saves and disposable preferences. A separate test helper for input and timing was present only in that environment. No claim is made for every GPU, resolution or targeting mode.
