import { SIZE, DIGEST, validModel } from './model-info.mjs';

const MODEL = new URL('./assets/model_quant.onnx', import.meta.url).href;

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
  if (count !== SIZE || !(await validModel(bytes))) {
    if (cached) await cache.delete(MODEL).catch(() => {});
    throw new Error('integrity');
  }
  postMessage({ type: 'starting' });
  if (!cached && cache) {
    try { await cache.put(MODEL, new Response(bytes)); } catch { /* Quota exceeded. */ }
  }
  return bytes;
}

export async function loadAssets(ort) {
  ort.env.wasm.wasmPaths = new URL('./assets/', import.meta.url).href;
  const [tokens, cmvn, model] = await Promise.all([
    resource('tokens.json'), resource('cmvn.json'), weights(),
  ]);
  return { tokens, cmvn, model };
}
