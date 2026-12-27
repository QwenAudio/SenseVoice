"""Exercise real multipart uploads without importing a model or downloading weights."""

import runpy
import sys
import unittest
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import soundfile as sf
import torch
import torchaudio
from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]


def encode(samples, rate, fmt="WAV"):
    output = BytesIO()
    sf.write(output, samples.numpy(), rate, format=fmt)
    return output.getvalue()


class AudioUploadTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = Mock()
        cls.model.inference.return_value = ([], {})
        loader = Mock(return_value=(cls.model, {}))
        with patch.dict(sys.modules, {
            "model": SimpleNamespace(SenseVoiceSmall=SimpleNamespace(from_pretrained=loader)),
            "funasr.utils.postprocess_utils": SimpleNamespace(rich_transcription_postprocess=str),
        }):
            cls.client = TestClient(runpy.run_path(str(ROOT / "api.py"))["app"])

    def setUp(self):
        self.model.reset_mock()

    def test_wav_and_mp3_without_torchcodec(self):
        mono = torch.sin(torch.arange(16000) * 0.1) * 0.25
        stereo = torch.tensor([0.5, -0.25]).repeat(4410, 1)
        files = [
            ("files", ("mono.wav", encode(mono, 16000))),
            ("files", ("stereo.wav", encode(stereo, 44100))),
            ("files", ("mono.mp3", encode(mono, 16000, "MP3"))),
        ]
        with patch.dict(sys.modules, {"torchcodec.decoders": None}):
            response = self.client.post("/api/v1/asr", files=files)
        self.assertEqual(response.status_code, 200)
        inputs = self.model.inference.call_args.kwargs
        self.assertEqual(inputs["key"], ["mono.wav", "stereo.wav", "mono.mp3"])
        self.assertEqual(inputs["fs"], 16000)
        wav, downmixed, mp3 = inputs["data_in"]
        torch.testing.assert_close(wav, mono, atol=1 / 32768, rtol=0)
        expected = torchaudio.functional.resample(stereo.T, 44100, 16000).mean(0)
        torch.testing.assert_close(downmixed, expected)
        self.assertEqual(mp3.ndim, 1)
        self.assertEqual(mp3.dtype, torch.float32)
        self.assertGreater(mp3.abs().max().item(), 0.1)

    def test_clean_text_preserves_speech_between_tags(self):
        raw = "<|zh|><|NEUTRAL|>你好<|en|><|Speech|>hello"
        result = ([{"key": "test.wav", "text": raw}], {})
        wav = encode(torch.zeros(1600), 16000)
        with patch.object(self.model.inference, "return_value", result):
            response = self.client.post("/api/v1/asr", files={"files": ("test.wav", wav)})
        self.assertEqual(response.status_code, 200)
        item = response.json()["result"][0]
        self.assertEqual(item["raw_text"], raw)
        self.assertEqual(item["clean_text"], "你好hello")

    def test_custom_keys_follow_upload_order(self):
        wav = encode(torch.zeros(1600), 16000)
        files = [("files", ("audio.wav", wav)), ("files", ("audio.wav", wav))]
        response = self.client.post("/api/v1/asr", files=files, data={"keys": "right,left"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.model.inference.call_args.kwargs["key"], ["right", "left"])

    def test_invalid_keys_fail_before_decoding_or_inference(self):
        files = [("files", ("a.wav", b"audio")), ("files", ("b.wav", b"audio"))]
        for keys in ("one", "one,two,three", ",two", "one,", "one,  "):
            with self.subTest(keys=keys), patch.object(torchaudio, "load") as decode:
                decode.return_value = (torch.ones(1, 320), 16000)
                response = self.client.post("/api/v1/asr", files=files, data={"keys": keys})
                self.assertEqual(response.status_code, 400)
                self.assertIn("keys", response.json()["detail"])
                decode.assert_not_called()
                self.model.inference.assert_not_called()

    def test_existing_decoder_is_preferred(self):
        audio = torch.ones(1, 320)
        with patch.object(torchaudio, "load", return_value=(audio, 16000)):
            response = self.client.post("/api/v1/asr", files={"files": ("test.wav", b"audio")})
        self.assertEqual(response.status_code, 200)
        torch.testing.assert_close(self.model.inference.call_args.kwargs["data_in"][0], audio[0])

    def test_nonfinite_float_wav_rejects_the_batch_before_inference(self):
        good = encode(torch.zeros(320), 16000)
        for sample in (float("nan"), float("inf"), -float("inf")):
            with self.subTest(sample=sample):
                stereo = torch.zeros(320, 2)
                stereo[100, 1] = sample
                buf = BytesIO()
                sf.write(buf, stereo.numpy(), 8000, format="WAV", subtype="FLOAT")
                with patch.object(torchaudio, "load", side_effect=ImportError):
                    response = self.client.post("/api/v1/asr", files=[
                        ("files", ("good.wav", good)),
                        ("files", ("invalid.wav", buf.getvalue())),
                    ])
                self.assertEqual(response.status_code, 400)
                self.model.inference.assert_not_called()

    def test_nonfinite_torchaudio_result_is_rejected(self):
        audio = torch.tensor([[0.0, float("nan")]])
        with patch.object(torchaudio, "load", return_value=(audio, 16000)):
            response = self.client.post("/api/v1/asr", files={"files": ("bad.wav", b"audio")})
        self.assertEqual(response.status_code, 400)
        self.model.inference.assert_not_called()

    def test_invalid_audio_never_reaches_inference(self):
        for payload in (b"", b"not an audio file", encode(torch.empty(0), 16000)):
            with self.subTest(size=len(payload)), patch.dict(sys.modules, {"torchcodec.decoders": None}):
                response = self.client.post("/api/v1/asr", files={"files": ("bad.wav", payload)})
                self.assertEqual(response.status_code, 400)
                self.model.inference.assert_not_called()
