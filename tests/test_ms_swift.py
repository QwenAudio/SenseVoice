"""Offline contracts for the SenseVoiceSmall ms-swift recipe."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples/ms_swift"))
import sense_data as data
import train


class SampleTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.a = self.root / "a.jsonl"
        self.b = self.root / "b.jsonl"
        self.item = json.loads((data.EXAMPLES / "train_example.jsonl").read_text(
            encoding="utf-8").splitlines()[0])
        self.item.update(key="a", source="some clip.wav")
        (self.root / self.item["source"]).touch()

    def write(self, path, **fields):
        path.write_text(json.dumps({**self.item, **fields}) + "\n", encoding="utf-8")

    def test_base_load_does_not_require_the_tuning_backend(self):
        for name in ("configuration.json", "config.yaml", "model.pt", "am.mvn",
                     "chn_jpn_yue_eng_ko_spectok.bpe.model"):
            (self.root / name).touch()
        base = SimpleNamespace(kwargs={"model": "SenseVoiceSmall"})
        modules = {"funasr": SimpleNamespace(AutoModel=Mock(return_value=base)),
                   "torch": SimpleNamespace(jit=SimpleNamespace()), "swift.tuners": None}
        with patch.dict(sys.modules, modules):
            self.assertIs(train.load_base(self.root, "cpu"), base)

    def test_only_missing_torchscript_gets_the_compatibility_hint(self):
        from types import ModuleType
        for name, expected in [("torch.jit", ValueError), ("other", AttributeError)]:
            module = ModuleType(name)
            failure = AttributeError("missing", name="script", obj=module)
            with self.subTest(name=name), patch("builtins.__import__", side_effect=failure):
                with self.assertRaises(expected) as raised:
                    train.load_tuners()
            if expected is ValueError:
                self.assertIn("torch<2.16", str(raised.exception))

    def test_bundled_examples_use_only_public_sample_paths(self):
        (self.root / "example").mkdir()
        for lang in ("zh", "en", "yue", "ko"):
            (self.root / f"example/{lang}.mp3").touch()
        a, b = data.splits(self.root)
        self.assertEqual([len(a), len(b)], [2, 2])
        self.assertEqual(len({row["source"] for row in a + b}), 4)
        for row in a + b:
            self.assertEqual(row["source"].stem, row["text_language"][2:-2])

    def test_notebook_has_a_clean_downloadable_adapter_workflow(self):
        path = ROOT / "examples/ms_swift/quickstart.ipynb"
        book = json.loads(path.read_text(encoding="utf-8"))
        code = {}
        for cell in book["cells"]:
            if cell["cell_type"] == "code":
                self.assertEqual(cell["outputs"], [])
                self.assertIsNone(cell["execution_count"])
                code[cell["id"]] = "".join(cell["source"])
                compile(code[cell["id"]], str(path), "exec")
        self.assertIn("FunAudioLLM/SenseVoiceSmall", code["setup"])
        self.assertIn("torch<2.16", code["setup"])
        self.assertIn("train.py", code["train"])
        self.assertIn("compare.py", code["compare"])
        self.assertIn("adapter_model.safetensors", code["compare"])
        self.assertNotIn("model.pt", code["compare"])
        self.assertIn("files.download(str(verified))", code["download"])

    def test_custom_splits_use_manifest_relative_paths(self):
        self.write(self.a)
        (self.root / "held out.wav").touch()
        self.write(self.b, key="b", source="held out.wav")
        a, b = data.splits(self.root / "unrelated", self.a, self.b)
        self.assertEqual(a[0]["source"].name, "some clip.wav")
        self.assertEqual(b[0]["key"], "b")

    def test_rejects_incomplete_or_leaking_splits(self):
        self.write(self.a)
        with self.assertRaisesRegex(ValueError, "both --train"):
            data.splits(self.root, self.a)
        self.write(self.b)
        with self.assertRaisesRegex(ValueError, "Duplicate key"):
            data.splits(self.root, self.a, self.b)
        self.write(self.b, key="b")
        with self.assertRaisesRegex(ValueError, "both training and validation"):
            data.splits(self.root, self.a, self.b)
        with patch.object(train, "example", return_value=(None, None, b"same audio")):
            with self.assertRaisesRegex(ValueError, "reused"):
                train.check_splits([self.item], [{"key": "renamed"}], None)

    def test_errors_identify_the_row(self):
        for error in ({"key": None}, {"target": " "}, {"target": "<|en|>word"},
                      {"text_language": "en"}, {"event_target": "<|en|>"},
                      {"emo_target": "neutral"}, {"with_or_wo_itn": False},
                      {"source": "missing.wav"}):
            self.write(self.a, **error)
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, r"a.jsonl:1:"):
                data.read_rows(self.a)
        self.a.write_text("\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "no recordings"):
            data.read_rows(self.a)

    def test_labels_follow_native_order_and_ctc_repeat_rule(self):
        tokenizer = Mock()
        values = {self.item[key]: [i] for i, key in enumerate(
            ("text_language", "emo_target", "event_target", "with_or_wo_itn"), 1)}
        values[self.item["target"]] = [5, 5]
        tokenizer.encode.side_effect = values.__getitem__
        self.assertEqual(data.labels(self.item, tokenizer, 3), [1, 2, 3, 4, 5, 5])
        with self.assertRaisesRegex(ValueError, "cannot align"):
            data.labels(self.item, tokenizer, 2)
        values[self.item["target"]] = [5, 0]
        with self.assertRaisesRegex(ValueError, "known transcript"):
            data.labels(self.item, tokenizer, 4)

    def test_no_overwrite(self):
        with self.assertRaisesRegex(ValueError, "new --output"):
            train.run(SimpleNamespace(output=self.root))


@unittest.skipUnless(importlib.util.find_spec("swift") and importlib.util.find_spec("funasr"),
                     "requires the optional training environment")
class AdapterTests(unittest.TestCase):
    def test_native_loss_gradient_and_adapter_round_trip(self):
        import copy
        import torch
        from swift.tuners import Swift
        from funasr.models.sense_voice.model import SenseVoiceSmall

        torch.manual_seed(0)
        base = SenseVoiceSmall(encoder="SenseVoiceEncoderSmall", input_size=16, vocab_size=25018,
                               encoder_conf=dict(output_size=16, linear_units=32, num_blocks=2,
                                                 input_layer="pe", tp_blocks=1))
        original = copy.deepcopy(base)
        model = train.add_lora(base)
        batch = train.collate([
            (torch.randn(8, 16), torch.tensor([24884, 25004, 24993, 25016, 2, 3]), None),
            (torch.randn(6, 16), torch.tensor([24885, 25004, 24993, 25017, 5]), None),
        ])
        self.assertEqual(batch["text"][1, -1], -1)
        self.assertEqual(batch["speech_lengths"].tolist(), [8, 6])
        params = [p for p in model.parameters() if p.requires_grad]
        optimizer = torch.optim.AdamW(params, lr=1e-3)
        loss, stats, _ = model(**batch)
        torch.testing.assert_close(loss.detach(), stats["loss_ctc"] + stats["loss_rich"])
        loss.mean().backward()
        self.assertTrue(all(".lora_" in k for k, p in model.named_parameters() if p.requires_grad))
        self.assertGreater(torch.nn.utils.clip_grad_norm_(params, 1.0, error_if_nonfinite=True), 0)
        optimizer.step()
        with tempfile.TemporaryDirectory() as tmp:
            model.save_pretrained(tmp, safe_serialization=True)
            self.assertTrue((Path(tmp) / "adapter_model.safetensors").is_file())
            reloaded = Swift.from_pretrained(original, tmp).merge_and_unload()
            expected = model.merge_and_unload()
            for k, value in expected.state_dict().items():
                torch.testing.assert_close(value, reloaded.state_dict()[k])


if __name__ == "__main__":
    unittest.main()
