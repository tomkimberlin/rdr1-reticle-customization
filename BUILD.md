# Build and test

The release ZIP includes the x64 plug-in. To reproduce it, use the [RedHook v0.8 SDK](https://github.com/K3rhos/RedHookSDK/tree/8c14c4bedecbf31d760ed7eae5437a713d183231) and [LLVM-MinGW](https://github.com/mstorsjo/llvm-mingw/releases/tag/20261202), release 20261202 UCRT, Clang 23.1.7. From the project root with both tool directories set to absolute paths, build into a new folder.

```sh
python3 build_plugin.py "$LLVM_MINGW/bin/x86_64-w64-mingw32-clang" "$SDK/Resources/Libraries/RedHook.lib" out
cp out/ReticleSettings.red .
sha256sum ReticleSettings.red
```

Expected SHA-256 is `98f3e3e9f6f59dbb4f23837c4d441c722aa369a38f61887a188be5cd986dba95`. The installer rejects a different plug-in. Requalify any modified build before updating the pinned hashes. See [installation](INSTALL.md) for local archive preparation. A Git checkout includes the two unchanged v1.1.1 tools. Check them with `sha256sum -c TOOLCHAIN.sha256`. Export archives omit them. The ZIP’s internal SHA256SUMS applies only to the published ZIP contents.

## Local tests

Run from a disposable checkout with Clang, Python and sanitizers. These tests do not open the game. The recovery suite interrupts its own child processes at each commit boundary.

```sh
clang -std=c17 -Wall -Wextra -Werror -fsanitize=address,undefined tests/callbacks.c -o controls -lm
./controls
python3 tests/control_identity.py
python3 tests/lifecycle.py
python3 tests/prefs.py
python3 tests/timing.py
python3 tests/recovery.py .
python3 tests/movies.py
python3 tests/first_focus.py
```

For an optional pixel check, use Pillow and run `python3 tests/first_focus.py docs/first-focus.png` in a checkout containing the [native screenshot](https://raw.githubusercontent.com/tomkimberlin/rdr1-reticle-customization/v1.2.0/docs/first-focus.png). The exact 4K calibration is in the test.

After an isolated installation, run the read-only archive check from the same checkout. It compares the candidate with all original archive members and runs the extracted HUD and list events with a small test interpreter. The game supplies its own renderer and input manager during live testing.

```sh
python3 tests/staged.py "${APPS:?Set the isolated steamapps directory}/.rdr-reticle-native-2668510-aiming-preview" "$APPS/common/Red Dead Redemption" "${MAGIC_RDR:?Set the local reader directory}"
```

## Scope

The installer checks the executable and three stock archives before preparing the seven files locally. The plug-in registers seven native controls under one heading and stores choices in a dedicated preferences file. The list and HUD share Classic geometry. The original outlined dot stays in gameplay and the menu approximates it with a vector shape.

The two always-visible rows in the reticle section carry read-only copies of all seven choices and a readiness flag. The list reads those fields before drawing the first preview. The extra fields do not accept input or consume visible columns. A saved opacity of zero intentionally hides the reticle.

See [verification and limits](docs/verification.md) and [rollback](INSTALL.md#return-to-v111). Keep all local game data, generated archives and third-party dependencies out of release bundles.
