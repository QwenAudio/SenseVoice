import contextlib
import io
import itertools
import json
import socket
import sys
import tempfile
import types
import unittest
import wave
from collections import deque
from pathlib import Path
from unittest.mock import patch

import stream_client as client


def event(kind, **fields):
    return client.OP_TEXT, json.dumps({"type": kind, **fields}).encode()


READY = event("session.created")
FINAL = "conversation.item.input_audio_transcription.completed"
CLOSE = ("close", b"")


class Peer:
    def __init__(self, ready, append, commit):
        self.pending = deque(ready)
        self.by_type = {"input_audio_buffer.append": append, "input_audio_buffer.commit": commit}
        self.sent = []
        self.closed = False

    def send_text(self, text):
        msg = json.loads(text)
        self.sent.append(msg)
        self.pending.extend(self.by_type.get(msg["type"], []))

    def next_event(self, timeout):
        return self.pending.popleft() if self.pending else None

    def close(self):
        self.closed = True


class FileClient(unittest.TestCase):
    def run_cli(self, *, ready=(READY,), append=(), commit=(), single_turn=False):
        peer = Peer(ready, append, commit)
        ticks = itertools.count(0, 0.125)
        clock = types.SimpleNamespace(time=ticks.__next__, monotonic=ticks.__next__, sleep=lambda _: None)
        stdout, stderr = io.StringIO(), io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            name = str(Path(tmp, "one.wav"))
            with wave.open(name, "wb") as out:
                out.setparams((1, 2, 16000, 0, "NONE", ""))
                out.writeframes(b"\x00\x01" * 1600)
            args = ["client", "localhost", "8000", name, "200"] + (["--single-turn"] if single_turn else [])
            with patch.object(client, "WSClient", return_value=peer), patch.object(client, "time", clock), \
                    patch.object(sys, "argv", args), \
                    contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                code = client.main()
        self.assertTrue(peer.closed)
        updates = [m for m in peer.sent if m["type"] == "session.update"]
        if updates:
            self.assertEqual(updates[0]["session"]["turn_detection"]["type"],
                             "none" if single_turn else "server_vad")
        return code, stdout.getvalue(), stderr.getvalue(), [m["type"] for m in peer.sent]

    def failure(self, **kw):
        code, out, err, sent = self.run_cli(**kw)
        self.assertNotEqual(code, 0)
        self.assertEqual(out, "")
        self.assertTrue(err.strip())
        return sent

    def test_rejected_session_sends_no_audio(self):
        sent = self.failure(ready=[event("error", message="session unavailable")], commit=[CLOSE])
        self.assertNotIn("input_audio_buffer.append", sent)

    def test_missing_session_sends_no_audio(self):
        sent = self.failure(ready=[], commit=[CLOSE])
        self.assertNotIn("input_audio_buffer.append", sent)

    def test_append_error_does_not_publish_earlier_segment(self):
        sent = self.failure(append=[event(FINAL, transcript="first"), event("error", message="not accepted")],
                            commit=[event(FINAL, transcript="last")])
        self.assertNotIn("input_audio_buffer.commit", sent)

    def test_error_after_commit(self):
        self.failure(commit=[event("error", error={"message": "recognition failed"}), CLOSE])

    def test_close_after_commit(self):
        self.failure(commit=[CLOSE])

    def test_timeout_does_not_publish_precommit_segment(self):
        self.failure(append=[event(FINAL, transcript="first")])

    def test_only_the_event_type_marks_completion(self):
        self.failure(commit=[event("notice", description=FINAL), CLOSE])

    def test_missing_transcript_is_not_an_empty_transcript(self):
        self.failure(commit=[event(FINAL)])

    def test_valid_empty_final(self):
        self.assertEqual(self.run_cli(commit=[event(FINAL, transcript="")])[:3], (0, "", ""))

    def test_invalid_wav_or_chunk_never_connects(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(client, "WSClient") as connect:
            name = str(Path(tmp, "input.wav"))
            for channels, hz, width, frames, truncate, chunk in [
                (2, 16000, 2, 100, 0, 200), (1, 8000, 2, 100, 0, 200),
                (1, 16000, 1, 100, 0, 200), (1, 16000, 2, 0, 0, 200),
                (1, 16000, 2, 100, 2, 200), (1, 16000, 2, 100, 0, -1),
            ]:
                with self.subTest(channels=channels, hz=hz, width=width, frames=frames,
                                  truncate=truncate, chunk=chunk):
                    with wave.open(name, "wb") as f:
                        f.setparams((channels, width, hz, 0, "NONE", ""))
                        f.writeframes(bytes(frames * channels * width))
                    if truncate:
                        path = Path(name)
                        path.write_bytes(path.read_bytes()[:-truncate])
                    with self.assertRaises(ValueError):
                        client.transcribe("localhost", 8000, name, chunk)
                    connect.assert_not_called()

    def test_segment_before_and_after_commit(self):
        code, out, err, _ = self.run_cli(append=[event(FINAL, transcript="first")],
                                         commit=[event(FINAL, transcript="last")])
        self.assertEqual((code, out, err), (0, "first last\n", ""))

    def test_single_turn_uses_manual_commit(self):
        self.assertEqual(self.run_cli(single_turn=True, commit=[event(FINAL, transcript="whole")])[:3],
                         (0, "whole\n", ""))

    def test_single_turn_rejects_early_segment_completion(self):
        sent = self.failure(single_turn=True, append=[event(FINAL, transcript="split")],
                            commit=[event(FINAL, transcript="tail")])
        self.assertNotIn("input_audio_buffer.commit", sent)

    def test_ping_is_answered_while_waiting_for_a_transcript(self):
        left, right = socket.socketpair()
        self.addCleanup(right.close)
        self.addCleanup(left.close)
        right.settimeout(2)
        right.sendall(b"HTTP/1.1 101 Switching Protocols\r\n\r\n" +
                      b"\x89\x03abc" + bytes([0x81, len(READY[1])]) + READY[1])
        with patch.object(socket, "create_connection", return_value=left):
            ws = client.WSClient("localhost", 8000, "/v1/realtime")
        self.addCleanup(ws.close)
        self.assertEqual(ws.next_event(1), READY)
        wire = b""
        while b"\r\n\r\n" not in wire:
            wire += right.recv(4096)
        pong = wire.split(b"\r\n\r\n", 1)[1]
        while len(pong) < 9:
            pong += right.recv(9 - len(pong))
        self.assertEqual(pong[:2], b"\x8a\x83")
        self.assertEqual(bytes(x ^ y for x, y in zip(pong[2:5], pong[6:])), b"abc")

    def test_fragmented_transcript_can_span_utf8_and_a_ping(self):
        left, right = socket.socketpair()
        self.addCleanup(right.close)
        self.addCleanup(left.close)
        message = {"type": FINAL, "transcript": "你好"}
        payload = json.dumps(message, ensure_ascii=False).encode()
        cut = payload.index("你".encode()) + 1
        first, last = payload[:cut], payload[cut:]
        right.sendall(b"HTTP/1.1 101 Switching Protocols\r\n\r\n" +
                      bytes([0x01, len(first)]) + first + b"\x89\x03abc" +
                      b"\x00\x00" + bytes([0x80, len(last)]) + last +
                      bytes([0x81, len(READY[1])]) + READY[1])
        with patch.object(socket, "create_connection", return_value=left):
            ws = client.WSClient("localhost", 8000, "/v1/realtime")
        self.addCleanup(ws.close)
        self.assertEqual(client.read_message(ws, 1), message)
        self.assertEqual(ws.next_event(1), READY)

    def test_close_does_not_publish_a_partial_transcript(self):
        left, right = socket.socketpair()
        self.addCleanup(right.close)
        self.addCleanup(left.close)
        right.sendall(b"HTTP/1.1 101 Switching Protocols\r\n\r\n" +
                      b"\x01\x01{\x88\x00")
        with patch.object(socket, "create_connection", return_value=left):
            ws = client.WSClient("localhost", 8000, "/v1/realtime")
        self.addCleanup(ws.close)
        self.assertEqual(ws.next_event(1), ("close", b""))

    def test_upgrade_and_ready_in_one_read(self):
        left, right = socket.socketpair()
        self.addCleanup(right.close)
        self.addCleanup(left.close)
        payload = READY[1]
        right.sendall(b"HTTP/1.1 101 Switching Protocols\r\n\r\n" +
                      bytes([0x81, len(payload)]) + payload)
        right.shutdown(socket.SHUT_WR)
        with patch.object(socket, "create_connection", return_value=left):
            ws = client.WSClient("localhost", 8000, "/v1/realtime")
        self.addCleanup(ws.close)
        self.assertEqual(ws.next_event(1), READY)


if __name__ == "__main__":
    unittest.main()
