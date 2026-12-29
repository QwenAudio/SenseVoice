// The portable build supplies local clips and a worker backed by the extracted files.
export const offline = false;

export async function readClip(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error('Clip unavailable');
  return response.blob();
}

export function createRecognizer() {
  return new Worker(new URL('./worker.mjs', import.meta.url), { type: 'module' });
}
