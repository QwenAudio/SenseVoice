# SenseVoice Offline

[Download the ZIP (about 245 MB)](https://huggingface.co/spaces/FunAudioLLM/SenseVoice-Web/resolve/main/SenseVoice-Offline.zip?download=true) · [SHA-256](https://huggingface.co/spaces/FunAudioLLM/SenseVoice-Web/resolve/main/SenseVoice-Offline.zip.sha256?download=true) · [中文](#离线版)

Extract the **entire** ZIP, open `SenseVoice-Offline/index.html` in a recent desktop Chrome browser and click **Transcribe sample**. Look for **滨海新区** in the transcript. You can disconnect before opening the page. The model, examples and runtime are included. No Python, account or server is needed.

- Choose a WAV or MP3, then **Transcribe**. The browser must support the codec. Transcription accepts 0.25 seconds to 5 minutes and up to 32 MB per file.
- To correct existing subtitles, choose **Open subtitles** and add a plain UTF-8 SRT or WebVTT file. Optionally add the matching recording for playback. [Editing instructions](../README.md#edit-an-existing-subtitle-file)
- Check the timing, edit the text and save TXT, SRT or VTT before switching files or closing the tab. The original recording stays on your computer.
- If you see an extraction warning, close the preview and extract the archive again. Keep `app.js`, `assets/`, `data/` and `style.css` beside `index.html`. Where local scripts are disabled by policy, use [the hosted editor](https://funaudiollm-sensevoice-web.static.hf.space/) if permitted.

## Verify a download

Save the ZIP and its checksum in the same folder. On macOS run `shasum -a 256 -c SenseVoice-Offline.zip.sha256`. On Linux run `sha256sum -c SenseVoice-Offline.zip.sha256`. In Windows PowerShell compare `(Get-FileHash .\SenseVoice-Offline.zip -Algorithm SHA256).Hash` with the first value in the checksum file.

## 离线版

[下载 ZIP（约 245 MB）](https://huggingface.co/spaces/FunAudioLLM/SenseVoice-Web/resolve/main/SenseVoice-Offline.zip?download=true) · [校验文件](https://huggingface.co/spaces/FunAudioLLM/SenseVoice-Web/resolve/main/SenseVoice-Offline.zip.sha256?download=true)

完整解压后，用新版桌面 Chrome 打开 `SenseVoice-Offline/index.html`，切换到中文，点「转写示例」。看到「滨海新区」就可以选择自己的文件了。第一次打开前就可以断网，模型和示例已在包内，无需安装 Python、注册账号或启动服务。

转写支持 0.25 秒至 5 分钟、最大 32 MB 的音视频，格式取决于浏览器解码能力。已有字幕可直接打开 UTF-8 编码的纯文本 SRT 或 WebVTT，按需添加本地视频校对。关闭页面或更换文件前保存 TXT、SRT 或 VTT。请勿在压缩包中预览网页，也不要单独移动网页文件。

## Build and check the archive

From `web/`, use Python 3.10+ and Node.js 22. Prepare the assets on a connected computer or see `python3 prepare.py --help` for local inputs. Keep those assets until packaging finishes. Choose a fresh output directory and ZIP path for each build.

```sh
python3 prepare.py
npm install --no-save --no-package-lock esbuild
node portable/build.cjs ../dist-offline
python3 portable/archive.py ../dist-offline ../SenseVoice-Offline.zip
```

The builder bundles the page and worker, then splits the model and WebAssembly into local scripts for browsers that restrict reads from `file:` URLs. The worker verifies the assembled model and WebAssembly before starting inference. The packager checks the files against the prepared assets and adds [instructions and credits](./START_HERE.txt). Keep the code, model and runtime licenses with the extracted app. See [sample credits](../README.md#sample-credits).

To exercise the actual ZIP with the browser offline, run these commands from `web/` in a fresh checkout with the ZIP one directory up.

```sh
python3 -m zipfile -e ../SenseVoice-Offline.zip ../extracted
npm install --no-save --no-package-lock esbuild playwright
npx playwright install chromium
node tests/portable.cjs ../extracted/SenseVoice-Offline
```
