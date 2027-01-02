#!/usr/bin/env python3
"""Transcribe long audio with SenseVoice using bounded, overlapping windows."""

import argparse
import json
import os
import shutil
import subprocess
import tempfile
from contextlib import ExitStack, contextmanager
from decimal import Decimal
from pathlib import Path

import numpy as np


def create_sensevoice_model(auto_model_class, *, model_name, device):
    """Build the integrated SenseVoice model without adding a VAD pipeline."""
    return auto_model_class(
        model=model_name,
        device=device,
        disable_update=True,
    )


@contextmanager
def ffmpeg_pcm_stream(input_path, *, start_ms=0, end_ms=None):
    """Yield ffmpeg stdout as mono 16 kHz little-endian int16 PCM."""
    command = [
        "ffmpeg",
        "-nostdin",
        "-xerror",
        "-v",
        "error",
        "-i",
        str(input_path),
    ]
    if start_ms or end_ms is not None:
        # Trim on the same sample grid used by the windower. Decoding from
        # the beginning also works when the container has no seek index.
        trim = f"atrim=start_sample={start_ms * 16}"
        if end_ms is not None:
            trim += f":end_sample={end_ms * 16}"
        command += [
            "-af",
            f"aformat=sample_fmts=s16:sample_rates=16000:channel_layouts=mono,{trim}",
        ]
    command += [
        "-f",
        "s16le",
        "-ac",
        "1",
        "-ar",
        "16000",
        "pipe:1",
    ]
    with tempfile.TemporaryFile() as errors:
        try:
            decoder = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=errors)
        except FileNotFoundError as error:
            raise RuntimeError("ffmpeg is required but was not found on PATH") from error

        try:
            yield decoder.stdout
        except BaseException:
            decoder.terminate()
            decoder.wait()
            raise
        finally:
            if decoder.stdout:
                decoder.stdout.close()

        return_code = decoder.wait()
        if return_code:
            errors.seek(0)
            detail = errors.read().decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"ffmpeg failed with exit code {return_code}: {detail}")


def iter_overlapping_windows(
    stream,
    *,
    sample_rate=16000,
    window_seconds=30,
    overlap_seconds=2,
):
    """Yield ``(start_sample, pcm)`` from a little-endian int16 stream."""
    if sample_rate <= 0 or window_seconds <= 0:
        raise ValueError("sample_rate and window_seconds must be positive")
    if not 0 < overlap_seconds < window_seconds:
        raise ValueError("overlap_seconds must be greater than 0 and below window_seconds")

    # Decimal durations such as 2.01 s can land just below a whole sample
    # in binary floating point, creating an extra window for one sample.
    window_samples = int(Decimal(str(window_seconds)) * sample_rate)
    overlap_samples = int(Decimal(str(overlap_seconds)) * sample_rate)
    if overlap_samples <= 0 or overlap_samples >= window_samples:
        raise ValueError("overlap_seconds produces an invalid sample count")

    stride_samples = window_samples - overlap_samples
    window_bytes = window_samples * 2
    stride_bytes = stride_samples * 2
    buffer = bytearray()
    start_sample = 0
    furthest_emitted_sample = 0
    eof = False

    while True:
        while len(buffer) < window_bytes and not eof:
            block = stream.read(window_bytes - len(buffer))
            if block:
                buffer.extend(block)
            else:
                eof = True

        if len(buffer) % 2:
            raise RuntimeError("decoder returned an incomplete int16 PCM sample")

        available_samples = min(len(buffer) // 2, window_samples)
        end_sample = start_sample + available_samples
        if available_samples == 0 or end_sample <= furthest_emitted_sample:
            break

        pcm = np.frombuffer(bytes(buffer[: available_samples * 2]), dtype="<i2").copy()
        yield start_sample, pcm
        furthest_emitted_sample = end_sample

        if len(buffer) <= stride_bytes:
            buffer.clear()
        else:
            del buffer[:stride_bytes]
        start_sample += stride_samples


def merge_transcripts(texts, *, min_overlap_chars=4, max_overlap_chars=200):
    """Merge chunks, removing only exact case-insensitive suffix/prefix overlap."""
    merged = ""
    current = ""
    for text in texts:
        # Even an empty or fully overlapping window ends the previous boundary.
        previous, current = current, text.strip()
        if not current:
            continue
        if not merged:
            merged = current
            continue

        # Case folding can change length (e.g. Straße and STRASSE). Match
        # folded boundaries but slice the original text at its own offset.
        suffixes = {
            previous[-size:].casefold()
            for size in range(min_overlap_chars, min(len(previous), max_overlap_chars) + 1)
        }
        overlap = 0
        for size in range(min(len(current), max_overlap_chars), min_overlap_chars - 1, -1):
            if current[:size].casefold() in suffixes:
                overlap = size
                break

        remainder = current[overlap:]
        if not remainder:
            continue
        # After an exact overlap the next window already supplies the boundary,
        # including any space before the next word.
        separator = "" if overlap else " "
        merged += separator + remainder
    return merged


def _check_output_paths(text_path, jsonl_path, input_path=None):
    """Check the resolved destinations before creating or replacing files."""
    text, chunks = text_path.resolve(), jsonl_path.resolve()
    if text == chunks or (input_path is not None and input_path.resolve() in (text, chunks)):
        raise ValueError("Input audio, transcript and chunk records need distinct paths")
    for path, other in ((text, chunks), (chunks, text)):
        if path.is_dir() or path in other.parents:
            raise ValueError(f"Output path {path} is a directory. Provide a filename.")


def write_outputs_atomically(text_path, jsonl_path, merged_text, chunks):
    """Publish merged text and lossless chunk records only after both serialize."""
    text_path = Path(text_path)
    jsonl_path = Path(jsonl_path)
    _check_output_paths(text_path, jsonl_path)
    text_path.parent.mkdir(parents=True, exist_ok=True)
    jsonl_path.parent.mkdir(parents=True, exist_ok=True)

    with ExitStack() as cleanup:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=text_path.parent, delete=False
        ) as text_tmp:
            cleanup.callback(Path(text_tmp.name).unlink, missing_ok=True)
            text_tmp.write(merged_text + "\n")
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=jsonl_path.parent, delete=False
        ) as jsonl_tmp:
            cleanup.callback(Path(jsonl_tmp.name).unlink, missing_ok=True)
            for chunk in chunks:
                json.dump(chunk, jsonl_tmp, ensure_ascii=False)
                jsonl_tmp.write("\n")

        # Each replace is atomic only for one file. Keep the old records
        # available in case the transcript is locked by another application.
        backup = None
        with ExitStack() as recovery:
            if os.path.lexists(jsonl_path):
                folder = Path(tempfile.mkdtemp(dir=jsonl_path.parent))
                recovery.callback(shutil.rmtree, folder)
                backup = folder / "previous.jsonl"
                shutil.copy2(jsonl_path, backup, follow_symlinks=False)

            os.replace(jsonl_tmp.name, jsonl_path)
            try:
                os.replace(text_tmp.name, text_path)
            except BaseException:
                if backup is None:
                    jsonl_path.unlink()
                else:
                    # If rollback also fails, retain the only copy for recovery.
                    recovery.pop_all()
                    os.replace(backup, jsonl_path)
                    folder.rmdir()
                raise


