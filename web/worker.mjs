import { loadAssets } from './model.mjs';
import * as ort from './assets/ort.wasm.min.mjs';
import { features } from './features.mjs';
import { decode } from './decode.mjs';
import { chunks, audible, RATE } from './audio.mjs';

ort.env.wasm.numThreads = 1;
let engine;

async function load() {
  const { tokens, cmvn, model } = await loadAssets(ort);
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
