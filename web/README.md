# SenseVoice in the browser

[Open SenseVoice Web](https://funaudiollm-sensevoice-web.static.hf.space/) · [中文版](https://funaudiollm-sensevoice-web.static.hf.space/?lang=zh) · [Space](https://huggingface.co/spaces/FunAudioLLM/SenseVoice-Web)

## Try subtitles without downloading a model

[Open the 9-second video](https://funaudiollm-sensevoice-web.static.hf.space/?demo=video) · [试改样片字幕](https://funaudiollm-sensevoice-web.static.hf.space/?demo=video&lang=zh)

Play the clip, select **Edit text**, change a line and choose **Apply edits**. Save **SRT** and **Download video** to get a matching pair for [cutting by caption in FunClip](https://github.com/modelscope/FunClip/blob/main/docs/chapters/README.md#cut-by-srt). The preview shows saved results. Select **Run model on video** to transcribe it again on your device. Save your edits first.

## Transcribe a recording

1. Select **Transcribe sample**. The Mandarin recording should read “我想问我在滨海新区有房。” Click a time to play that line again.
2. Drop your own recording or video onto the page and select **Transcribe**.
3. Choose **Edit text**, correct a line, then select **Apply edits**. The transcript and video captions update together. The times stay the same.
4. Save **TXT** for your notes, **SRT** for a video editor or **VTT** for a web player. The subtitles are separate files. The original video stays unchanged. Save your changes before switching clips or reloading.

Use clips from 0.25 seconds to 5 minutes, up to 32 MB. WAV and MP3 are good starting points. M4A, MP4 and WebM depend on your browser's codecs. If a video fails, check that it has audio, try another browser or use a WAV or MP3 of its soundtrack. The model recognizes Mandarin, Cantonese, English, Japanese and Korean. If auto-detection struggles with a short clip, pick its language and try again.

## What runs on your device

- The first transcription downloads about 256 MB of public files. A recent desktop browser with WebAssembly SIMD and enough free memory is recommended. No GPU or account is required.
- The app reads the selected file in memory. It sends no audio, filenames or transcripts to a server. The host and its CDN serve public assets. The app checks the SHA-256 digest of the model and caches it when browser storage allows.
- Keep this tab open after the first successful transcription to process more files offline. Reloading can require a connection. To remove the cached model, clear site data in your browser.
- A worker runs the [quantized model](https://modelscope.cn/models/iic/SenseVoiceSmall-onnx) with ONNX Runtime Web on one CPU thread. Web Audio resamples the recording to 16 kHz mono. Longer clips are split near lower-energy regions into windows up to 25 seconds.
- Subtitle times are estimates based on CTC frames spaced 60 ms apart. Review cue boundaries, especially around pauses and split points. Emotion and event labels are predictions. This demo does not assign speaker IDs.

## Run a local copy

From the repository root, use Python 3.10 or newer. The preparation script uses the standard library and verifies the downloaded model, runtime archive and notices. Generated files stay in `web/assets/` and are excluded from Git.

```sh
python3 web/prepare.py
python3 -m http.server 8080 --bind 127.0.0.1 --directory web
```

Open [http://127.0.0.1:8080/](http://127.0.0.1:8080/). For the saved preview alone you can skip preparation and open [the sample](http://127.0.0.1:8080/?demo=video). Append `?lang=zh` to open the Chinese interface. For a network deployment, serve the static files over **HTTPS** so the worker can verify the model with Web Crypto. Serve `.mjs` as JavaScript and `.wasm` as `application/wasm`. Opening the file directly or using plain HTTP on a LAN address will fail.

For a host with no network access, prepare the assets on a connected machine and copy `index.html`, `style.css`, the top-level `.mjs` files, `example/` and `assets/` together. Include the [MIT license](../LICENSE), [model license](../MODEL_LICENSE.md) and the runtime and third-party notices in `assets/ORT-LICENSE.txt`. Run `python3 web/prepare.py --help` for options to use local copies of the upstream files.

For longer recordings or batch processing, see the [Python examples](../README.md#python-cpu).

## Check a change

Run the unit tests from `web/` with Node.js 22 and Python. They use synthetic input and local fixtures.

```sh
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -p 'test_*.py'
```

For an optional end-to-end check, start the local server above, then run these commands in a second terminal from `web/`. The check uses the public sample to verify editing, playback, offline file selection, switching back to the sample, model caching and all three download formats.

```sh
npm install --no-save --no-package-lock playwright
npx playwright install chromium
node tests/preview.cjs
node tests/browser.cjs
```

The preview test works without model assets. To check video transcription and the caption track too, run `VIDEO_SAMPLE=example/chapters.webm node tests/browser.cjs` with a short video containing speech. Use a codec supported by the test browser, such as VP8 with Opus.

## Sample credits

The [FunClip sample](https://github.com/modelscope/FunClip/blob/main/docs/chapters/README.md#sample-credits--样片来源) uses Mandarin speech from [FLEURS](https://huggingface.co/datasets/google/fleurs) by Google and the FLEURS authors. FunClip trimmed the recording, adjusted pauses and added bilingual cards and a waveform. We kept the MP4, made a WebM copy and generated captions for each encoding with SenseVoice Web. The two clips and saved captions are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
