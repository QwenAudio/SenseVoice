# sensevoice-server — OpenAI-compatible STT server (SenseVoiceSmall on ggml)

Streaming + file transcription over HTTP, backed by the **SenseVoiceSmall** ggml
runtime with built-in **FSMN-VAD**. The C++ server runs on CPU by default
and requires no Python interpreter.

Provides two OpenAI-compatible surfaces:

- **REST** `POST /v1/audio/transcriptions` — transcribe an uploaded audio file
  (WAV, MP3 or FLAC, decoded to 16 kHz mono) in `json` / `text` /
  `verbose_json` / `srt` / `vtt`, or as an SSE stream.
- **Realtime WebSocket** `/v1/realtime?intent=transcription` — stream base64
  PCM16 chunks and receive incremental **partial** transcripts plus VAD
  end-pointed **final** transcripts (OpenAI realtime transcription protocol).

## Try live captions on CPU

Start in the repository root on Linux or macOS with Git, CMake, a C++17
toolchain and curl. The first build fetches the pinned llama.cpp revision.
These commands download about 256 MB of public weights into a new folder.
Review the [SenseVoiceSmall Q8](https://huggingface.co/FunAudioLLM/SenseVoiceSmall-GGUF)
and [FSMN-VAD](https://huggingface.co/FunAudioLLM/fsmn-vad-GGUF) model cards first.

```bash
rt=runtime/llama.cpp
cmake -S "$rt" -B "$rt/build" -DCMAKE_BUILD_TYPE=Release
cmake --build "$rt/build" --target sensevoice-server --parallel 2
models=$(mktemp -d) || exit 1
curl -fL https://huggingface.co/FunAudioLLM/SenseVoiceSmall-GGUF/resolve/90c1c61912018b70ada0fcc024ea24aca62f2e63/sensevoice-small-q8.gguf -o "$models/sensevoice-small-q8.gguf"
curl -fL https://huggingface.co/FunAudioLLM/fsmn-vad-GGUF/resolve/6840bae4c5c92ee8c04faaf4db23dd0105098d7f/fsmn-vad.gguf -o "$models/fsmn-vad.gguf"
"$rt/build/bin/sensevoice-server" -m "$models/sensevoice-small-q8.gguf" -vad "$models/fsmn-vad.gguf" \
    --web "$rt/sensevoice-server/webui" 127.0.0.1 8040
```

Open <http://127.0.0.1:8040/> in the same browser you use for the microphone.
Press **Start**, speak, then **Stop**. Interim text can change as the model
hears more speech. Each final sentence should occupy its own line.

To try the same server without a microphone, open a second terminal in the
repository root and send the [six-second sample](../tests/sample.wav) with
Python 3. The example uses only the standard library.

```bash
python3 runtime/llama.cpp/tests/stream_client.py 127.0.0.1 8040 runtime/llama.cpp/tests/sample.wav 200
```

Expected text is **我想问我在滨海新区有房**. Trailing punctuation may vary.
The server runs locally and the CLI prints the final text. To compare other
CPU options see the [FunASR deployment guide](https://www.funasr.com/en/llama-cpp.html).

## Server options

```bash
sensevoice-server -m model/sensevoice-small-q8.gguf -vad model/fsmn-vad.gguf [host [port]]
```

- `-m, --model`    SenseVoice GGUF (required)
- `-vad, --vad`    FSMN-VAD GGUF — used for sentence/utterance end-pointing
- `-ngl, --ngl <N>`  layers offloaded to CUDA GPU; any value > 0 runs the whole model
  on device 0 (default `0` = CPU). Requires a build with `-DGGML_CUDA=ON`; the server
  falls back to CPU when no CUDA device is present. The fbank frontend and FSMN-VAD
  always stay on CPU.
- `--keep-tags`    keep `<|lang|>/<|emo|>/<|event|>` meta tokens in text
- `--threads <N>`  ggml compute threads (default 8)
- `--partial-ms <N>`  minimum WS partial-transcription cadence, ms (default 400). Partials
  are decoded on a per-session worker thread, only when no newer audio is queued, and
  at most every 2x the previous partial's decode time, so long utterances on small
  CPUs degrade the caption refresh rate instead of building an ever-growing backlog.
- `--vad-maxseg <ms>` max single VAD segment (default 30000)
- `--vad-slot-ms <ms>`  idle slot: when no audible chunk arrives within this window the
  VAD buffers are finalized and reset until new chunks come in (default 2000). Measured
  in received (quiet) audio, or wall clock only while the client sends nothing, so the
  server's own decode time never forces an end-point.
- `--vad-soft-split-ms <ms>` streaming only: once an open VAD segment is longer than this,
  end it at the next pause of `--vad-soft-sil-ms` (default 10000 / 200; `0` = off). The
  regular end-point needs ~1.85 s of silence, so continuous speech otherwise only splits
  at the hard `--vad-maxseg` cut (30 s, often mid-word), which costs accuracy.
- `--read-timeout-s <N>` HTTP socket read timeout, s (default 300)
- `--ws-idle-timeout-s <N>` close a realtime session when the client sends no message for
  N s (default 60; `0` = off), counted from its last message or from the end of the work it
  queued (a long final decode is not idleness): the server sends a close frame
  `1001 "idle timeout"` and the slot is free once the handshake completes. Server pings
  (every min(30, N/3) s) keep live clients' sockets active; a peer that answers nothing for
  N+2 s is dropped. On disconnect the server drops queued audio and asks
  the CPU backend to cancel an in-flight decode. A GPU decode can still
  run to completion.
- `--max-connections <N>` maximum active WebSocket clients (default 4;
  accepted range 1 to 128)
- `--max-audio-seconds <N>` maximum decoded audio per REST request and maximum
  buffered audio per WebSocket session (default 300; accepted range 1 to 3600)
  On exceeding the session audio limit the server sends an error and initiates a
  WebSocket close with code 1009. A client should finish the close handshake.
  If input arrives faster than decoding, the reader pauses between batches
  (up to 256 messages or 4 MiB of payload per batch, or one larger message).
- `--web <dir>`      serve the directory at `/` (mic webui; open `http://host:port/`)
- positional `host` (default `127.0.0.1`) and `port` (default `8040`)

```
[server] listening on 127.0.0.1:8040
[server]   POST /v1/audio/transcriptions
[server]   WS   /v1/realtime?intent=transcription
```

## Build

Same build as the CLI tools (fetches pinned llama.cpp; static, self-contained):

```bash
cd runtime/llama.cpp
cmake -B build -DCMAKE_BUILD_TYPE=Release     # -> build/bin/sensevoice-server
cmake --build build -j
```

## REST: file transcription

Upload a WAV, MP3 or FLAC file. FSMN-VAD segments it internally;
each segment is transcribed and results are concatenated.

The default build cannot decode Ogg Opus or Ogg Vorbis. Convert these files
to WAV before uploading, for example with FFmpeg:

```bash
ffmpeg -i audio.ogg -ar 16000 -ac 1 -c:a pcm_s16le audio.wav
```

```bash
# plain JSON (default)
curl -F file=@audio.wav http://127.0.0.1:8040/v1/audio/transcriptions
# {"text":"我想问我在滨海新区有房。"}

# plain text
curl -F file=@audio.wav -F response_format=text http://127.0.0.1:8040/v1/audio/transcriptions

# segments + timestamps
curl -F file=@audio.wav -F response_format=verbose_json http://127.0.0.1:8040/v1/audio/transcriptions
# {"task":"transcribe","language":"zh","duration":6.01,"text":"...",
#  "segments":[{"id":0,"start":0.77,"end":5.98,"start_ms":770,"end_ms":5980,"text":"..."}]}

# subtitles
curl -F file=@audio.wav -F response_format=srt  http://127.0.0.1:8040/v1/audio/transcriptions
curl -F file=@audio.wav -F response_format=vtt  http://127.0.0.1:8040/v1/audio/transcriptions

# SSE stream: transcript.text.delta, then transcript.text.done
curl -N -F file=@audio.wav -F stream=true http://127.0.0.1:8040/v1/audio/transcriptions
```

Other OpenAI-compatible endpoints: `GET /v1/models` (model list) and
`GET /health` (liveness).

## Web UI — live mic transcription

A zero-build browser UI (`webui/index.html`) streams the microphone to the
realtime endpoint and renders dictation live:

```bash
sensevoice-server -m model/sensevoice-small-q8.gguf -vad model/fsmn-vad.gguf \
    --web runtime/llama.cpp/sensevoice-server/webui
# open http://127.0.0.1:8040/
```

- Mic audio is captured in the browser, downsampled to 16 kHz mono, base64-PCM16
  encoded, and sent as `input_audio_buffer.append` chunks.
- While a sentence is still open (interim), the current line **updates in
  place** from `...transcription.delta` messages.
- When VAD commits the sentence, `...transcription.completed` moves it to its
  **own line** and a fresh interim line starts.
- **Stop** sends the remaining audio and commits the turn. Keep the page open
  for the final text. **Start** on the same host reuses the open connection
  and clears the previous audio buffer before sending the next recording.
  Close the tab to release the connection when you finish. Starting with a
  different host closes the previous connection.
- Top bar shows WS / VAD / mic status plus an input-level meter; the host/port
  field lets you point the page at a server running elsewhere (no `--web`
  required).

## Realtime WebSocket: streaming transcription

Client protocol (OpenAI realtime transcription):

| direction     | event                                                        |
|---------------|--------------------------------------------------------------|
| client → server | `session.update` (set `turn_detection.type: "server_vad"` or `"none"`) |
| client → server | `input_audio_buffer.append`  — `{"audio": "<base64 pcm16>"}`  (16 kHz mono) |
| client → server | `input_audio_buffer.commit` — force-endpoint the current turn |
| client → server | `input_audio_buffer.clear`  — reset the session buffer      |
| server → client | `session.created`                                            |
| server → client | `input_audio_buffer.speech_started/stopped` (VAD turn detection) |
| server → client | `conversation.item.input_audio_transcription.delta` — partial with current `transcript` |
| server → client | `input_audio_buffer.committed`, `conversation.item.created` |
| server → client | `conversation.item.input_audio_transcription.completed` — final `transcript` |

The audio buffer is **16 kHz mono PCM16**; base64-encode every chunk and stream
it via `input_audio_buffer.append`. FSMN-VAD runs incrementally on each chunk:
it end-points utterances, emits `speech_started`/`speech_stopped`, and streams
hypothesis updates (throttled by `--partial-ms`) while speech is open. For each
`...transcription.delta`, replace the current partial for its `item_id` with
`transcript`. An empty `transcript` clears the partial. The `delta` field keeps
its legacy behavior, with a suffix on extension and the revised text on a
rewrite. On segment finalization, the final `transcript` arrives in
`...transcription.completed`.

Idle CPU: VAD only scores frames when new audio actually arrives. Chunks with no
real signal are written straight into the score cache as silence votes without
running the NN, and once `--vad-slot-ms` elapses with no audible chunk the open
VAD state and session buffer are reset, so a connected-but-quiet client parks at
~0% CPU until the next speech burst.

With the local server above already running, try the bundled short-file
probe from the repository root. It uses Python's standard library and sends
the repository's mono 16 kHz PCM16 WAV in 200 ms chunks. For this short
clip, request a single turn: the server decodes it when the client commits.

```bash
python3 runtime/llama.cpp/tests/stream_client.py 127.0.0.1 8040 runtime/llama.cpp/tests/sample.wav 200 --single-turn
```

The reference text for this sample is [我想问我在滨海新区有房。](../tests/golden/sensevoice.txt).
After sending commit, the probe waits up to 90 seconds for a segment
completion. On success it exits 0 and prints the observed final segments
together; an explicitly empty transcript may produce no text. A server
error, premature close or missing completion exits nonzero with a diagnostic
on stderr and no partial result on stdout. Check the exit code before using
the text. Changing the host sends the audio there; use only an authorized server.

Without `--single-turn`, the original server VAD mode is used. Its
completions refer to segments, not the entire WAV. If a segment ended
before commit and no further completion arrives, the probe cannot confirm
that turn. For a whole-file result, use the HTTP transcription request above
instead of retrying or treating partial segments as a complete transcript.

## Implementation notes

- The SenseVoice engine (80-mel fbank + LFR, SAN-M encoder, CTC head, detok) is
  duplicated verbatim from the validated `funasr-sensevoice` CLI so the CLI and
  its goldens stay untouched.
- Streaming VAD scores incoming audio incrementally. Packet size and the
  optional pause-based split can affect segment boundaries. Compare final
  text and timings with the same input cadence when tuning latency.
- Transport is vendored cpp-httplib (WebSocket, multipart, SSE/`DataSink`).
  Long-lived WebSockets use a bounded thread pool. `--max-connections` caps
  active WebSocket sessions while two workers remain available for HTTP.
- REST uploads are decoded to 16k mono by miniaudio (any sample rate / channel
  count / bit depth).

## Tests

```bash
# end-to-end: REST json/text/verbose_json/SSE + WS streaming vs the golden transcript
MODEL_GGUF=model/sensevoice-small-q8.gguf VAD_GGUF=model/fsmn-vad.gguf \
    runtime/llama.cpp/tests/run_server_smoke.sh
```

`tests/stream_client.py` is the WS test client; `tests/run_regression.sh` also
runs the server smoke when the binary and models are present.
