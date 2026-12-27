"""Exercise the browser asset builder offline with a small pinned model and tarball."""

import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "prepare.py"
spec = importlib.util.spec_from_file_location("prepare", SCRIPT)
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)


class PrepareTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.assets = self.root / "assets"
        self.tgz = self.root / "ort.tgz"
        self.files = {
            "model_quant.onnx": b"weights",
            "tokens.json": b'["<unk>"]',
            "am.mvn": (
                "<AddShift> 560 560\n<LearnRateCoef> 0 [ " + "-2 " * 560 + "]\n"
                "<Rescale> 560 560\n<LearnRateCoef> 0 [ " + "0.25 " * 560 + "]\n"
            ).encode(),
            "LICENSE": b"license\n",
            "ThirdPartyNotices.txt": b"notices\n",
        }
        for name, contents in self.files.items():
            (self.root / name).write_bytes(contents)
        for name in ("MODEL_HASHES", "NOTICE_HASHES"):
            checks = {k: hashlib.sha256(self.files[k]).hexdigest() for k in getattr(prepare, name)}
            self.override(name, checks)
        self.archive()

    def override(self, name, value):
        change = patch.object(prepare, name, value)
        change.start()
        self.addCleanup(change.stop)

    def archive(self, members=None):
        with tarfile.open(self.tgz, "w:gz") as archive:
            for name in members or prepare.RUNTIME:
                entry = tarfile.TarInfo("package/dist/" + name)
                entry.size = 3
                archive.addfile(entry, io.BytesIO(b"ort"))
            archive.addfile(tarfile.TarInfo("../outside"))
        self.override("ORT_SHA512", hashlib.sha512(self.tgz.read_bytes()).hexdigest())

    def local(self):
        with patch.object(prepare, "urlopen", side_effect=AssertionError("unexpected network")):
            prepare.build(self.assets, self.root, self.tgz, self.root)

    def test_layout_and_cmvn(self):
        self.local()
        self.assertEqual({p.name for p in self.assets.iterdir()}, {
            "model_quant.onnx", "tokens.json", "cmvn.json", "sample.wav", "MODEL_LICENSE.md",
            "ort.wasm.min.mjs", "ort-wasm-simd-threaded.mjs", "ort-wasm-simd-threaded.wasm",
            "ORT-LICENSE.txt",
        })
        self.assertEqual(json.loads((self.assets / "cmvn.json").read_bytes()),
                         {"mean": [-2] * 560, "scale": [0.25] * 560})
        self.assertEqual((self.assets / "ORT-LICENSE.txt").read_bytes(), b"license\n\nnotices\n")
        self.assertFalse((self.root / "outside").exists())

    def test_corrupt_sources_cannot_replace_previous_assets(self):
        self.local()
        current = self.assets / "model_quant.onnx"
        current.write_bytes(b"keep this")
        for path in [self.tgz, self.root / "model_quant.onnx", self.root / "ThirdPartyNotices.txt"]:
            with self.subTest(path=path.name):
                saved = path.read_bytes()
                path.write_bytes(saved + b"!")
                with self.assertRaisesRegex(ValueError, "checksum"):
                    self.local()
                self.assertEqual(current.read_bytes(), b"keep this")
                path.write_bytes(saved)

    def test_missing_runtime_component(self):
        self.archive(prepare.RUNTIME[:1])
        with self.assertRaisesRegex(ValueError, "Missing"):
            self.local()
        self.assertFalse(self.assets.exists())

    def test_stereo_preview_matches_its_caption_fixture(self):
        self.override("STEREO_SHA256", "0" * 64)
        with self.assertRaisesRegex(ValueError, "alternating.wav"):
            self.local()
        self.assertFalse(self.assets.exists())

    def test_invalid_vectors(self):
        for value in (b"", b"<AddShift> 560 560\n<LearnRateCoef> 0 [ 1 2 ]",
                      self.files["am.mvn"].replace(b"-2 ", b"nan ")):
            with self.assertRaises(ValueError):
                prepare.cmvn(value.decode())

    def test_downloads_are_pinned(self):
        requests = []

        def fetch(url, **kwargs):
            requests.append(url)
            name = url.rsplit("/", 1)[-1]
            return io.BytesIO(self.tgz.read_bytes() if name.endswith(".tgz") else self.files[name])

        with patch.object(prepare, "urlopen", side_effect=fetch):
            prepare.build(self.assets)
        self.assertEqual(len(requests), 6)
        self.assertTrue(all(url.startswith("https://") for url in requests))
        self.assertEqual(sum(prepare.REVISION in url for url in requests), 3)
        self.assertEqual(sum(prepare.VERSION in url for url in requests), 3)


if __name__ == "__main__":
    unittest.main()
