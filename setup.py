"""Install from a clean Steam build using only local inputs."""

import argparse
import sys
import tempfile
from pathlib import Path

import installer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("steamapps", type=Path)
    parser.add_argument("redhook_zip", type=Path)
    parser.add_argument("magic_rdr", type=Path)
    args = parser.parse_args()
    apps = args.steamapps.absolute()
    game = apps / "common" / installer.TITLE
    installer.idle()
    installer.safe_game(apps, game)
    installer.check_plugin_path(game)
    status = installer.operate("status", apps)
    if status.startswith("native preview"):
        print(status)
        return
    if not status.startswith("stock"):
        raise ValueError("Run installer.py recover before installing again.")
    # Preparation uses the unchanged, separately supplied v1.1.1 tools.
    # Status, no-op installs, removal and recovery are independent of them.
    directory = Path(__file__).resolve().parent
    for name, expected in (
        ("build/tools/archive.py", "dabafa5063043f13ff19e651dc7d6d54492071c749ac4623d39a17f24b93cbd1"),
        ("build/tools/build_resources.py", "03dfaa266f91b72cc076bcfc7f8ff3e4d474cf08d834af7ade6c792b779111cf"),
    ):
        if installer.digest(directory / name) != expected:
            raise ValueError("The v1.1.1 build tools are missing or changed. See INSTALL.md.")
    from prepare import prepare

    plugin = Path(__file__).resolve().with_name("ReticleSettings.red")
    with tempfile.TemporaryDirectory(dir=apps, prefix=".rdr-build-") as temp:
        stage = Path(temp) / "stage"
        prepare(game, args.magic_rdr, plugin, args.redhook_zip, stage)
        print(installer.operate("install", apps, stage))


if __name__ == "__main__":
    try:
        main()
    except ImportError:
        sys.exit("Install the dependencies in requirements.txt before setup.")
    except (ValueError, OSError, RuntimeError) as e:
        sys.exit("Installation stopped. " + str(e))
