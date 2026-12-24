import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest


MODULE_PATH = (
    Path(__file__).resolve().parents[1] / "benchmarks" / "ser" / "evaluate.py"
)


def load_evaluator():
    spec = importlib.util.spec_from_file_location("ser_evaluate", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_normalize_label_accepts_casia_aliases():
    evaluator = load_evaluator()

    assert evaluator.normalize_label("fear") == "fearful"
    assert evaluator.normalize_label("surprise") == "surprised"
    assert evaluator.normalize_label("NEUTRAL") == "neutral"


def test_extract_emotion_reads_raw_sensevoice_tag():
    evaluator = load_evaluator()

    assert (
        evaluator.extract_emotion("<|zh|><|HAPPY|><|Speech|><|withitn|>hello")
        == "happy"
    )


def test_compute_metrics_reports_ua_wa_and_confusion_without_dropping_classes():
    evaluator = load_evaluator()

    result = evaluator.compute_metrics(
        ["angry", "angry", "fearful", "happy"],
        ["angry", "happy", "fearful", "happy"],
    )

    assert result["wa"] == pytest.approx(0.75)
    assert result["ua"] == pytest.approx((0.5 + 1.0 + 1.0) / 3)
    assert result["confusion"]["angry"] == {"angry": 1, "happy": 1}


def test_extract_emotion_rejects_output_without_an_emotion_tag():
    evaluator = load_evaluator()

    with pytest.raises(ValueError, match="emotion tag"):
        evaluator.extract_emotion("plain transcript")


@pytest.mark.parametrize(
    "bad_record",
    [
        '{"audio": "second.wav", "label": "calm"}',
        '{"audio": "second.wav", "label": "sad", "label": "happy"}',
        '{"audio": "second.wav", "audio": "other.wav", "label": "sad"}',
        '{"audio": " ", "label": "happy"}',
        '{"audio": "second.wav"}',
        '[]',
        '{"audio":',
    ],
)
def test_invalid_manifest_fails_before_model_load(tmp_path, monkeypatch, bad_record):
    evaluator = load_evaluator()
    model = Mock()
    model.return_value.generate.return_value = [{"text": "<|HAPPY|>"}]
    monkeypatch.setitem(sys.modules, "funasr", SimpleNamespace(AutoModel=model))
    path = tmp_path / "samples.jsonl"
    path.write_text('{"audio": "first.wav", "label": "happy"}\n\n' + bad_record, encoding="utf-8")

    with pytest.raises(ValueError, match="manifest line 3"):
        evaluator.evaluate(path, "test", "cpu")
    model.assert_not_called()


def test_valid_manifest_keeps_aliases_and_unicode_in_json_strings(tmp_path, monkeypatch):
    evaluator = load_evaluator()
    model = Mock()
    model.return_value.generate.return_value = [{"text": "<|FEARFUL|>"}]
    monkeypatch.setitem(sys.modules, "funasr", SimpleNamespace(AutoModel=model))
    path = tmp_path / "samples.jsonl"
    path.write_text('{"audio": "one.wav", "label": "fear", "text": "a\u2028b"}\n', encoding="utf-8")

    result = evaluator.evaluate(path, "test", "cpu")
    assert result["wa"] == result["ua"] == 1.0
    model.return_value.generate.assert_called_once_with(input="one.wav", language="auto", use_itn=True)


def test_readmes_link_the_ser_reproduction_contract():
    root = Path(__file__).resolve().parents[1]

    for readme in (root / "README.md", root / "README_zh.md"):
        text = readme.read_text(encoding="utf-8")
        assert "benchmarks/ser/README.md" in text
