#!/usr/bin/env python3
"""Compute micro-CER and optional real-time factor for matching transcripts."""

import argparse
import json
import math
import re
import sys
import unicodedata
from pathlib import Path


def normalize_zh(s):
    s = re.sub(r"<\|[^|]*\|>", "", s)
    return re.sub(r"[^\w一-鿿]", "", s).upper()


def edist(r, h):
    """Levenshtein distance using one row of the distance matrix."""
    d = list(range(len(h) + 1))
    for i, ref_char in enumerate(r, 1):
        prev = d[0]
        d[0] = i
        for j, hyp_char in enumerate(h, 1):
            cur = d[j]
            d[j] = min(cur + 1, d[j - 1] + 1, prev + (ref_char != hyp_char))
            prev = cur
    return d[-1]


def reference_stem(item):
    identifier = item.get("id", item.get("key"))
    if type(identifier) is int:
        return f"{identifier:03d}"
    if isinstance(identifier, str) and identifier.strip():
        return identifier
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refs", required=True, type=Path, help="JSON list of references")
    parser.add_argument("--hyp_dir", required=True, type=Path, help="Directory of <stem>.txt transcripts")
    parser.add_argument("--time_file", type=Path, help="Optional lines of <stem> <compute_seconds>")
    args = parser.parse_args()
    if not args.hyp_dir.is_dir():
        parser.error(f"Transcript directory not found: {args.hyp_dir}")

    refs = {}
    with args.refs.open(encoding="utf-8") as source:
        records = json.load(source)
        if not isinstance(records, list):
            parser.error("Expected a JSON array of references")
        for index, item in enumerate(records, 1):
            if not isinstance(item, dict) or not isinstance(item.get("ref"), str):
                parser.error(f"Reference {index} needs an object with a string 'ref' field")
            stem = reference_stem(item)
            if stem is None:
                parser.error(f"Reference {index} needs an integer or nonempty string id or key")
            if stem in refs:
                parser.error(f"Duplicate reference for {stem}.txt")
            refs[stem] = item
    if not refs:
        parser.error("The reference list is empty")

    # Only unambiguous references can match an alternate Unicode spelling.
    aliases = {}
    for stem in refs:
        normalized = unicodedata.normalize("NFC", stem)
        aliases[normalized] = stem if normalized not in aliases else None

    transcripts = {}
    for file in args.hyp_dir.iterdir():
        if file.suffix != ".txt" or not file.is_file():
            continue
        stem = file.stem
        if stem not in refs:
            stem = aliases.get(unicodedata.normalize("NFC", stem))
            if stem is None:
                continue
            expected = args.hyp_dir / f"{stem}.txt"
            if not expected.is_file() or not expected.samefile(file):
                continue
        transcripts[stem] = file
    missing = [stem for stem in refs if stem not in transcripts]
    if not transcripts:
        parser.error(f"No matching transcripts in {args.hyp_dir}. Expected files such as {missing[0]}.txt")
    if missing:
        examples = ", ".join(f"{stem}.txt" for stem in missing[:3])
        print(f"Warning: missing {len(missing)} of {len(refs)} transcripts, including {examples}", file=sys.stderr)

    times = {}
    if args.time_file and args.time_file.is_file():
        with args.time_file.open(encoding="utf-8") as source:
            for line in source:
                fields = line.strip().rsplit(maxsplit=1)
                if len(fields) == 2:
                    try:
                        seconds = float(fields[1])
                    except ValueError:
                        continue
                    if math.isfinite(seconds) and seconds >= 0:
                        times[fields[0]] = seconds

    errors = characters = 0
    runtime = duration = 0.0
    skipped = 0
    for stem, file in transcripts.items():
        ref = normalize_zh(refs[stem]["ref"])
        hyp = normalize_zh(file.read_text(encoding="utf-8"))
        errors += edist(ref, hyp)
        characters += len(ref)
        if stem in times and "duration" in refs[stem]:
            raw_duration = refs[stem]["duration"]
            try:
                seconds = float(raw_duration)
            except (TypeError, ValueError, OverflowError):
                skipped += 1
                continue
            # float(True) is 1.0, but a JSON boolean is not a duration.
            if isinstance(raw_duration, bool) or not 0 < seconds < float("inf"):
                skipped += 1
                continue
            runtime += times[stem]
            duration += seconds
    if skipped:
        print(
            f"Warning: RTF excludes {skipped} timed transcript(s) with invalid audio duration",
            file=sys.stderr,
        )
    if characters == 0:
        parser.error("Matched transcripts have no reference characters after normalization")

    result = f"files={len(transcripts)}  micro-CER={errors / characters * 100:.2f}%"
    if duration > 0 and runtime > 0:
        result += f"  RTF={runtime / duration:.4f} ({duration / runtime:.1f}x real-time)"
    print(result)


if __name__ == "__main__":
    main()
