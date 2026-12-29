import { SIZE, validModel } from '../model-info.mjs';
import tokens from '../assets/tokens.json';
import cmvn from '../assets/cmvn.json';
import { glue, wasmSize, wasmHash } from 'offline-runtime';

function readAssets() {
  return new Promise((resolve, reject) => {
    const { port1, port2 } = new MessageChannel();
    const model = new Uint8Array(SIZE);
    const wasm = new Uint8Array(wasmSize);
    let m = 0, w = 0;
    port1.onmessage = ({ data }) => {
      const { name, bytes } = data;
      if (name === 'model' && m + bytes.length <= SIZE) {
        model.set(bytes, m);
        m += bytes.length;
        postMessage({ type: 'load', cached: true, percent: Math.floor(100 * m / SIZE) });
      } else if (name === 'wasm' && w + bytes.length <= wasmSize) {
        wasm.set(bytes, w);
        w += bytes.length;
      } else {
        port1.close();
        if (data.done && m === SIZE && w === wasmSize) resolve({ model, wasm });
        else reject(new Error('Incomplete offline files'));
      }
    };
    postMessage({ type: 'offline-assets' }, [port2]);
  });
}

export async function loadAssets(ort) {
  const { model, wasm } = await readAssets();
  const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', wasm));
  if (!hash.every((byte, i) => byte === wasmHash[i]) || !(await validModel(model))) {
    throw new Error('Offline file integrity check failed');
  }
  postMessage({ type: 'starting' });
  const mjs = URL.createObjectURL(new Blob([glue], { type: 'text/javascript' }));
  ort.env.wasm.wasmPaths = { mjs };
  ort.env.wasm.wasmBinary = wasm;
  return { model, tokens, cmvn };
}
