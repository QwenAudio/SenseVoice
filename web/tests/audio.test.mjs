import { test } from 'node:test';
import assert from 'node:assert/strict';
import { RATE, MAX_SECONDS, audioTracks, audible, chunks } from '../audio.mjs';

test('cuts at a pause and never skips or repeats samples', () => {
  const pcm = new Float32Array(32 * RATE).fill(0.3);
  pcm.fill(0, 17 * RATE, 17.5 * RATE);
  const [[first, gap], [next, last]] = [...chunks(pcm)];
  assert.equal(first, 0);
  assert.ok(gap > 17 * RATE && gap < 17.5 * RATE);
  assert.equal(next, gap);
  assert.equal(last, pcm.length);
});

test('short audio stays intact and long tails retain at least three seconds', () => {
  for (const n of [0.5, 25, 25.01, 55, 121, MAX_SECONDS]) {
    const pcm = new Float32Array(n * RATE);
    const ranges = [...chunks(pcm)];
    let offset = 0;
    for (const [a, b] of ranges) {
      assert.equal(a, offset);
      assert.ok(b - a <= 25 * RATE);
      assert.ok(n < 3 || b - a >= 3 * RATE);
      offset = b;
    }
    assert.equal(offset, pcm.length);
    if (n <= 25) assert.equal(ranges.length, 1);
  }
});

test('skip digital silence but retain audio near the end', () => {
  const pcm = new Float32Array(RATE * 3 + 99);
  assert.equal(audible(pcm), false);
  pcm.fill(0.05, pcm.length - 50);
  assert.equal(audible(pcm), true);
});

test('only stereo offers isolated tracks, even if the mix cancels to silence', () => {
  const left = new Float32Array([0.5, -0.25]);
  const right = new Float32Array([-0.5, 0.25]);
  const blank = new Float32Array(2);
  const tracks = (...samples) => audioTracks({
    length: 2, numberOfChannels: samples.length, getChannelData: i => samples[i],
  });
  assert.deepEqual(tracks(left), { mix: left });
  assert.deepEqual(Object.keys(tracks(left, right, blank)), ['mix']);
  assert.deepEqual(tracks(left, right), { mix: blank, left, right });
  const call = tracks(left, blank);
  assert.equal(audible(call.right), false);
  assert.equal(audible(call.left), true);
  assert.deepEqual(call.mix, new Float32Array([0.25, -0.125]));
});
