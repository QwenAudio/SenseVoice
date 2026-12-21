import json
import subprocess
import sys
import tempfile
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
