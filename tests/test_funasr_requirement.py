import re
from pathlib import Path
from urllib.parse import unquote, urlparse


ROOT = Path(__file__).resolve().parents[1]


def test_funasr_requirement_preserves_webui_word_boundaries():
    from packaging.requirements import Requirement

    lines = (ROOT / "requirements.txt").read_text().splitlines()
    req, = [Requirement(line) for line in lines if line.startswith("funasr")]
    assert "1.4.25" not in req.specifier
    assert "1.4.26" in req.specifier
    assert "1.4.30" in req.specifier


def test_readmes_use_the_shared_requirements_file():
    for readme in ["README.md", "README_zh.md", "README_ja.md"]:
        text = (ROOT / readme).read_text()
        assert "python -m pip install -r requirements.txt" in text
        assert not re.search(r"`funasr\s*[=<>]", text, re.I)


def test_readmes_surface_sensevoice_gguf_edge_path():
    required_links = [
        "https://www.funasr.com/llama-cpp.html",
        "https://huggingface.co/FunAudioLLM/SenseVoiceSmall-GGUF",
    ]
    for readme in ["README.md", "README_zh.md", "README_ja.md"]:
        text = (ROOT / readme).read_text()
        for link in required_links:
            assert link in text


def test_readmes_surface_current_funasr_release():
    required = [
        "python -m pip install -U funasr",
        "https://github.com/modelscope/FunASR/releases/latest",
        "https://github.com/QwenAudio/SenseVoice/releases",
    ]
    for relpath in ["README.md", "README_zh.md", "README_ja.md"]:
        text = (ROOT / relpath).read_text()
        assert not re.search(r"\bfunasr\s*==", text, re.I), relpath
        for marker in required:
            assert marker in text, f"{relpath} is missing {marker}"


def test_readmes_surface_orca_sensevoice_desktop_integration():
    required_links = [
        "https://github.com/stablyai/orca",
        "https://github.com/stablyai/orca/pull/7436",
        "https://github.com/stablyai/orca/releases/tag/v1.4.206",
        "https://github.com/stablyai/orca/releases/tag/v1.4.316",
        "sherpa-onnx",
        "transcribe-cpp",
        "GGUF",
    ]
    release_markers = {
        "README.md": ("stable release", "Download the SenseVoice model", "non-streaming"),
        "README_zh.md": ("稳定版", "先下载 SenseVoice 模型", "非流式"),
        "README_ja.md": ("安定版", "SenseVoice モデルをダウンロード", "非ストリーミング"),
    }
    for relpath, markers in release_markers.items():
        text = (ROOT / relpath).read_text()
        orca_lines = [line for line in text.splitlines() if line.startswith("- [Orca]")]
        assert len(orca_lines) == 1, f"{relpath} must have one Orca entry"
        entry = orca_lines[0]
        for marker in ["Orca", "SenseVoice", *required_links, *markers]:
            assert marker in entry, f"{relpath} is missing {marker} in its Orca entry"
        assert "v1.4.159-rc.1" not in entry
        assert "v1.4.158" not in entry


def test_readme_relative_markdown_links_point_to_existing_files():
    link_pattern = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
    for relpath in ["README.md", "README_zh.md", "README_ja.md"]:
        readme_path = ROOT / relpath
        for target in link_pattern.findall(readme_path.read_text()):
            parsed = urlparse(target)
            if parsed.scheme or parsed.netloc or target.startswith("#"):
                continue
            link_path = unquote(parsed.path)
            if not link_path or link_path.startswith("#"):
                continue
            resolved = (readme_path.parent / link_path).resolve()
            assert resolved.exists(), f"{relpath} links to missing file: {target}"


def test_readmes_link_to_cpu_and_live_caption_examples_before_the_diagram():
    for name, locale in [("README.md", "en/"), ("README_zh.md", ""), ("README_ja.md", "en/")]:
        text = (ROOT / name).read_text(encoding="utf-8")
        intro = text.split('src="image/sensevoice2.png"', 1)[0]
        links = re.findall(r"\]\(([^)]+)\)", intro)
        assert f"https://www.funasr.com/{locale}llama-cpp.html#sensevoice-cpu" in links, name
        assert "https://github.com/modelscope/FunASR/releases/tag/runtime-llamacpp-v0.2.6" in links, name
        assert "./runtime/llama.cpp/sensevoice-server/README.md#try-live-captions-on-cpu" in links, name
        assert "./runtime/llama.cpp/README.md#your-first-transcript" in text, name

    for path, heading in [
        ("runtime/llama.cpp/sensevoice-server/README.md", "Try live captions on CPU"),
        ("runtime/llama.cpp/README.md", "Your first transcript"),
    ]:
        assert f"## {heading}" in (ROOT / path).read_text(encoding="utf-8").splitlines()


def test_readme_header_navigation_has_matching_destinations():
    for name in ["README.md", "README_zh.md", "README_ja.md"]:
        text = (ROOT / name).read_text(encoding="utf-8")
        header = text.split("</h4>", 1)[0]
        targets = re.findall(r'href="#([^"]+)"', header)
        assert targets, name
        anchors = set(re.findall(r'<a (?:name|id)="([^"]+)"', text))
        for target in targets:
            assert target in anchors or f"# {target}" in text.splitlines(), f"{name} has no anchor for {target}"


def test_numpy_requirement_accepts_existing_1x_and_2x_environments():
    from packaging.requirements import Requirement

    lines = (ROOT / "requirements.txt").read_text().splitlines()
    requirements = [Requirement(line) for line in lines if line.strip() and not line.startswith("#")]
    numpy = [req for req in requirements if req.name.lower() == "numpy"]
    assert len(numpy) == 1
    for version in ("1.26.4", "2.5.5"):
        assert version in numpy[0].specifier
