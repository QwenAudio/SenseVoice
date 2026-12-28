"""Fit a SenseVoiceSmall LoRA with ms-swift and FunASR's native ASR loss."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from sense_data import labels, splits, waveform


def load_base(folder, device):
    import torch
    from funasr import AutoModel

    for name in ("configuration.json", "config.yaml", "model.pt", "am.mvn",
                 "chn_jpn_yue_eng_ko_spectok.bpe.model"):
        if not (folder / name).is_file():
            raise ValueError(f"Missing SenseVoiceSmall file: {folder / name}")
    if device == "cuda" and (not torch.cuda.is_available() or torch.cuda.device_count() != 1):
        raise ValueError("Use --device cuda with one visible GPU, or select cpu")
    asr = AutoModel(model=str(folder.resolve()), trust_remote_code=False, disable_update=True,
                    disable_pbar=True, device=device, ncpu=4)
    if asr.kwargs["model"] != "SenseVoiceSmall":
        raise ValueError("Use a SenseVoiceSmall checkpoint")
    return asr


def example(row, asr):
    import torch
    from funasr.utils.load_utils import extract_fbank

    audio = waveform(row["source"])
    features, lengths = extract_fbank([audio], frontend=asr.kwargs["frontend"])
    text = labels(row, asr.kwargs["tokenizer"], int(lengths.item()))
    return features[0], torch.tensor(text), hashlib.sha256(audio).digest()


def check_splits(train, validation, asr):
    # Check decoded samples as well as filenames. Do not retain a corpus in memory.
    seen = set()
    for row in train:
        seen.add(example(row, asr)[2])
    for row in validation:
        if example(row, asr)[2] in seen:
            raise ValueError(f"{row['key']}: training audio reused in validation")


def collate(samples):
    import torch
    from torch.nn.utils.rnn import pad_sequence

    speech, text, _ = zip(*samples)
    return {
        "speech": pad_sequence(speech, batch_first=True),
        "speech_lengths": torch.tensor(list(map(len, speech)), dtype=torch.int32),
        "text": pad_sequence(text, batch_first=True, padding_value=-1),
        "text_lengths": torch.tensor(list(map(len, text)), dtype=torch.int32),
    }


def epoch(model, asr, rows, args, optimizer=None):
    import torch
    from torch.utils.data import DataLoader

    training = optimizer is not None
    model.train(training)
    loader = DataLoader(rows, batch_size=args.batch_size, shuffle=training,
                        collate_fn=lambda group: collate([example(row, asr) for row in group]))
    total = 0.0
    for batch in loader:
        if training:
            optimizer.zero_grad(set_to_none=True)
        inputs = {k: v.to(args.device) for k, v in batch.items()}
        loss, _, _ = model(**inputs)
        loss = loss.mean()
        if not torch.isfinite(loss):
            raise ValueError("Non-finite loss. Check transcripts, audio and learning rate.")
        if training:
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0, error_if_nonfinite=True)
            optimizer.step()
        total += loss.item() * len(batch["text"])
    return total / len(rows)


def evaluate(model, asr, rows, args):
    import torch

    # FunASR samples the language query even during evaluation. Repeat the
    # same draws every epoch without advancing the training RNG.
    devices = [0] if args.device == "cuda" else []
    with torch.no_grad(), torch.random.fork_rng(devices=devices):
        torch.random.default_generator.manual_seed(42)
        return epoch(model, asr, rows, args)


def load_tuners():
    try:
        import swift.tuners as tuners
        # Access lazy attributes directly so import errors keep their original cause.
        return tuners.LoraConfig, tuners.Swift
    except AttributeError as error:
        if error.name != "script" or getattr(error.obj, "__name__", None) != "torch.jit":
            raise
        raise ValueError("This ms-swift build needs torch.jit.script. Use a compatible build or "
                         "an environment with torch<2.16 and matching torchaudio.") from error


def add_lora(base):
    LoraConfig, Swift = load_tuners()

    config = LoraConfig(r=4, lora_alpha=8, target_modules=["linear_q_k_v", "linear_out"])
    return Swift.prepare_model(base, config)


def run(args):
    if args.output.exists() or args.output.is_symlink():
        raise ValueError("Choose a new --output directory")
    if min(args.epochs, args.batch_size) < 1 or not 0 < args.lr < math.inf:
        raise ValueError("Use positive epochs, batch size and a finite positive learning rate")
    train, validation = splits(args.model, args.train, args.validation)
    asr = load_base(args.model, args.device)
    check_splits(train, validation, asr)
    print(f"Checked {len(train)} training and {len(validation)} validation recordings")
    if args.check_only:
        return

    import torch
    torch.manual_seed(42)
    model = add_lora(asr.model)
    params = {k: v for k, v in model.named_parameters() if v.requires_grad}
    if not params or any(".lora_" not in k for k in params):
        raise RuntimeError("Expected only LoRA weights to be trainable")
    count = sum(p.numel() for p in params.values())
    print(f"Trainable parameters: {count}")
    optimizer = torch.optim.AdamW(params.values(), lr=args.lr)
    baseline = evaluate(model, asr, validation, args)
    print(f"Initial validation loss: {baseline:.5f}")
    history = []
    for index in range(args.epochs):
        loss = epoch(model, asr, train, args, optimizer)
        val = evaluate(model, asr, validation, args)
        history.append({"epoch": index + 1, "train_loss": loss, "validation_loss": val})
        print(json.dumps(history[-1]))
    args.output.mkdir(parents=True)
    model.save_pretrained(str(args.output), safe_serialization=True)
    metrics = {"initial_validation_loss": baseline, "trainable": count, "history": history}
    (args.output / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    print(f"Final adapter: {args.output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True, help="Local SenseVoiceSmall folder")
    parser.add_argument("--output", type=Path, required=True, help="New adapter folder")
    parser.add_argument("--train", type=Path, help="Training JSONL")
    parser.add_argument("--validation", type=Path, help="Held-out JSONL")
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--batch-size", type=int, default=2)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--check-only", action="store_true", help="Validate both splits without training")
    args = parser.parse_args()
    try:
        run(args)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
