import * as modelInfo from './model-info.mjs';

const MODEL = new URL('./assets/model_quant.onnx', import.meta.url).href;

async function resource(name) {
  const r = await fetch(new URL('./assets/' + name, import.meta.url));
  if (!r.ok) throw new Error('asset');
  return r.json();
}

// One buffer per load. Only the public model can enter this cache.
export async function weights({ SIZE, DIGEST, validModel }) {
  const bytes = new Uint8Array(SIZE);
  let count = 0, previous = -1;

  async function read(response, cached) {
    if (response.status === 200) {
      // A server that ignores Range has already sent us a fresh copy.
      count = 0;
      previous = -1;
    } else if (response.status !== 206 || !count ||
               response.headers.get('Content-Range')?.toLowerCase() !== `bytes ${count}-${SIZE - 1}/${SIZE}`) {
      response.body?.cancel().catch(() => {});
      throw new Error('model response');
    }

    const reader = response.body.getReader();
    while (true) {
      const { value, done } = await reader.read();
      if (done) return;
      if (count + value.length > SIZE) {
        reader.cancel().catch(() => {});
        throw new Error('size');
      }
      bytes.set(value, count);
      count += value.length;
      const percent = Math.floor(count * 100 / SIZE);
      if (percent !== previous) {
        postMessage({ type: 'load', percent, cached });
        previous = percent;
      }
    }
  }

  let cache, cached;
  try {
    cache = await caches.open('sensevoice-' + DIGEST);
    cached = await cache.match(MODEL);
  } catch (error) {
    // Cache Storage can be unavailable on embedded pages.
    if (error.name === 'AbortError') throw error;
  }
  if (cached) {
    try {
      await read(cached, true);
    } catch (error) {
      if (error.name === 'AbortError') throw error;
      count = 0;
    }
    if (count === SIZE && await validModel(bytes)) {
      postMessage({ type: 'starting' });
      return bytes;
    }
    try { await cache.delete(MODEL); } catch { /* A verified download can still replace it. */ }
    count = 0;
  }

  for (let attempt = 0; attempt < 3 && count < SIZE; attempt++) {
    if (attempt) await new Promise(resolve => setTimeout(resolve, 250 * attempt));
    const options = cached || attempt ? { cache: 'reload' } : {};
    if (count) options.headers = { Range: `bytes=${count}-` };
    try {
      await read(await fetch(MODEL, options), false);
    } catch (error) {
      // Fetch and stream failures can interrupt a valid prefix. Never retry a cancellation.
      if (error.name !== 'TypeError' && error.name !== 'NetworkError') throw error;
    }
  }
  if (count !== SIZE || !(await validModel(bytes))) throw new Error('integrity');
  postMessage({ type: 'starting' });
  if (cache) {
    try { await cache.put(MODEL, new Response(bytes)); } catch { /* Quota exceeded. */ }
  }
  return bytes;
}

export async function loadAssets(ort) {
  ort.env.wasm.wasmPaths = new URL('./assets/', import.meta.url).href;
  const [tokens, cmvn, model] = await Promise.all([
    resource('tokens.json'), resource('cmvn.json'), weights(modelInfo),
  ]);
  return { tokens, cmvn, model };
}
