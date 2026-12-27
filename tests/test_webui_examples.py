"""Check WebUI examples without downloading weights or starting a server."""

import runpy
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import numpy as np
import soundfile as sf


ROOT = Path(__file__).resolve().parents[1]


class WebUIExamplesTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.snapshot = self.root / "model cache"
        self.local = self.root / "example"
        self.local.mkdir()
        (self.snapshot / "example").mkdir(parents=True)

    def load(self, postprocess=None):
        model = SimpleNamespace(model_path=str(self.snapshot))
        gradio = MagicMock()
        modules = {
            "funasr": SimpleNamespace(AutoModel=lambda **kwargs: model),
            "funasr.utils.postprocess_utils": postprocess or MagicMock(),
            "gradio": gradio,
            "torch": MagicMock(),
            "torchaudio": MagicMock(),
        }
        entry = self.root / "webui.py"
        shutil.copyfile(ROOT / "webui.py", entry)
        with patch.dict(sys.modules, modules):
            app = runpy.run_path(str(entry))
        return app, gradio

    def write_audio(self, path, rate):
        data = np.sin(np.arange(rate // 4) * 0.1) * 0.3
        sf.write(path, data, rate)

    def test_model_clips_are_decoded_and_paired_with_languages(self):
        for lang in ("zh", "yue", "en", "ja", "ko"):
            self.write_audio(self.snapshot / "example" / f"{lang}.mp3", 16000)
        app, gradio = self.load()
        app["launch"]()
        gradio.Examples.assert_called_once()
        args = gradio.Examples.call_args.kwargs
        self.assertFalse(args["run_on_click"])
        self.assertFalse(args["cache_examples"])
        rows = args["examples"]
        self.assertEqual([lang for _, lang in rows], ["zh", "yue", "en", "ja", "ko"])
        for (rate, samples), _ in rows:
            self.assertEqual(rate, 16000)
            self.assertEqual(samples.dtype, np.int16)
            self.assertGreater(np.max(np.abs(samples)), 1000)

    def test_local_override_and_optional_examples(self):
        self.write_audio(self.snapshot / "example" / "en.mp3", 16000)
        self.write_audio(self.local / "en.mp3", 24000)
        self.write_audio(self.local / "rich_2.wav", 8000)
        self.write_audio(self.local / "unrelated.wav", 8000)
        self.write_audio(self.snapshot / "private.wav", 8000)
        app, _ = self.load()
        rows = app["load_audio_examples"](self.snapshot, self.local)
        self.assertEqual([(audio[0], lang) for audio, lang in rows], [(24000, "en"), (8000, "auto")])

    def test_corrupt_local_clip_falls_back_to_checkpoint(self):
        (self.local / "en.mp3").write_bytes(b"not audio")
        self.write_audio(self.snapshot / "example" / "en.mp3", 16000)
        app, _ = self.load()
        rows = app["load_audio_examples"](self.snapshot, self.local)
        self.assertEqual([(audio[0], lang) for audio, lang in rows], [(16000, "en")])

    def test_upload_only_launch_when_examples_are_missing(self):
        app, gradio = self.load()
        app["launch"]()
        gradio.Examples.assert_not_called()
        gradio.Audio.assert_called_once()
        gradio.Blocks.return_value.__enter__.return_value.launch.assert_called_once()

    def test_transcript_keeps_words_apart_and_survives_music_only_segments(self):
        from funasr.utils import postprocess_utils

        app, _ = self.load(postprocess_utils)
        speech = "<|en|><|NEUTRAL|><|Speech|><|withitn|>"
        music = "<|en|><|NEUTRAL|><|BGM|><|withitn|>"
        korean = "<|ko|><|NEUTRAL|><|Speech|><|withitn|>"
        chinese = "<|zh|><|NEUTRAL|><|Speech|><|withitn|>"
        for raw, expected in (
            (f"{speech}we are done. {speech}next item", "we are done. next item"),
            (f"{korean}다음 {korean}문장", "다음 문장"),
            (f"{chinese}你好 {chinese}世界", "你好世界"),
            (f"{music} {music}", "🎼"),
        ):
            with self.subTest(raw=raw):
                app["model"].generate = lambda **kwargs: [{"text": raw}]
                self.assertEqual(app["model_inference"]("call.wav", "auto"), expected)
