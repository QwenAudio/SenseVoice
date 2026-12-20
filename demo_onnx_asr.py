"""Use SenseVoiceSmall with onnx-asr's audio reader and optional Silero segmentation."""

import argparse
from pathlib import Path

import onnx_asr
import soundfile as sf
from funasr_onnx import SenseVoiceSmall
from funasr_onnx.utils.postprocess_utils import rich_transcription_postprocess
from onnx_asr.adapters import TextResultsAsrAdapter
from onnx_asr.asr import Asr, TimestampedResult
from onnx_asr.preprocessors.resampler import Resampler


MODEL_FILES = ["model_quant.onnx", "config.yaml", "am.mvn", "chn_jpn_yue_eng_ko_spectok.bpe.model"]


class SenseVoiceAsr(Asr):
    """Decode one unpadded 16 kHz recording at a time with the quantized model."""

    supported_languages = ("en", "ja", "ko", "yue", "zh")
    max_audio_duration_s = 30

    def __init__(self, model):
        self.model = model

    def recognize_batch(self, waveforms, waveforms_len, /, **kwargs):
        """Return text only. VAD supplies the segment boundaries."""
        language = kwargs.get("language") or "auto"
        for audio, length in zip(waveforms, waveforms_len, strict=True):
            if length > 16_000 * self.max_audio_duration_s:
                raise ValueError("Use --vad for audio longer than 30 seconds.")
            # The wrapper treats scalar string arguments as possible file paths.
            raw, = self.model(audio[:length], language=[language], textnorm=["withitn"])
            yield TimestampedResult(rich_transcription_postprocess(raw))


def load_asr(model_dir: Path | None = None) -> TextResultsAsrAdapter:
    """Use a complete local folder or fetch just the four ONNX runtime files."""
    if model_dir is None:
        from modelscope import snapshot_download

        model_dir = Path(snapshot_download("iic/SenseVoiceSmall-onnx", allow_patterns=MODEL_FILES))
    for name in MODEL_FILES:
        if not (model_dir / name).is_file():
            raise FileNotFoundError(model_dir / name)
    model = SenseVoiceSmall(str(model_dir), quantize=True)
    return TextResultsAsrAdapter(SenseVoiceAsr(model), Resampler(16_000, {"providers": ["CPUExecutionProvider"]}))


def main() -> None:
    """Transcribe a local recording or the English demo clip."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", nargs="?", type=Path, help="WAV or MP3 file (default: download the English sample)")
    parser.add_argument("--language", choices=("auto", *SenseVoiceAsr.supported_languages), default="auto")
    parser.add_argument("--model-dir", type=Path, help="Local SenseVoiceSmall-onnx directory")
    parser.add_argument("--vad", action="store_true", help="Download Silero VAD and print segment times in seconds")
    parser.add_argument("--vad-dir", type=Path, help="Enable VAD using a local directory containing silero_vad.onnx")
    args = parser.parse_args()
    if args.vad_dir and not (args.vad_dir / "silero_vad.onnx").is_file():
        parser.error(f"Missing silero_vad.onnx in {args.vad_dir}")
    if args.audio is None:
        if args.model_dir or args.vad_dir:
            parser.error("Pass a local recording when using local model directories.")
        from modelscope.hub.file_download import model_file_download

        args.audio = model_file_download("iic/SenseVoiceSmall", "example/en.mp3")

    audio, rate = sf.read(args.audio, dtype="float32", always_2d=True)
    asr = load_asr(args.model_dir)
    if args.vad or args.vad_dir:
        vad = onnx_asr.load_vad("silero", path=args.vad_dir)
        segmented = asr.with_vad(vad, min_silence_duration_ms=500)
        for part in segmented.recognize(audio, sample_rate=rate, channel="mean", language=args.language):
            print(f"{part.start:.3f} {part.end:.3f} {part.text}")
    else:
        print(asr.recognize(audio, sample_rate=rate, channel="mean", language=args.language))


if __name__ == "__main__":
    main()
