#!/usr/bin/env python3
"""Prepare a self-hosted SenseVoiceSmall demo using only the Python standard library."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import tarfile
import tempfile
from urllib.request import urlopen

WEB = Path(__file__).resolve().parent
STEREO_SHA256 = "5b29f621e0e7fe5c1cfb7bdb385f50df4e8f874391057f24d1e8c651f579e1c9"
REVISION = "4e95991ddb34c70e9b94f026d62ac82a9d941ae1"
MODEL_URL = f"https://modelscope.cn/models/iic/SenseVoiceSmall-onnx/resolve/{REVISION}/"
MODEL_HASHES = {
    "model_quant.onnx": "21dc965f689a78d1604717bf561e40d5a236087c85a95584567835750549e822",
    "tokens.json": "a2594fc1474e78973149cba8cd1f603ebed8c39c7decb470631f66e70ce58e97",
    "am.mvn": "29b3c740a2c0cfc6b308126d31d7f265fa2be74f3bb095cd2f143ea970896ae5",
}

VERSION = "1.31.1"
ORT_URL = f"https://registry.npmjs.org/onnxruntime-web/-/onnxruntime-web-{VERSION}.tgz"
# The npm registry's dist.integrity SHA-512 digest, in hex.
ORT_SHA512 = (
    "e46787f9b590f87c4cd74cfb7ab1a5b16aabcabc0c6d2be6ff5b6422c2934f8f"
    "20d1f235f555d5542e37e6de2ded5b0f75241e4bb366b993d7ad0ef793cd9447"
)
RUNTIME = ("ort.wasm.min.mjs", "ort-wasm-simd-threaded.mjs", "ort-wasm-simd-threaded.wasm")
# The npm tarball omits both notices. Use the corresponding upstream release.
NOTICE_URL = f"https://cdn.jsdelivr.net/gh/microsoft/onnxruntime@v{VERSION}/"
NOTICE_HASHES = {
    "LICENSE": "2f07c72751aed99790b8a4869cf2311df85a860b22ded05fa22803587a48922c",
    "ThirdPartyNotices.txt": "143764b952fdb1a7c69ce653bfba74a7744d6a8a573bfb73e235fba356c83de3",
}


def checked_copy(source, target, digest, algorithm="sha256"):
    reader = source.open("rb") if isinstance(source, Path) else urlopen(source, timeout=90)
    checksum = hashlib.new(algorithm)
    with reader, target.open("wb") as output:
        for block in iter(lambda: reader.read(1024 * 1024), b""):
            checksum.update(block)
            output.write(block)
    if checksum.hexdigest() != digest:
        raise ValueError(f"{algorithm} checksum mismatch for {target.name}")


def cmvn(text):
    """Keep the signed Kaldi AddShift values for (feature + mean) * scale."""
    vectors = {}
    for field, tag in (("mean", "AddShift"), ("scale", "Rescale")):
        match = re.search(rf"<{tag}>\s+560\s+560\s+<LearnRateCoef>\s+\S+\s+\[([^\]]+)\]", text)
        values = list(map(float, match[1].split())) if match else []
        if len(values) != 560 or not all(map(math.isfinite, values)):
            raise ValueError(f"Invalid {tag} vector in am.mvn")
        vectors[field] = values
    return vectors


def unpack_runtime(archive, output):
    pending = {"package/dist/" + name: name for name in RUNTIME}
    with tarfile.open(archive, "r|gz") as tar:
        for member in tar:
            if member.name in pending and member.isfile():
                path = output / pending.pop(member.name)
                with tar.extractfile(member) as src, path.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
    if pending:
        raise ValueError(f"Missing runtime files: {', '.join(pending)}")


def build(assets, model_dir=None, ort_tgz=None, ort_notices_dir=None):
    # The saved stereo captions in example.mjs depend on this precise recording.
    stereo = WEB / "example" / "alternating.wav"
    if hashlib.sha256(stereo.read_bytes()).hexdigest() != STEREO_SHA256:
        raise ValueError(f"sha256 checksum mismatch for {stereo.name}")
    # Verify every input in a staging directory before replacing any working file.
    with tempfile.TemporaryDirectory(dir=assets.parent) as temp:
        staging = Path(temp)
        output = staging / "output"
        output.mkdir()
        for name, digest in MODEL_HASHES.items():
            source = model_dir / name if model_dir else MODEL_URL + name
            checked_copy(source, output / name, digest)
        mvn = output / "am.mvn"
        (output / "cmvn.json").write_text(json.dumps(cmvn(mvn.read_text("ascii"))), encoding="utf-8")
        mvn.unlink()

        archive = staging / "ort.tgz"
        checked_copy(ort_tgz or ORT_URL, archive, ORT_SHA512, "sha512")
        unpack_runtime(archive, output)
        notices = []
        for name, digest in NOTICE_HASHES.items():
            source = ort_notices_dir / name if ort_notices_dir else NOTICE_URL + name
            checked_copy(source, staging / name, digest)
            notices.append((staging / name).read_bytes())
        (output / "ORT-LICENSE.txt").write_bytes(b"\n".join(notices))
        shutil.copyfile(WEB.parent / "runtime/llama.cpp/tests/sample.wav", output / "sample.wav")
        shutil.copyfile(WEB.parent / "MODEL_LICENSE.md", output / "MODEL_LICENSE.md")

        assets.mkdir(exist_ok=True)
        for path in output.iterdir():
            path.replace(assets / path.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, help="Local model_quant.onnx, tokens.json and am.mvn")
    parser.add_argument("--ort-tgz", type=Path, help=f"Local onnxruntime-web {VERSION} npm tarball")
    parser.add_argument("--ort-notices-dir", type=Path,
                        help=f"Directory with LICENSE and ThirdPartyNotices.txt from ONNX Runtime v{VERSION}")
    args = parser.parse_args()
    build(WEB / "assets", args.model_dir, args.ort_tgz, args.ort_notices_dir)
    print("Ready. Serve the web directory over HTTP or HTTPS.")
