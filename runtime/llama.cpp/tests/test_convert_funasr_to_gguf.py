"""Exercise the GGUF wrapper offline with no model dependencies."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


RUNTIME = Path(__file__).resolve().parents[1]
SCRIPT = RUNTIME / "convert-funasr-to-gguf.py"


class ConverterTests(unittest.TestCase):
    def test_missing_exporter_stops_before_download(self):
        with tempfile.TemporaryDirectory() as directory:
            script = shutil.copy(SCRIPT, directory)
            for model, exporter in (
                ("paraformer", "export_paraformer_gguf.py"),
                ("nano-encoder", "export_encoder_gguf.py"),
            ):
                with self.subTest(model=model):
                    result = subprocess.run(
                        [sys.executable, "-I", "-S", script, model, "--wtype", "f16"],
                        capture_output=True, text=True,
                    )
                    self.assertEqual(result.returncode, 1)
                    self.assertIn(f"cannot find {exporter}", result.stderr)
                    self.assertIn("modelscope/FunASR", result.stderr)
                    self.assertNotIn("downloading", result.stdout)

    def test_bundled_exporters_pass_the_expected_arguments(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script = shutil.copy(SCRIPT, root)
            (root / "model.pt").touch()
            (root / "am.mvn").touch()
            (root / "huggingface_hub.py").write_text(
                "def snapshot_download(repo): return '.'\n"
            )
            for model, exporter, stem in (
                ("sensevoice", "export_sensevoice_gguf.py", "sensevoice-small"),
                ("fsmn-vad", "export_vad_gguf.py", "fsmn-vad"),
            ):
                with self.subTest(model=model):
                    self.assertTrue((RUNTIME / exporter).is_file())
                    (root / exporter).write_text(
                        "from pathlib import Path\n"
                        "import sys\n"
                        "Path(sys.argv[sys.argv.index('--out') + 1]).write_text(' '.join(sys.argv[1:]))\n"
                    )
                    subprocess.run(
                        [sys.executable, "-E", "-S", script, model], cwd=root,
                        check=True, capture_output=True, text=True,
                    )
                    args = (root / f"{stem}.gguf").read_text().split()
                    self.assertEqual(Path(args[args.index("--model_pt") + 1]).name, "model.pt")
                    self.assertEqual(Path(args[args.index("--mvn") + 1]).name, "am.mvn")
                    self.assertEqual("--wtype" in args, model == "sensevoice")


if __name__ == "__main__":
    unittest.main()
