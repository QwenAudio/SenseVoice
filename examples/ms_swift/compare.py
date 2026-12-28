"""Compare the original and adapted SenseVoiceSmall on one local recording."""
import argparse
import json
from pathlib import Path

from sense_data import LANGUAGES, waveform
from train import load_base, load_tuners


def compare(model, adapter, path, *, device="cpu", language="auto", use_itn=True):
    for name in ("adapter_config.json", "adapter_model.safetensors"):
        if not (adapter / name).is_file():
            raise ValueError(f"Missing {adapter / name}")
    config = json.loads((adapter / "adapter_config.json").read_text(encoding="utf-8"))
    if config.get("peft_type") != "LORA" or set(config.get("target_modules", [])) != {
        "linear_q_k_v", "linear_out"
    }:
        raise ValueError("Use an adapter from this SenseVoiceSmall recipe")
    audio = waveform(path)
    _, Swift = load_tuners()
    asr = load_base(model, device)

    def decode():
        asr.model.eval()
        return asr.generate(input=audio.copy(), cache={}, language=language, use_itn=use_itn)[0]["text"]

    before = decode()
    adapted = Swift.from_pretrained(asr.model, str(adapter.resolve()))
    asr.model = adapted.merge_and_unload()
    return {"original": before, "adapted": decode()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True, help="Original SenseVoiceSmall folder")
    parser.add_argument("--adapter", type=Path, required=True, help="Local LoRA output folder")
    parser.add_argument("--audio", type=Path, help="Default: example/yue.mp3 from the model")
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    parser.add_argument("--language", choices=("auto", *LANGUAGES), default="auto")
    parser.add_argument("--no-itn", action="store_true", help="Request unnormalized text")
    args = parser.parse_args()
    try:
        result = compare(args.model, args.adapter, args.audio or args.model / "example/yue.mp3",
                         device=args.device, language=args.language, use_itn=not args.no_itn)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
