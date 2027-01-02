([简体中文](./README_zh.md)|English|[日本語](./README_ja.md)|[Türkçe](./README_tr.md))


# Introduction

SenseVoiceSmall transcribes Mandarin, Cantonese, English, Japanese and Korean. It can also predict the language, emotion and sound events in a recording.

**Try the public recordings**

- [Can you hear the place name?](https://www.funasr.com/en/blog/speech-30-days/day-01.html) Listen to six seconds of Mandarin, then [run the same clip in Colab](https://colab.research.google.com/github/QwenAudio/SenseVoice/blob/main/examples/first_transcript.ipynb) on CPU to compare the text and download a TXT file.
- [Label two speakers in one recording](https://huggingface.co/spaces/FunAudioLLM/SenseVoice?demo=speakers) · Select **Label speakers on CPU**. Do both readings of *I did go* get the same ID? Edit the labels and download the SRT. The Space processes uploads on its server.
- **[Same words, different tone](https://huggingface.co/spaces/FunAudioLLM/SenseVoice?demo=emotion)** · Listen to two readings of the same sentence. Which sounds happier? Select **Compare both on CPU** to see the transcripts and predicted emotion tags side by side. No upload or installation needed.
- [Edit saved captions on a 9-second video](https://www.funasr.com/tools/sensevoice/?demo=video) · [Edit a stereo transcript with left and right labels](https://www.funasr.com/tools/sensevoice/?demo=stereo) · No model download. Pause at 4 seconds and choose **Edit text**. Place the cursor between 个 and 篇 in the second caption, select **Split here**, then **Apply edits**. Save as SRT or WebVTT.

**Use your own files locally**

- [Review an existing SRT or WebVTT](https://www.funasr.com/tools/sensevoice/?demo=edit) · Drop in your subtitles and optionally the video. Replay, correct or split a line without uploading files, downloading a model or transcribing again.
- **Transcribe audio or video locally in your browser** (up to 5 minutes and 32 MB). Edit the text and save TXT, SRT or WebVTT. [Formats and self-hosting](./web/README.md).
  - **[Open the web app](https://www.funasr.com/tools/sensevoice/)** · [Hugging Face mirror](https://funaudiollm-sensevoice-web.static.hf.space/) · Try the sample or drop a file. The first transcription downloads about 256 MB.
  - **[Download the offline ZIP](https://www.funasr.com/downloads/sensevoice/1a8d6c268544/SenseVoice-Offline.zip)** (about 245 MB) · Extract everything and open `index.html`. [Offline guide](./web/portable/README.md).
- **[Create SRT subtitles offline on Windows 10/11 x64](https://www.funasr.com/en/deploy/llama-cpp.html#windows-subtitles)** · Verify the ZIP, extract it and open `FunASR.exe`. Drop in a WAV, MP3 or FLAC. The app includes SenseVoiceSmall and runs on CPU without Python.
- **Try six seconds of speech on your CPU.** On Linux or Apple silicon, [download the CLI](https://github.com/modelscope/FunASR/releases/tag/runtime-llamacpp-v0.2.6) and [transcribe the sample](https://www.funasr.com/en/llama-cpp.html#sensevoice-cpu). The Q8 model, voice activity detector and WAV total about 256 MB. Add `--srt` for subtitles. For a microphone, [build the live caption server](./runtime/llama.cpp/sensevoice-server/README.md#try-live-captions-on-cpu).
- [Transcribe a WAV on CPU with Python](#python-cpu) from any folder. No repository clone required.
- [Transcribe long meetings with Node.js](examples/node/README.md) on CPU. Review each interval as JSON Lines.
- [Dictate into a desktop app with Handy](https://github.com/modelscope/FunASR/blob/main/docs/community_projects.md#handy) · Select **SenseVoice Small** (about 241 MiB) for Mandarin, Cantonese, English, Japanese or Korean.

[Train a small LoRA on CPU in Colab](https://colab.research.google.com/github/QwenAudio/SenseVoice/blob/main/examples/ms_swift/quickstart.ipynb) or [run locally](examples/ms_swift/README.md). Four public clips take you from training to reloading the adapter.

<div align="center">  
<img src="image/sensevoice2.png">
</div>

[//]: # (<div align="center"><img src="image/sensevoice.png" width="700"/> </div>)

<div align="center">  
<h4>
<a href="https://www.funasr.com/en/"> Homepage </a>
｜<a href="#updates"> What's New </a>
｜<a href="#Benchmarks"> Benchmarks </a>
｜<a href="#Install"> Install </a>
｜<a href="#Usage"> Usage </a>
｜<a href="#Community"> Community </a>
</h4>

Model Zoo:
[modelscope](https://www.modelscope.cn/models/iic/SenseVoiceSmall), [huggingface](https://huggingface.co/FunAudioLLM/SenseVoiceSmall), [paper](https://arxiv.org/abs/2407.04051)

Online Demo:
[modelscope demo](https://www.modelscope.cn/studios/iic/SenseVoice), [huggingface space](https://huggingface.co/spaces/FunAudioLLM/SenseVoice)


</div>

> **SenseVoiceSmall** supports ASR and language ID for Mandarin, Cantonese, English, Japanese, and Korean, together with emotion and audio-event tags. It does not assign speaker IDs on its own.

- **Who spoke when?** [Run SenseVoiceSmall with FSMN-VAD and CAM++ on CPU](./README.md#speaker-diarization) or [save an interview as SRT with FunASR](https://www.funasr.com/en/docs/command-line.html#speakers-and-hotwords).
- **Do two clips have the same speaker?** [Try the two public clips in Jev-Tiny](https://huggingface.co/spaces/FunAudioLLM/qwen-audio-jev?demo=tiny-speakers) under **Same speaker?**, then select **Decide with Tiny**. The [Qwen-Audio-Jev example](https://github.com/QwenAudio/Qwen-Audio-Jev/blob/main/examples/noul.json) estimates the probability of a match. It cannot establish someone’s identity.


<a name="Highligts"></a>
# Highlights 🎯
**SenseVoice** focuses on high-accuracy multilingual speech recognition, speech emotion recognition, and audio event detection.
- **Research scope vs released checkpoint:** The broader SenseVoice work reports training on more than 400,000 hours and support for more than 50 languages. The released SenseVoiceSmall checkpoint linked above supports Mandarin, Cantonese, English, Japanese, and Korean; the benchmark comparisons below are task- and language-specific.
- **Rich transcribe:** 
  - Possess excellent emotion recognition capabilities, achieving and surpassing the effectiveness of the current best emotion recognition models on test data.
  - Offer sound event detection capabilities, supporting the detection of various common human-computer interaction events such as bgm, applause, laughter, crying, coughing, and sneezing.
- **Efficient Inference:** SenseVoiceSmall uses a non-autoregressive end-to-end framework for low-latency inference; see the benchmark setup and comparison below.
- **Convenient Finetuning:** Provide convenient finetuning scripts and strategies, allowing users to easily address long-tail sample issues according to their business scenarios.
- **Service Deployment:** Offer service deployment pipeline,  supporting multi-concurrent requests, with client-side languages including Python, C++, HTML, Java, and C#, among others.

<a name="updates"></a>
<a name="What's News"></a>
# What's New 🔥
- **Current deployment path:** install [FunASR](https://pypi.org/project/funasr/) for SenseVoice Python, OpenAI-compatible service, and container workflows. [Release notes](https://github.com/modelscope/FunASR/releases/latest) · [SenseVoice releases](https://github.com/QwenAudio/SenseVoice/releases)
- **Long audio without VAD:** `long_audio_no_vad.py` uses bounded overlapping windows and preserves raw chunk outputs, so hour-scale recordings do not require one unbounded GPU allocation. [Run it ->](./long_audio_no_vad.py)
- **Integrated diarization alternative:** the wider FunASR ecosystem supports OpenMOSS/MOSS-Transcribe-Diarize for offline transcription, timestamps, and anonymous speaker labels without composing external VAD and speaker models. [Deployment guide ->](https://www.funasr.com/en/deploy/moss-transcribe-diarize.html)

> See [Releases](https://github.com/QwenAudio/SenseVoice/releases) for the complete version history.

<a name="Benchmarks"></a>
# Benchmarks 📝

## Multilingual Speech Recognition
We compared the performance of multilingual speech recognition between SenseVoice and Whisper on open-source benchmark datasets, including AISHELL-1, AISHELL-2, Wenetspeech, LibriSpeech, and Common Voice. In terms of Chinese and Cantonese recognition, the SenseVoice-Small model has advantages.

<div align="center">  
<img src="image/asr_results1.png" width="400" /><img src="image/asr_results2.png" width="400" />
</div>

## Speech Emotion Recognition

Due to the current lack of widely-used benchmarks and methods for speech emotion recognition, we conducted evaluations across various metrics on multiple test sets and performed a comprehensive comparison with numerous results from recent benchmarks. The selected test sets encompass data in both Chinese and English, and include multiple styles such as performances, films, and natural conversations. Without finetuning on the target data, SenseVoice was able to achieve and exceed the performance of the current best speech emotion recognition models.

For a reproducible zero-shot CASIA or RAVDESS rerun, use the [SER evaluation contract](./benchmarks/ser/README.md). It reads the raw SenseVoice emotion tag and reports both UA and WA instead of deriving labels from formatted transcription text.

<div align="center">  
<img src="image/ser_table.png" width="1000" />
</div>

Furthermore, we compared multiple open-source speech emotion recognition models on the test sets, and the results indicate that the SenseVoice-Large model achieved the best performance on nearly all datasets, while the SenseVoice-Small model also surpassed other open-source models on the majority of the datasets.

<div align="center">  
<img src="image/ser_figure.png" width="500" />
</div>

## Audio Event Detection

Although trained exclusively on speech data, SenseVoice can still function as a standalone event detection model. We compared its performance on the environmental sound classification ESC-50 dataset against the widely used industry models BEATS and PANN. The SenseVoice model achieved commendable results on these tasks. However, due to limitations in training data and methodology, its event classification performance has some gaps compared to specialized AED models.

<div align="center">  
<img src="image/aed_figure.png" width="500" />
</div>

## Computational  Efficiency

In the benchmark setup shown below, SenseVoiceSmall uses a non-autoregressive end-to-end architecture and, at a similar parameter count, runs more than 5 times faster than Whisper-Small and 15 times faster than Whisper-Large.

<div align="center">  
<img src="image/inference.png" width="1000" />
</div>


<a name="python-cpu"></a>
# Transcribe a short WAV with Python on CPU

Use a fresh Python environment or skip the first command if you already have compatible PyTorch and torchaudio packages.

```shell
python -m pip install torch torchaudio
python -m pip install funasr
```

```python
from funasr import AutoModel
from funasr.utils.postprocess_utils import rich_transcription_postprocess

model = AutoModel(model="iic/SenseVoiceSmall", device="cpu", disable_update=True)
audio = "https://isv-data.oss-cn-hangzhou.aliyuncs.com/ics/MaaS/ASR/test_audio/asr_example_en.wav"
result = model.generate(input=audio, language="auto", use_itn=True)
print(rich_transcription_postprocess(result[0]["text"]))
```

On the first run, FunASR downloads SenseVoiceSmall from ModelScope. For the two-second sample, look for `He tried to think how it could be.` To use your own short WAV, set `audio` to its local path. For longer recordings, see [segmentation with FSMN-VAD](#Usage).

**[Day 1 exercise](./examples/first_transcript.ipynb) on your computer.** Save the WAV from the lesson as `day-01.wav` in your working directory and set `audio = "day-01.wav"` in the example above. Look for `滨海新区` (Binhai New Area).

<a name="Install"></a>
# Requirements

The following examples use the source files in this repository. Run this command from the repository root.

```shell
python -m pip install -r requirements.txt
```

This command keeps compatible packages. If the WebUI joins English or Korean words across pauses, upgrade FunASR with `python -m pip install -U funasr` and restart the WebUI.

<a name="Usage"></a>
# Usage

## Inference

Supports common audio formats. Long recordings must be segmented before they are
sent to the encoder; the example below uses FSMN-VAD for that segmentation.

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
    merge_vad=True,  #
    merge_length_s=15,
)
text = rich_transcription_postprocess(res[0]["text"])
print(text)
```

<details><summary>Parameter Description (Click to Expand)</summary>

- `model_dir`: The name of the model, or the path to the model on the local disk.
- `trust_remote_code`:
  - When `True`, it means that the model's code implementation is loaded from `remote_code`, which specifies the exact location of the `model` code (for example, `model.py` in the current directory). It supports absolute paths, relative paths, and network URLs.
  - When `False`, it indicates that the model's code implementation is the integrated version within [FunASR](https://github.com/modelscope/FunASR). At this time, modifications made to `model.py` in the current directory will not be effective, as the version loaded is the internal one from FunASR. For the model code, [click here to view](https://github.com/modelscope/FunASR/tree/main/funasr/models/sense_voice).
- `vad_model`: This indicates the activation of VAD (Voice Activity Detection). The purpose of VAD is to split long audio into shorter clips. In this case, the inference time includes both VAD and SenseVoice total consumption, and represents the end-to-end latency. If you wish to test the SenseVoice model's inference time separately, the VAD model can be disabled.
- `vad_kwargs`: Specifies the configurations for the VAD model. `max_single_segment_time`: denotes the maximum duration for audio segmentation by the `vad_model`, with the unit being milliseconds (ms).
- `use_itn`: Whether the output result includes punctuation and inverse text normalization.
- `batch_size_s`: Indicates the use of dynamic batching, where the total duration of audio in the batch is measured in seconds (s).
- `merge_vad`: Whether to merge short audio fragments segmented by the VAD model, with the merged length being `merge_length_s`, in seconds (s).
- `ban_emo_unk`: Whether to ban the output of the `emo_unk` token.
</details>

### Long audio without VAD

Passing an hour-long waveform to one `model.generate` call can make encoder
memory grow far beyond the audio file size. When VAD is not acceptable, use the
bounded-memory reference script instead. It decodes through ffmpeg, runs
SenseVoice on fixed 30-second windows with 2 seconds of overlap, and does not
configure a VAD model:

```bash
python long_audio_no_vad.py meeting.mp3 \
  --output meeting.txt \
  --window-seconds 30 \
  --overlap-seconds 2
```

Use `--chunks-output` to choose a different JSONL file. Both output options take filenames. Keep the input audio, transcript and chunk records at three distinct paths.

To recheck a passage from 10:00 up to 10:45, select a range directly in the
recording. This runs inference only on the selected audio and keeps the
original recording times in `passage.chunks.jsonl`.

```bash
python long_audio_no_vad.py meeting.mp3 --device cpu \
  --start-ms 600000 --end-ms 645000 --output passage.txt
```

Both bounds are in milliseconds. The start is inclusive and defaults to zero.
Omit the exclusive end to continue through the rest of the recording. FFmpeg
decodes from the beginning and trims after conversion to mono 16 kHz audio,
so a late start still incurs decoding time.

If FFmpeg reports a decoding error or returns no audio frames, the script leaves both outputs untouched.
The script skips inference only for windows whose decoded samples are all zero.
Their JSONL records keep the original offsets with empty `raw_text` and `text` fields.

The merged transcript removes only exact text repeated across adjacent window
boundaries. `meeting.chunks.jsonl` retains every raw model response and window
offset, so nonmatching output is never silently discarded; pass `--no-dedupe`
to disable even exact-overlap removal. Window offsets describe input boundaries,
not word timestamps. This path avoids whole-recording encoder OOM, but fixed
boundaries can still change recognition around a cut. The VAD pipeline above
remains the recommended default when content-based segmentation is acceptable.

### Speaker Diarization

For a two-person recording, save the file as `interview.wav` and run the following after installing FunASR and CPU PyTorch. The first run downloads three models. FSMN-VAD finds speech, SenseVoiceSmall transcribes it and CAM++ supplies speaker embeddings for clustering. The audio stays on your computer.

```python
from funasr import AutoModel
from funasr.utils.postprocess_utils import rich_transcription_postprocess

model = AutoModel(
    model="iic/SenseVoiceSmall",
    vad_model="fsmn-vad",
    vad_kwargs={"max_single_segment_time": 30000, "max_end_silence_time": 350},
    spk_model="cam++",
    spk_mode="vad_segment",
    device="cpu",
    disable_update=True,
)
result = model.generate(
    input="interview.wav",
    cache={},
    language="auto",
    use_itn=True,
    merge_vad=False,
    preset_spk_num=2,
)
turns = result[0].get("sentence_info", []) if result else []
for turn in turns:
    text = rich_transcription_postprocess(turn["text"])
    print(f"{turn['start'] / 1000:.2f}s  Speaker {turn['spk']}  {text}")
```

Keep `merge_vad=False` so that two people separated by a short pause can receive different labels. This example uses 350 ms of silence to end a speech segment. If the number of speakers is unknown, omit `preset_spk_num`. A wrong count may split one voice into several IDs. IDs apply only within the recording. Check short or overlapping turns by ear.

<details>
<summary>Use punctuation and word timing with the repository's model.py</summary>

To group words by punctuation, run this second example from an up-to-date, trusted SenseVoice checkout. It loads the local `model.py` and the additional CT-Transformer punctuation model. Upgrading the FunASR package alone leaves the checkout unchanged.

```python
from funasr import AutoModel
from funasr.utils.postprocess_utils import rich_transcription_postprocess

model = AutoModel(
    model="iic/SenseVoiceSmall",
    trust_remote_code=True,
    remote_code="./model.py",
    vad_model="fsmn-vad",
    vad_kwargs={"max_single_segment_time": 30000, "max_end_silence_time": 350},
    spk_model="cam++",
    punc_model="ct-punc",
    spk_mode="punc_segment",
    device="cpu",
    disable_update=True,
)
result = model.generate(
    input="interview.wav",
    cache={},
    language="auto",
    use_itn=True,
    merge_vad=False,
    output_timestamp=True,
    preset_spk_num=2,
)
turns = result[0].get("sentence_info", []) if result else []
for turn in turns:
    text = rich_transcription_postprocess(turn["text"])
    print(f"{turn['start'] / 1000:.2f}s  Speaker {turn['spk']}  {text}")
```

With `output_timestamp=True`, `timestamp` contains `[start_ms, end_ms]` pairs
aligned one-to-one with `words`. Older copies of this repository returned
`[token, start_seconds, end_seconds]` triples, which are incompatible with
FunASR's VAD timestamp aggregation. Direct callers must now read the token or
word from `words`, not from `timestamp[i][0]`. See [demo2.py](./demo2.py).

</details>

### Batch transcription of short clips

For transcription alone, you can omit VAD when every recording is shorter than 30 seconds. Set `batch_size` to fit your device.
```python
model = AutoModel(model=model_dir, trust_remote_code=True, device="cuda:0")

res = model.generate(
    input=f"{model.model_path}/example/en.mp3",
    cache={},
    language="zh", # "zh", "en", "yue", "ja", "ko", "nospeech"
    use_itn=False,
    batch_size=64, 
)
```

For more usage, please refer to [docs](https://github.com/modelscope/FunASR/blob/main/docs/tutorial/README.md)

### Inference directly

Supports input of audio in any format, with an input duration limit of 30 seconds or less.

```python
from model import SenseVoiceSmall
from funasr.utils.postprocess_utils import rich_transcription_postprocess

model_dir = "iic/SenseVoiceSmall"
m, kwargs = SenseVoiceSmall.from_pretrained(model=model_dir, device="cuda:0")
m.eval()

res = m.inference(
    data_in=f"{kwargs['model_path']}/example/en.mp3",
    language="auto", # "zh", "en", "yue", "ja", "ko", "nospeech"
    use_itn=False,
    ban_emo_unk=False,
    **kwargs,
)

text = rich_transcription_postprocess(res[0][0]["text"])
print(text)
```

### Export and Test
<details><summary>ONNX and LibTorch on CPU</summary>

From the repository root, choose one demo. Both transcribe the same English recording and
download the required files on first use.

#### ONNX

For a new ONNX environment, use Python 3.12. The optional `onnx-asr` example requires Python 3.11 or later.

```bash
python -m pip install "funasr-onnx>=0.4.12" "modelscope>=1.38.1"
python demo_onnx.py
```

[demo_onnx.py](./demo_onnx.py) loads the 241 MB quantized graph from
[`iic/SenseVoiceSmall-onnx`](https://modelscope.cn/models/iic/SenseVoiceSmall-onnx) with
`quantize=True`. It fetches only the tokenizer and sample from `iic/SenseVoiceSmall`.
You can skip PyTorch and local export.

To transcribe longer recordings with [onnx-asr](https://github.com/istupakov/onnx-asr),
use [the adapter in this repository](./demo_onnx_asr.py). Try the English clip first.

```bash
python -m pip install "funasr-onnx>=0.4.12" "modelscope>=1.38.1" "onnx-asr[hub]>=0.13.0"
python demo_onnx_asr.py --vad
```

For your own recording, run `python demo_onnx_asr.py recording.wav --vad`. The first use of
`--vad` downloads [Silero VAD](https://huggingface.co/istupakov/silero-vad-onnx) (2.2 MB).
Each line shows the segment start and end in seconds, then the transcript. Omit `--vad` for a
single clip of up to 30 seconds. For offline use, pass a local recording, `--model-dir DIR`
and optionally `--vad-dir DIR` containing `silero_vad.onnx`.

#### LibTorch

```bash
python -m pip install -r requirements.txt "funasr-torch>=0.1.7"
python demo_libtorch.py
```

[demo_libtorch.py](./demo_libtorch.py) downloads `iic/SenseVoiceSmall` and exports
`model.torchscript` on the first run. The model directory needs write access and about
940 MB of extra space for this file.

Check for `50 pieces of gold.` in the output. Both standalone runtimes use
`textnorm="withitn"` for number formatting and punctuation. Try `textnorm="woitn"`
to get `fifty pieces of gold` on this clip. The `use_itn` option belongs to the
`AutoModel.generate` examples above.

</details>

### Run on CPU / edge — llama.cpp / GGUF (no GPU, no Python)

[Transcribe the bundled WAV on CPU](./runtime/llama.cpp/README.md#your-first-transcript). The guide builds the C++ recognizer, uses one SenseVoiceSmall F16 GGUF file, and compares the transcript with the supplied reference. Python is used by the optional download tool, not by the recognizer.

The short example needs no voice activity detector. For longer recordings, see [when to add VAD](./runtime/llama.cpp/README.md#when-to-add-vad). For an application that sends audio over HTTP or WebSocket, use the [server guide](./runtime/llama.cpp/sensevoice-server/README.md).

[Releases](https://github.com/QwenAudio/SenseVoice/releases) · [GGUF weights](https://huggingface.co/FunAudioLLM/SenseVoiceSmall-GGUF) · [FunASR GGUF guide](https://www.funasr.com/llama-cpp.html) · [CPU benchmarks](./runtime/llama.cpp/BENCHMARKS.md)

## Service

[Dictate in LibreChat with SenseVoice](./examples/librechat/README.md) · [Copy the speech configuration](./examples/librechat/stt.yaml)

### Deployment with FastAPI

After installing the requirements, start the server from the repository root.
The first start downloads SenseVoiceSmall if needed. `auto` uses CUDA when
available and falls back to CPU. Set `SENSEVOICE_DEVICE=cpu` to force CPU.

```bash
export SENSEVOICE_DEVICE=auto
python -m uvicorn api:app --host 127.0.0.1 --port 50000
```

Wait for startup to finish. In a second terminal at the repository root,
send the included six-second recording.

```bash
curl -fsS -F 'files=@runtime/llama.cpp/tests/sample.wav' http://127.0.0.1:50000/api/v1/asr
```

Look for `result[0].clean_text` in the JSON response. Replace the path after
`@` to transcribe your own recording, or open [the local API docs](http://127.0.0.1:50000/docs)
to choose a file in your browser.

To locate words in a recording, request alignment with the multipart field
`output_timestamp=true`. You can repeat `-F 'files=@...'` to send a batch.

```bash
curl -fsS -F 'files=@runtime/llama.cpp/tests/sample.wav' -F 'output_timestamp=true' \
  http://127.0.0.1:50000/api/v1/asr
```

Pair `result[i].words[j]` with `result[i].timestamp[j]`. Each pair of numbers
is a start and end in milliseconds from the beginning of that file. An
English word can span several characters, so use the returned words for
highlighting. When alignment produces no words, both arrays are empty.
Omit the field to skip alignment and receive the usual text response.

## 🐳 Docker Support

### CPU with Docker Compose

From the repository root, use Docker Compose v2 with `--wait` support.
This builds [the CPU image](./Dockerfile.cpu) from source on Linux x86-64.
You only need Docker. The first start downloads SenseVoiceSmall into a
named volume and may take several minutes.

```bash
docker compose up --build --wait
curl -fsS -F 'files=@runtime/llama.cpp/tests/sample.wav' http://127.0.0.1:50000/api/v1/asr
```

Check that `result[0].clean_text` contains `滨海新区`. To try your own file,
open [the API docs](http://127.0.0.1:50000/docs). The port is bound to
localhost. Stop with `docker compose down` to keep the cached model.
The first download of `model.pt` uses up to four connections with recent ModelScope clients.
If the service reports `unhealthy`, check `docker compose logs --tail 50 sensevoice`.
While the download is progressing, let it finish and check `docker compose ps`.
If a proxy rejects range requests, set `MODELSCOPE_DOWNLOAD_PARALLEL_WORKERS=1` in your shell and run the same start command again.

### Start the CPU server with local weights

If the server cannot reach ModelScope, copy a complete, trusted
[SenseVoiceSmall snapshot](https://www.modelscope.cn/models/iic/SenseVoiceSmall)
to `$HOME/models/SenseVoiceSmall`. Place `model.pt`, `config.yaml`, `configuration.json`,
`am.mvn` and `chn_jpn_yue_eng_ko_spectok.bpe.model` directly in that directory. Build the image while
online. Stop any service using port 50000 before running it.

```bash
docker build -f Dockerfile.cpu -t sensevoice-cpu .
docker run --rm --pull=never -p 127.0.0.1:50000:50000 \
  --mount "type=bind,source=$HOME/models/SenseVoiceSmall,target=/weights,readonly" \
  -e SENSEVOICE_MODEL_DIR=/weights sensevoice-cpu
```

To use the same folder with Compose, run this **instead of** `docker run`.
The override mounts the snapshot read-only and fails if the folder is missing.

```bash
export SENSEVOICE_HOST_MODEL_DIR="$HOME/models/SenseVoiceSmall"
docker compose -f docker-compose.yaml -f docker-compose.local.yaml up --build --wait
```

Stop the service with `docker compose -f docker-compose.yaml -f docker-compose.local.yaml down`.

Send the same WAV request from another terminal. The mount is read-only.
For FastAPI outside Docker, set `export SENSEVOICE_MODEL_DIR="$HOME/models/SenseVoiceSmall"`
before starting Uvicorn. If the directory is incomplete, startup fails with the
missing filename. Unset the variable to use the default model download.

### NVIDIA GPU

Use the CUDA Dockerfile with the NVIDIA container runtime. Stop the CPU
service first to free port 50000.

```bash
docker build -t sensevoice .
docker run --rm --gpus all -p 127.0.0.1:50000:50000 -v sensevoice-models:/models sensevoice
```

Both paths build locally. The published GitHub container package requires authentication.

## Finetune

For a first run, [train and reload a LoRA with ms-swift](examples/ms_swift/README.md). The shell recipe below is for training on your own data.

### Requirements

```shell
python -m pip install -r requirements.txt
command -v sensevoice2jsonl funasr-train-ds torchrun
```

### Prepare training and validation data

Data examples

```text
{"key": "example_zh", "text_language": "<|zh|>", "emo_target": "<|NEUTRAL|>", "event_target": "<|Speech|>", "with_or_wo_itn": "<|withitn|>", "target": "开放时间早上9点至下午5点。", "source": "example/zh.mp3", "target_len": 14, "source_len": 561}
{"key": "example_en", "text_language": "<|en|>", "emo_target": "<|NEUTRAL|>", "event_target": "<|Speech|>", "with_or_wo_itn": "<|withitn|>", "target": "The tribal chieftain called for the boy and presented him with 50 pieces of gold.", "source": "example/en.mp3", "target_len": 15, "source_len": 717}
```

Full ref to `data/train_example.jsonl`

<details><summary>Data Prepare Details</summary>

Description：
- `key`: audio file unique ID
- `source`：path to the audio file
- `source_len`：number of fbank frames of the audio file
- `target`：transcription
- `target_len`：length of target
- `text_language`：language id of the audio file
- `emo_target`：emotion label of the audio file
- `event_target`：event label of the audio file
- `with_or_wo_itn`：whether includes punctuation and inverse text normalization


`train_text.txt`


```bash
BAC009S0764W0121 甚至出现交易几乎停滞的情况
BAC009S0916W0489 湖北一公司以员工名义贷款数十员工负债千万
asr_example_cn_en 所有只要处理 data 不管你是做 machine learning 做 deep learning 做 data analytics 做 data science 也好 scientist 也好通通都要都做的基本功啊那 again 先先对有一些>也许对
ID0012W0014 he tried to think how it could be
```

`train_wav.scp`



```bash
BAC009S0764W0121 https://isv-data.oss-cn-hangzhou.aliyuncs.com/ics/MaaS/ASR/test_audio/BAC009S0764W0121.wav
BAC009S0916W0489 https://isv-data.oss-cn-hangzhou.aliyuncs.com/ics/MaaS/ASR/test_audio/BAC009S0916W0489.wav
asr_example_cn_en https://isv-data.oss-cn-hangzhou.aliyuncs.com/ics/MaaS/ASR/test_audio/asr_example_cn_en.wav
ID0012W0014 https://isv-data.oss-cn-hangzhou.aliyuncs.com/ics/MaaS/ASR/test_audio/asr_example_en.wav
```

`train_text_language.txt`

The language ids include `<|zh|>`、`<|en|>`、`<|yue|>`、`<|ja|>` and `<|ko|>`.

```bash
BAC009S0764W0121 <|zh|>
BAC009S0916W0489 <|zh|>
asr_example_cn_en <|zh|>
ID0012W0014 <|en|>
```

`train_emo.txt`

The emotion labels include`<|HAPPY|>`、`<|SAD|>`、`<|ANGRY|>`、`<|NEUTRAL|>`、`<|FEARFUL|>`、`<|DISGUSTED|>` and `<|SURPRISED|>`.

```bash
BAC009S0764W0121 <|NEUTRAL|>
BAC009S0916W0489 <|NEUTRAL|>
asr_example_cn_en <|NEUTRAL|>
ID0012W0014 <|NEUTRAL|>
```

`train_event.txt`

The event labels include`<|BGM|>`、`<|Speech|>`、`<|Applause|>`、`<|Laughter|>`、`<|Cry|>`、`<|Sneeze|>`、`<|Breath|>` and `<|Cough|>`.

```bash
BAC009S0764W0121 <|Speech|>
BAC009S0916W0489 <|Speech|>
asr_example_cn_en <|Speech|>
ID0012W0014 <|Speech|>
```

From the SenseVoice repository root, put the five lists above in `data/`. Prepare a separate validation set with the same filenames starting with `val_` instead of `train_`. Replace the example URLs with absolute audio paths. Use matching IDs across the lists for each split. Choose one conversion method. Use this command if you have all five lists.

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

With only the audio and transcript lists, SenseVoice predicts language, emotion and event labels. Review these predictions before training.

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

### Start training

Run from the repository root with your own manifests. The paths in `data/*_example.jsonl` are relative to the SenseVoiceSmall model directory for the LoRA example. The command below preserves any assigned GPUs and defaults to GPU 0.

```bash
CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES-0}" TRAIN_DATA="$PWD/data/train.jsonl" VAL_DATA="$PWD/data/val.jsonl" bash finetune.sh
```

Use `TRAIN_DATA` and `VAL_DATA` for other manifest paths. To run on two GPUs, set `CUDA_VISIBLE_DEVICES=0,1`. The script looks for `funasr-train-ds`. To specify a trainer, set `TRAIN_TOOL` to the absolute path of `funasr/bin/train_ds.py`.

## WebUI

```shell
python webui.py
```

Open the local URL, choose the `en` example and click **Start** to transcribe it. The WebUI uses available clips from the SenseVoiceSmall model download (`zh`, `yue`, `en`, `ja`, `ko`). If your copy has no examples, upload a recording or use the microphone.

<div align="center"><img src="image/webui.png" width="700"/> </div>


## Remarkable Third-Party Work
- Triton (GPU) Deployment Best Practices: Using Triton + TensorRT, tested with FP32, achieving an acceleration ratio of 526 on V100 GPU. FP16 support is in progress. [Repository](https://github.com/modelscope/FunASR/blob/main/runtime/triton_gpu/README.md)
- Sherpa-onnx Deployment Best Practices: Supports using SenseVoice in 10 programming languages: C++, C, Python, C#, Go, Swift, Kotlin, Java, JavaScript, and Dart. Also supports deploying SenseVoice on platforms like iOS, Android, and Raspberry Pi. [Repository](https://k2-fsa.github.io/sherpa/onnx/sense-voice/index.html)
- [Orca](https://github.com/stablyai/orca) supports local dictation on macOS, Linux and Windows. Download the SenseVoice model in Orca before working offline. [v1.4.316](https://github.com/stablyai/orca/releases/tag/v1.4.316) uses GGUF with `transcribe-cpp` for non-streaming recognition. The [original sherpa-onnx integration](https://github.com/stablyai/orca/pull/7436) in the [v1.4.206 stable release](https://github.com/stablyai/orca/releases/tag/v1.4.206) supports automatic detection of Mandarin, Cantonese, English, Japanese and Korean.
- [SenseVoice.cpp](https://github.com/lovemefan/SenseVoice.cpp). Inference of SenseVoice in pure C/C++ based on GGML, supporting 3-bit, 4-bit, 5-bit, 8-bit quantization, etc. with no third-party dependencies.
- [streaming-sensevoice](https://github.com/pengzhendong/streaming-sensevoice) processes inference in chunks. To achieve pseudo-streaming, it employs a truncated attention mechanism, sacrificing some accuracy. Additionally, this technology supports CTC prefix beam search and hot-word boosting features.
- [OmniSenseVoice](https://github.com/lifeiteng/OmniSenseVoice) is optimized for lightning-fast inference and batching process. 
- [SenseVoice Hotword](https://www.modelscope.cn/models/dengcunqin/SenseVoiceSmall_hotword)，Neural Network Hotword Enhancement，[Contextualized End-to-End Speech Recognition with Contextual Phrase Prediction Network](https://mp.weixin.qq.com/s/1QkIvh8j7rrUjRyWOgAvdA)。
<!-- qwen-audio-guide:start -->
## Qwen Audio Model Guide

<table>
<thead>
<tr>
<th align="left" scope="col" width="19%">Category</th>
<th align="left" scope="col" width="81%">Model repositories</th>
</tr>
</thead>
<tbody>
<tr>
<th align="left" scope="row">Speech to Text</th>
<td><a href="https://github.com/QwenAudio/Fun-ASR">Fun-ASR</a>（<a href="https://github.com/QwenAudio/Fun-ASR">Fun-ASR-Nano</a>、<a href="https://github.com/QwenAudio/Fun-ASR">Fun-ASR-MLT-Nano</a>） · <strong><a href="https://github.com/QwenAudio/SenseVoice">SenseVoice</a></strong></td>
</tr>
<tr>
<th align="left" scope="row">Text to Speech</th>
<td><a href="https://github.com/QwenAudio/CosyVoice">CosyVoice model</a>（<a href="https://github.com/QwenAudio/CosyVoice">Fun-CosyVoice 3.0</a>、<a href="https://github.com/QwenAudio/CosyVoice">CosyVoice 2.0</a>、<a href="https://github.com/QwenAudio/CosyVoice">CosyVoice 1.0</a>）</td>
</tr>
<tr>
<th align="left" scope="row">Voice conversation</th>
<td><a href="https://github.com/QwenAudio/Fun-Audio-Chat">Fun-Audio-Chat</a></td>
</tr>
<tr>
<th align="left" scope="row">Audio Decisions &amp; Creation</th>
<td><a href="https://github.com/QwenAudio/ThinkSound">ThinkSound</a> · <a href="https://github.com/QwenAudio/FunCineForge">FunCineForge</a> · <a href="https://github.com/QwenAudio/FunMusic">FunMusic</a> · <a href="https://github.com/QwenAudio/OmniAudio">OmniAudio</a></td>
</tr>
</tbody>
</table>

<p><strong>Related tools</strong> · <a href="https://github.com/modelscope/FunASR">FunASR</a> · <a href="https://github.com/modelscope/FunClip">FunClip</a></p>

> [!NOTE]
> **Official commercial API services** — Alongside the open-source models above, the team offers independently developed, closed-source flagship models. Choose an API for speech recognition, speech synthesis, or real-time conversation. <kbd>Paid API · Closed-Source</kbd>
> - **Commercial model series:** Speech recognition: [Qwen-Audio-3.1 ASR series](https://docs.qwencloud.com/developer-guides/speech/speech-to-text-models) · Speech synthesis: [Qwen-Audio-3.1 TTS series](https://docs.qwencloud.com/developer-guides/speech/tts-models) · Real-time conversation: [Qwen-Audio-3.1 Realtime series](https://docs.qwencloud.com/developer-guides/speech/s2s-models)
> - **Paid API & Commercial Apps:** See API pricing and docs on [QwenCloud](https://docs.qwencloud.com/developer-guides/getting-started/model-selection#speech) and [Alibaba Cloud Model Studio](https://www.alibabacloud.com/help/en/model-studio/models#speech); try commercial apps at [CosyVoice APP, PC, and Studio](https://cosyvoice.net/?lang=en) <kbd>Commercial App</kbd>.
<!-- qwen-audio-guide:end -->

## License

- Source code in this repository is licensed under the [MIT License](./LICENSE).
- **SenseVoiceSmall weights may be used commercially** under the [FunASR Model Open Source License Agreement v1.1](https://github.com/modelscope/FunASR/blob/414a50e35713c11d500c0dfe38741a028a8dfab3/MODEL_LICENSE). You may run paid apps or hosted services, distribute original or converted weights, and keep fine-tuned weights private. Credit the source and authors and retain the SenseVoiceSmall name.
- See the [SenseVoiceSmall model license and attribution example](./MODEL_LICENSE.md) for §3, app distribution and third-party conversions. Check the specific model card for other models.

<a name="Community"></a>
# Community
If you encounter problems in use, you can directly raise Issues on the github page.

You can also scan the following DingTalk group QR code to join the community group for communication and discussion.

|                          FunASR                          |
|:--------------------------------------------------------:|
| <img src="image/dingding_funasr.png" width="250"/></div> |

<a href="https://star-history.dera.page/#QwenAudio/SenseVoice&modelscope/FunASR&QwenAudio/Fun-ASR&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://star-history.dera.page/svg?repos=QwenAudio/SenseVoice,modelscope/FunASR,QwenAudio/Fun-ASR&type=Date&theme=dark" />
    <source media="(prefers-color-scheme: light)" srcset="https://star-history.dera.page/svg?repos=QwenAudio/SenseVoice,modelscope/FunASR,QwenAudio/Fun-ASR&type=Date" />
    <img alt="Star History Chart" src="https://star-history.dera.page/svg?repos=QwenAudio/SenseVoice,modelscope/FunASR,QwenAudio/Fun-ASR&type=Date" />
  </picture>
</a>
