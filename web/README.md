# SenseVoice in the browser

[Open SenseVoice Web](https://funaudiollm-sensevoice-web.static.hf.space/) · [中文版](https://funaudiollm-sensevoice-web.static.hf.space/?lang=zh) · [Space](https://huggingface.co/spaces/FunAudioLLM/SenseVoice-Web)

## Transcribe without an internet connection

[Get SenseVoice Offline](./portable/README.md) · [下载离线版](./portable/README.md#离线版)

Extract the full ZIP and open `index.html` in desktop Chrome. The model is included, so the first transcription works offline. No installation or local server is needed.

## Edit an existing subtitle file

[Open the local editor](https://funaudiollm-sensevoice-web.static.hf.space/?demo=edit) · [打开本地字幕编辑器](https://funaudiollm-sensevoice-web.static.hf.space/?demo=edit&lang=zh)

1. Choose **Open subtitles**. Use a plain UTF-8 SRT or WebVTT file with up to 2,000 cues and 1 MB. You can also drop the subtitles and media together.
2. Optionally choose **Add media**. Click a timestamp to play from that line. This uses the browser player, so playback depends on codec support. The transcription limits of 5 minutes and 32 MB do not apply to playback.
3. Choose **Edit text**, correct the lines and choose **Apply edits**. With media attached, you can also [split a caption](#split-a-caption-at-the-current-time).
4. Download a copy before closing the tab. For example, open `talk.srt` and choose **Save VTT** to get `talk-edited.vtt`. **Save TXT** omits the timestamps.

Files stay in the browser. You can disconnect after opening the editor. It skips the model download. Imported cues must be in start-time order and may overlap. Use plain text without styles, cue settings, regions or comments. Export generates new SRT numbers and omits WebVTT identifiers.

## Try subtitles without downloading a model

[Open the 9-second video](https://funaudiollm-sensevoice-web.static.hf.space/?demo=video) · [试改样片字幕](https://funaudiollm-sensevoice-web.static.hf.space/?demo=video&lang=zh)

### Split a caption at the current time

1. Pause the video at about 4 seconds, during the second caption.
2. Choose **Edit text**, then place the cursor between 个 and 篇 in `这是一个篇章的结束，`.
3. Choose **Split here**. The first half ends and the second begins where you paused. Select **Apply edits** to keep the split or **Cancel** to discard your changes.
4. Choose **Save SRT** or **Save VTT**. For [cutting by caption in FunClip](https://github.com/modelscope/FunClip/blob/main/docs/chapters/README.md#cut-by-srt), pair the SRT with the file from **Download video**.

The preview uses saved captions. **Run model on video** transcribes the clip again on your device. Save your edits first.

### Keep two lines in one caption

In **Edit text**, press Enter where you want the line to wrap, then choose **Apply edits**. The video preview, SRT and VTT keep the break and the original time range. Blank lines are removed. Copy and TXT use continuous text.

For example, if a Japanese line is too wide in a video editor, wrap it after the comma. In OpenCut Classic, choose **Captions → Import** and select the saved UTF-8 SRT. Check the result at your project's font size and aspect ratio.

```text
今日はこの町の小さな公園を歩きながら、
季節の変化を感じてみましょう。
```

## Transcribe the two sides of a call

[Try the 8 kHz stereo example](https://funaudiollm-sensevoice-web.static.hf.space/?demo=stereo) · [试改双声道字幕](https://funaudiollm-sensevoice-web.static.hf.space/?demo=stereo&lang=zh)

Play the sample and follow the three lines marked `[L]`, `[R]`, `[L]`. One voice alternates between channels so you can check the timing. Try the same split at 4 seconds. Both halves keep the `[R]` label. **Run model on WAV** repeats the transcription locally.

For a call recorded with one person on each side, open the file and choose **Channels → Both separately**. Select **Transcribe** to process the two channels in turn. TXT, SRT and VTT keep the labels in time order, including overlapping speech. To check a quiet reply, try **Left only** or **Right only**. Playback always uses the original recording. You can switch modes without losing applied edits. Save before rerunning a mode or opening another file.

The selector appears only for two-channel files. Leave **Mix** selected for ordinary stereo audio. L and R indicate recording channels. If the voices share a channel, this option cannot separate them.

## Transcribe a recording

1. Select **Transcribe sample**. The Mandarin recording should read “我想问我在滨海新区有房。” Click a time to play that line again.
2. Drop your own recording or video onto the page and select **Transcribe**.
3. Choose **Edit text**, correct a line, then select **Apply edits**. The transcript and video captions update together. Text corrections keep the timing. To change where a caption ends, [split it at the current time](#split-a-caption-at-the-current-time).
4. Save **TXT** for your notes, **SRT** for a video editor or **VTT** for a web player. The subtitles are separate files. The original video stays unchanged. Save your changes before switching clips or reloading.

Use clips from 0.25 seconds to 5 minutes, up to 32 MB. WAV and MP3 are good starting points. M4A, MP4 and WebM depend on your browser's codecs. If a video fails, check that it has audio, try another browser or use a WAV or MP3 of its soundtrack. The model recognizes Mandarin, Cantonese, English, Japanese and Korean. If auto-detection struggles with a short clip, pick its language and try again.

## What runs on your device

- The first transcription downloads about 256 MB of public files. A recent desktop browser with WebAssembly SIMD and enough free memory is recommended. No GPU or account is required.
- If the model download stops early, keep the tab open. The app retries up to twice and requests the remaining bytes. If the server sends the entire file, the progress bar starts over. Stopping transcription or reloading the page discards the partial download.
- The app reads the selected file in memory. It sends no audio, filenames or transcripts to a server. The host and its CDN serve public assets. The app checks the model’s SHA-256 digest before use and caches the verified file when browser storage allows. A damaged cache entry triggers a fresh download.
- Keep this tab open after the first successful transcription to process more files offline. Reloading can require a connection. To remove the cached model, clear site data in your browser.
- A worker runs the [quantized model](https://modelscope.cn/models/iic/SenseVoiceSmall-onnx) with ONNX Runtime Web on one CPU thread. Web Audio resamples the recording to 16 kHz. The default mixes all channels to mono. Separate transcription runs the same model once for each channel. Longer clips are split near lower-energy regions into windows up to 25 seconds.
- Subtitle times are estimates based on CTC frames spaced 60 ms apart. Review cue boundaries, especially around pauses and split points. Emotion and event labels are predictions. This demo does not assign speaker IDs.

## Run a local copy

From the repository root, use Python 3.10 or newer. The preparation script uses the standard library and verifies the downloaded model, runtime archive and notices. Generated files stay in `web/assets/` and are excluded from Git.

```sh
python3 web/prepare.py
python3 -m http.server 8080 --bind 127.0.0.1 --directory web
```

Open [http://127.0.0.1:8080/](http://127.0.0.1:8080/). For the saved preview alone you can skip preparation and open [the sample](http://127.0.0.1:8080/?demo=video). Append `?lang=zh` to open the Chinese interface. For a network deployment, serve the static files over **HTTPS** so the worker can verify the model with Web Crypto. Serve `.mjs` as JavaScript and `.wasm` as `application/wasm`. This server build requires localhost or HTTPS. To open `index.html` directly, use [the offline ZIP](./portable/README.md).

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
node tests/editor.cjs
node tests/preview.cjs
node tests/browser.cjs
```

The editor and preview tests work without model assets. To check video transcription and the caption track too, run `VIDEO_SAMPLE=example/chapters.webm node tests/browser.cjs` with a short video containing speech. Use a codec supported by the test browser, such as VP8 with Opus.

## Sample credits

The [FunClip sample](https://github.com/modelscope/FunClip/blob/main/docs/chapters/README.md#sample-credits--样片来源) uses Mandarin speech from [FLEURS](https://huggingface.co/datasets/google/fleurs) by Google and the FLEURS authors. FunClip trimmed the recording, adjusted pauses and added bilingual cards and a waveform. We kept the MP4, made a WebM copy and generated captions for each encoding with SenseVoice Web. The two clips and saved captions are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

We also made an 8 kHz stereo WAV from the audio in that clip, adjusted its level and placed successive phrases on the left, right and left channels. The [WAV](./example/alternating.wav) and its saved captions are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
