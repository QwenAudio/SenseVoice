"""Exercise real multipart uploads without importing a model or downloading weights."""

import os
import runpy
import sys
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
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


class ModelSourceTest(unittest.TestCase):
    def setUp(self):
        self.hub = Mock(return_value=(Mock(), {}))
        self.local = Mock(return_value=(Mock(), {}))

    def start(self, directory=None):
        with patch.dict(os.environ, SENSEVOICE_DEVICE="cpu"), patch.dict(sys.modules, {
            "model": SimpleNamespace(SenseVoiceSmall=SimpleNamespace(from_pretrained=self.hub)),
            "funasr": SimpleNamespace(AutoModel=SimpleNamespace(build_model=self.local)),
            "funasr.utils.postprocess_utils": SimpleNamespace(rich_transcription_postprocess=str),
        }):
            if directory is None:
                os.environ.pop("SENSEVOICE_MODEL_DIR", None)
            else:
                os.environ["SENSEVOICE_MODEL_DIR"] = str(directory)
            runpy.run_path(str(ROOT / "api.py"))

    def test_unset_uses_the_default_model(self):
        self.start()
        self.hub.assert_called_once_with(model="iic/SenseVoiceSmall", device="cpu")
        self.local.assert_not_called()

    def test_local_snapshot_never_uses_the_hub(self):
        with TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            for name in ("configuration.json", "config.yaml", "model.pt", "am.mvn",
                         "chn_jpn_yue_eng_ko_spectok.bpe.model"):
                (root / name).write_bytes(b"fixture")
            self.start(root)
            self.local.assert_called_once_with(
                model=str(root), device="cpu", init_param=str(root / "model.pt"),
                trust_remote_code=False,
            )
            self.hub.assert_not_called()

    def test_incomplete_snapshot_fails_before_model_loading(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "configuration.json").write_text("{}")
            (root / "config.yaml").write_text("model: SenseVoiceSmall")
            (root / "model.pt").touch()
            with self.assertRaisesRegex(FileNotFoundError, "model.pt"):
                self.start(root)
            with self.assertRaisesRegex(ValueError, "SENSEVOICE_MODEL_DIR"):
                self.start("")
            self.hub.assert_not_called()
            self.local.assert_not_called()


class AudioUploadTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = Mock()
        loader = Mock(return_value=(cls.model, {}))
        with patch.dict(os.environ), patch.dict(sys.modules, {
            "model": SimpleNamespace(SenseVoiceSmall=SimpleNamespace(from_pretrained=loader)),
            "funasr.utils.postprocess_utils": SimpleNamespace(rich_transcription_postprocess=str),
        }):
            os.environ.pop("SENSEVOICE_MODEL_DIR", None)
            cls.client = TestClient(runpy.run_path(str(ROOT / "api.py"))["app"])

    def setUp(self):
        self.model.inference = Mock(return_value=([], {}))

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
        wav = encode(torch.full((1600,), 0.125), 16000)
        with patch.object(self.model, "inference", return_value=result):
            response = self.client.post("/api/v1/asr", files={"files": ("test.wav", wav)})
        self.assertEqual(response.status_code, 200)
        item = response.json()["result"][0]
        self.assertEqual(item["raw_text"], raw)
        self.assertEqual(item["clean_text"], "你好hello")

    def test_word_timestamps_are_per_upload_and_per_request(self):
        wav = encode(torch.full((1600,), 0.125), 16000)
        files = [("files", ("a.wav", wav)), ("files", ("b.wav", wav))]

        def transcribe(*, key, output_timestamp=False, **options):
            results = [{"key": key[0], "text": "<|en|>hello"}, {"key": key[1], "text": ""}]
            if output_timestamp:
                results[0].update(words=["hello"], timestamp=[[0, 90]])
                results[1].update(words=[], timestamp=[])
            return results, {}

        with patch.object(self.model, "inference", side_effect=transcribe):
            response = self.client.post(
                "/api/v1/asr", files=files, data={"keys": "speech,quiet", "output_timestamp": "true"}
            )
            self.assertEqual(response.status_code, 200)
            speech, quiet = response.json()["result"]
            self.assertEqual((speech["key"], speech["clean_text"]), ("speech", "hello"))
            self.assertEqual((speech["words"], speech["timestamp"]), (["hello"], [[0, 90]]))
            self.assertEqual((quiet["key"], quiet["words"], quiet["timestamp"]), ("quiet", [], []))

            for options in ({}, {"output_timestamp": "false"}):
                plain = self.client.post("/api/v1/asr", files=files, data=options)
                self.assertEqual(plain.status_code, 200)
                for item in plain.json()["result"]:
                    self.assertNotIn("timestamp", item)
                    self.assertNotIn("words", item)

    def test_timestamp_limit_uses_each_original_upload_duration(self):
        """Keep the full alignment and clip only a final frame past the audio."""
        for samples, rate, end_ms in (
            (16, 16000, 1), (160, 8000, 20), (480, 16000, 30), (496, 16000, 30),
            (1322, 44100, 29),  # Resampling rounds this up to 480 samples at 16 kHz.
        ):
            with self.subTest(samples=samples, rate=rate):
                wav = encode(torch.full((samples,), 0.125), rate)
                rows = [{"key": "short", "text": "hi", "words": ["hi"], "timestamp": [[0, 30]]}]
                self.model.inference.return_value = rows, {}
                response = self.client.post(
                    "/api/v1/asr", files={"files": ("short", wav)}, data={"output_timestamp": "true"}
                )
                self.assertEqual(response.status_code, 200)
                item = response.json()["result"][0]
                self.assertEqual((item["words"], item["timestamp"]), (["hi"], [[0, end_ms]]))

    def test_no_partial_or_zero_length_word_at_clip_end(self):
        """Do not invent a time for a word starting at or past the last millisecond."""
        files = []
        rows = []
        for samples in (1, 320, 480, 496, 1600):
            wav = encode(torch.full((samples,), 0.125), 16000)
            files.append(("files", (str(samples), wav)))
            rows.append({"key": str(samples), "text": "你好", "words": ["你", "好"],
                         "timestamp": [[0, 30], [30, 90]]})
        self.model.inference.return_value = rows, {}
        response = self.client.post("/api/v1/asr", files=files, data={"output_timestamp": "true"})
        self.assertEqual(response.status_code, 200)
        items = response.json()["result"]
        self.assertEqual([item["clean_text"] for item in items], ["你好"] * 5)
        self.assertEqual([item["words"] for item in items], [[], [], [], ["你", "好"], ["你", "好"]])
        expected = [[], [], [], [[0, 30], [30, 31]], [[0, 30], [30, 90]]]
        self.assertEqual([item["timestamp"] for item in items], expected)

    def test_custom_keys_follow_upload_order(self):
        wav = encode(torch.full((1600,), 0.125), 16000)
        files = [("files", ("audio.wav", wav)), ("files", ("audio.wav", wav))]
        response = self.client.post("/api/v1/asr", files=files, data={"keys": "right,left"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.model.inference.call_args.kwargs["key"], ["right", "left"])

    def test_silent_uploads_need_no_inference(self):
        mono = encode(torch.zeros(32000), 16000)
        stereo = encode(torch.zeros(8000, 2), 8000)
        files = [("files", ("first.wav", mono)), ("files", ("second.wav", stereo))]
        for enabled in (False, True):
            response = self.client.post(
                "/api/v1/asr", files=files, data={"output_timestamp": str(enabled).lower()}
            )
            self.assertEqual(response.status_code, 200)
            expected = [
                {"key": name, "text": "", "raw_text": "", "clean_text": ""}
                for name in ("first.wav", "second.wav")
            ]
            if enabled:
                for item in expected:
                    item.update(words=[], timestamp=[])
            self.assertEqual(response.json()["result"], expected)
            self.model.inference.assert_not_called()

    def test_silence_keeps_batch_order_and_preserves_quiet_audio(self):
        silence = encode(torch.zeros(1600), 16000)
        quiet = torch.zeros(1600)
        quiet[300] = 1 / 32768  # One PCM16 step above digital silence.
        clip = encode(quiet, 16000)
        files = [("files", ("same.wav", data)) for data in (silence, clip, silence, clip)]
        rows = [
            {"key": "one", "text": "hello", "words": ["hello"], "timestamp": [[0, 50]]},
            {"key": "two", "text": "你好", "words": ["你", "好"], "timestamp": [[0, 40], [40, 80]]},
        ]
        with patch.object(self.model, "inference", return_value=(rows, {})) as infer:
            response = self.client.post(
                "/api/v1/asr", files=files,
                data={"keys": "pause,one,pause,two", "output_timestamp": "true"},
            )
        self.assertEqual(response.status_code, 200)
        sent = infer.call_args.kwargs
        self.assertEqual(sent["key"], ["one", "two"])
        self.assertEqual(len(sent["data_in"]), 2)
        self.assertTrue(torch.equal(sent["data_in"][0], quiet))
        items = response.json()["result"]
        self.assertEqual([item["key"] for item in items], ["pause", "one", "pause", "two"])
        self.assertEqual([item["clean_text"] for item in items], ["", "hello", "", "你好"])
        self.assertEqual([item["words"] for item in items], [[], ["hello"], [], ["你", "好"]])
        self.assertEqual([item["timestamp"] for item in items], [[], [[0, 50]], [], [[0, 40], [40, 80]]])

    def test_partial_batch_cannot_assign_results_to_the_wrong_file(self):
        clip = encode(torch.full((1600,), 0.125), 16000)
        files = [("files", ("first.wav", clip)), ("files", ("second.wav", clip))]
        with patch.object(self.model, "inference", return_value=([{"text": "one"}], {})):
            response = self.client.post("/api/v1/asr", files=files)
        self.assertEqual(response.status_code, 500)
        self.assertNotIn("result", response.json())

    def test_empty_model_response_cannot_return_only_the_silent_files(self):
        speech = encode(torch.full((1600,), 0.125), 16000)
        silence = encode(torch.zeros(1600), 16000)
        files = [("files", ("first.wav", speech)), ("files", ("second.wav", silence))]
        response = self.client.post("/api/v1/asr", files=files)
        self.assertEqual(response.status_code, 500)
        self.assertNotIn("result", response.json())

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
