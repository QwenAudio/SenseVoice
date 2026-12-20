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
  // Track the current row and the lines committed by the page.
  const finals = [];
  let interim;
  const transcript = document.getElementById('transcript');
  transcript.querySelector = () => interim;
  transcript.appendChild = line => { interim = line; };
  document.createTextNode = text => ({textContent: text});
  document.createElement = () => {
    const line = {textContent: '', append(text) { this.textContent += text.textContent; }};
    line.classList = {
      remove() {},
      add(name) {
        if (name === 'final') { finals.push(line); interim = null; }
      },
    };
    return line;
  };
  class WebSocket {
    static OPEN = 1;
    readyState = 1;
    messages = [];
    constructor(url) { this.url = url; sockets.push(this); queueMicrotask(() => this.onopen()); }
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
    host: document.getElementById('host'),
    lines: () => [...finals, interim].filter(Boolean).map(line => line.textContent),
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
      // Exercise reconnects as well as the same-connection case below.
      ui.sockets[turn].close();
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

test('revisions replace partials and empty results do not commit stale text', async () => {
  const ui = page(rate);
  await ui.click();
  const send = (type, fields) => ui.sockets[0].onmessage({data: JSON.stringify({
    type: 'conversation.item.input_audio_transcription.' + type, ...fields,
  })});
  send('delta', {delta: '今天', transcript: '今天'});
  send('delta', {delta: '下雨', transcript: '今天下雨'});
  assert.deepEqual(ui.lines(), ['今天下雨']);
  send('delta', {delta: '明天放晴', transcript: '明天放晴'});
  assert.deepEqual(ui.lines(), ['明天放晴']);
  send('delta', {delta: '明天', transcript: '明天'});
  assert.deepEqual(ui.lines(), ['明天']);
  send('delta', {delta: '', transcript: ''});
  assert.deepEqual(ui.lines(), ['']);
  send('delta', {delta: '临时'});
  send('completed', {transcript: ''});
  assert.deepEqual(ui.lines(), ['']);
  send('delta', {delta: '好'});
  send('delta', {delta: '好'});
  assert.deepEqual(ui.lines(), ['好好']);
  send('completed', {transcript: '好好。'});
  assert.deepEqual(ui.lines(), ['好好。', '']);
});

test('a second recording on the same host reuses one connection', async () => {
  const ui = page(rate);
  for (let i = 0; i < 2; ++i) {
    await ui.click();
    ui.feed(new Float32Array(100).fill(0.5));
    await ui.click();
  }
  assert.equal(ui.sockets.length, 1);
  assert.deepEqual(ui.sockets[0].messages.map(m => m.type), [
    'session.update', 'input_audio_buffer.append', 'input_audio_buffer.commit',
    'input_audio_buffer.clear', 'input_audio_buffer.append', 'input_audio_buffer.commit',
  ]);
});

test('changing host retires the old connection and ignores its late callbacks', async () => {
  const ui = page(rate);
  await ui.click();
  await ui.click();
  const old = ui.sockets[0];
  ui.host.value = 'localhost:8041';
  await ui.click();
  assert.equal(old.readyState, 3);
  assert.equal(ui.sockets.length, 2);
  old.onmessage({data: JSON.stringify({
    type: 'conversation.item.input_audio_transcription.delta', transcript: 'stale',
  })});
  old.onclose();
  ui.feed(new Float32Array(100));
  await ui.click();
  assert.deepEqual(ui.lines(), []);
  assert.deepEqual(ui.sockets[1].messages.map(m => m.type),
    ['session.update', 'input_audio_buffer.append', 'input_audio_buffer.commit']);
});
