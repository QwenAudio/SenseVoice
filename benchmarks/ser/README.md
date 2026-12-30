# Reproducing SenseVoice SER Measurements

The SER table in the project README reports zero-shot results. It is not a
promise that every dataset mirror, parser, or aggregate metric produces the
same number. In particular, the CASIA SenseVoiceSmall row is **70.0 UA / 70.0
WA** for the six-label benchmark protocol shown in the table.

Use `evaluate.py` to make a local evaluation reproducible. It accepts a JSONL
manifest; every non-empty line must contain an audio path or URL and one of the
following labels:

```json
{"audio": "/data/CASIA/angry/example.wav", "label": "angry"}
```

The accepted canonical labels are `angry`, `fearful`, `happy`, `neutral`,
`sad`, and `surprised`. Dataset spellings `fear` and `surprise` are normalized
to `fearful` and `surprised`.

```bash
python benchmarks/ser/evaluate.py casia.jsonl \
  --model iic/SenseVoiceSmall --device cuda:0 --output casia-results.json
```

The evaluator reads the raw `<|EMOTION|>` tag returned by SenseVoice before
calling rich-text post-processing. Do not infer the label by splitting the
formatted transcription: tags and display text have different contracts.

`wa` is accuracy over all records. `ua` is the mean recall over labels present
in the manifest. The JSON result includes per-label recall and a confusion map;
unknown labels, missing emotion tags, and malformed manifest records fail the
run instead of being skipped.

CASIA and RAVDESS distributions are controlled by their respective providers.
## Comparing runs

Use `--run-info` to include a `run_info` object alongside the existing metrics.
For example, to compare two local checkpoints on the same split:

```bash
python benchmarks/ser/evaluate.py casia.jsonl --model /models/SenseVoiceSmall \
  --device cpu --run-info --dataset-version casia-test-v1 --output first.json
```

Repeat with the second checkpoint and a different output file. Check the
manifest SHA-256 and dataset version before comparing the confusion maps.
The digest covers the exact JSONL bytes, including line endings. Keep the
audio files and their mapping to labels separately. A manifest digest alone
cannot detect changes to audio at the same path.

To compare per-label recall for the same manifest and split, run:

```python
import json
from pathlib import Path

first, second = [json.loads(Path(name).read_text(encoding="utf-8"))
                 for name in ("first.json", "second.json")]
for key in ("manifest_sha256", "dataset_version", "inference"):
    if first["run_info"][key] != second["run_info"][key]:
        raise ValueError(f"Different {key}, check the runs before comparing")
for label, recall in sorted(first["recall_by_label"].items()):
    print(label, f'{second["recall_by_label"][label] - recall:+.2%}')
```

For hub models, `--model-revision` passes a revision to FunASR. Both this
option and `--dataset-version` enable run info automatically. The revision
is the requested value. Compare `checkpoint_sha256` to identify the weights
behind a moving revision. This adds one streaming read of the checkpoint.
Local model paths are reported as `local`.

The report includes the requested device, the device reported by FunASR,
inference options, and versions of FunASR, ModelScope and PyTorch. Unavailable
values, including a checkpoint file that FunASR does not expose, appear as
`null`. The default invocation still emits only metrics.
