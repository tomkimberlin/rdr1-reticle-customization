# Build and test

The release ZIP includes the x64 plug-in. To reproduce it, use the [RedHook v0.8 SDK](https://github.com/K3rhos/RedHookSDK/tree/8c14c4bedecbf31d760ed7eae5437a713d183231) and [LLVM-MinGW](https://github.com/mstorsjo/llvm-mingw/releases/tag/20261202), release 20261202 UCRT, Clang 23.1.7. From the project root with both tool directories set to absolute paths, build into a new folder.

```sh
python3 build_plugin.py "$LLVM_MINGW/bin/x86_64-w64-mingw32-clang" "$SDK/Resources/Libraries/RedHook.lib" out
cp out/ReticleSettings.red .
sha256sum ReticleSettings.red
```

Expected SHA-256 is `6322199e7505989335a80edc80e46d0a7022c73d7b929186bdb462307a8f155d`. The installer rejects a different plug-in. Requalify any modified build before updating the pinned hashes. See [installation](INSTALL.md) for local archive preparation. Skip the release checksum file when working from a Git checkout.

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
```

After an isolated installation, run the read-only archive check from the same checkout. It compares the candidate with all original archive members and runs the extracted HUD and list events with a small test interpreter. The game supplies its own renderer and input manager during live testing.

```sh
python3 tests/staged.py "${APPS:?Set the isolated steamapps directory}/.rdr-reticle-native-2668510-aiming-preview" "$APPS/common/Red Dead Redemption" "${MAGIC_RDR:?Set the local reader directory}"
```

## Scope

The installer verifies the executable and three stock archives. It inserts two headings and four native controls, adds their labels, and extends the two list and two HUD movies. Its compatibility layer uses a build-specific command registry. The title menu needs the window thread before the gameplay script starts. A one-time dispatch notification on the verified game window's own thread starts a timer, which stops when gameplay takes over. The mod never reads the message contents. The native focus and value callbacks use the game's progress bars. Default values pass stock rendering through. A dedicated preference file uses atomic writes. Close the game before changing any plug-in files.

No game files, archive keys, RedHook runtime, Magic RDR sources, profile data or test saves belong in a release.
