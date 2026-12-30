# SenseVoiceSmall on llama.cpp / GGUF

Transcribe the short Chinese recording included in this repository using a CPU
and a local file. You need two things: the C++ program that reads audio, and a
GGUF file containing the SenseVoiceSmall model. Building the program does not
download model weights. This example needs neither a GPU, a VAD model, a
microphone, nor a running transcription service.

## Your first transcript

Use a Linux shell with Git, CMake, a C/C++ toolchain with C++17 support, and
Python 3 with `venv` and pip for the download tool. Python is not needed to run
the built recognizer. Keep the following commands in the same directory.

**1. Build the recognizer.** From a fresh checkout:

```bash
git clone https://github.com/QwenAudio/SenseVoice.git
cd SenseVoice/runtime/llama.cpp
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --target llama-funasr-sensevoice --parallel 2
```

The first configure normally fetches the llama.cpp revision pinned in
[CMakeLists.txt](CMakeLists.txt). For an offline build, supply that revision's
local checkout via `-DFETCHCONTENT_SOURCE_DIR_LLAMA=/absolute/path/to/llama.cpp`
when configuring. You do not need to copy examples into a llama.cpp checkout.

**2. Get one model file.** [Download the F16 model (470 MB)](https://huggingface.co/FunAudioLLM/SenseVoiceSmall-GGUF/resolve/main/sensevoice-small-f16.gguf)
and save it as `models/sensevoice-small-f16.gguf` under `runtime/llama.cpp`.
If you already have the file, set `MODEL` to its path instead.

```bash
MODEL=./models/sensevoice-small-f16.gguf
```

<details>
<summary>Download from a terminal with the Hugging Face CLI</summary>

If `hf` is already on your PATH, run the download command directly. To
install it in a Python environment, run `python -m pip install -U huggingface_hub`.

```bash
hf download FunAudioLLM/SenseVoiceSmall-GGUF sensevoice-small-f16.gguf --local-dir ./models
```

This downloads only the F16 model. For long recordings, you can get the
same model **and** FSMN-VAD in one command instead:

```bash
bash download-funasr-model.sh sensevoice ./models f16
```

Use `q8` or `f32` for another precision and adjust `MODEL` accordingly.
Omitting the third argument or passing `all` downloads every precision plus VAD.

</details>

**3. Transcribe the supplied clip and check it.** With the local binary, GGUF,
and sample in place, this step does not use the network or upload the audio:

```bash
./build/bin/llama-funasr-sensevoice -m "$MODEL" -a tests/sample.wav > transcript.txt &&
  diff -u tests/golden/sensevoice.txt transcript.txt
```

`diff` is silent on success. Open `transcript.txt`; for this sample and the
reference F16 model, the [expected line](tests/golden/sensevoice.txt) is:

```text
我想问我在滨海新区有房。
```

For your own authorized short recording, replace `tests/sample.wav` with its
quoted path and omit the comparison with the sample's golden file. The CLI
writes text to stdout and diagnostics to stderr. Check the exit status before
using stdout. A `load gguf failed` error means the model could not be opened
as a GGUF; `read audio failed` refers to the audio input. If you get integer
IDs rather than words, check that you did not pass `--ids` and that your GGUF
contains the embedded vocabulary (`sv.vocab`).

## When to add VAD

Without `--vad`, the CLI decodes the entire file as one segment. For long
recordings, voice activity detection (VAD) finds speech regions before
recognition. It uses a **second** [FSMN-VAD GGUF](https://huggingface.co/FunAudioLLM/fsmn-vad-GGUF).
With that file already available, pass its local path after `--vad`; the CLI
concatenates the segment transcripts. For an HTTP or realtime application,
see the [server guide](sensevoice-server/README.md) instead.

## How text is produced

The audio frontend decodes to 16 kHz mono, computes 80-bin log-mel features,
and stacks frames into 560-dimensional inputs. The SAN-M encoder processes the
features and four query embeddings for language, event, emotion and text
normalization. The CTC head selects token IDs; the decoder collapses adjacent
repeats and drops blanks. With the vocabulary embedded in the GGUF, **the C++
CLI itself** turns those IDs into text. Use `--keep-tags` for the model's
metadata tags or `--ids` for raw CTC IDs.

To convert the original checkpoint, run
`python convert-funasr-to-gguf.py sensevoice --wtype f16 --outdir ./models`
with PyTorch, NumPy, gguf, sentencepiece and huggingface_hub installed.
This checkout includes the SenseVoice and FSMN-VAD exporters. Use the
[full FunASR runtime](https://github.com/modelscope/FunASR/tree/main/runtime/llama.cpp)
for Paraformer and Fun-ASR-Nano.

For custom checkpoints see the [SenseVoice exporter](export_sensevoice_gguf.py)
(`--wtype f32|f16|q8_0`, `--spm` for an explicit SentencePiece model) and
the [VAD exporter](export_vad_gguf.py). The SenseVoice exporter also accepts
`--model-spec` for an audio.cpp schema-v1 export. The SenseVoice frontend uses
raw log-mel features; do not apply the checkpoint's CMVN statistics to them.

See the [runtime design](DESIGN.md) for implementation details, the
[regression guide](tests/README.md) for test coverage, and the
[benchmark report](BENCHMARKS.md) for results on its listed hardware and audio.
