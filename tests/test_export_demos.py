"""Exercise both standalone runtime examples without downloading a model."""

import re
import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]


class ExportDemoTest(unittest.TestCase):
    def test_cpu_demos_use_the_downloaded_sample_and_enable_normalization(self):
        with tempfile.TemporaryDirectory() as work:
            snapshot = Path(work) / "custom cache" / "checkpoint"
            (snapshot / "example").mkdir(parents=True)
            graph = Path(work) / "onnx"
            graph.mkdir()
            files = ["model_quant.onnx", "config.yaml", "am.mvn"]
            tokenizer = "chn_jpn_yue_eng_ko_spectok.bpe.model"
            for name in files:
                (graph / name).write_bytes(name.encode())
            (snapshot / tokenizer).write_bytes(b"tokenizer")
            audio = snapshot / "example" / "en.mp3"
            audio.touch()
            locations = {"iic/SenseVoiceSmall": snapshot, "iic/SenseVoiceSmall-onnx": graph}

            def download(repo, **kwargs):
                return str(locations[repo])

            def download_file(repo, name):
                return str(locations[repo] / name)

            for script, runtime in (("demo_onnx.py", "funasr_onnx"), ("demo_libtorch.py", "funasr_torch")):
                with self.subTest(script=script):
                    model = Mock(return_value=["transcript"])

                    def load(folder, **kwargs):
                        if runtime == "funasr_onnx":
                            self.assertIs(kwargs["quantize"], True)
                            for name in files:
                                self.assertEqual((Path(folder) / name).read_bytes(), name.encode())
                            self.assertEqual((Path(folder) / tokenizer).read_bytes(), b"tokenizer")
                        else:
                            self.assertEqual(Path(folder), snapshot)
                            self.assertEqual(kwargs["device"], "cpu")
                        return model

                    modules = {
                        "modelscope": SimpleNamespace(snapshot_download=download),
                        "modelscope.hub.file_download": SimpleNamespace(model_file_download=download_file),
                        runtime: SimpleNamespace(SenseVoiceSmall=load),
                        runtime + ".utils.postprocess_utils": SimpleNamespace(rich_transcription_postprocess=str),
                    }
                    with patch.dict(sys.modules, modules), patch("builtins.print") as output:
                        runpy.run_path(str(ROOT / script), run_name="__main__")
                    model.assert_called_once_with([str(audio)], language="auto", textnorm="withitn")
                    output.assert_called_once_with("transcript")
            self.assertFalse((graph / tokenizer).exists())

    def test_readmes_use_the_same_runtime_commands(self):
        for name in ("README.md", "README_zh.md", "README_ja.md"):
            with self.subTest(name=name):
                guide = (ROOT / name).read_text(encoding="utf-8")
                for script in ("demo_onnx.py", "demo_onnx_asr.py --vad", "demo_libtorch.py"):
                    self.assertIn(f"python {script}", guide)
                self.assertIn('textnorm="withitn"', guide)
                self.assertNotIn(".cache/modelscope/hub/", guide)

    def test_default_installs_keep_compatible_packages(self):
        for name in ("README.md", "README_zh.md", "README_ja.md"):
            with self.subTest(name=name):
                guide = (ROOT / name).read_text(encoding="utf-8")
                installs = re.findall(r"^(?:python -m )?pip install (.+)$", guide, re.M)
                for package in ("funasr-onnx", "funasr-torch", "onnx-asr[hub]"):
                    self.assertTrue(any(package in line for line in installs), package)
                for line in installs:
                    self.assertNotIn("==", line)
                    self.assertNotRegex(line, r"(?:^|\s)(?:-U|--upgrade)(?:\s|$)")
