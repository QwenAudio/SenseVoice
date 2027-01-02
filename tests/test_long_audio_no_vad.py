import io
import json
import tempfile
import unittest
import wave
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np

from long_audio_no_vad import (
    create_sensevoice_model,
    ffmpeg_pcm_stream,
    iter_overlapping_windows,
    main,
    merge_transcripts,
    write_outputs_atomically,
)


class ShortReadStream(io.BytesIO):
    def read(self, size=-1):
        if size < 0:
            return super().read(size)
        return super().read(min(size, 5))


class LongAudioNoVadTest(unittest.TestCase):
    def test_model_is_created_without_vad_or_remote_code(self):
        calls = []

        class FakeAutoModel:
            def __init__(self, **kwargs):
                calls.append(kwargs)

        create_sensevoice_model(
            FakeAutoModel,
            model_name="iic/SenseVoiceSmall",
            device="cpu",
        )

        self.assertEqual(
            calls,
            [
                {
                    "model": "iic/SenseVoiceSmall",
                    "device": "cpu",
                    "disable_update": True,
                }
            ],
        )

    def test_windows_cover_input_and_do_not_emit_overlap_only_tail(self):
        samples = np.arange(11, dtype=np.int16)
        stream = ShortReadStream(samples.tobytes())

        windows = list(
            iter_overlapping_windows(
                stream,
                sample_rate=1,
                window_seconds=6,
                overlap_seconds=2,
            )
        )

        self.assertEqual([start for start, _ in windows], [0, 4, 8])
        self.assertEqual(
            [window.tolist() for _, window in windows],
            [[0, 1, 2, 3, 4, 5], [4, 5, 6, 7, 8, 9], [8, 9, 10]],
        )

    def test_decimal_window_and_stride_keep_complete_samples(self):
        def windows(count, window, overlap):
            return [
                (start, len(pcm))
                for start, pcm in iter_overlapping_windows(
                    io.BytesIO(bytes(2 * count)),
                    window_seconds=window,
                    overlap_seconds=overlap,
                )
            ]

        # A 2.01 s recording at 16 kHz fits exactly in one window.
        self.assertEqual(windows(32160, 2.01, 1), [(0, 32160)])
        self.assertEqual(windows(64000, 3, 2.01), [(0, 48000), (15840, 48000), (31680, 32320)])
        # A genuine fraction of a sample is still truncated.
        self.assertEqual(windows(16001, 1.00005, 0.5), [(0, 16000), (8000, 8001)])

    def test_window_validation_rejects_invalid_overlap(self):
        for overlap in (0, 6, 7):
            with self.subTest(overlap=overlap):
                with self.assertRaisesRegex(ValueError, "overlap_seconds"):
                    list(
                        iter_overlapping_windows(
                            io.BytesIO(b""),
                            sample_rate=1,
                            window_seconds=6,
                            overlap_seconds=overlap,
                        )
                    )

    def test_merge_only_removes_exact_boundary_overlap(self):
        self.assertEqual(
            merge_transcripts(["alpha beta", "beta gamma"], min_overlap_chars=4),
            "alpha beta gamma",
        )
        self.assertEqual(
            merge_transcripts(["repeat", "unrelated"], min_overlap_chars=4),
            "repeat unrelated",
        )

    def test_overlap_preserves_spacing_in_the_second_window(self):
        cases = [
            (["turn left", "LEFT, then stop"], "turn left, then stop"),
            (["a useful test", "testing method"], "a useful testing method"),
            (["今天阳光明媚", "阳光明媚。"], "今天阳光明媚。"),
            (["可以实时识别", "实时识别语音"], "可以实时识别语音"),
            (["turn left", "left now"], "turn left now"),
        ]
        for chunks, expected in cases:
            with self.subTest(chunks=chunks):
                self.assertEqual(merge_transcripts(chunks), expected)

    def test_overlap_with_different_casefold_lengths(self):
        cases = [
            (["Die Straße", "STRASSE ist frei"], "Die Straße ist frei"),
            (["Die STRASSE", "Straße, bitte"], "Die STRASSE, bitte"),
            (["next oﬃce", "OFFICE hours"], "next oﬃce hours"),
        ]
        for chunks, expected in cases:
            with self.subTest(chunks=chunks):
                self.assertEqual(merge_transcripts(chunks), expected)

    def test_silent_window_breaks_overlap(self):
        self.assertEqual(
            merge_transcripts(["请立即撤离", "  ", "请立即撤离"]),
            "请立即撤离 请立即撤离",
        )

    def test_fully_overlapping_window_still_limits_the_next_match(self):
        self.assertEqual(
            merge_transcripts(["alpha bravo", "bravo", "alpha bravo"]),
            "alpha bravo alpha bravo",
        )

    def test_atomic_outputs_keep_raw_chunks_when_merged_text_deduplicates(self):
        chunks = [
            {"index": 0, "start_ms": 0, "end_ms": 6000, "raw_text": "alpha beta"},
            {"index": 1, "start_ms": 4000, "end_ms": 10000, "raw_text": "beta gamma"},
        ]

        with tempfile.TemporaryDirectory() as tmp:
            text_path = Path(tmp) / "result.txt"
            jsonl_path = Path(tmp) / "result.chunks.jsonl"
            write_outputs_atomically(
                text_path,
                jsonl_path,
                "alpha beta gamma",
                chunks,
            )

            self.assertEqual(text_path.read_text(encoding="utf-8"), "alpha beta gamma\n")
            records = [
                json.loads(line)
                for line in jsonl_path.read_text(encoding="utf-8").splitlines()
            ]
            self.assertEqual(records, chunks)

    def test_failed_transcript_replace_rolls_back_chunks(self):
        for existing in (False, True):
            with self.subTest(existing=existing), tempfile.TemporaryDirectory() as tmp:
                text = Path(tmp) / "transcript.txt"
                chunks = Path(tmp) / "records" / "chunks.jsonl"
                chunks.parent.mkdir()
                if existing:
                    chunks.write_bytes(b"original chunks")

                def records(destination=text):
                    # The transcript destination becomes a directory after preflight.
                    yield {"text": "new"}
                    destination.mkdir()

                with self.assertRaises(OSError):
                    write_outputs_atomically(text, chunks, "new", records())
                self.assertTrue(text.is_dir())
                if existing:
                    self.assertEqual(chunks.read_bytes(), b"original chunks")
                self.assertEqual(set(chunks.parent.iterdir()), {chunks} if existing else set())
                self.assertEqual(set(Path(tmp).iterdir()), {chunks.parent, text})

    def test_failed_second_temporary_file_leaves_no_transcript(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = Path(tmp) / "transcript.txt"
            chunks = Path(tmp) / "records" / "chunks.jsonl"
            create = tempfile.NamedTemporaryFile

            def no_space(*args, **kwargs):
                if Path(kwargs["dir"]) == chunks.parent:
                    raise OSError("out of space")
                return create(*args, **kwargs)

            with patch("tempfile.NamedTemporaryFile", side_effect=no_space), self.assertRaisesRegex(
                OSError, "out of space"
            ):
                write_outputs_atomically(text, chunks, "new", [])
            self.assertEqual(list(Path(tmp).iterdir()), [chunks.parent])

    def test_cli_rejects_overlapping_paths_before_loading_the_model(self):
        for args in (
            ["audio.wav", "--output", "audio.wav"],
            ["audio.wav", "--chunks-output", "audio.wav"],
            ["audio.wav", "--output", "out.txt", "--chunks-output", "folder/../out.txt"],
            ["out.chunks.jsonl", "--output", "out.txt"],
        ):
            with self.subTest(args=args), patch("sys.argv", ["long_audio_no_vad.py", *args]):
                errors = io.StringIO()
                with patch.dict("sys.modules", {"funasr": None}), redirect_stderr(errors):
                    with self.assertRaises(SystemExit) as error:
                        main()
                self.assertEqual(error.exception.code, 2)
                self.assertIn("distinct", errors.getvalue())

    def test_cli_preserves_both_outputs_on_decode_failure_but_accepts_silence(self):
        backend = Mock()
        backend.AutoModel.return_value.generate.return_value = [{"text": ""}]
        backend.rich_transcription_postprocess = str
        modules = {"funasr": backend, "funasr.utils.postprocess_utils": backend}
        with tempfile.TemporaryDirectory() as tmp, patch.dict("sys.modules", modules):
            wav = Path(tmp) / "input.wav"
            text = Path(tmp) / "out.txt"
            chunks = Path(tmp) / "out.chunks.jsonl"
            args = ["long_audio_no_vad.py", str(wav), "--output", str(text)]
            for case in ("empty", "truncated", "silence"):
                with self.subTest(case=case), patch("sys.argv", args):
                    with wave.open(str(wav), "wb") as audio:
                        audio.setparams((1, 2, 16000, 0, "NONE", ""))
                        audio.writeframes(b"" if case == "empty" else bytes(32000))
                    if case == "truncated":
                        # The header still promises a full second of PCM.
                        wav.write_bytes(wav.read_bytes()[:-1])
                    text.write_bytes(b"old text")
                    chunks.write_bytes(b"old chunks")
                    if case == "silence":
                        generate = backend.AutoModel.return_value.generate
                        generate.reset_mock()
                        main()
                        generate.assert_not_called()
                        self.assertEqual(json.loads(chunks.read_text())["end_ms"], 1000)
                        self.assertEqual(text.read_text(), "\n")
                        # Three empty windows must not add spaces to the transcript.
                        with patch("sys.argv", args + ["--no-dedupe", "--window-seconds", "0.5",
                                                      "--overlap-seconds", "0.25"]):
                            main()
                        generate.assert_not_called()
                        self.assertEqual(len(chunks.read_text().splitlines()), 3)
                        self.assertEqual(text.read_text(), "\n")
                    else:
                        with self.assertRaisesRegex(SystemExit, "no audio frames|ffmpeg failed"):
                            main()
                        self.assertEqual(text.read_bytes(), b"old text")
                        self.assertEqual(chunks.read_bytes(), b"old chunks")

    def test_only_all_zero_windows_skip_recognition_and_still_break_overlap(self):
        backend = Mock()
        generate = backend.AutoModel.return_value.generate
        generate.return_value = [{"text": "same words"}]
        backend.rich_transcription_postprocess = str
        modules = {"funasr": backend, "funasr.utils.postprocess_utils": backend}
        with tempfile.TemporaryDirectory() as tmp, patch.dict("sys.modules", modules):
            wav = Path(tmp) / "input.wav"
            text = Path(tmp) / "out.txt"
            samples = np.zeros(32000, dtype="<i2")
            samples[0], samples[-1] = 1, -1
            with wave.open(str(wav), "wb") as audio:
                audio.setparams((1, 2, 16000, 0, "NONE", ""))
                audio.writeframes(samples.tobytes())
            args = ["long_audio_no_vad.py", str(wav), "--output", str(text),
                    "--window-seconds", "1", "--overlap-seconds", "0.5"]
            for options in ([], ["--no-dedupe"]):
                with self.subTest(options=options), patch("sys.argv", args + options):
                    generate.reset_mock()
                    main()
                    self.assertEqual(generate.call_count, 2)
                    self.assertEqual(text.read_text(), "same words same words\n")
            records = text.with_suffix(".chunks.jsonl")
            chunks = [json.loads(line) for line in records.read_text().splitlines()]
            self.assertEqual([c["index"] for c in chunks], [0, 1, 2])
            self.assertEqual(chunks[1], {
                "index": 1, "start_ms": 500, "end_ms": 1500, "raw_text": "", "text": "",
            })

    def test_cli_range_keeps_absolute_window_times_and_only_scores_selected_pcm(self):
        backend = Mock()
        generate = backend.AutoModel.return_value.generate
        generate.return_value = [{"text": "speech"}]
        backend.rich_transcription_postprocess = str
        modules = {"funasr": backend, "funasr.utils.postprocess_utils": backend}
        with tempfile.TemporaryDirectory() as tmp, patch.dict("sys.modules", modules):
            path = Path(tmp) / "recording.wav"
            samples = np.arange(24000, dtype="<i2")
            with wave.open(str(path), "wb") as audio:
                audio.setparams((1, 2, 16000, 0, "NONE", ""))
                audio.writeframes(samples.tobytes())
            transcript = Path(tmp) / "excerpt.txt"
            args = ["long_audio_no_vad.py", str(path), "--output", str(transcript),
                    "--start-ms", "213", "--end-ms", "1264",
                    "--window-seconds", "0.5", "--overlap-seconds", "0.1"]
            with patch("sys.argv", args):
                main()
            records = transcript.with_suffix(".chunks.jsonl")
            windows = [json.loads(line) for line in records.read_text().splitlines()]
            expected = [(213, 713), (613, 1113), (1013, 1264)]
            self.assertEqual([(w["start_ms"], w["end_ms"]) for w in windows], expected)
            self.assertEqual(generate.call_count, len(expected))
            for call, (start, end) in zip(generate.call_args_list, expected):
                np.testing.assert_array_equal(call.kwargs["input"], samples[start * 16:end * 16] / 32768)

            previous = transcript.read_bytes(), records.read_bytes()
            with patch("sys.argv", args[:4] + ["--start-ms", "1500"]):
                with self.assertRaisesRegex(SystemExit, "no audio"):
                    main()
            self.assertEqual(previous, (transcript.read_bytes(), records.read_bytes()))
            self.assertEqual(generate.call_count, len(expected))

    def test_invalid_ranges_fail_before_model_loading(self):
        for start, end in [(-1, 10), (20, 20), (30, 10)]:
            args = ["long_audio_no_vad.py", "audio.wav", "--start-ms", str(start), "--end-ms", str(end)]
            with self.subTest(start=start), patch("sys.argv", args), redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    main()
                self.assertEqual(error.exception.code, 2)

    def test_same_output_path_keeps_existing_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.txt"
            path.write_bytes(b"existing")
            with self.assertRaisesRegex(ValueError, "distinct"):
                write_outputs_atomically(path, path, "merged", [])
            self.assertEqual(path.read_bytes(), b"existing")

    def test_directory_as_transcript_path_keeps_previous_chunks(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "chunks.jsonl"
            path.write_bytes(b"previous")
            with self.assertRaisesRegex(ValueError, "directory"):
                write_outputs_atomically(Path(tmp), path, "merged", [])
            self.assertEqual(path.read_bytes(), b"previous")
            directory = Path(tmp) / "new"
            with self.assertRaisesRegex(ValueError, "directory"):
                write_outputs_atomically(directory, directory / "chunks.jsonl", "merged", [])
            self.assertFalse(directory.exists())

    def test_ffmpeg_stream_decodes_container_audio_to_mono_16khz_pcm(self):
        samples = np.array([0, 1000, -1000, 2000], dtype=np.int16)
        with tempfile.TemporaryDirectory() as tmp:
            wav_path = Path(tmp) / "input.wav"
            with wave.open(str(wav_path), "wb") as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(16000)
                wav_file.writeframes(samples.tobytes())

            with ffmpeg_pcm_stream(wav_path) as stream:
                decoded = np.frombuffer(stream.read(), dtype="<i2")

            np.testing.assert_array_equal(decoded, samples)


if __name__ == "__main__":
    unittest.main()
