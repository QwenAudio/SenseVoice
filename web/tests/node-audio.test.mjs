import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { RATE, chunks } from '../audio.mjs';
import { splitPcm } from '../../examples/node/segments.mjs';

async function collect(parts, limit = 8) {
  const rows = [];
  for await (const row of splitPcm(parts, limit)) rows.push(row);
  return rows;
}

test('the browser keeps its 25 s default and other window limits use the same quiet cut', () => {
  const pcm = new Float32Array(26 * RATE).fill(0.25);
  assert.deepEqual([...chunks(pcm)], [[0, 22 * RATE], [22 * RATE, pcm.length]]);
  pcm.fill(0, 6 * RATE, 6.5 * RATE);
  const ranges = [...chunks(pcm, 8)];
  assert.ok(ranges[0][1] > 6 * RATE && ranges[0][1] < 6.5 * RATE);
  assert.equal(ranges[0][1], ranges[1][0]);
  assert.equal(ranges.at(-1)[1], pcm.length);
});

test('arbitrary byte packets, even inside one PCM16 sample, keep every sample exactly once', async () => {
  const count = 24 * RATE + 17;
  const data = Buffer.alloc(count * 2);
  for (let i = 0; i < count; i++) data.writeInt16LE(i % 65536 - 32768, i * 2);
  const parts = [data.subarray(0, 1), data.subarray(1, 3999), data.subarray(3999)];
  const rows = await collect(parts);
  let offset = 0;
  for (const { start, samples } of rows) {
    assert.equal(start, offset);
    assert.ok(samples.length > 0 && samples.length <= 8 * RATE);
    for (let i = 0; i < samples.length; i++, offset++) {
      assert.equal(samples[i], data.readInt16LE(offset * 2) / 32768);
    }
  }
  assert.equal(offset, count);
});

test('an exact window is not cut, and one more sample leaves a usable tail', async () => {
  const full = Buffer.alloc(8 * RATE * 2);
  const [row] = await collect([full]);
  assert.equal(row.samples.length, 8 * RATE);
  const rows = await collect([full, Buffer.alloc(2)]);
  assert.equal(rows.length, 2);
  assert.ok(rows[1].samples.length > 0.9 * RATE);
  assert.equal(rows[1].start + rows[1].samples.length, 8 * RATE + 1);
});

test('yields before EOF and stops reading while the consumer is paused', async () => {
  let reads = 0;
  async function* packets() {
    for (let i = 0; i < 1000; i++) {
      reads++;
      yield Buffer.alloc(2 * RATE);
    }
  }
  for await (const { start } of splitPcm(packets(), 8)) {
    assert.equal(start, 0);
    break;
  }
  assert.equal(reads, 9);
});

test('rejects partial samples, stream failures and unsafe window limits', async () => {
  assert.deepEqual(await collect([]), []);
  await assert.rejects(collect([Buffer.alloc(3)]), /PCM16/);
  async function* broken() {
    yield Buffer.alloc(3200);
    throw new Error('decoder failed');
  }
  await assert.rejects(collect(broken()), /decoder failed/);
  for (const limit of [0, 7, 8.5, 26, NaN, Infinity]) {
    await assert.rejects(collect([], limit), RangeError);
    assert.throws(() => [...chunks(new Float32Array(), limit)], RangeError);
  }
});

test('defaults to 12 seconds and agrees with in-memory splitting regardless of packet size', async () => {
  const data = Buffer.alloc(RATE * 2 * 65 + 2);
  for (let i = 0; i < data.length; i += 2) data.writeInt16LE((i % 3219) - 1650, i);
  const ref = Float32Array.from({ length: data.length / 2 }, (_, i) => data.readInt16LE(i * 2) / 32768);
  const parts = [];
  for (let i = 0; i < data.length; i += 1337) parts.push(data.subarray(i, i + 1337));
  const actual = [];
  for await (const { start, samples } of splitPcm(parts)) actual.push([start, start + samples.length]);
  assert.deepEqual(actual, [...chunks(ref, 12)]);
});

test('help and argument validation work before installing the recognizer', () => {
  const cli = fileURLToPath(new URL('../../examples/node/transcribe.mjs', import.meta.url));
  const run = (...args) => spawnSync(process.execPath, [cli, ...args], { encoding: 'utf8' });
  const help = run('--help');
  assert.equal(help.status, 0);
  assert.match(help.stdout, /--max-seconds/);
  for (const args of [[], ['a', 'b', '--language', 'ar'], ['a', 'b', '--max-seconds', '7']]) {
    const result = run(...args);
    assert.equal(result.status, 1);
    assert.equal(result.stdout, '');
    assert.match(result.stderr, /--max-seconds|8 to 25/);
  }
});
