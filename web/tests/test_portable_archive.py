"""Exercise the ZIP builder without downloading a model or installing Node."""
import base64
import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

SCRIPT = Path(__file__).resolve().parents[1] / "portable/archive.py"
spec = importlib.util.spec_from_file_location("portable_archive", SCRIPT)
archive = importlib.util.module_from_spec(spec)
spec.loader.exec_module(archive)


class PortableArchiveTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.web, self.folder = root / "web", root / "build"
        self.output = root / "demo.zip"
        self.sidecar = root / "demo.zip.sha256"
        for directory in ("web/assets", "web/example", "build/data", "build/assets"):
            (root / directory).mkdir(parents=True)
        options = patch.multiple(archive, WEB=self.web, BLOCK=3)
        options.start()
        self.addCleanup(options.stop)

        for name in ("LICENSE", "assets/MODEL_LICENSE.md", "assets/ORT-LICENSE.txt", "style.css"):
            source = self.web / name if name.endswith((".txt", ".css")) else root / Path(name).name
            source.write_text(name)
            (self.folder / name).write_bytes(source.read_bytes())
        (self.folder / "index.html").write_text("""connect-src 'none' <script src="./app.js"></script>""")
        model = b"weights"
        digest = hashlib.sha256(model).hexdigest()
        (self.web / "model-info.mjs").write_text(
            f"export const SIZE = {len(model)};\nexport const DIGEST = '{digest}';\n"
        )
        app = [digest.encode(), str(list(hashlib.sha256(b"wasm").digest())).encode()]
        for name in ("assets/sample.wav", "example/alternating.wav",
                     "example/chapters.mp4", "example/chapters.webm"):
            (self.web / name).write_text(name)
            app.append(base64.b64encode(name.encode()))
        for key, filename, data in [("wasm", "ort-wasm-simd-threaded.wasm", b"wasm"),
                                    ("model", "model_quant.onnx", model)]:
            (self.web / "assets" / filename).write_bytes(data)
            for n in range(0, len(data), 3):
                name = f"data/{key}-{n // 3}.js"
                app.append(name.encode())
                encoded = base64.b64encode(data[n:n + 3])
                (self.folder / name).write_bytes(b'document.currentScript.block="' + encoded + b'";\n')
        (self.folder / "app.js").write_bytes(b" ".join(app))

    def test_reproducible_layout_and_hash(self):
        archive.package(self.folder, self.output)
        second = self.output.with_name("another.zip")
        archive.package(self.folder, second)
        self.assertEqual(self.output.read_bytes(), second.read_bytes())
        digest = hashlib.sha256(self.output.read_bytes()).hexdigest()
        self.assertEqual(self.sidecar.read_text(), f"{digest}  demo.zip\n")
        with zipfile.ZipFile(self.output) as z:
            expected = {"SenseVoice-Offline/" + p.relative_to(self.folder).as_posix(): p.read_bytes()
                        for p in self.folder.rglob("*") if p.is_file()}
            expected["SenseVoice-Offline/START_HERE.txt"] = archive.START.read_bytes()
            self.assertCountEqual(z.namelist(), expected)
            for name, contents in expected.items():
                self.assertEqual(z.read(name), contents)
            self.assertIn(b"CC BY 4.0", z.read("SenseVoice-Offline/START_HERE.txt"))

    def rejected(self):
        with self.assertRaises(ValueError):
            archive.package(self.folder, self.output)
        self.assertFalse(self.output.exists())
        self.assertFalse(self.sidecar.exists())

    def test_damaged_assets_and_mismatched_model(self):
        for path in (self.folder / "data/model-0.js", self.folder / "data/wasm-1.js",
                     self.folder / "assets/ORT-LICENSE.txt", self.folder / "LICENSE",
                     self.folder / "app.js", self.folder / "index.html", self.web / "model-info.mjs"):
            with self.subTest(name=path.name):
                original = path.read_bytes()
                path.write_bytes(b"broken")
                self.rejected()
                path.write_bytes(original)

    def test_changed_runtime_with_matching_blocks_but_stale_worker(self):
        (self.web / "assets/ort-wasm-simd-threaded.wasm").write_bytes(b"wasX")
        (self.folder / "data/wasm-1.js").write_bytes(b'document.currentScript.block="WA==";\n')
        self.rejected()

    def test_extra_or_missing_files(self):
        for name in (".env", "assets/notes.txt", "data/model-3.js"):
            with self.subTest(name=name):
                path = self.folder / name
                path.touch()
                self.rejected()
                path.unlink()
        (self.folder / "data/model-1.js").unlink()
        self.rejected()

    def test_symlink_to_matching_content(self):
        path = self.folder / "LICENSE"
        path.unlink()
        try:
            path.symlink_to(self.web.parent / "LICENSE")
        except OSError as error:
            self.skipTest(str(error))
        self.rejected()

    def test_existing_outputs_are_preserved(self):
        with self.assertRaises(ValueError):
            archive.package(self.folder, self.folder / "bad.zip")
        for path in (self.sidecar, self.output):
            with self.subTest(name=path.name):
                path.write_bytes(b"existing")
                with self.assertRaises(FileExistsError):
                    archive.package(self.folder, self.output)
                self.assertEqual(path.read_bytes(), b"existing")
                path.unlink()
                self.assertFalse(self.output.exists())
                self.assertFalse(self.sidecar.exists())
