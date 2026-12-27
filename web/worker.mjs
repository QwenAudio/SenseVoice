import * as ort from './assets/ort.wasm.min.mjs';
import { features } from './features.mjs';
import { decode } from './decode.mjs';
import { chunks, audible, RATE } from './audio.mjs';

ort.env.wasm.numThreads = 1;
ort.env.wasm.wasmPaths = new URL('./assets/', import.meta.url).href;

const MODEL = new URL('./assets/model_quant.onnx', import.meta.url).href;
const SIZE = 241216270;
const DIGEST = '21dc965f689a78d1604717bf561e40d5a236087c85a95584567835750549e822';
let engine;

async function resource(name) {
  const r = await fetch(new URL('./assets/' + name, import.meta.url));
  if (!r.ok) throw new Error('asset');
  return r.json();
}

async function weights() {
  // Only the public model can enter this cache. Audio is never passed to fetch.
  let cache, response;
  try {
    cache = await caches.open('sensevoice-' + DIGEST);
    response = await cache.match(MODEL);
  } catch { /* Cache Storage may be disabled in embedded pages. */ }
  const cached = !!response;
  if (!cached) response = await fetch(MODEL);
  if (!response.ok) throw new Error('model');
  const reader = response.body.getReader();
  const bytes = new Uint8Array(SIZE);
  let count = 0;
  let previous = -1;
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    if (count + value.length > SIZE) throw new Error('size');
    bytes.set(value, count);
    count += value.length;
    const percent = Math.floor(count * 100 / SIZE);
    if (percent !== previous) {
      postMessage({ type: 'load', percent, cached });
      previous = percent;
    }
  }
  const hash = await crypto.subtle.digest('SHA-256', bytes);
  const hex = Array.from(new Uint8Array(hash), b => b.toString(16).padStart(2, '0')).join('');
  if (count !== SIZE || hex !== DIGEST) {
    if (cached) await cache.delete(MODEL).catch(() => {});
    throw new Error('integrity');
  }
  postMessage({ type: 'starting' });
  if (!cached && cache) {
    try { await cache.put(MODEL, new Response(bytes)); } catch { /* Quota exceeded. */ }
  }
  return bytes;
}

async function load() {
  const [tokens, cmvn, model] = await Promise.all([
    resource('tokens.json'), resource('cmvn.json'), weights(),
  ]);
  const session = await ort.InferenceSession.create(model, { executionProviders: ['wasm'] });
  return { tokens, cmvn, session };
}

const scalar = n => new ort.Tensor('int32', Int32Array.of(n), [1]);

async function recognize({ session, tokens, cmvn }, pcm, language, splitChannel) {
  const x = features(pcm, cmvn);
  const frames = x.length / 560;
  const result = await session.run({
    speech: new ort.Tensor('float32', x, [1, frames, 560]),
    speech_lengths: scalar(frames), language: scalar(language), textnorm: scalar(14),
  });
  const length = Number(result.encoder_out_lens.data[0]);
  return decode(result.ctc_logits.data, length, tokens, pcm.length / RATE, splitChannel);
}

self.onmessage = async ({ data: { pcm, language, splitChannel } }) => {
  try {
    if (!audible(pcm)) return postMessage({ type: 'done', parts: [] });
    engine ??= await load();
    const parts = [];
    for (const [from, to] of chunks(pcm)) {
      postMessage({ type: 'run', percent: Math.floor(100 * from / pcm.length) });
      const samples = pcm.subarray(from, to);
      if (!audible(samples)) continue;
      const part = await recognize(engine, samples, language, splitChannel);
      for (const cue of part.cues) {
        cue.start += from / RATE;
        cue.end += from / RATE;
      }
      parts.push(part);
    }
    postMessage({ type: 'done', parts });
  } catch (error) {
    postMessage({ type: 'error', stage: engine ? 'run' : 'load' });
  }
};
