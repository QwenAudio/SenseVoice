// Exercise the bundled page's Start, audio callback and Stop without a microphone.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const html = fs.readFileSync(path.join(__dirname, '../sensevoice-server/webui/index.html'), 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const rate = 16000, packet = 3200;

function page(sampleRate) {
  const elements = new Map(), sockets = [];
  let callback;
  const document = {getElementById(id) {
    if (!elements.has(id)) elements.set(id, {
      style: {}, classList: {add() {}, remove() {}},
      addEventListener(name, fn) { this[name] = fn; },
    });
    return elements.get(id);
  }};
  class WebSocket {
    static OPEN = 1;
    readyState = 1;
    messages = [];
    constructor() { sockets.push(this); queueMicrotask(() => this.onopen()); }
    send(msg) { this.messages.push(JSON.parse(msg)); }
    close() { this.readyState = 3; }
  }
  const audioNode = () => ({connect() {}, disconnect() {}});
  class AudioContext {
    sampleRate = sampleRate;
    createMediaStreamSource() { return audioNode(); }
    createScriptProcessor() { callback = audioNode(); return callback; }
    close() {}
  }
  vm.runInNewContext(script, {
    document, WebSocket, btoa, location: {host: 'localhost', protocol: 'http:'},
    window: {AudioContext, addEventListener() {}},
    navigator: {mediaDevices: {async getUserMedia() { return {getTracks: () => []}; }}},
  });
  return {
    click: () => document.getElementById('btn').click(),
    feed: samples => callback.onaudioprocess({inputBuffer: {getChannelData: () => samples}}),
    sockets,
  };
}

for (const hz of [16000, 32000, 44100, 48000]) {
  test(`two recordings at ${hz} Hz match one-pass PCM, including both tails`, async () => {
    const ui = page(hz);
    for (const [turn, blocks] of [8, 3].entries()) {
      await ui.click();
      const frames = ui.sockets[turn].messages;
      const count = blocks * 4096;
      const samples = Float32Array.from({length: count}, (_, i) =>
        ((i * 13 + turn * 57) % 255 - 127) / 128);
      for (let i = 0; i < count; i += 4096) ui.feed(samples.subarray(i, i + 4096));
      await ui.click();
      assert.equal(frames[0].type, 'session.update');
      assert.equal(frames.at(-1).type, 'input_audio_buffer.commit');
      const chunks = frames.slice(1, -1).map(frame => {
        assert.equal(frame.type, 'input_audio_buffer.append');
        return Buffer.from(frame.audio, 'base64');
      });
      const expected = Math.floor(count * rate / hz);
      const got = Buffer.concat(chunks);
      assert.equal(got.length, expected * 2, 'wrong number of PCM bytes on this connection');
      assert.ok(chunks.every((chunk, i) => chunk.length === packet * 2 ||
        (i === chunks.length - 1 && chunk.length > 0 && chunk.length < packet * 2)));
      for (let i = 0; i < expected; i++) {
        const index = Math.floor((i + 0.5) * hz / rate);
        assert.equal(got.readInt16LE(i * 2), Math.trunc(samples[index] * 32767),
          `recording ${turn + 1}, output sample ${i}`);
      }
    }
  });
}
