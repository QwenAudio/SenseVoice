// Browsers cannot fetch() adjacent file: URLs. Load the extracted data in
// small classic scripts on demand, then transfer each buffer to the worker.
import { clips, assets, workerSource } from 'offline-files';

export const offline = true;
document.getElementById('extract')?.remove();

function unpack(encoded) {
  if (Uint8Array.fromBase64) return Uint8Array.fromBase64(encoded);
  const text = atob(encoded);
  const bytes = new Uint8Array(text.length);
  for (let i = 0; i < text.length; i++) bytes[i] = text.charCodeAt(i);
  return bytes;
}

export async function readClip(path) {
  const { data, type } = clips[path];
  return new Blob([unpack(data)], { type });
}

function readBlock(path, signal) {
  return new Promise((resolve, reject) => {
    const script = document.createElement('script');
    function finish() {
      signal.removeEventListener('abort', finish);
      script.remove();
      if (script.block) resolve(script.block);
      else reject(new Error('Missing offline data'));
    }
    script.src = path;
    script.onload = script.onerror = finish;
    signal.addEventListener('abort', finish, { once: true });
    document.head.append(script);
  });
}

async function sendFiles(port, signal) {
  try {
    for (const [name, files] of Object.entries(assets)) {
      for (const path of files) {
        if (signal.aborted) return;
        const bytes = unpack(await readBlock(path, signal));
        port.postMessage({ name, bytes }, [bytes.buffer]);
      }
    }
    port.postMessage({ done: true });
  } catch {
    if (!signal.aborted) port.postMessage({ error: true });
  } finally {
    port.close();
  }
}

export function createRecognizer() {
  const url = URL.createObjectURL(new Blob([workerSource], { type: 'text/javascript' }));
  // A module worker can fail CORS checks on the opaque origin of a file: page.
  const worker = new Worker(url);
  const controller = new AbortController();
  const terminate = worker.terminate.bind(worker);
  worker.terminate = () => {
    controller.abort();
    URL.revokeObjectURL(url);
    terminate();
  };
  worker.addEventListener('message', event => {
    if (event.data.type === 'offline-assets') {
      event.stopImmediatePropagation();
      sendFiles(event.ports[0], controller.signal);
    }
  });
  return worker;
}