def _parse_args():
    parser = argparse.ArgumentParser(
        description="SenseVoice long-audio inference without VAD"
    )
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, default=Path("transcript.txt"))
    parser.add_argument("--chunks-output", type=Path)
    parser.add_argument("--model", default="iic/SenseVoiceSmall")
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--language", default="auto")
    parser.add_argument("--start-ms", type=int, default=0, help="First millisecond to transcribe")
    parser.add_argument("--end-ms", type=int, help="Exclusive end in milliseconds (default: EOF)")
    parser.add_argument("--window-seconds", type=float, default=30)
    parser.add_argument("--overlap-seconds", type=float, default=2)
    parser.add_argument("--no-dedupe", action="store_true")
    parser.add_argument("--no-itn", action="store_true")
    args = parser.parse_args()
    if args.start_ms < 0:
        parser.error("--start-ms must be non-negative")
    if args.end_ms is not None and args.end_ms <= args.start_ms:
        parser.error("--end-ms must be greater than --start-ms")
    try:
        if args.chunks_output is None:
            args.chunks_output = args.output.with_suffix(".chunks.jsonl")
        _check_output_paths(args.output, args.chunks_output, args.input)
    except ValueError as error:
        parser.error(str(error))
    return args


def main():
    args = _parse_args()
    from funasr import AutoModel
    from funasr.utils.postprocess_utils import rich_transcription_postprocess

    model = create_sensevoice_model(
        AutoModel,
        model_name=args.model,
        device=args.device,
    )
    chunks = []
    try:
        with ffmpeg_pcm_stream(args.input, start_ms=args.start_ms, end_ms=args.end_ms) as pcm_stream:
            for index, (start_sample, pcm_i16) in enumerate(
                iter_overlapping_windows(
                    pcm_stream,
                    window_seconds=args.window_seconds,
                    overlap_seconds=args.overlap_seconds,
                )
            ):
                start_sample += args.start_ms * 16
                # An all-zero window can hallucinate speech. Keep it as a boundary for deduplication.
                if pcm_i16.any():
                    pcm = pcm_i16.astype(np.float32) / 32768.0
                    result = model.generate(
                        input=pcm,
                        cache={},
                        language=args.language,
                        use_itn=not args.no_itn,
                        batch_size_s=args.window_seconds,
                    )
                    raw_text = result[0]["text"]
                    text = rich_transcription_postprocess(raw_text)
                else:
                    raw_text = text = ""
                chunks.append(
                    {
                        "index": index,
                        "start_ms": round(start_sample * 1000 / 16000),
                        "end_ms": round((start_sample + len(pcm_i16)) * 1000 / 16000),
                        "raw_text": raw_text,
                        "text": text,
                    }
                )
    except RuntimeError as error:
        raise SystemExit(str(error)) from error

    if not chunks:
        raise SystemExit("FFmpeg decoded no audio frames. Check the input recording.")

    texts = [chunk["text"] for chunk in chunks]
    merged = " ".join(filter(None, texts)) if args.no_dedupe else merge_transcripts(texts)
    write_outputs_atomically(args.output, args.chunks_output, merged, chunks)
    print(f"wrote {args.output} and {args.chunks_output} ({len(chunks)} windows)")


if __name__ == "__main__":
    main()
