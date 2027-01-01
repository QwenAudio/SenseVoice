import { chunks, windowSamples } from '../../web/audio.mjs';

// Decode mono 16 kHz signed little-endian PCM from any async iterable of Buffers.
// One sample of lookahead distinguishes a full final window from a longer file.
export async function* splitPcm(source, maxSeconds = 12) {
  const buffer = Buffer.alloc((windowSamples(maxSeconds) + 1) * 2);
  let used = 0;
  let start = 0;

  function take() {
    const pcm = new Float32Array(used / 2);
    for (let i = 0; i < pcm.length; i++) pcm[i] = buffer.readInt16LE(2 * i) / 32768;
    const [, end] = chunks(pcm, maxSeconds).next().value;
    const segment = { start, samples: pcm.subarray(0, end) };
    buffer.copyWithin(0, 2 * end, used);
    used -= 2 * end;
    start += end;
    return segment;
  }

  for await (const block of source) {
    let offset = 0;
    while (offset < block.length) {
      const count = Math.min(buffer.length - used, block.length - offset);
      buffer.set(block.subarray(offset, offset + count), used);
      offset += count;
      used += count;
      if (used === buffer.length) yield take();
    }
  }
  if (used % 2) throw new Error('Truncated PCM16 sample');
  if (used) yield take();
}
