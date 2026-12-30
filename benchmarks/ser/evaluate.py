#!/usr/bin/env python3
"""Evaluate zero-shot SenseVoice emotion predictions from a JSONL manifest."""

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from importlib import metadata
from pathlib import Path


CANONICAL_LABELS = (
    "angry",
    "fearful",
    "happy",
    "neutral",
    "sad",
    "surprised",
)
LABEL_ALIASES = {
    "angry": "angry",
    "fear": "fearful",
    "fearful": "fearful",
    "happy": "happy",
    "neutral": "neutral",
    "sad": "sad",
    "surprise": "surprised",
    "surprised": "surprised",
}
EMOTION_TAG = re.compile(r"<\|(?P<label>[A-Z_]+)\|>")


def normalize_label(label):
    """Map dataset and model spellings to the six CASIA evaluation labels."""
    normalized = label.strip().lower()
    try:
        return LABEL_ALIASES[normalized]
    except KeyError as exc:
        raise ValueError(f"unsupported emotion label: {label!r}") from exc


def extract_emotion(raw_text):
    """Read SenseVoice's raw emotion control tag before text post-processing."""
    for match in EMOTION_TAG.finditer(raw_text):
        label = match.group("label").lower()
        if label in LABEL_ALIASES:
            return normalize_label(label)
    raise ValueError(f"SenseVoice output has no supported emotion tag: {raw_text!r}")


def compute_metrics(references, predictions):
    """Return weighted accuracy, unweighted accuracy, and a sparse confusion map."""
    if not references:
        raise ValueError("no evaluation records")
    if len(references) != len(predictions):
        raise ValueError("reference and prediction counts differ")

    confusion = defaultdict(Counter)
    totals = Counter()
    correct = Counter()
    for reference, prediction in zip(references, predictions):
        reference = normalize_label(reference)
        prediction = normalize_label(prediction)
        totals[reference] += 1
        confusion[reference][prediction] += 1
        if reference == prediction:
            correct[reference] += 1

    recalls = {label: correct[label] / totals[label] for label in totals}
    return {
        "records": len(references),
        "wa": sum(correct.values()) / len(references),
        "ua": sum(recalls.values()) / len(recalls),
        "recall_by_label": recalls,
        "confusion": {label: dict(confusion[label]) for label in sorted(confusion)},
    }


def _unique_fields(pairs):
    """Reject repeated fields before JSON decoding can discard a path or label."""
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"duplicate JSON field {key!r}")
        fields[key] = value
    return fields


def read_manifest(path, *, digest=None):
    records = []
    # Preserve original line endings so the digest covers the exact bytes parsed.
    with Path(path).open(encoding="utf-8", newline="") as stream:
        for line_number, line in enumerate(stream, 1):
            if digest is not None:
                digest.update(line.encode("utf-8"))
            if not line.strip():
                continue
            try:
                record = json.loads(line, object_pairs_hook=_unique_fields)
                if not isinstance(record, dict):
                    raise ValueError("expected a JSON object")
                if not isinstance(record.get("audio"), str) or not record["audio"].strip():
                    raise ValueError("expected a nonempty audio path or URL")
                if not isinstance(record.get("label"), str):
                    raise ValueError("expected a string label")
                normalize_label(record["label"])
            except ValueError as error:
                raise ValueError(f"manifest line {line_number}: {error}") from error
            records.append(record)
    if not records:
        raise ValueError("manifest contains no records")
    return records


def _checkpoint_sha256(checkpoint):
    if not checkpoint or not Path(checkpoint).is_file():
        return None
    digest = hashlib.sha256()
    with Path(checkpoint).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _versions(funasr):
    versions = {"funasr": getattr(funasr, "__version__", None)}
    for package in ("modelscope", "torch"):
        try:
            versions[package] = metadata.version(package)
        except metadata.PackageNotFoundError:
            versions[package] = None
    return versions


def evaluate(
    manifest, model_name, device, *, run_info=False, model_revision=None, dataset_version=None
):
    digest = hashlib.sha256() if run_info or model_revision or dataset_version else None
    records = read_manifest(manifest, digest=digest)
    import funasr

    options = {}
    if model_revision:
        options["model_revision"] = model_revision
    model = funasr.AutoModel(model=model_name, device=device, disable_update=True, **options)
    inference = {"language": "auto", "use_itn": True}
    if digest is not None:
        settings = getattr(model, "kwargs", {})
        info = {
            "manifest_sha256": digest.hexdigest(),
            "dataset_version": dataset_version,
            "model": "local" if Path(model_name).exists() else model_name,
            "requested_revision": model_revision,
            "checkpoint_sha256": _checkpoint_sha256(settings.get("init_param")),
            "requested_device": device,
            "device": settings.get("device"),
            "inference": inference,
            "versions": _versions(funasr),
        }

    references, predictions = [], []
    for index, record in enumerate(records, 1):
        result = model.generate(input=record["audio"], **inference)
        try:
            raw_text = result[0]["text"]
            predictions.append(extract_emotion(raw_text))
        except (IndexError, KeyError, TypeError, ValueError) as error:
            raise ValueError(
                f"Invalid SenseVoice output for record {index}: expected text with an emotion tag"
            ) from error
        references.append(record["label"])
    metrics = compute_metrics(references, predictions)
    if digest is not None:
        metrics["run_info"] = info
    return metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", help="JSONL records with audio and label fields")
    parser.add_argument("--model", default="iic/SenseVoiceSmall")
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--run-info", action="store_true", help="Include input hashes and inference settings")
    parser.add_argument("--model-revision", help="Request this FunASR model revision and include run info")
    parser.add_argument("--dataset-version", help="Record a dataset version or split and include run info")
    args = parser.parse_args()

    if args.output and args.output.exists() and args.output.samefile(args.manifest):
        parser.error("--output must differ from the input manifest")

    result = evaluate(
        args.manifest,
        args.model,
        args.device,
        run_info=args.run_info,
        model_revision=args.model_revision,
        dataset_version=args.dataset_version,
    )
    rendered = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
