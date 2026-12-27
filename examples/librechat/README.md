# Dictate a message in LibreChat with SenseVoice

[中文](README_zh.md) · [Copy the YAML](stt.yaml) · [LibreChat speech settings](https://www.librechat.ai/docs/configuration/stt_tts#funasr-sensevoice)

Use this setup when the **LibreChat API and FunASR share the same host and network namespace**.
LibreChat sends recordings to the local CPU service. Sending a message still
shares the text with your selected chat provider.

## 1. Check speech recognition first

Use a separate Python environment with a [matching PyTorch and torchaudio pair](https://pytorch.org/get-started/locally/).
Install FFmpeg and make sure `ffmpeg -version` works so the server can decode
browser recordings. The first start may download model weights.

```sh
python -m pip install torch torchaudio
python -m pip install funasr fastapi uvicorn python-multipart
funasr-server --host 127.0.0.1 --port 8000 --device cpu --model sensevoice
```

Keep the server running. In another terminal, run this from the root of a
SenseVoice checkout, or replace the path after `@` with your own short WAV.

```sh
curl -fsS -F 'file=@runtime/llama.cpp/tests/sample.wav' -F 'model=sensevoice' http://127.0.0.1:8000/v1/audio/transcriptions
```

The [six-second sample](../../runtime/llama.cpp/tests/sample.wav) should return a
JSON `text` field containing `滨海新区`. LibreChat reads this field.
The repository's standalone `/api/v1/asr` example uses a different response format.

## 2. Connect LibreChat

Merge [this snippet](stt.yaml) into your existing `librechat.yaml`. Keep any
`speech.tts` settings and configure just one provider under `speech.stt`.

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

The `openai` block selects the request format. The key is a placeholder.
FunASR has no built-in authentication. Keep the service on loopback.

Restart the LibreChat API and reload the page. Under **Settings → Speech →
Speech to text**, select **External** and leave **Auto send text** off.
Use the microphone, speak a sentence and press **Stop**. Check the words
in the message box before sending. The FunASR terminal should show a
successful `POST /v1/audio/transcriptions`.

## If dictation fails

- **No request in the server log** — Check that the engine is External and the
  API loaded your YAML. The entry under `allowedAddresses` must match the
  URL's exact host and port, without the scheme or path.
- **LibreChat runs in Docker** — Loopback points to the API container.
  Use the [container example](https://www.librechat.ai/docs/configuration/stt_tts#funasr-sensevoice)
  on a trusted network. Update both addresses and test connectivity from the API container.
  Never expose the unauthenticated port to the internet.
- **No microphone or no recording** — Check browser permissions and use HTTPS
  or localhost. See [LibreChat's voice guide](https://www.librechat.ai/docs/user_guides/voice).
- **WAV works but a recording fails** — Check FFmpeg in the server's environment.
  The same local transcription request was tested with WAV, browser-recorded
  WebM/Opus, Ogg/Opus and M4A.
