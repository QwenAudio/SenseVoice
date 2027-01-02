# SenseVoice

「简体中文」|「[English](./README.md)」|「[日本語](./README_ja.md)」|「[Türkçe](./README_tr.md)」

SenseVoiceSmall 支持普通话、粤语、英语、日语和韩语转写，还可以识别语种、预测说话时的情绪并标注声音事件。

**用公开样例体验**

- [听得出录音里的地名吗？](https://www.funasr.com/blog/speech-30-days/day-01.html) 先听六秒普通话，再[用 Colab 的 CPU 转写同一段录音](https://colab.research.google.com/github/QwenAudio/SenseVoice/blob/main/examples/first_transcript.ipynb)，核对地名并下载 TXT。
- [给一段双人录音标注说话人](https://huggingface.co/spaces/FunAudioLLM/SenseVoice?demo=speakers) · 点击 **Label speakers on CPU**，看看两次读到 *I did go* 时的编号是否相同。校对后可下载 SRT。自行上传的录音会在服务器上处理。
- **[同一句话，两种语气](https://huggingface.co/spaces/FunAudioLLM/SenseVoice?demo=emotion)** · 听听两段英文录音，哪一段听起来更开心？点击 **Compare both on CPU**，并排查看转写和模型预测的情感标签。无需安装或上传录音。
- [试改 9 秒样片的预存字幕](https://www.funasr.com/tools/sensevoice/?demo=video&lang=zh) · [试改左右声道分别标注的字幕](https://www.funasr.com/tools/sensevoice/?demo=stereo&lang=zh) · 两个示例均使用预存字幕，无需下载模型。在第 4 秒暂停，点**修改文字**，把光标放在第二条字幕的“个”和“篇”之间，点**在此拆分**。选择**应用修改**后即可下载 SRT 或 WebVTT。

**在本机处理自己的文件**

- [校对已有的 SRT 或 WebVTT](https://www.funasr.com/tools/sensevoice/?demo=edit&lang=zh) · 拖入字幕，可同时添加原视频回听、改字、拆句。无需上传、下载模型或重新转写。
- **用浏览器转写音视频**（最长 5 分钟、最大 32 MB）。文件留在本机，校对后可下载 TXT、SRT 或 WebVTT。[支持格式和自行部署](./web/README.md)。
  - **[打开网页版](https://www.funasr.com/tools/sensevoice/?lang=zh)** · [Hugging Face 备用入口](https://funaudiollm-sensevoice-web.static.hf.space/?lang=zh) · 试用示例或拖入文件，首次转写需下载约 256 MB。
  - **[下载离线版 ZIP](https://www.funasr.com/downloads/sensevoice/1a8d6c268544/SenseVoice-Offline.zip)**（约 245 MB）· 完整解压后打开 `index.html`。[离线版使用说明](./web/portable/README.md#离线版)。
- **[在 Windows 10/11 x64 上离线生成 SRT 字幕](https://www.funasr.com/deploy/llama-cpp.html#windows-subtitles)**。核对 ZIP 校验值，完整解压后打开 `FunASR.exe`，拖入 WAV、MP3 或 FLAC 即可。内含 SenseVoiceSmall，用 CPU 就能运行，无需安装 Python。
- **用 CPU 转写一段六秒录音。** 在 Linux 或搭载 Apple 芯片的 Mac 上，[下载命令行程序](https://github.com/modelscope/FunASR/releases/tag/runtime-llamacpp-v0.2.6)，再[按示例转写](https://www.funasr.com/llama-cpp.html#sensevoice-cpu)。Q8 模型、语音活动检测模型和录音共约 256 MB。加上 `--srt` 可生成字幕。如需麦克风实时字幕，请[从源码构建服务](./runtime/llama.cpp/sensevoice-server/README.md#try-live-captions-on-cpu)。
- [用 Python 在 CPU 上转写一段 WAV](#python-cpu)。任意目录都能运行，无需克隆仓库。
- [用 Node.js 在 CPU 上转写长会议](examples/node/README.md#中文)。按停顿附近的低音量位置分段，逐行输出时间和文字。
- [用 Handy 在电脑上听写](https://github.com/modelscope/FunASR/blob/main/docs/community_projects_zh.md#handy) · 选择 **SenseVoice Small**（约 241 MiB），支持普通话、粤语、英语、日语和韩语。

[在 Colab 用 CPU 训练 LoRA](https://colab.research.google.com/github/QwenAudio/SenseVoice/blob/main/examples/ms_swift/quickstart.ipynb)，也可以[本地运行](examples/ms_swift/README_zh.md)。用四段公开录音完成训练、验证和重新加载。

<div align="center">  
<img src="image/sensevoice2.png">
</div>

<div align="center">  
<h4>
<a href="https://www.funasr.com/"> Homepage </a>
｜<a href="#最新动态"> 最新动态 </a>
｜<a href="#Benchmarks"> 性能评测 </a>
｜<a href="#环境安装"> 环境安装 </a>
｜<a href="#用法教程"> 用法教程 </a>
｜<a href="#联系我们"> 联系我们 </a>

</h4>

模型仓库：[modelscope](https://www.modelscope.cn/models/iic/SenseVoiceSmall)，[huggingface](https://huggingface.co/FunAudioLLM/SenseVoiceSmall)，[论文](https://arxiv.org/abs/2407.04051)

在线体验：
[modelscope demo](https://www.modelscope.cn/studios/iic/SenseVoice), [huggingface space](https://huggingface.co/spaces/FunAudioLLM/SenseVoice)

</div>

> **SenseVoiceSmall** 支持中文、粤语、英文、日文和韩文的 ASR 与语种识别，并输出情感和音频事件标签。单独使用该模型不会输出说话人编号。

- **一段录音里，谁在什么时候说话？** [在 CPU 上组合 SenseVoiceSmall、FSMN-VAD 和 CAM++](./README.md#speaker-diarization)，也可以[用 FunASR 把访谈直接导出为 SRT](https://www.funasr.com/docs/command-line.html#speakers-and-hotwords)。
- **两段录音里是同一个人在说话吗？** [试听 Jev-Tiny 的两段公开样音](https://huggingface.co/spaces/FunAudioLLM/qwen-audio-jev?demo=tiny-speakers)，在 **Same speaker?** 下点击 **Decide with Tiny**。[Qwen-Audio-Jev 示例](https://github.com/QwenAudio/Qwen-Audio-Jev/blob/main/examples/noul.json)给出同一人说话的概率，无法确认真实身份。

<a name="核心功能"></a>

<!-- qwen-audio-guide:start -->
## Qwen Audio 模型导览

<table>
<thead>
<tr>
<th align="left" scope="col" width="19%">方向</th>
<th align="left" scope="col" width="81%">模型仓库</th>
</tr>
</thead>
<tbody>
<tr>
<th align="left" scope="row">语音转文字</th>
<td><a href="https://github.com/QwenAudio/Fun-ASR">Fun-ASR</a>（<a href="https://github.com/QwenAudio/Fun-ASR">Fun-ASR-Nano</a>、<a href="https://github.com/QwenAudio/Fun-ASR">Fun-ASR-MLT-Nano</a>） · <strong><a href="https://github.com/QwenAudio/SenseVoice">SenseVoice</a></strong></td>
</tr>
<tr>
<th align="left" scope="row">文字转语音</th>
<td><a href="https://github.com/QwenAudio/CosyVoice">CosyVoice model</a>（<a href="https://github.com/QwenAudio/CosyVoice">Fun-CosyVoice 3.0</a>、<a href="https://github.com/QwenAudio/CosyVoice">CosyVoice 2.0</a>、<a href="https://github.com/QwenAudio/CosyVoice">CosyVoice 1.0</a>）</td>
</tr>
<tr>
<th align="left" scope="row">语音对话</th>
<td><a href="https://github.com/QwenAudio/Fun-Audio-Chat">Fun-Audio-Chat</a></td>
</tr>
<tr>
<th align="left" scope="row">音频理解与生成</th>
<td><a href="https://github.com/QwenAudio/ThinkSound">ThinkSound</a> · <a href="https://github.com/QwenAudio/FunCineForge">FunCineForge</a> · <a href="https://github.com/QwenAudio/FunMusic">FunMusic</a> · <a href="https://github.com/QwenAudio/OmniAudio">OmniAudio</a></td>
</tr>
</tbody>
</table>

> [!NOTE]
> **官方商业 API 服务** — 除上表中的开源模型外，团队还提供独立研发的闭源旗舰模型。你可以按任务选择语音识别、语音合成或实时对话 API。 <kbd>商用付费 API · 未开源</kbd>
> - **商业模型系列：** 语音识别：[Qwen-Audio-3.1 ASR 系列](https://platform.qianwenai.com/docs/developer-guides/speech/speech-to-text-models) · 语音合成：[Qwen-Audio-3.1 TTS 系列](https://platform.qianwenai.com/docs/developer-guides/speech/tts-models) · 实时对话：[Qwen-Audio-3.1 Realtime 系列](https://platform.qianwenai.com/docs/developer-guides/speech/s2s-models)
> - **接入与商业产品：** 付费 API 文档见 [千问 AI 平台](https://platform.qianwenai.com/docs/developer-guides/getting-started/model-selection#%E8%AF%AD%E9%9F%B3) 与 [阿里云百炼](https://help.aliyun.com/zh/model-studio/models#%E8%AF%AD%E9%9F%B3)；终端商业应用见 [CosyVoice APP / PC / Studio](https://cosyvoice.net.cn/?lang=zh-CN) <kbd>商业产品</kbd>。
<!-- qwen-audio-guide:end -->

# 核心功能 🎯

**SenseVoice** 专注于高精度多语言语音识别、情感辨识和音频事件检测。

- **研究范围与已发布 checkpoint：** 更广泛的 SenseVoice 研究描述采用超过 40 万小时数据训练并覆盖 50 多种语言；当前公开的 SenseVoiceSmall checkpoint 支持中文、粤语、英文、日文和韩文，下面的 benchmark 对比仅对应所列任务与语种。
- **富文本识别：**
  - 具备优秀的情感识别，能够在测试数据上达到和超过目前最佳情感识别模型的效果。
  - 支持声音事件检测能力，支持音乐、掌声、笑声、哭声、咳嗽、喷嚏等多种常见人机交互事件进行检测。
- **高效推理：** SenseVoiceSmall 采用非自回归端到端框架，具有低延迟推理能力；具体测试条件与速度对比见下方 benchmark。
- **微调定制：** 具备便捷的微调脚本与策略，方便用户根据业务场景修复长尾样本问题。
- **服务部署：** 具有完整的服务部署链路，支持多并发请求，支持客户端语言有，python、c++、html、java 与 c# 等。

<a name="最新动态"></a>

# 最新动态 🔥

- **当前部署路径：** 安装 [FunASR](https://pypi.org/project/funasr/)，即可使用 SenseVoice 的 Python、OpenAI 兼容服务与容器工作流。[发布说明](https://github.com/modelscope/FunASR/releases/latest) · [SenseVoice Releases](https://github.com/QwenAudio/SenseVoice/releases)
- **长音频无需 VAD：** `long_audio_no_vad.py` 使用有界重叠窗口并保留原始 chunk 输出，小时级录音不必一次送入模型占用无界显存。[运行脚本 ->](./long_audio_no_vad.py)
- **一体化说话人标注：** 更广泛的 FunASR 生态已接入 OpenMOSS/MOSS-Transcribe-Diarize，离线输出转写、时间戳和匿名说话人标签，不需要业务侧手工拼 VAD 与 speaker 模型。[部署指南 ->](https://www.funasr.com/deploy/moss-transcribe-diarize.html)

> 完整版本历史请查看 [Releases](https://github.com/QwenAudio/SenseVoice/releases)。

<a name="Benchmarks"></a>

# 性能评测 📝

## 多语言语音识别

我们在开源基准数据集（包括 AISHELL-1、AISHELL-2、Wenetspeech、Librispeech 和 Common Voice）上比较了 SenseVoice 与 Whisper 的多语言语音识别性能和推理效率。在中文和粤语识别效果上，SenseVoice-Small 模型具有明显的效果优势。

<div align="center">  
<img src="image/asr_results1.png" width="400" /><img src="image/asr_results2.png" width="400" />
</div>

## 情感识别

由于目前缺乏被广泛使用的情感识别测试指标和方法，我们在多个测试集的多种指标进行测试，并与近年来 Benchmark 上的多个结果进行了全面的对比。所选取的测试集同时包含中文 / 英文两种语言以及表演、影视剧、自然对话等多种风格的数据，在不进行目标数据微调的前提下，SenseVoice 能够在测试数据上达到和超过目前最佳情感识别模型的效果。

需要复现零训练的 CASIA 或 RAVDESS 结果时，请使用 [SER 评测契约](./benchmarks/ser/README.md)。该脚本直接读取 SenseVoice 原始情感标签，同时输出 UA 和 WA；不要从富文本转写结果中用字符串切分推断情感标签。

<div align="center">  
<img src="image/ser_table.png" width="1000" />
</div>

同时，我们还在测试集上对多个开源情感识别模型进行对比，结果表明，SenseVoice-Large 模型可以在几乎所有数据上都达到了最佳效果，而 SenseVoice-Small 模型同样可以在多数数据集上取得超越其他开源模型的效果。

<div align="center">  
<img src="image/ser_figure.png" width="500" />
</div>

## 事件检测

尽管 SenseVoice 只在语音数据上进行训练，它仍然可以作为事件检测模型进行单独使用。我们在环境音分类 ESC-50 数据集上与目前业内广泛使用的 BEATS 与 PANN 模型的效果进行了对比。SenseVoice 模型能够在这些任务上取得较好的效果，但受限于训练数据与训练方式，其事件分类效果专业的事件检测模型相比仍然有一定的差距。

<div align="center">  
<img src="image/aed_figure.png" width="500" />
</div>

## 推理效率

在下图所示 benchmark 设置中，SenseVoiceSmall 采用非自回归端到端架构；在参数量与 Whisper-Small 相当的情况下，其推理速度比 Whisper-Small 快 5 倍以上，比 Whisper-Large 快 15 倍。

<div align="center">  
<img src="image/inference.png" width="1000" />
</div>

<a name="python-cpu"></a>
# 用 Python 在 CPU 上转写短录音

建议使用新的 Python 环境。已有兼容的 PyTorch 和 torchaudio 时，跳过第一条命令。

```shell
python -m pip install torch torchaudio
python -m pip install funasr
```

```python
from funasr import AutoModel
from funasr.utils.postprocess_utils import rich_transcription_postprocess

model = AutoModel(model="iic/SenseVoiceSmall", device="cpu", disable_update=True)
audio = "https://isv-data.oss-cn-hangzhou.aliyuncs.com/ics/MaaS/ASR/test_audio/asr_example_zh.wav"
result = model.generate(input=audio, language="auto", use_itn=True)
print(rich_transcription_postprocess(result[0]["text"]))
```

首次运行时，FunASR 会从魔搭下载 SenseVoiceSmall。示例录音约六秒，转写结果为“欢迎大家来体验达摩院推出的语音识别模型。”将 `audio` 换成本地短 WAV 文件的路径即可转写自己的录音。长录音请参考 [FSMN-VAD 分段示例](#用法教程)。

**想在本机重做[第一课的练习](./examples/first_transcript.ipynb)？** 在当前工作目录将课程录音另存为 `day-01.wav`，将上面示例的音频改为 `audio = "day-01.wav"`，看看结果里有没有“滨海新区”。

<a name="环境安装"></a>

# 安装依赖环境 🐍

以下示例会用到仓库源码。请在仓库根目录执行安装命令。

```shell
python -m pip install -r requirements.txt
```

这条命令会保留已安装的兼容版本。如果网页端把停顿前后的英语或韩语单词连在一起，请运行 `python -m pip install -U funasr`，然后重启网页端。

<a name="用法教程"></a>

# 用法 🛠️

## 推理

### 使用 funasr 推理

支持常见格式音频输入。长录音必须先分段再送入编码器；下例使用 FSMN-VAD 完成分段。

使用 `remote_code="./model.py"` 时，升级 FunASR 包不会同步更新本地的
`model.py`，请同时更新仓库源码。当前时间戳格式为 `timestamp=[[开始毫秒, 结束毫秒], ...]`，
与 `words` 一一对应；旧版的 `[词元, 开始秒, 结束秒]` 三元组不兼容 VAD 聚合。
直接调用模型的代码也需改为从 `words` 读取文字，参见 [demo2.py](./demo2.py)。
双人录音请参考 [CPU 说话人分离示例](./README.md#speaker-diarization)。示例保留停顿边界，每段发言使用录音内的匿名编号。人数不确定时可去掉 `preset_spk_num`，短句或重叠发言需要复听核对。

```python
from funasr import AutoModel
from funasr.utils.postprocess_utils import rich_transcription_postprocess

model_dir = "iic/SenseVoiceSmall"


model = AutoModel(
    model=model_dir,
    trust_remote_code=True,
    remote_code="./model.py",  
    vad_model="fsmn-vad",
    vad_kwargs={"max_single_segment_time": 30000},
    device="cuda:0",
)

# en
res = model.generate(
    input=f"{model.model_path}/example/en.mp3",
    cache={},
    language="auto",  # "zh", "en", "yue", "ja", "ko", "nospeech"
    use_itn=True,
    batch_size_s=60,
    merge_vad=True,
    merge_length_s=15,
)
text = rich_transcription_postprocess(res[0]["text"])
print(text)
```

<details><summary> 参数说明（点击展开）</summary>

- `model_dir`：模型名称，或本地磁盘中的模型路径。
- `trust_remote_code`：
  - `True` 表示 model 代码实现从 `remote_code` 处加载，`remote_code` 指定 `model` 具体代码的位置（例如，当前目录下的 `model.py`），支持绝对路径与相对路径，以及网络 url。
  - `False` 表示，model 代码实现为 [FunASR](https://github.com/modelscope/FunASR) 内部集成版本，此时修改当前目录下的 `model.py` 不会生效，因为加载的是 funasr 内部版本，模型代码 [点击查看](https://github.com/modelscope/FunASR/tree/main/funasr/models/sense_voice)。
- `vad_model`：表示开启 VAD，VAD 的作用是将长音频切割成短音频，此时推理耗时包括了 VAD 与 SenseVoice 总耗时，为链路耗时，如果需要单独测试 SenseVoice 模型耗时，可以关闭 VAD 模型。
- `vad_kwargs`：表示 VAD 模型配置，`max_single_segment_time`: 表示 `vad_model` 最大切割音频时长，单位是毫秒 ms。
- `use_itn`：输出结果中是否包含标点与逆文本正则化。
- `batch_size_s` 表示采用动态 batch，batch 中总音频时长，单位为秒 s。
- `merge_vad`：是否将 vad 模型切割的短音频碎片合成，合并后长度为 `merge_length_s`，单位为秒 s。
- `ban_emo_unk`：禁用 emo_unk 标签，禁用后所有的句子都会被赋与情感标签。默认 `False`

</details>

### 不使用 VAD 的长音频推理

把一小时波形直接传给一次 `model.generate` 会使编码器内存远大于音频文件本身。
当业务不能接受 VAD 时，可使用有界内存参考脚本。它通过 ffmpeg 解码，以默认 30 秒
窗口和 2 秒重叠调用 SenseVoice，并且不会配置 VAD 模型：

```bash
python long_audio_no_vad.py meeting.mp3 \
  --output meeting.txt \
  --window-seconds 30 \
  --overlap-seconds 2
```

可用 `--chunks-output` 指定分段记录的 JSONL 文件。两个输出参数都需要填写文件名。输入音频、全文和分段记录应使用三个不同的路径。

如果 FFmpeg 报告解码错误或未解出任何音频帧，脚本会退出并保留原有的两个输出文件。
只有解码后采样值全为零的窗口才会跳过识别。JSONL 仍保留该窗口的时间范围，`raw_text` 和 `text` 为空字符串。

合并文本只删除相邻窗口边界处完全相同的重复文字。`meeting.chunks.jsonl` 会保留每个
窗口的原始模型输出和窗口偏移，因此不匹配的内容不会被静默丢弃；传入 `--no-dedupe`
可连完全匹配的去重也关闭。窗口偏移是输入窗口边界，并非逐词时间戳。此路径避免把
整段录音送入编码器造成 OOM，但固定切点仍可能影响边界附近的识别；业务允许按内容
分段时，仍推荐使用上面的 VAD pipeline。

如果输入均为短音频（小于 30s），并且需要批量化推理，为了加快推理效率，可以移除 vad 模型，并设置 `batch_size`

```python
model = AutoModel(model=model_dir, trust_remote_code=True, device="cuda:0")

res = model.generate(
    input=f"{model.model_path}/example/en.mp3",
    cache={},
    language="auto", # "zh", "en", "yue", "ja", "ko", "nospeech"
    use_itn=True,
    batch_size=64, 
)
```

更多详细用法，请参考 [文档](https://github.com/modelscope/FunASR/blob/main/docs/tutorial/README.md)

### 直接推理

支持任意格式音频输入，输入音频时长限制在 30s 以下

```python
from model import SenseVoiceSmall
from funasr.utils.postprocess_utils import rich_transcription_postprocess

model_dir = "iic/SenseVoiceSmall"
m, kwargs = SenseVoiceSmall.from_pretrained(model=model_dir, device="cuda:0")
m.eval()

res = m.inference(
    data_in=f"{kwargs ['model_path']}/example/en.mp3",
    language="auto", # "zh", "en", "yue", "ja", "ko", "nospeech"
    use_itn=False,
    ban_emo_unk=False,
    **kwargs,
)

text = rich_transcription_postprocess(res [0][0]["text"])
print(text)
```

## 服务部署

Undo

### 导出与测试

<details><summary>在 CPU 上运行 ONNX 和 LibTorch</summary>

在仓库根目录任选一种方式，首次运行会下载所需文件。两个示例转写同一段英文录音。

#### ONNX

新建 ONNX 环境推荐使用 Python 3.12。可选的 `onnx-asr` 长录音示例需要 Python 3.11 或更高版本。

```bash
python -m pip install "funasr-onnx>=0.4.12" "modelscope>=1.38.1"
python demo_onnx.py
```

[demo_onnx.py](./demo_onnx.py) 通过 `quantize=True` 加载
[`iic/SenseVoiceSmall-onnx`](https://modelscope.cn/models/iic/SenseVoiceSmall-onnx)
中约 241 MB 的量化模型，仅从 `iic/SenseVoiceSmall` 获取分词器和示例录音。
无需安装 PyTorch 或在本地导出模型。

要用 [onnx-asr](https://github.com/istupakov/onnx-asr) 分段转写长录音，可先用[本仓库的适配示例](./demo_onnx_asr.py)试跑英文样本。

```bash
python -m pip install "funasr-onnx>=0.4.12" "modelscope>=1.38.1" "onnx-asr[hub]>=0.13.0"
python demo_onnx_asr.py --vad
```

转写自己的录音时，运行 `python demo_onnx_asr.py recording.wav --vad`。首次启用 `--vad` 会下载
[Silero VAD](https://huggingface.co/istupakov/silero-vad-onnx)（约 2.2 MB）。每行依次显示片段开始秒数、结束秒数和文本。
30 秒以内的短录音可省略 `--vad`。离线使用时传入本地录音和 `--model-dir DIR`，如需分段，再用
`--vad-dir DIR` 指定含 `silero_vad.onnx` 的目录。

#### LibTorch

```bash
python -m pip install -r requirements.txt "funasr-torch>=0.1.7"
python demo_libtorch.py
```

[demo_libtorch.py](./demo_libtorch.py) 首次运行时下载 `iic/SenseVoiceSmall`，
并在模型目录中导出 `model.torchscript`。请确保该目录可写，并为导出文件额外预留约 940 MB。

检查输出中是否有 `50 pieces of gold.`。两个独立运行包均使用
`textnorm="withitn"` 处理数字和标点。改成 `textnorm="woitn"` 后，
这段录音的结果为 `fifty pieces of gold`。上文的 `AutoModel.generate` 示例使用 `use_itn`。

</details>

### CPU/边缘端运行：llama.cpp / GGUF（无需 GPU，无需 Python）

[用 CPU 转写仓库自带的一段中文录音](./runtime/llama.cpp/README.md#your-first-transcript)。按教程编译 C++ 识别程序，准备一个 SenseVoiceSmall F16 GGUF 权重文件，再把输出与仓库提供的参考文本比较。识别程序不需要 Python；教程中可选的下载工具才用到它。

这段短录音不需要语音活动检测（VAD）模型。要先把长录音分成语音片段，可看[何时添加 VAD](./runtime/llama.cpp/README.md#when-to-add-vad)；应用需要通过 HTTP 或 WebSocket 发送音频时，请看[服务接入指南](./runtime/llama.cpp/sensevoice-server/README.md)。

[发行版本](https://github.com/QwenAudio/SenseVoice/releases) · [GGUF 权重](https://huggingface.co/FunAudioLLM/SenseVoiceSmall-GGUF) · [FunASR GGUF 指南](https://www.funasr.com/llama-cpp.html) · [CPU 基准测试](./runtime/llama.cpp/BENCHMARKS.md)

### 部署

[在 LibreChat 中用 SenseVoice 语音输入](./examples/librechat/README_zh.md) · [复制语音配置](./examples/librechat/stt.yaml)

### 使用 FastAPI 部署

安装依赖后，在仓库根目录启动服务。首次启动时会按需下载 SenseVoiceSmall。
`auto` 优先使用 CUDA，无可用 GPU 时使用 CPU。也可以设为 `SENSEVOICE_DEVICE=cpu`。

```bash
export SENSEVOICE_DEVICE=auto
python -m uvicorn api:app --host 127.0.0.1 --port 50000
```

等待服务启动完成，在另一个终端进入仓库根目录，发送自带的六秒录音。

```bash
curl -fsS -F 'files=@runtime/llama.cpp/tests/sample.wav' http://127.0.0.1:50000/api/v1/asr
```

在返回的 JSON 中查看 `result[0].clean_text`。把 `@` 后的路径换成自己的录音，
也可以打开[本地 API 文档](http://127.0.0.1:50000/docs)在浏览器中选择文件。

### 用 Docker Compose 在 CPU 上启动

在仓库根目录执行下面两条命令。适用于 Linux x86-64，需安装支持 `--wait` 的 Docker Compose v2。
[CPU 镜像](./Dockerfile.cpu)从源码构建，无需 CUDA 或登录容器仓库。
首次启动会下载 SenseVoiceSmall 到持久卷，可能需要几分钟。

```bash
docker compose up --build --wait
curl -fsS -F 'files=@runtime/llama.cpp/tests/sample.wav' http://127.0.0.1:50000/api/v1/asr
```

用仓库样音测试时，`result[0].clean_text` 应包含“滨海新区”。
打开[本机接口页面](http://127.0.0.1:50000/docs)可以上传自己的录音。
服务端口仅绑定本机。运行 `docker compose down` 停止服务，保留已下载的模型。
新版 ModelScope 首次下载 `model.pt` 时最多使用四个连接。如果服务显示 `unhealthy`，用
`docker compose logs --tail 50 sensevoice` 查看进度。下载仍在继续时，等它完成后用
`docker compose ps` 检查服务。如果代理拒绝分段下载，在终端设置环境变量
`MODELSCOPE_DOWNLOAD_PARALLEL_WORKERS=1`，再执行上面的启动命令。

### 使用本地权重启动 CPU 服务

如果服务器无法访问 ModelScope，可以提前把完整、可信的
[SenseVoiceSmall 模型](https://www.modelscope.cn/models/iic/SenseVoiceSmall)
放到 `$HOME/models/SenseVoiceSmall` 目录。目录下应直接包含 `model.pt`、`config.yaml`、
`configuration.json`、`am.mvn` 和 `chn_jpn_yue_eng_ko_spectok.bpe.model`。先联网构建镜像，运行前请释放 50000 端口。

```bash
docker build -f Dockerfile.cpu -t sensevoice-cpu .
docker run --rm --pull=never -p 127.0.0.1:50000:50000 \
  --mount "type=bind,source=$HOME/models/SenseVoiceSmall,target=/weights,readonly" \
  -e SENSEVOICE_MODEL_DIR=/weights sensevoice-cpu
```

如果使用 Compose，可用以下命令替代上面的 `docker run`。目录以只读方式挂载，路径写错时不会创建空目录。

```bash
export SENSEVOICE_HOST_MODEL_DIR="$HOME/models/SenseVoiceSmall"
docker compose -f docker-compose.yaml -f docker-compose.local.yaml up --build --wait
```

使用 `docker compose -f docker-compose.yaml -f docker-compose.local.yaml down` 停止服务。

模型目录以只读方式挂载。启动后在另一个终端执行上面的 WAV 请求。
直接用 FastAPI 时，在启动 Uvicorn 前执行 `export SENSEVOICE_MODEL_DIR="$HOME/models/SenseVoiceSmall"`。
缺少文件时服务会停止启动并提示文件名。取消设置该变量即可恢复默认下载方式。

### 使用 NVIDIA GPU

先停止 CPU 服务，释放 50000 端口。安装 NVIDIA 容器运行时后，使用 CUDA 镜像。

```bash
docker build -t sensevoice .
docker run --rm --gpus all -p 127.0.0.1:50000:50000 -v sensevoice-models:/models sensevoice
```

以上两种方式都在本地构建。直接拉取 GitHub 容器包需要认证。

## 微调

初次尝试可以[用 ms-swift 训练并重新加载 LoRA](examples/ms_swift/README_zh.md)。下方的脚本用于自己的训练数据。

### 安装训练环境

```shell
python -m pip install -r requirements.txt
command -v sensevoice2jsonl funasr-train-ds torchrun
```

### 数据准备

数据格式需要包括如下几个字段：

```text
{"key": "example_zh", "text_language": "<|zh|>", "emo_target": "<|NEUTRAL|>", "event_target": "<|Speech|>", "with_or_wo_itn": "<|withitn|>", "target": "开放时间早上9点至下午5点。", "source": "example/zh.mp3", "target_len": 14, "source_len": 561}
{"key": "example_en", "text_language": "<|en|>", "emo_target": "<|NEUTRAL|>", "event_target": "<|Speech|>", "with_or_wo_itn": "<|withitn|>", "target": "The tribal chieftain called for the boy and presented him with 50 pieces of gold.", "source": "example/en.mp3", "target_len": 15, "source_len": 717}
```

详细可以参考：`data/train_example.jsonl`

<details><summary > 数据准备细节介绍 </summary>

- `key`: 数据唯一 ID
- `source`：音频文件的路径
- `source_len`：音频文件的 fbank 帧数
- `target`：音频文件标注文本
- `target_len`：音频文件标注文本长度
- `text_language`：音频文件的语种标签
- `emo_target`：音频文件的情感标签
- `event_target`：音频文件的事件标签
- `with_or_wo_itn`：标注文本中是否包含标点与逆文本正则化

可以用指令 `sensevoice2jsonl` 从 train_wav.scp、train_text.txt、train_text_language.txt、train_emo.txt 和 train_event.txt 生成，准备过程如下：

`train_text.txt`

左边为数据唯一 ID，需与 `train_wav.scp` 中的 `ID` 一一对应
右边为音频文件标注文本，格式如下：

```bash
BAC009S0764W0121 甚至出现交易几乎停滞的情况
BAC009S0916W0489 湖北一公司以员工名义贷款数十员工负债千万
asr_example_cn_en 所有只要处理 data 不管你是做 machine learning 做 deep learning 做 data analytics 做 data science 也好 scientist 也好通通都要都做的基本功啊那 again 先先对有一些 > 也许对
ID0012W0014 he tried to think how it could be
```

`train_wav.scp`

左边为数据唯一 ID，需与 `train_text.txt` 中的 `ID` 一一对应
右边为音频文件的路径，格式如下

```bash
BAC009S0764W0121 https://isv-data.oss-cn-hangzhou.aliyuncs.com/ics/MaaS/ASR/test_audio/BAC009S0764W0121.wav
BAC009S0916W0489 https://isv-data.oss-cn-hangzhou.aliyuncs.com/ics/MaaS/ASR/test_audio/BAC009S0916W0489.wav
asr_example_cn_en https://isv-data.oss-cn-hangzhou.aliyuncs.com/ics/MaaS/ASR/test_audio/asr_example_cn_en.wav
ID0012W0014 https://isv-data.oss-cn-hangzhou.aliyuncs.com/ics/MaaS/ASR/test_audio/asr_example_en.wav
```

`train_text_language.txt`

左边为数据唯一 ID，需与 `train_wav.scp` 中的 `ID` 一一对应
右边为音频文件的语种标签，支持 `<|zh|>`、`<|en|>`、`<|yue|>`、`<|ja|>` 和 `<|ko|>`，格式如下

```bash
BAC009S0764W0121 <|zh|>
BAC009S0916W0489 <|zh|>
asr_example_cn_en <|zh|>
ID0012W0014 <|en|>
```

`train_emo.txt`

左边为数据唯一 ID，需与 `train_wav.scp` 中的 `ID` 一一对应
右边为音频文件的情感标签，支持 `<|HAPPY|>`、`<|SAD|>`、`<|ANGRY|>`、`<|NEUTRAL|>`、`<|FEARFUL|>`、`<|DISGUSTED|>` 和 `<|SURPRISED|>`，格式如下

```bash
BAC009S0764W0121 <|NEUTRAL|>
BAC009S0916W0489 <|NEUTRAL|>
asr_example_cn_en <|NEUTRAL|>
ID0012W0014 <|NEUTRAL|>
```

`train_event.txt`

左边为数据唯一 ID，需与 `train_wav.scp` 中的 `ID` 一一对应
右边为音频文件的事件标签，支持 `<|BGM|>`、`<|Speech|>`、`<|Applause|>`、`<|Laughter|>`、`<|Cry|>`、`<|Sneeze|>`、`<|Breath|>` 和 `<|Cough|>`，格式如下

```bash
BAC009S0764W0121 <|Speech|>
BAC009S0916W0489 <|Speech|>
asr_example_cn_en <|Speech|>
ID0012W0014 <|Speech|>
```

在 SenseVoice 仓库根目录下，将上面五份列表放入 `data/`。另备独立验证集，把文件名前缀从 `train_` 换成 `val_`。请将示例网址替换为本地音频的绝对路径，同一数据集的各份列表按录音 ID 对齐。两种转换方式任选一种。备齐五份列表后运行以下命令。

```bash
(
  set -e
  for split in train val; do
    sensevoice2jsonl \
      ++scp_file_list="[data/${split}_wav.scp,data/${split}_text.txt,data/${split}_text_language.txt,data/${split}_emo.txt,data/${split}_event.txt]" \
      ++data_type_list="[source,target,text_language,emo_target,event_target]" \
      ++jsonl_file_out="data/${split}.jsonl"
  done
)
```

如果只有音频和转写文本两份列表，可以用 SenseVoice 预测语种、情感和事件标签。训练前请核对预测结果。

```bash
(
  set -e
  for split in train val; do
    sensevoice2jsonl \
      ++scp_file_list="[data/${split}_wav.scp,data/${split}_text.txt]" \
      ++data_type_list="[source,target]" \
      ++model_dir=iic/SenseVoiceSmall \
      ++jsonl_file_out="data/${split}.jsonl"
  done
)
```

</details>

### 启动训练

准备好自己的训练和验证清单后，在仓库根目录执行。`data/*_example.jsonl` 中的音频路径供 LoRA 示例使用，相对于 SenseVoiceSmall 模型目录解析。下方命令保留已分配的 GPU，未指定时默认使用 GPU 0。

```bash
CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES-0}" TRAIN_DATA="$PWD/data/train.jsonl" VAL_DATA="$PWD/data/val.jsonl" bash finetune.sh
```

使用其他清单时，请修改 `TRAIN_DATA` 和 `VAL_DATA`。双卡可设为 `CUDA_VISIBLE_DEVICES=0,1`。脚本会查找 `funasr-train-ds`。如需指定训练入口，请把 `TRAIN_TOOL` 设为 `funasr/bin/train_ds.py` 的绝对路径。

## WebUI

```shell
python webui.py
```

打开终端显示的本地网址，选择 `en` 示例，点击 **Start** 即可转写。页面会列出 SenseVoiceSmall 模型目录中已有的示例（`zh`、`yue`、`en`、`ja`、`ko`）。如果没有示例，可上传录音或使用麦克风。

<div align="center"><img src="image/webui.png" width="700"/> </div>

## 优秀三方工作

- Triton（GPU）部署最佳实践，triton + tensorrt，fp32 测试，V100 GPU 上加速比 526，fp16 支持中，[repo](https://github.com/modelscope/FunASR/blob/main/runtime/triton_gpu/README.md)
- sherpa-onnx 部署最佳实践，支持在 10 种编程语言里面使用 SenseVoice, 即 C++, C, Python, C#, Go, Swift, Kotlin, Java, JavaScript, Dart. 支持在 iOS, Android, Raspberry Pi 等平台使用 SenseVoice，[repo](https://k2-fsa.github.io/sherpa/onnx/sense-voice/index.html)
- [Orca](https://github.com/stablyai/orca) 支持在 macOS、Linux 和 Windows 上本地听写。请在应用内先下载 SenseVoice 模型，再离线使用。[v1.4.316](https://github.com/stablyai/orca/releases/tag/v1.4.316) 通过 `transcribe-cpp` 加载 GGUF 模型，采用非流式识别。[v1.4.206 稳定版](https://github.com/stablyai/orca/releases/tag/v1.4.206) 使用[早期的 sherpa-onnx 实现](https://github.com/stablyai/orca/pull/7436)，可自动识别普通话、粤语、英语、日语和韩语。
- [SenseVoice.cpp](https://github.com/lovemefan/SenseVoice.cpp) 基于GGML，在纯C/C++中推断SenseVoice，支持3位、4位、5位、8位量化等，无需第三方依赖。
- [流式SenseVoice](https://github.com/pengzhendong/streaming-sensevoice)，通过分块（chunk）的方式进行推理，为了实现伪流式处理，采用了截断注意力机制（truncated attention），牺牲了部分精度。此外，该技术还支持CTC前缀束搜索（CTC prefix beam search）以及热词增强功能。
- [OmniSenseVoice](https://github.com/lifeiteng/OmniSenseVoice) 轻量化推理库，支持batch推理。
- [SenseVoice Hotword](https://www.modelscope.cn/models/dengcunqin/SenseVoiceSmall_hotword)，神经网络热词增强，[WeNet 中开源基于 CPPN 的神经网络热词增强](https://mp.weixin.qq.com/s/1QkIvh8j7rrUjRyWOgAvdA)。

## 许可证

- 本仓库源码采用 [MIT License](./LICENSE)。
- **SenseVoiceSmall 权重允许商用**，适用 [FunASR 模型开源协议 v1.1](https://github.com/modelscope/FunASR/blob/414a50e35713c11d500c0dfe38741a028a8dfab3/MODEL_LICENSE)。可用于付费应用或在线服务，可分发原始或转换后的权重，也可将微调权重保留为私有。请注明出处和作者信息，并保留 SenseVoiceSmall 模型名称。
- 第 3 条的含义、应用分发、第三方转换和署名示例详见 [SenseVoiceSmall 模型许可与商用说明](./MODEL_LICENSE.md)。其他模型请查阅相应模型卡。

# 联系我们

如果您在使用中遇到问题，可以直接在 github 页面提 Issues。欢迎语音兴趣爱好者扫描以下的钉钉群二维码加入社区群，进行交流和讨论。

|                          FunASR                          |
|:--------------------------------------------------------:|
| <img src="image/dingding_funasr.png" width="250"/></div> |
