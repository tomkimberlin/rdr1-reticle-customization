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
