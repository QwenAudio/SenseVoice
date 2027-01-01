# Local meeting transcription with Node.js

[简体中文](#中文)

Transcribe a local recording on CPU with SenseVoiceSmall and `sherpa-onnx-node`.
FFmpeg reads the file progressively. The example loads the recognizer once and
prints one JSON line per window, so you can review a long meeting as it runs.

## Try a recording

From the SenseVoice repository root, use a recent Node.js release, npm, FFmpeg
and Bash. The commands download the [int8 model and matching vocabulary](https://modelscope.cn/models/pengzhendong/sherpa-onnx-sense-voice-zh-en-ja-ko-yue)
from a community mirror. If you have both files, set `MODEL` to their directory
and skip the download. After setup, recognition works offline.

```bash
npm install --prefix examples/node --no-save --package-lock=false sherpa-onnx-node
MODEL="$HOME/sensevoice-sherpa-int8"
mkdir -p "$MODEL"
base="https://modelscope.cn/models/pengzhendong/sherpa-onnx-sense-voice-zh-en-ja-ko-yue/resolve/73eca47697f980daa3d16112404174b6b950b514"
for name in tokens.txt model.int8.onnx; do
  curl -fsSL --retry 2 "$base/$name" -o "$MODEL/$name.part" &&
    mv "$MODEL/$name.part" "$MODEL/$name" || break
done
```

Try the [stereo sample](../../web/README.md#sample-credits) with a short limit to see a cut.

```bash
node examples/node/transcribe.mjs "$MODEL" web/example/alternating.wav --max-seconds 8
```

```jsonl
{"start_s":0,"end_s":6.12,"text":"这并不是告别，这是一个篇章的结束。"}
{"start_s":6.12,"end_s":8.81,"text":"也是新篇章的开始。"}
```

Use a new output filename for your recording. Redirection overwrites existing
files. Keep the output only if the command succeeds, since a later decode error
can leave partial results.

```bash
node examples/node/transcribe.mjs "$MODEL" meeting.mp4 --language zh > meeting.jsonl
```

The first audio track is mixed to mono at 16 kHz. Language defaults to `auto`.
Choose `zh`, `en`, `ja`, `ko` or `yue` when you know the language. The times
mark consecutive audio windows in seconds, including pauses. An empty interval
keeps its place. Review the recording before treating these as subtitle times.

## Pick a window length

Start with the 12-second default. Try `--max-seconds 8` and `--max-seconds 20`
on the same excerpt. Listen around each cut and check names, repeated words and
sentence endings. Compare omissions, wall time and peak memory on your device.

The [splitter](./segments.mjs) accepts a stream of mono PCM16LE buffers. It
looks for the quietest 240 ms between 64% and 88% of the limit and cuts at the
center. With a 12-second limit, it searches from 7.68 to 10.56 seconds. The last
window stays intact if it fits. The browser uses the same rule with a 25-second
limit. This heuristic can split a word during continuous speech or background
noise. For explicit speech detection, see the [VAD example](../../README.md#inference).

In a desktop app, run synchronous recognition in a worker. This example reads
recordings, so the wait for a full window can be too long for live dictation.

## 中文

从 SenseVoice 仓库根目录运行上面的命令。请先装好 Node.js、npm 和 FFmpeg，使用 Bash 终端。
第一段命令会从社区镜像下载量化模型和词表。已有这两个文件时，设置 `MODEL` 指向它们所在的目录，
跳过下载即可。首次配置后可以断网使用。

先运行双声道样音。把上限设为 8 秒时，示例在 6.12 秒处切开，末句“也是新篇章的开始”单独成行。
换成自己的录音时，请选新的输出文件名。重定向会覆盖同名文件，中途解码失败可能留下部分结果，
请先确认命令成功。

程序取第一条音轨，转为 16 kHz 单声道。默认自动识别语言，也可指定 `zh`、`en`、`ja`、`ko` 或 `yue`。
每行的起止秒数表示输入片段的范围，包含停顿，静音段也保留位置。做字幕前要回听校时。

建议从默认的 12 秒开始，再用同一段录音比较 8 秒和 20 秒。12 秒上限时，程序在第 7.68 到 10.56 秒之间
寻找能量最低的 240 毫秒，从中点切开。最后一段放得下就整段识别。请重点回听切点两侧的人名、重复词和句尾，
同时记录耗时和峰值内存。持续讲话和背景噪声都可能让切点落在词中间。
需要语音检测时可参考 [VAD 示例](../../README_zh.md#推理)。

桌面应用可以在独立工作线程中运行识别，避免阻塞界面。这里按文件分段，等待窗口填满会带来延迟。
