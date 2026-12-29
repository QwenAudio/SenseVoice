import json
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "runtime" / "llama.cpp" / "benchmarks" / "compute_cer.py"


class ComputeCerTest(unittest.TestCase):
    """Exercise the benchmark CLI with transcript filenames."""

    def test_reference_identifiers(self) -> None:
        """Match string identifiers literally and pad integer identifiers."""
        for field in ("id", "key"):
            for value, stem in (("clip-a", "clip-a"), ("7", "7"), (7, "007")):
                with self.subTest(field=field, value=value), tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    refs = root / "refs.json"
                    refs.write_text(json.dumps([{field: value, "ref": "가나", "duration": 2}]), encoding="utf-8")
                    (root / f"{stem}.txt").write_text("나", encoding="utf-8")
                    output = subprocess.check_output(
                        [sys.executable, SCRIPT, "--refs", refs, "--hyp_dir", root], text=True
                    )
                    self.assertEqual(output.strip(), "files=1  micro-CER=50.00%")


class ScoringCoverageTest(unittest.TestCase):
    def score(self, refs, transcripts, *, timing=None, isolated=False, folder="hyps"):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ref_path = root / "refs.json"
            ref_path.write_text(json.dumps(refs), encoding="utf-8")
            hyps = root / folder
            hyps.mkdir()
            for name, text in transcripts.items():
                (hyps / f"{name}.txt").write_text(text, encoding="utf-8")
            cmd = [sys.executable]
            if isolated:
                cmd.append("-S")
            cmd.extend([SCRIPT, "--refs", ref_path, "--hyp_dir", hyps])
            if timing is not None:
                times = root / "times.txt"
                times.write_text(timing, encoding="utf-8")
                cmd.extend(["--time_file", times])
            return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")

    def test_hangul_filename_normalization(self) -> None:
        """Match alternate spellings only when the filesystem resolves both."""
        stem = "녹음"
        decomposed = unicodedata.normalize("NFD", stem)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / f"{decomposed}.txt").touch()
            alias = (root / f"{stem}.txt").exists()

        refs = [{"id": stem, "ref": "가", "duration": 2}]
        result = self.score(refs, {decomposed: "가"}, timing=f"{stem} 0.5\n")
        if alias:
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "files=1  micro-CER=0.00%  RTF=0.2500 (4.0x real-time)")
        else:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("No matching", result.stderr)

        refs.append({"id": decomposed, "ref": "나"})
        result = self.score(refs, {decomposed: "나", stem: "가"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("files=1 " if alias else "files=2  micro-CER=0.00%", result.stdout)

    def test_no_match_has_no_score(self):
        result = self.score([{"id": "0072", "ref": "你好"}], {"072": "你好"})
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("micro-CER", result.stdout)
        self.assertIn("No matching", result.stderr)
        self.assertIn("0072.txt", result.stderr)

    def test_empty_normalized_reference_has_no_score(self):
        result = self.score([{"key": "a", "ref": "<|zh|>。"}], {"a": ""})
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("micro-CER", result.stdout)
        self.assertIn("no reference characters", result.stderr)

    def test_partial_result_warns_about_missing_files(self):
        refs = [{"id": "a", "ref": "abcd"}, {"id": "b", "ref": "abc"}]
        result = self.score(refs, {"a": "abc", "unrelated": "xyz"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "files=1  micro-CER=25.00%")
        self.assertIn("1 of 2", result.stderr)
        self.assertIn("b.txt", result.stderr)

    def test_colliding_stems_do_not_overwrite_references(self):
        refs = [{"id": 7, "ref": "a"}, {"key": "007", "ref": "b"}]
        result = self.score(refs, {"007": "b"})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Duplicate", result.stderr)
        self.assertNotIn("micro-CER", result.stdout)

    def test_no_identifier(self):
        result = self.score([{"ref": "a"}], {"None": "a"})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("id", result.stderr)
        self.assertIn("key", result.stderr)

    def test_micro_average_and_timing_without_site_packages(self):
        refs = [
            {"id": "说话人.甲", "ref": "你好！", "duration": 3},
            {"key": 7, "ref": "ABCD", "duration": 1},
        ]
        result = self.score(
            refs,
            {"说话人.甲": "<|zh|>好", "007": "abcd", "extra": "ignored"},
            timing="说话人.甲 0.75\n007 0.25\n",
            isolated=True,
            folder="clips [1]",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual(result.stdout.strip(), "files=2  micro-CER=16.67%  RTF=0.2500 (4.0x real-time)")

    def test_missing_duration_excludes_only_the_timing(self) -> None:
        """Count both transcripts for CER but only the timed pair for RTF."""
        refs = [{"id": "a", "ref": "가", "duration": 2}, {"id": "b", "ref": "나"}]
        result = self.score(refs, {"a": "가", "b": ""}, timing="a 0.5\nb 0.5\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "files=2  micro-CER=50.00%  RTF=0.2500 (4.0x real-time)")

    def test_invalid_compute_time_excludes_only_the_timing(self) -> None:
        """Keep the transcript in CER when the reported time is negative or nonfinite."""
        refs = [{"id": "a", "ref": "가", "duration": 2}, {"id": "b", "ref": "나", "duration": 3}]
        for value in ("-0.25", "NaN", "inf", "-inf"):
            with self.subTest(value=value):
                result = self.score(refs, {"a": "가", "b": ""}, timing=f"a 0.5\nb {value}\n")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "files=2  micro-CER=50.00%  RTF=0.2500 (4.0x real-time)")

    def test_timing_uses_the_whole_transcript_stem(self) -> None:
        """A numeric suffix must not replace the timing of a shorter stem."""
        refs = [
            {"id": "take", "ref": "甲", "duration": 3},
            {"id": "take 10", "ref": "乙", "duration": 5},
        ]
        for timing in ("take 0.5\ntake 10 1.5\n", "  take 10 1.5\n  take 0.5\n"):
            with self.subTest(timing=timing):
                result = self.score(refs, {"take": "甲", "take 10": "乙"}, timing=timing)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "files=2  micro-CER=0.00%  RTF=0.2500 (4.0x real-time)")

    def test_exact_and_empty_files_both_count(self):
        refs = [{"key": "u", "ref": "你好"}]
        for text, expected in (("你好", "0.00%"), ("", "100.00%")):
            with self.subTest(text=text):
                result = self.score(refs, {"u": text})
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), f"files=1  micro-CER={expected}")

    def test_invalid_reference_duration_keeps_cer_and_other_timings(self) -> None:
        """An unusable audio duration must not affect the other timing pairs."""
        for duration in (None, True, False, "unknown", 0, -1, "NaN", "inf", 10**400):
            with self.subTest(duration=duration):
                refs = [
                    {"id": "a", "ref": "甲", "duration": "2"},
                    {"id": "b", "ref": "乙", "duration": duration},
                ]
                result = self.score(refs, {"a": "甲", "b": ""}, timing="a 0.5\nb 1\n", isolated=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "files=2  micro-CER=50.00%  RTF=0.2500 (4.0x real-time)")
                self.assertIn("RTF excludes 1", result.stderr)

    def test_invalid_reference_structure_has_no_score(self):
        valid = {"id": "a", "ref": "hello"}
        for refs, message in (
            (valid, "JSON array"),
            ([valid, None], "Reference 2"),
            ([valid, {"id": "b"}], "Reference 2"),
            ([{"id": "a", "ref": None}], "Reference 1"),
            ([{"id": "a", "ref": ["hello"]}], "Reference 1"),
        ):
            with self.subTest(refs=refs):
                result = self.score(refs, {"a": "hello"}, isolated=True)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn(message, result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertNotIn("micro-CER", result.stdout)

    def test_empty_list_has_no_score(self):
        result = self.score([], {})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("reference list is empty", result.stderr)
        self.assertNotIn("micro-CER", result.stdout)
