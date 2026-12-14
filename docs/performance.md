# Installer performance on synthetic inputs

These are local development measurements against [v1.3.1](https://github.com/tomkimberlin/rdr1-reticle-customization/tree/562fa3bea4864632db41ff21b2caf40b22a7828a). The Python and PowerShell production scripts matched the two published ZIPs. No live game or game data was used. The numbers cannot predict Steam Deck, NTFS, editor or in-game frame times.

## Where time and memory went

Both paths repeatedly hash large files to establish a known state before changing anything. The candidate hashes source bytes during the copy into exclusive scratch storage, reads back the resulting file independently and keeps the precommit, postcommit and final verifications. A successful transaction can use the just-verified state to decide whether to remove an empty preferences directory. A failed operation always rechecks the state before removing one. Only independent hashes run concurrently, with at most three workers. No digest survives between operations.

On Windows the installer requested an unused inventory twice for each archive. The new switch selects four exact paths per pass and retains directory counts, identity, duplicate, resource type and final archive checks. Running the editor script manually without the switch still produces the complete audit. Download preflight streams SHA-256. Extraction still uses a separately verified immutable copy.

On Linux the archive writer and compression paths use buffer views. The list compressor reuses the last trial when the exact-size search needs that same block. Windows reads the menu into one mutable buffer and releases it after writing. Its pinned v1.2.0 transform dependency is unchanged.

## Installer transactions

Median of three alternating pairs per installer on an Apple M5 Max, macOS arm64 (Darwin 27.2), CPython 3.13.18. Values show **v1.3.1 → candidate**. Wall and process CPU times are in milliseconds. Peak resident memory is in decimal MB for a fresh worker, including its interpreter. Both modules used the POSIX host adapter with the process check stubbed. These timings start with an already prepared stage, exclude launchers, downloads and process startup, and include real temporary files, synchronization and backup verification on the host filesystem.

| Module and action | Wall ms | CPU ms | Peak MB |
| --- | ---: | ---: | ---: |
| Linux fresh | 1902.65 → 1532.62 | 1880.53 → 1745.79 | 37.98 → 33.65 |
| Linux repeat status | 249.44 → 162.54 | 245.60 → 250.16 | 35.90 → 32.83 |
| Linux remove | 1384.16 → 1211.48 | 1371.85 → 1234.84 | 38.01 → 33.70 |
| Linux reinstall | 1474.63 → 1182.54 | 1468.24 → 1347.09 | 38.06 → 33.49 |
| Linux remove + reinstall | 2858.79 → 2398.46 | 2840.08 → 2581.93 | 38.06 → 33.70 |
| Windows fresh | 1857.92 → 1606.79 | 1849.98 → 1773.79 | 38.08 → 34.01 |
| Windows repeat status | 244.84 → 162.97 | 244.27 → 249.26 | 36.01 → 32.87 |
| Windows remove | 1352.57 → 1118.23 | 1337.72 → 1235.37 | 37.06 → 33.62 |
| Windows reinstall | 1519.81 → 1171.17 | 1491.05 → 1337.54 | 38.13 → 33.41 |
| Windows remove + reinstall | 2872.38 → 2289.39 | 2828.77 → 2572.90 | 38.17 → 33.77 |

A repeat is the verified status step used when already installed. The update proxy combines removal and reinstallation from retained originals in each pair, with the higher peak of the two. It does not model another version's migration. The time saved on repeat checks costs about 2% more CPU time. A single two-worker trial varied by action and showed no consistent wall-time advantage. Slow disks and low-power CPUs need separate checks before release.

Both modules used the same seven synthetic stage lengths (331,111,881 bytes total), three estimated stock lengths and a synthetic 32 MiB executable. Logical bytes count binary application reads and writes. OS cache hits are included and filesystem metadata and text journals are excluded. Physical device traffic was not measured.

| Transaction | Read bytes before | Read bytes after | Written bytes both |
| --- | ---: | ---: | ---: |
| Fresh | 5,678,732,342 | 4,687,556,884 | 660,063,577 |
| Repeat status | 693,618,405 | 693,618,405 | 0 |
| Remove | 4,021,224,738 | 3,363,321,346 | 328,951,696 |
| Reinstall | 4,360,765,587 | 3,698,541,825 | 331,111,881 |

Backups including the journal occupied 328,952,001 bytes after install in both trials. Removing rollback data or trusting file timestamps would defeat recovery and integrity checks.

## Asset processing

The PowerShell row measures the four production directory walks on PowerShell 7.7.1 arm64, three alternating pairs. Mock tables contain 207 and 8,939 files, 15 directory entries each and a 4 KiB test payload per file. The timer excludes startup and fixture creation. Process peak includes the runtime and mock compilation, measured via the host's child resource usage. No external editor ran. The other rows are five alternating pairs with synthetic buffers, zstandard 0.26.0 and independent output checks outside the timed region.

| Step | Wall ms | CPU ms | Peak MB |
| --- | ---: | ---: | ---: |
| Windows editor directory walks | 1086.18 → 18.90 | 1283.34 → 22.67 | 310.90 → 256.66 |
| Linux archive write, clustered edits | 29.09 → 29.62 | 25.23 → 13.47 | 434.83 → 230.34 |
| Linux archive write, spread edits | 80.17 → 20.70 | 19.42 → 13.62 | 272.22 → 230.26 |
| Windows 21.5 MB menu load | 3.28 → 2.32 | 3.28 → 2.30 | 65.40 → 43.93 |
| Windows 14.4 MB ZIP check | 5.82 → 5.90 | 5.81 → 5.73 | 37.99 → 23.71 |
| Linux pair of list frames | 14.80 → 11.78 | 14.43 → 11.57 | 43.42 → 43.29 |
| Linux HUD frame | 1.49 → 1.25 | 1.49 → 1.25 | 50.43 → 50.46 |

The directory walk made 16 extraction calls instead of 18,292 (99.91% fewer), and wrote 65,536 bytes instead of 4,125,704. That 57.5× speedup applies only to the synthetic walk. The archive tests edit at 1/3/4/5 MiB or 40/80/120/160 MiB in a 207,725,248-byte buffer. Temporary file write latency varied widely. Peak memory and CPU were the consistent gains. All paired outputs matched byte for byte, including the two exact-size compressed list frames. The menu loader and preflight changes primarily reduce memory.

## Downloads and runtime

The published Windows and Linux ZIPs are 143,402 and 132,098 bytes respectively. Keeping the same entry lists and recompressing only changed files at the original Deflate level 6 projects 144,185 and 132,761 bytes. This adds 783 and 663 bytes. The unchanged fixed downloads besides the main ZIP total 15,270,364 bytes for Windows (the helper ZIP is already bundled) and 1,028,965 for Linux, excluding wheels, reader setup, checksum text and protocol overhead. No network reduction is claimed. Both the originals and candidate accepted the same pinned local input ZIPs. These projections exclude subsequent documentation and test changes in the release ZIPs.

The plug-in and drawing code were untouched. Generated HUD, refresh observer and preview bytecode matched the baseline byte for byte. The model ran 35,280 settings combinations across five HUD transitions (maximum 181 virtual-machine steps) and seven focused controls (maximum 1,526 steps), including no writes on unchanged ticks. All 504 foreground pixels and the complete panel matched the stored 4K capture. Four simulated minutes of scheduler checks included zero cold stock HUD publications and 40 refreshes per active minute. These counts cannot establish actual FPS, CPU, GPU or memory overhead versus an unmodified game.

Both installer modules passed recovery with and without existing preferences, including 28 injected post-commit errors and 72 abrupt child exits in total. The tests check corrupted source and scratch data separately, reject independent changes and preserve a synthetic profile sentinel. The Windows test injects failed replacements through the actual imported replacement function. The editor fixture rejected missing, duplicate and misnamed targets and incorrect file and directory entry counts. The full manual inventory mode remained available.

## Reproduce

Use trusted checkouts of the release and this branch in sibling directories named `base` and `candidate`. Run from their parent on a POSIX host with Python 3.11+, zstandard 0.26.0, Pillow for screenshot verification, Clang for native model tests and PowerShell 7 for the directory fixture. No Steam path is an argument. Use fresh processes for each PowerShell trial and alternate the two modes. Compare medians by action and side (0 is the release). On hosts that report no PowerShell peak working set, measure child peak memory externally.

```sh
python3 -IB candidate/tests/bench_install.py base candidate 3 > transactions.jsonl
python3 -IB candidate/tests/bench_assets.py base candidate 5 > assets.jsonl
pwsh -NoProfile -NonInteractive -File candidate/tests/bench_editor.ps1 base
pwsh -NoProfile -NonInteractive -File candidate/tests/bench_editor.ps1 candidate -TargetsOnly -Check
pwsh -NoProfile -NonInteractive -File candidate/tests/bench_editor.ps1 candidate
cd candidate
python3 -B tests/recovery.py .
python3 -B tests/recovery.py windows
python3 -B tests/first_focus.py docs/first-focus.png
python3 -B tests/movies.py
for test in timing lifecycle prefs control_identity; do python3 -B tests/$test.py; done
clang -std=c17 -Wall -Wextra -Werror -fsanitize=address,undefined tests/callbacks.c -o controls -lm
./controls
```

For native validation, use disposable authorized stock installations to verify the real editor round trip with 32-bit Windows PowerShell and the Linux reader, the exact seven-file hashes on each platform, launch, Display and first-focus behavior, repeat installation, removal, recovery and preference preservation. Measure native wall time and CPU separately on each machine. Use matched scenes with and without the mod to measure game overhead. No live compatibility or end-to-end speed claim follows from these fixtures.
