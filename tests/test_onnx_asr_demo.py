"""Exercise the optional onnx-asr example without the runtimes or model files."""

import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch


DEMO = Path(__file__).resolve().parents[1] / "demo_onnx_asr.py"


class OnnxAsrDemoTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.model = Mock()
        self.adapter = Mock()
        self.vad = Mock()
        self.hub = Mock()
        self.hub.snapshot_download.return_value = str(self.folder)
        self.hub.model_file_download.return_value = "en.mp3"
        modules = {
            "funasr_onnx": SimpleNamespace(SenseVoiceSmall=self.model),
            "funasr_onnx.utils.postprocess_utils": SimpleNamespace(rich_transcription_postprocess=str),
            "onnx_asr": SimpleNamespace(load_vad=self.vad),
            "onnx_asr.asr": SimpleNamespace(Asr=object, TimestampedResult=str),
            "onnx_asr.adapters": SimpleNamespace(TextResultsAsrAdapter=self.adapter),
            "onnx_asr.preprocessors.resampler": SimpleNamespace(Resampler=Mock()),
            "soundfile": SimpleNamespace(read=Mock(return_value=("audio", 48000))),
            "modelscope": self.hub,
            "modelscope.hub.file_download": self.hub,
        }
        with patch.dict(sys.modules, modules):
            self.demo = runpy.run_path(str(DEMO))
        self.modules = modules

    def test_batch_discards_padding_and_preserves_order(self):
        engine = Mock(side_effect=[["first"], ["second"]])
        asr = self.demo["SenseVoiceAsr"](engine)
        results = asr.recognize_batch([[1, 2], [3, 0]], [2, 1], language="en")
        self.assertEqual(list(results), ["first", "second"])
        engine.assert_called_with([3], language=["en"], textnorm=["withitn"])
        with self.assertRaisesRegex(ValueError, "--vad"):
            list(asr.recognize_batch([[0]], [31 * 16000]))

    def test_default_downloads_only_runtime_files_and_one_sample(self):
        for name in self.demo["MODEL_FILES"]:
            (self.folder / name).touch()
        with patch.dict(sys.modules, self.modules), patch.object(sys, "argv", ["demo"]), patch("builtins.print"):
            self.demo["main"]()
        self.hub.snapshot_download.assert_called_once_with(
            "iic/SenseVoiceSmall-onnx", allow_patterns=self.demo["MODEL_FILES"]
        )
        self.hub.model_file_download.assert_called_once_with("iic/SenseVoiceSmall", "example/en.mp3")
        self.model.assert_called_once_with(str(self.folder), quantize=True)
        self.vad.assert_not_called()

    def test_missing_local_graph_does_not_trigger_export(self):
        with self.assertRaises(FileNotFoundError):
            self.demo["load_asr"](self.folder)
        self.model.assert_not_called()
        self.hub.snapshot_download.assert_not_called()

    def test_local_vad_prints_seconds_without_hub_calls(self):
        for name in [*self.demo["MODEL_FILES"], "silero_vad.onnx"]:
            (self.folder / name).touch()
        segmented = self.adapter.return_value.with_vad.return_value
        segmented.recognize.return_value = [SimpleNamespace(start=0.25, end=2.5, text="speech")]
        args = ["demo", "clip.wav", "--model-dir", str(self.folder), "--vad-dir", str(self.folder)]
        with patch.dict(sys.modules, self.modules), patch.object(sys, "argv", args), patch("builtins.print") as output:
            self.demo["main"]()
        output.assert_called_once_with("0.250 2.500 speech")
        self.vad.assert_called_once_with("silero", path=self.folder)
        self.hub.snapshot_download.assert_not_called()
        self.hub.model_file_download.assert_not_called()
