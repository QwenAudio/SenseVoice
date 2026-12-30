import hashlib
import importlib.util
import json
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


@pytest.mark.parametrize("alias", [False, True])
def test_cli_rejects_manifest_as_output_before_inference(tmp_path, monkeypatch, alias):
    evaluator = load_evaluator()
    manifest = tmp_path / "input.jsonl"
    original = b'{"audio":"a.wav","label":"happy"}\n'
    manifest.write_bytes(original)
    output = manifest
    if alias:
        output = tmp_path / "report.json"
        output.hardlink_to(manifest)
    evaluate = Mock(return_value={"records": 1})
    monkeypatch.setattr(evaluator, "evaluate", evaluate)
    monkeypatch.setattr(sys, "argv", ["evaluate.py", str(manifest), "--output", str(output)])

    with pytest.raises(SystemExit) as exc:
        evaluator.main()
    assert exc.value.code == 2
    evaluate.assert_not_called()
    assert manifest.read_bytes() == original


def test_cli_updates_a_distinct_report(tmp_path, monkeypatch):
    evaluator = load_evaluator()
    manifest = tmp_path / "input.jsonl"
    manifest.write_text('{"audio":"a.wav","label":"happy"}\n', encoding="utf-8")
    output = tmp_path / "report.json"
    output.write_text("old", encoding="utf-8")
    monkeypatch.setattr(evaluator, "evaluate", Mock(return_value={"records": 1}))
    monkeypatch.setattr(sys, "argv", ["evaluate.py", str(manifest), "--output", str(output)])

    evaluator.main()
    assert json.loads(output.read_text(encoding="utf-8")) == {"records": 1}


@pytest.mark.parametrize("bad_output", [None, [], [{}], [{"text": None}], [{"text": "no tag"}]])
def test_invalid_model_output_identifies_the_record(tmp_path, monkeypatch, bad_output):
    evaluator = load_evaluator()
    model = Mock()
    model.return_value.generate.side_effect = [[{"text": "<|HAPPY|>"}], bad_output]
    monkeypatch.setitem(sys.modules, "funasr", SimpleNamespace(AutoModel=model))
    path = tmp_path / "samples.jsonl"
    path.write_text(
        '{"audio":"first.wav","label":"happy"}\n'
        '{"audio":"second.wav","label":"sad"}\n',
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="record 2"):
        evaluator.evaluate(path, "test", "cpu")


def test_run_info_identifies_the_inputs_used_for_scoring(tmp_path, monkeypatch, capsys):
    evaluator = load_evaluator()
    manifest = tmp_path / "private.jsonl"
    raw = '\r\n{"audio":"秘密.wav","label":"fear","text":"a\u2028b"}\r\n'.encode()
    manifest.write_bytes(raw)
    checkpoint = tmp_path / "local" / "model.pt"
    checkpoint.parent.mkdir()
    checkpoint.write_bytes(b"weights")
    model = Mock()
    model.return_value.kwargs = {"init_param": str(checkpoint), "device": "cpu"}

    def predict(**kwargs):
        # A later read of the manifest could describe a different experiment.
        manifest.write_text("changed", encoding="utf-8")
        return [{"text": "<|FEARFUL|>"}]

    model.return_value.generate.side_effect = predict
    monkeypatch.setitem(sys.modules, "funasr", SimpleNamespace(AutoModel=model, __version__="1.4.30"))
    output = tmp_path / "result.json"
    monkeypatch.setattr(sys, "argv", [
        "evaluate.py", str(manifest), "--device", "cuda:0", "--output", str(output),
        "--run-info", "--model-revision", "v1", "--dataset-version", "split-2",
    ])
    evaluator.main()

    report = json.loads(output.read_text(encoding="utf-8"))
    assert json.loads(capsys.readouterr().out) == report
    assert "秘密" not in str(report) and str(tmp_path) not in str(report)
    info = report.pop("run_info")
    assert report == evaluator.compute_metrics(["fear"], ["fearful"])
    assert info["manifest_sha256"] == hashlib.sha256(raw).hexdigest()
    assert info["checkpoint_sha256"] == hashlib.sha256(b"weights").hexdigest()
    assert info["dataset_version"] == "split-2"
    assert info["model"] == "iic/SenseVoiceSmall"
    assert info["requested_revision"] == "v1"
    assert info["requested_device"] == "cuda:0"
    assert info["device"] == "cpu"
    assert info["versions"]["funasr"] == "1.4.30"
    model.assert_called_once_with(
        model="iic/SenseVoiceSmall", device="cuda:0", disable_update=True, model_revision="v1"
    )
    model.return_value.generate.assert_called_once_with(input="秘密.wav", **info["inference"])


def test_local_model_run_info_and_default_report(tmp_path, monkeypatch):
    evaluator = load_evaluator()
    manifest = tmp_path / "list.jsonl"
    manifest.write_text('{"audio":"voice.wav","label":"happy"}', encoding="utf-8")
    model = Mock()
    model.return_value.kwargs = {}
    model.return_value.generate.return_value = [{"text": "<|HAPPY|>"}]
    monkeypatch.setitem(sys.modules, "funasr", SimpleNamespace(AutoModel=model))
    args = (manifest, str(tmp_path), "cpu")
    with monkeypatch.context() as guard:
        guard.setattr(evaluator, "_checkpoint_sha256", Mock(side_effect=AssertionError))
        plain = evaluator.evaluate(*args)
    assert plain == evaluator.compute_metrics(["happy"], ["happy"])
    model.assert_called_once_with(model=str(tmp_path), device="cpu", disable_update=True)
    report = evaluator.evaluate(*args, run_info=True)
    info = report.pop("run_info")
    assert report == plain
    assert info["checkpoint_sha256"] is None
    assert info["model"] == "local"
    assert info["requested_revision"] is None
    assert str(tmp_path) not in str(info)


def test_readmes_link_the_ser_reproduction_contract():
    root = Path(__file__).resolve().parents[1]

    for readme in (root / "README.md", root / "README_zh.md"):
        text = readme.read_text(encoding="utf-8")
        assert "benchmarks/ser/README.md" in text
