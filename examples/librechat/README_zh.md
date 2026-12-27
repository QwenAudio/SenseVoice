# 在 LibreChat 中用 SenseVoice 语音输入

[English](README.md) · [复制 YAML](stt.yaml) · [LibreChat 语音配置](https://www.librechat.ai/docs/configuration/stt_tts#funasr-sensevoice)

以下配置适用于 **LibreChat API 与 FunASR 在同一台机器、同一网络命名空间运行**的场景。
录音由本机 CPU 转写。发送消息后，文字仍会交给你选择的聊天模型服务。

## 1. 先确认能识别语音

建议使用独立的 Python 环境，安装[相互匹配的 PyTorch 和 torchaudio](https://pytorch.org/get-started/locally/)。
先安装 FFmpeg 并确认 `ffmpeg -version` 可用，以便解码浏览器录音。首次启动时可能需要下载模型。

```sh
python -m pip install torch torchaudio
python -m pip install funasr fastapi uvicorn python-multipart
funasr-server --host 127.0.0.1 --port 8000 --device cpu --model sensevoice
```

保持服务运行。另开终端，在 SenseVoice 仓库根目录执行以下命令。也可以将 `@` 后面的路径换成自己的短 WAV 文件。

```sh
curl -fsS -F 'file=@runtime/llama.cpp/tests/sample.wav' -F 'model=sensevoice' http://127.0.0.1:8000/v1/audio/transcriptions
```

用[仓库内的 6 秒样音](../../runtime/llama.cpp/tests/sample.wav)测试时，返回的 JSON 中应有 `text` 字段，内容包含“滨海新区”。
LibreChat 读取这个字段。仓库里单独部署的 `/api/v1/asr` 示例使用另一种返回格式。

## 2. 接入 LibreChat

将[这段配置](stt.yaml)合并到现有的 `librechat.yaml` 中。保留已有的 `speech.tts` 设置，`speech.stt` 下只配置一个服务。

```yaml
speech:
  stt:
    allowedAddresses:
      - "127.0.0.1:8000"
    openai:
      url: "http://127.0.0.1:8000/v1/audio/transcriptions"
      apiKey: "not-required"
      model: "sensevoice"
```

`openai` 表示请求格式，密钥仅用于占位。FunASR 服务没有内置认证，请保持仅本机可访问。

重启 LibreChat API，刷新页面。在 **Settings → Speech → Speech to text** 中选择 **External**，先关闭 **Auto send text**。
点击麦克风，说一句话，点 **Stop**，检查输入框中的文字后再发送。
FunASR 终端应显示一次成功的 `POST /v1/audio/transcriptions` 请求。

## 常见问题

- **服务端没有收到请求**。确认选择了 External，API 已加载新配置。`allowedAddresses` 只填主机名或 IP 加端口，需与 URL 一致，省去协议和路径。
- **LibreChat 在 Docker 里运行**。此时回环地址指向 API 容器本身。参照[容器配置示例](https://www.librechat.ai/docs/configuration/stt_tts#funasr-sensevoice)，在可信网络中同时修改两处地址，从 API 容器内测试连通性。请勿向公网开放未认证的端口。
- **找不到麦克风或无法录音**。检查浏览器权限，使用 HTTPS 或 localhost 打开页面。参见 [LibreChat 语音指南](https://www.librechat.ai/docs/user_guides/voice)。
- **WAV 能识别，浏览器录音失败**。检查启动服务的环境能否调用 FFmpeg。本地已用 WAV、浏览器录制的 WebM/Opus、Ogg/Opus 和 M4A 验证转写请求。
