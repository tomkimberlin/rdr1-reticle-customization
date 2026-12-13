"""Offline launcher tests. Disposable synthetic inputs only, no game or reader."""

import contextlib
import hashlib
import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import installer
import quickstart as q


def digest(data):
    return hashlib.sha256(data).hexdigest()


def put(file, data):
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(data)


def package(folder, name, files):
    path = folder / name
    with zipfile.ZipFile(path, "w") as z:
        for n, data in files.items():
            z.writestr(q.NAME + "/" + n, data)
    return name, digest(path.read_bytes())


class QuickStart(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.apps = self.root / "Steam & test" / "steamapps"
        self.game = self.apps / "common" / installer.TITLE
        self.manifest = self.apps / "appmanifest_2668510.acf"
        put(self.manifest, b'"appid" "2668510"\n"buildid" "16471194"\n'
            b'"StateFlags" "4"\n"installdir" "Red Dead Redemption"\n')
        self.reader = self.root / "reader ; $(exit 4)"
        put(self.reader / "Magic_RDR/Application/AppGlobals.cs", b"fixture")
        self.pref = self.game / "ReticleSettings/aiming.ini"
        self.save = self.apps / "compatdata/2668510/sentinel"
        for path in self.pref, self.save:
            put(path, b"unchanged")
        put(self.game / "RDR.exe", b"fixture")
        stock, native = {}, {}
        for n, h in installer.STOCK.items():
            if h:
                put(self.game / n, n.encode())
            stock[n] = digest(n.encode()) if h else None
            native[n] = digest(("mod" + n).encode())
        # The real transaction code runs against fixture hashes in the temporary ZIP.
        program = (ROOT / "installer.py").read_text()
        program = program.replace('if __name__ == "__main__":',
            f'EXE = "{digest(b"fixture")}"\nSTOCK = {stock!r}\nNATIVE = {native!r}\n'
            'if __name__ == "__main__":')
        helpers = {"build/tools/" + n: b"# fixture" for n in ("archive.py", "build_resources.py")}
        setup = (ROOT / "setup.py").read_text()
        for line in (ROOT / "TOOLCHAIN.sha256").read_text().splitlines():
            expected, name = line.split()
            setup = setup.replace(expected, digest(helpers[name]))
        stub = """from installer import NATIVE
def prepare(game, reader, plugin, runtime, stage):
    assert runtime.read_bytes() == b'loader'
    assert reader.name == 'reader ; $(exit 4)'
    for key in NATIVE:
        p = stage / key
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_bytes(('mod' + key).encode())
"""
        program += """
original = change
def change(*args):
    original(*args)
    if (args[1].parent / "test-interrupt").exists() and args[3] == NATIVE["game/content.rpf"]:
        raise OSError("simulated failure after first replacement")
"""
        mod = package(self.root, q.MOD[0], {
            "installer.py": program, "setup.py": setup, "prepare.py": stub,
        })
        tools = package(self.root, q.TOOLS[0], helpers)
        put(self.root / q.LOADER[0], b"loader")
        self.deps = self.enterContext(patch.object(q, "dependencies"))
        self.enterContext(patch.multiple(q, MOD=mod, TOOLS=tools, LOADER=(q.LOADER[0], digest(b"loader"))))
        self.enterContext(patch.dict(q.os.environ, {"PYTHONPATH": str(self.reader)}))
        put(self.reader / "sitecustomize.py", b"import os; os._exit(77)")

    def launch(self, action, reader=None):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            q.execute(action, self.root, self.apps, reader)
        return out.getvalue()

    def test_detection(self):
        with self.assertRaises(ValueError):
            q.library(self.root, None)
        for n in (".local/share/Steam", ".steam/steam"):
            root = self.root / n
            root.parent.mkdir(parents=True, exist_ok=True)
            root.symlink_to(self.apps.parent)
        self.assertEqual(q.library(self.root, None), self.apps)
        put(self.root / ".var/app/com.valvesoftware.Steam/data/Steam/steamapps" / self.manifest.name, b"x")
        with self.assertRaises(ValueError):
            q.library(self.root, None)
        self.assertEqual(q.library(self.root, self.apps), self.apps)

    def test_lifecycle(self):
        self.assertIn("verified", self.launch("check", self.reader))
        self.assertFalse((self.apps / installer.STATE).exists())
        self.deps.assert_not_called()
        self.assertIn("backups verified", self.launch("install", self.reader))
        for name in (q.TOOLS[0], q.LOADER[0]):
            (self.root / name).unlink()
        self.assertIn("backups verified", self.launch("install"))
        self.deps.assert_called_once()
        self.assertIn("restored", self.launch("uninstall"))
        self.assertIn("stock", self.launch("status"))
        for key, expected in installer.STOCK.items():
            path = self.game / key
            self.assertEqual(path.read_bytes() if path.exists() else None, key.encode() if expected else None)
        for path in self.pref, self.save:
            self.assertEqual(path.read_bytes(), b"unchanged")

    def test_mid_install_rollback(self):
        put(self.game / "game/test-interrupt", b"fixture")
        with self.assertRaises(q.subprocess.CalledProcessError):
            self.launch("install", self.reader)
        self.assertIn("stock (originals retained)", self.launch("status"))
        for path in self.pref, self.save:
            self.assertEqual(path.read_bytes(), b"unchanged")

    def test_rejections(self):
        with self.assertRaisesRegex(ValueError, "reader"):
            self.launch("install")
        for pin in (q.MOD, q.TOOLS, q.LOADER):
            path = self.root / pin[0]
            data = path.read_bytes()
            path.unlink()
            with self.assertRaisesRegex(ValueError, "original"):
                self.launch("install", self.reader)
            path.write_bytes(data + b"changed")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                self.launch("install", self.reader)
            path.write_bytes(data)
        (self.game / "RDR.exe").write_bytes(b"changed")
        with self.assertRaises(q.subprocess.CalledProcessError):
            self.launch("install", self.reader)
        self.deps.assert_not_called()
        self.assertFalse((self.apps / installer.STATE).exists())

    def test_reject_wheel(self):
        with patch.object(q.urllib.request, "urlopen", return_value=io.BytesIO(b"changed")):
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                self.fetch(self.root, 13)
        self.assertFalse((self.root / "deps").exists())

    fetch = staticmethod(q.dependencies)


if __name__ == "__main__":
    unittest.main()
