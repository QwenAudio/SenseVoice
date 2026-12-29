"""Package the output of build.cjs against the same prepared web assets."""

import argparse
import base64
from contextlib import ExitStack
import hashlib
from pathlib import Path
import re
import zipfile


WEB = Path(__file__).resolve().parents[1]
START = Path(__file__).with_name("START_HERE.txt")
PREFIX = "SenseVoice-Offline/"
BLOCK = 3 * 1024 * 1024  # writeBlocks() in build.cjs


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while data := stream.read(1024 * 1024):
            digest.update(data)
    return digest.hexdigest()


def members(folder):
    """Yield only the files built for this release, one data block at a time."""
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError("Expected a regular build directory")
    names = set()
    for path in folder.rglob("*"):
        name = path.relative_to(folder).as_posix()
        if path.is_symlink():
            raise ValueError(f"Unexpected symlink: {name}")
        if path.is_file():
            names.add(name)
        elif name not in ("assets", "data") or not path.is_dir():
            raise ValueError(f"Unexpected entry: {name}")

    sources = {
        "LICENSE": WEB.parent / "LICENSE",
        "assets/MODEL_LICENSE.md": WEB.parent / "MODEL_LICENSE.md",
        "assets/ORT-LICENSE.txt": WEB / "assets/ORT-LICENSE.txt",
        "style.css": WEB / "style.css",
    }
    binaries = {
        "wasm": WEB / "assets/ort-wasm-simd-threaded.wasm",
        "model": WEB / "assets/model_quant.onnx",
    }
    blocks = {
        key: [f"data/{key}-{i}.js" for i in range((path.stat().st_size + BLOCK - 1) // BLOCK)]
        for key, path in binaries.items()
    }
    expected = {*sources, "app.js", "index.html", *blocks["model"], *blocks["wasm"]}
    if names != expected:
        raise ValueError(f"Missing or unexpected file: {min(names ^ expected)}")

    html = (folder / "index.html").read_bytes()
    app = (folder / "app.js").read_bytes()
    if b' src="./app.js"' not in html or b"connect-src 'none'" not in html:
        raise ValueError("Expected the offline index.html")
    paths = re.findall(rb"data/(?:model|wasm)-[0-9]+\.js", app)
    if paths != [p.encode() for p in blocks["wasm"] + blocks["model"]]:
        raise ValueError("Incorrect data block list in app.js")
    for clip in ("assets/sample.wav", "example/alternating.wav",
                 "example/chapters.mp4", "example/chapters.webm"):
        data = (WEB / clip).read_bytes()
        if not data or base64.b64encode(data) not in app:
            raise ValueError(f"Missing or changed sample: {clip}")

    yield "START_HERE.txt", START.read_bytes()
    yield "index.html", html
    yield "app.js", app
    for name, source in sources.items():
        data = (folder / name).read_bytes()
        if not data or data != source.read_bytes():
            raise ValueError(f"Missing or changed content: {name}")
        yield name, data

    # Check the literal script wrapper too. Valid decoded bytes alone are not sufficient.
    for key, source in binaries.items():
        digest = hashlib.sha256()
        with source.open("rb") as stream:
            for name in blocks[key]:
                raw = stream.read(BLOCK)
                digest.update(raw)
                script = b'document.currentScript.block="' + base64.b64encode(raw) + b'";\n'
                if script != (folder / name).read_bytes():
                    raise ValueError(f"Changed block: {name}")
                yield name, script
        if key == "wasm":
            # build.cjs embeds the WASM digest as an array of bytes in the worker.
            expected = b"[" + b",".join(str(n).encode() for n in digest.digest()) + b"]"
            if not blocks[key] or expected not in app.replace(b" ", b""):
                raise ValueError("Runtime SHA-256 mismatch")
        else:
            info = (WEB / "model-info.mjs").read_text(encoding="utf-8")
            if (f"export const SIZE = {source.stat().st_size};" not in info
                    or f"export const DIGEST = '{digest.hexdigest()}';" not in info
                    or digest.hexdigest().encode() not in app):
                raise ValueError("Model size or SHA-256 mismatch")


def package(folder, output):
    checksum = output.with_name(output.name + ".sha256")
    if output.suffix.lower() != ".zip" or output.resolve().is_relative_to(folder.resolve()):
        raise ValueError("Choose a new .zip outside the build directory")
    if checksum.exists() or checksum.is_symlink():
        raise FileExistsError(checksum)
    with ExitStack() as cleanup:
        with output.open("xb") as target:
            cleanup.callback(output.unlink)
            with zipfile.ZipFile(target, "w") as archive:
                for name, data in members(folder):
                    # Fixed ZIP timestamps and permissions, independent of the build machine.
                    entry = zipfile.ZipInfo(PREFIX + name)
                    entry.create_system = 3
                    entry.external_attr = 0o100644 << 16
                    archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
        line = f"{sha256(output)}  {output.name}\n"
        with checksum.open("x", encoding="utf-8", newline="\n") as sidecar:
            cleanup.callback(checksum.unlink)
            sidecar.write(line)
        cleanup.pop_all()
        return line


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        print(package(args.folder, args.output), end="")
    except (OSError, ValueError) as error:
        parser.error(str(error))
