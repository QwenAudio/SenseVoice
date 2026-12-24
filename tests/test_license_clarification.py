from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASE_LICENSE = (
    "https://github.com/modelscope/FunASR/blob/"
    "414a50e35713c11d500c0dfe38741a028a8dfab3/MODEL_LICENSE"
)


def test_readmes_distinguish_source_and_weight_licenses():
    for filename, commercial_use in (
        ("README.md", "SenseVoiceSmall weights may be used commercially"),
        ("README_zh.md", "SenseVoiceSmall 权重允许商用"),
        ("README_ja.md", "SenseVoiceSmall の重みは商用利用できます"),
    ):
        text = (ROOT / filename).read_text(encoding="utf-8")
        assert "(./LICENSE)" in text and "MIT" in text
        assert BASE_LICENSE in text and "(./MODEL_LICENSE.md)" in text
        assert commercial_use in text
        assert "issuecomment-5463240506" not in text


def test_model_license_covers_both_distributions_and_derivatives():
    text = (ROOT / "MODEL_LICENSE.md").read_text(encoding="utf-8")
    notice, agreement = text.split("```text\n", 1)
    for marker in (
        BASE_LICENSE,
        "https://huggingface.co/FunAudioLLM/SenseVoiceSmall",
        "https://modelscope.cn/models/iic/SenseVoiceSmall",
        "Commercial use is permitted",
        "§3",
        "§2.2",
        "Keep fine-tuned weights private",
        "ONNX",
        "third-party",
        "允许商用",
        "保留 SenseVoiceSmall 模型名称",
    ):
        assert marker in notice
    assert "Version: 1.1" in agreement
    assert "FunASR 模型开源协议" in agreement


def test_model_license_records_the_revision_date_in_both_languages():
    text = (ROOT / "MODEL_LICENSE.md").read_text(encoding="utf-8")
    agreement = text.split("```text\n", 1)[1].split("\n```", 1)[0]
    assert "Terms revised on 2024-11-20." in agreement
    assert "本版条款修订于 2024-11-20。" in agreement
    assert agreement.count("2023 Alibaba Group.") == 2
    assert agreement.count("2023 阿里巴巴集团。") == 2
