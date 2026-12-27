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

**2. Get one model file.** If you already have the F16 GGUF, set `MODEL` to
its path and skip this block. Otherwise, with permission to install the CLI and
download that file from [the model repository](https://huggingface.co/FunAudioLLM/SenseVoiceSmall-GGUF):

```bash
python3 -m venv .venv-hf
.venv-hf/bin/python -m pip install "huggingface_hub[cli]==0.36.2"
.venv-hf/bin/hf download FunAudioLLM/SenseVoiceSmall-GGUF sensevoice-small-f16.gguf --local-dir ./models
MODEL=./models/sensevoice-small-f16.gguf
```

This selects one file by name. The separate `download-funasr-model.sh sensevoice`
helper requests all matching ASR GGUFs **and** the VAD weights; it is not needed
for this example. If the Hub request fails, fix the reported access, certificate
or file error before retrying; do not fall back to downloading the entire repo.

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

For custom checkpoints see the [SenseVoice exporter](export_sensevoice_gguf.py)
(`--wtype f32|f16|q8_0`, `--spm` for an explicit SentencePiece model) and
the [VAD exporter](export_vad_gguf.py). The SenseVoice exporter also accepts
`--model-spec` for an audio.cpp schema-v1 export. The SenseVoice frontend uses
raw log-mel features; do not apply the checkpoint's CMVN statistics to them.

See the [runtime design](DESIGN.md) for implementation details, the
[regression guide](tests/README.md) for test coverage, and the
[benchmark report](BENCHMARKS.md) for results on its listed hardware and audio.
