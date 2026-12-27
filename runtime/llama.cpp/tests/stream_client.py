#!/usr/bin/env python3
"""Minimal OpenAI-realtime-style WebSocket STT client for sensevoice-server.

Zero-dependency file probe over a stdlib socket. Streams a 16 kHz mono PCM16
WAV with server VAD by default. Prints observed final segments together after
receiving a completion following commit. Use --single-turn for a short clip
that should be decoded as one turn rather than segmented by VAD.

Usage:
  stream_client.py HOST PORT WAV [CHUNK_MS] [--single-turn]
"""
import argparse
import base64
import json
import os
import queue
import socket
import struct
import sys
import threading
import time
import wave

OP_CONTINUATION = 0x0
OP_TEXT = 0x1
OP_BIN = 0x2
OP_CLOSE = 0x8
OP_PING = 0x9
OP_PONG = 0xA


class WSClient:
    def __init__(self, host, port, path):
        self.sock = socket.create_connection((host, port), timeout=30)
        self.sock.settimeout(30)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (
            "GET %s HTTP/1.1\r\n"
            "Host: %s:%d\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            "Sec-WebSocket-Key: %s\r\n"
            "Sec-WebSocket-Version: 13\r\n"
            "\r\n" % (path, host, port, key)
        )
        self.sock.sendall(req.encode())
        resp = b""
        while b"\r\n\r\n" not in resp:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("connection closed during handshake")
            resp += chunk
        head, _, self._pending = resp.partition(b"\r\n\r\n")
        if b" 101 " not in head.split(b"\r\n")[0]:
            raise RuntimeError("handshake failed: %r" % head)

        self._writer = threading.Lock()
        self.events = queue.Queue()
        self._stop = threading.Event()
        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._reader.start()

    def _send_frame(self, opcode, payload):
        mask = os.urandom(4)
        b0 = 0x80 | opcode
        n = len(payload)
        if n < 126:
            hdr = struct.pack("!BB", b0, 0x80 | n)
        elif n < 65536:
            hdr = struct.pack("!BBH", b0, 0x80 | 126, n)
        else:
            hdr = struct.pack("!BBQ", b0, 0x80 | 127, n)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        # The reader may answer a server heartbeat during an audio upload.
        with self._writer:
            self.sock.sendall(hdr + mask + masked)

    def send_text(self, s):
        self._send_frame(OP_TEXT, s.encode())

    def send_binary(self, b):
        self._send_frame(OP_BIN, b)

    def _recvn(self, n):
        # A TCP read of the upgrade headers may include the first event frame.
        buf, self._pending = self._pending[:n], self._pending[n:]
        while len(buf) < n:
            try:
                chunk = self.sock.recv(n - len(buf))
            except socket.timeout:
                if self._stop.is_set():
                    raise RuntimeError("closed")
                continue
            if not chunk:
                raise RuntimeError("closed")
            buf += chunk
        return buf

    def _recv_frame(self):
        b0, b1 = self._recvn(2)
        op = b0 & 0x0F
        masked = bool(b1 & 0x80)
        ln = b1 & 0x7F
        if ln == 126:
            ln = struct.unpack("!H", self._recvn(2))[0]
        elif ln == 127:
            ln = struct.unpack("!Q", self._recvn(8))[0]
        mask_key = self._recvn(4) if masked else b""
        data = self._recvn(ln)
        if masked:
            data = bytes(b ^ mask_key[i % 4] for i, b in enumerate(data))
        return bool(b0 & 0x80), op, data

    def _read_loop(self):
        message_op = None
        fragments = bytearray()
        try:
            while not self._stop.is_set():
                final, op, data = self._recv_frame()
                if op == OP_PING:
                    self._send_frame(OP_PONG, data)
                    continue
                if op == OP_CLOSE:
                    self.events.put(("close", data))
                    break
                if op == OP_PONG:
                    continue

                # A JSON event can span frames, even inside a UTF-8 character.
                # Control frames above do not interrupt the current message.
                if op == OP_CONTINUATION:
                    if message_op is None:
                        raise RuntimeError("unexpected continuation frame")
                    fragments.extend(data)
                    if final:
                        self.events.put((message_op, bytes(fragments)))
                        fragments.clear()
                        message_op = None
                elif message_op is not None:
                    raise RuntimeError("expected a continuation frame")
                elif final:
                    self.events.put((op, data))
                else:
                    message_op = op
                    fragments.extend(data)
        except RuntimeError:
            self.events.put(("close", b""))
        except socket.error:
            self.events.put(("close", b""))

    def next_event(self, timeout):
        """Block up to `timeout`s for the next complete (opcode, payload) message."""
        try:
            return self.events.get(timeout=timeout)
        except queue.Empty:
            return None

    def close(self):
        self._stop.set()
        try:
            self._send_frame(OP_CLOSE, struct.pack("!H", 1000))
        except OSError:
            pass
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self.sock.close()


