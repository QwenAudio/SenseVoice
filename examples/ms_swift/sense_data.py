"""Read SenseVoice JSONL with explicit labels and local recordings."""
import json
import math
from pathlib import Path

LANGUAGES = ("zh", "en", "yue", "ja", "ko")
TAGS = {
    "text_language": LANGUAGES,
    "emo_target": ("HAPPY", "SAD", "ANGRY", "NEUTRAL", "FEARFUL", "DISGUSTED",
                   "SURPRISED", "OTHER", "EMO_UNKNOWN"),
    "event_target": ("Speech", "Speech_Noise"),
    "with_or_wo_itn": ("withitn", "woitn"),
}
EXAMPLES = Path(__file__).resolve().parents[2] / "data"


def read_rows(path, root=None):
    root = path.parent if root is None else root
    rows = []
    with path.open(encoding="utf-8-sig") as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            where = f"{path}:{number}"
            try:
                row = json.loads(line)
            except ValueError as exc:
                raise ValueError(f"{where}: invalid JSON") from exc
            if not isinstance(row, dict):
                raise ValueError(f"{where}: expected a JSON object")
            for key in ("key", "source", "target", *TAGS):
                if not isinstance(row.get(key), str) or not row[key].strip():
                    raise ValueError(f"{where}: missing or empty {key}")
                row[key] = row[key].strip()
            for key, allowed in TAGS.items():
                if row[key] not in {f"<|{value}|>" for value in allowed}:
                    raise ValueError(f"{where}: invalid {key}")
            if "<|" in row["target"]:
                raise ValueError(f"{where}: keep special tags out of target")
            audio = (root / row["source"]).resolve()
            if not audio.is_file():
                raise ValueError(f"{where}: missing local audio {audio}")
            row["source"] = audio
            rows.append(row)
    if not rows:
        raise ValueError(f"{path}: no recordings")
    return rows


def splits(model, train=None, validation=None):
    if (train is None) != (validation is None):
        raise ValueError("Supply both --train and --validation")
    if train is None:
        left = read_rows(EXAMPLES / "train_example.jsonl", model)
        right = read_rows(EXAMPLES / "val_example.jsonl", model)
    else:
        left, right = read_rows(train), read_rows(validation)
    keys = set()
    for row in left + right:
        if row["key"] in keys:
            raise ValueError(f"Duplicate key: {row['key']}")
        keys.add(row["key"])
    if {r["source"] for r in left} & {r["source"] for r in right}:
        raise ValueError("A recording appears in both training and validation")
    return left, right


def waveform(path):
    import numpy as np
    import soundfile as sf
    from scipy.signal import resample_poly

    with sf.SoundFile(path) as f:
        rate = f.samplerate
        if not 0.1 * rate <= len(f) <= 30 * rate:
            raise ValueError(f"{path}: use a clip between 0.1 and 30 seconds")
        samples = f.read(dtype="float32", always_2d=True).mean(axis=1)
    if rate != 16000:
        divisor = math.gcd(rate, 16000)
        samples = resample_poly(samples, 16000 // divisor, rate // divisor)
    if not np.isfinite(samples).all() or not samples.any():
        raise ValueError(f"{path}: invalid or silent audio")
    return samples


def labels(row, tokenizer, frames):
    tags = [tokenizer.encode(row[name]) for name in TAGS]
    if any(len(ids) != 1 or ids[0] == 0 for ids in tags):
        raise ValueError(f"{row['key']}: expected one SenseVoice token per tag")
    ids = tokenizer.encode(row["target"])
    if not ids or 0 in ids or len(ids) > 200:
        raise ValueError(f"{row['key']}: expected 1–200 known transcript tokens")
    # CTC needs a blank frame between identical adjacent tokens.
    required = len(ids) + sum(a == b for a, b in zip(ids, ids[1:]))
    if required > frames:
        raise ValueError(f"{row['key']}: transcript cannot align to {frames} frames")
    return [token[0] for token in tags] + ids
