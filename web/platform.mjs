// The portable build supplies local clips and a worker backed by the extracted files.
export const offline = false;

export async function readClip(path, reload = false) {
  // A failed sample can be a cacheable HTTP 200 with invalid audio.
  const response = reload
    ? await fetch(new URL(path, import.meta.url), { cache: 'reload' })
    : await fetch(path);
  if (!response.ok) throw new Error('Clip unavailable');
  return response.blob();
}

export function createRecognizer() {
  return new Worker(new URL('./worker.mjs', import.meta.url), { type: 'module' });
}