COMPLETED = "conversation.item.input_audio_transcription.completed"


def read_message(ws, timeout):
    event = ws.next_event(timeout)
    if event is None:
        return None
    op, data = event
    if op in ("close", OP_CLOSE):
        raise RuntimeError("connection closed before the expected event")
    if op != OP_TEXT:
        return None
    message = json.loads(data)
    if not isinstance(message, dict) or not isinstance(message.get("type"), str):
        raise ValueError("expected a JSON event with a type")
    if message["type"] == "error":
        error = message.get("error")
        detail = error.get("message") if isinstance(error, dict) else None
        raise RuntimeError("server error: %s" % (detail or message.get("message") or "unspecified"))
    if message["type"] == COMPLETED and not isinstance(message.get("transcript"), str):
        raise ValueError("completion has no string transcript")
    return message


def wait_for(ws, kind, seconds):
    deadline = time.monotonic() + seconds
    while (remaining := deadline - time.monotonic()) > 0:
        message = read_message(ws, remaining)
        if message is not None and message["type"] == kind:
            return message
    raise RuntimeError("timed out waiting for " + kind)


def transcribe(host, port, wav_path, chunk_ms, single_turn=False):
    if chunk_ms <= 0:
        raise ValueError("CHUNK_MS must be positive")
    with wave.open(wav_path, "rb") as w:
        if (w.getnchannels(), w.getframerate(), w.getsampwidth()) != (1, 16000, 2):
            raise ValueError("expected a mono 16 kHz PCM16 WAV")
        frames = w.readframes(w.getnframes())
        if not frames or len(frames) != w.getnframes() * 2:
            raise ValueError("empty or truncated WAV")

    ws = WSClient(host, port, "/v1/realtime?intent=transcription")
    transcripts = []
    try:
        wait_for(ws, "session.created", 2)
        mode = "none" if single_turn else "server_vad"
        ws.send_text(json.dumps({"type": "session.update", "session": {"turn_detection": {"type": mode}}}))
        chunk = 16000 * chunk_ms // 1000 * 2
        for off in range(0, len(frames), chunk):
            audio = base64.b64encode(frames[off:off + chunk]).decode()
            ws.send_text(json.dumps({"type": "input_audio_buffer.append", "audio": audio}))
            for _ in range(200):
                message = read_message(ws, 0.01)
                if message is None:
                    break
                if message["type"] == COMPLETED:
                    if single_turn:
                        raise RuntimeError("unexpected segment completion before manual commit")
                    transcripts.append(message["transcript"])
            time.sleep(0.02)
        ws.send_text('{"type":"input_audio_buffer.commit"}')
        transcripts.append(wait_for(ws, COMPLETED, 90)["transcript"])
    finally:
        ws.close()
    out = " ".join(transcripts).strip()
    if out:
        print(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("host")
    parser.add_argument("port", type=int)
    parser.add_argument("wav", help="mono 16 kHz PCM16 WAV")
    parser.add_argument("chunk_ms", nargs="?", type=int, default=200)
    parser.add_argument("--single-turn", action="store_true", help="commit a short clip as one turn without VAD splitting")
    args = parser.parse_args()
    try:
        transcribe(args.host, args.port, args.wav, args.chunk_ms, args.single_turn)
    except (OSError, RuntimeError, ValueError, wave.Error, EOFError) as exc:
        print("stream_client:", exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
