# 在 CPU 或单张 GPU 上微调 SenseVoiceSmall

[English](README.md) · [打开 Colab](https://colab.research.google.com/github/QwenAudio/SenseVoice/blob/main/examples/ms_swift/quickstart.ipynb) · [源代码](https://github.com/QwenAudio/SenseVoice)

在新的 Colab CPU 运行时选择“全部运行”，即可训练、验证、重新加载并下载 LoRA 适配器。涉及私密录音时建议本地运行。推理时需要配套的 SenseVoiceSmall 原模型。

## 本地运行

建议使用全新的 Python 3.12 环境。如果已有配套的 PyTorch 和 torchaudio，尤其是 CUDA 环境，请跳过安装 CPU 版的那一行。ms-swift 4.6.2 会调用 PyTorch 2.16 已移除的 `torch.jit.script`。如果当前环境缺少这个接口，请新建兼容的环境。原模型权重约 893 MiB。

只想检查录音和标签时，可保留现有配套的 PyTorch 和 torchaudio，运行 `python -m pip install 'funasr>=1.5' soundfile scipy`。准备好本地 SenseVoiceSmall 模型后，使用 `--check-only` 即可，无需安装 ms-swift。训练和对比适配器时再安装下方的依赖。

```bash
git clone --depth 1 https://github.com/QwenAudio/SenseVoice.git
cd SenseVoice
python -m pip install "torch<2.16" torchaudio --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r examples/ms_swift/requirements.txt
hf download FunAudioLLM/SenseVoiceSmall --local-dir ./SenseVoiceSmall
python examples/ms_swift/train.py --model ./SenseVoiceSmall --output ./sense-lora
python examples/ms_swift/compare.py --model ./SenseVoiceSmall --adapter ./sense-lora
```

也可以把 `hf download` 那一行替换为 `modelscope download --model iic/SenseVoiceSmall --local_dir ./SenseVoiceSmall`。请将模型下载到空目录，每次训练指定新的输出目录。后续命令均在 SenseVoice 仓库根目录执行。

[训练清单](../../data/train_example.jsonl)和[验证清单](../../data/val_example.jsonl)使用模型目录下 `example/` 中的四段公开录音。普通话和英语用于训练，粤语和韩语用于验证。标签由 SenseVoiceSmall 生成，只用于检查流程。加载适配器前后得到相同的转写很正常。

## 换成自己的录音

准备两份 UTF-8 编码的 JSONL，每行对应一条录音，使用唯一编号。音频可以写绝对路径或相对于清单文件的路径。下面是一条中性情绪、英文、数字已规范化的示例。

```json
{"key":"en-001","source":"clips/001.wav","target":"Room 42.","text_language":"<|en|>","emo_target":"<|NEUTRAL|>","event_target":"<|Speech|>","with_or_wo_itn":"<|withitn|>"}
```

- 四种标签单独填写。语言可选 `zh`、`en`、`yue`、`ja`、`ko`，事件可选 `Speech` 或 `Speech_Noise`，按文本形式选 `withitn` 或 `woitn`。请逐条核对情绪等[标签取值](sense_data.py)。
- 每条音频长 0.1 至 30 秒，自动混成单声道并重采样至 16 kHz。文本需能与音频对齐，分词后长度为 1 至 200 个 token。长度字段由脚本计算。
- 建议按说话人或录音场次划分训练集和验证集。预检会拦截重复编号、跨集共用的文件路径和解码后完全相同的录音。重编码或部分重叠的片段仍需自行检查。

```bash
python examples/ms_swift/train.py --model ./SenseVoiceSmall --train train.jsonl --validation val.jsonl --check-only --output ./domain-lora
python examples/ms_swift/train.py --model ./SenseVoiceSmall --train train.jsonl --validation val.jsonl --epochs 3 --batch-size 2 --lr 0.0001 --output ./domain-lora
python examples/ms_swift/compare.py --model ./SenseVoiceSmall --adapter ./domain-lora --audio clips/test.wav --language en
```

CUDA 环境中只有一张可见 GPU 时，在训练或对比命令后加 `--device cuda`。请保留调度器的设备分配。如需未规范化文本，添加 `--no-itn`。对比命令默认使用 `example/yue.mp3`，自动检测语言并开启文本规范化。

## 保存与复用

[ms-swift](https://github.com/modelscope/ms-swift) 提供 Python 适配器接口。训练保留 FunASR 的 SenseVoice CTC 转写损失，以及语言、情绪、事件和 ITN 标签损失，仅训练注意力投影中的秩为 4 的 LoRA 参数。无需在 `swift sft` 中注册模型。

- `metrics.json` 记录训练前的验证损失和每轮的训练、验证损失。默认保存**最后一轮**的适配器。评估识别精度时请另用人工标注的独立录音。
- 保留 `adapter_config.json`、`adapter_model.safetensors` 和生成的 `additional_config.json`（如有），并记下原模型版本。笔记本只打包适配器文件。对比脚本在内存中合并权重，原模型文件保持不变。
- 多卡训练可继续使用[原有脚本](../../README_zh.md#微调)。
