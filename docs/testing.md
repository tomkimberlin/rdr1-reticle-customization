# What was tested in 1.0.0

The release contains the same plug-in tested at 4K and 1080p. The Linux installer generated seven files matching the tested installation byte for byte. On a separate Steam library copy, uninstall restored the original executable and archive hashes and removed all four added files. Reinstall produced the same seven hashes.

At 4K the title menu and pause menu showed both bars. Controller and keyboard changes moved the selected control independently. The six existing slider positions stayed fixed. Back and reopen kept the values. Cancelling the reset preserved both choices, and confirming it returned the pair to 100%. A prior cold relaunch with this same plug-in and archives restored 200% size and 75% opacity in both menus. At 1080p both menus accepted controller changes.

The final 4K package check loaded 150% and 100% on cold start, changed the values to 160% and 90%, reset them and restored 150% and 100% in the pause menu. A repeat launch stopped at a Rockstar cloud conflict before the game opened. Neither version was selected. The previous successful relaunch and separate-process preference tests provide the persistence coverage.

In a story mission replay, the game displayed the red target dot, blue protected-character cross and three simultaneous Dead Eye marks. The marked objective completed normally. A separate test helper made the scope available in the isolated game. Horizontal and vertical lines measured 10 pixels across, matching the original scope. No test helper ships in the mod.

Two 15-second captures of the same stationary view at 3840 × 2160 compared slider settings with the same plug-in loaded.

| Size at full opacity | Frames sampled | Median | 95th percentile | 99th percentile | Longest frame |
| --- | ---: | ---: | ---: | ---: | ---: |
| 100% | 1,436 | 10.43 ms | 11.34 ms | 11.80 ms | 13.62 ms |
| 150% | 1,445 | 10.37 ms | 11.18 ms | 11.63 ms | 29.30 ms |

These short samples can’t establish the performance cost compared with a clean game or predict performance in other scenes.
