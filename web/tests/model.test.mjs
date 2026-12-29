import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import test from 'node:test';
import { weights } from '../model.mjs';

const model = Uint8Array.of(4, 8, 15, 16, 23, 42);
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const info = { SIZE: model.length, DIGEST: hash(model), validModel: bytes => hash(bytes) === info.DIGEST };
const url = new URL('../assets/model_quant.onnx', import.meta.url).href;

function serve(t, responses, cache) {
  const ranges = [], events = [];
  t.mock.method(globalThis, 'fetch', async (path, options) => {
    assert.equal(path, url);
    assert.equal(options?.body, undefined);
    ranges.push(new Headers(options?.headers).get('Range'));
    const next = responses.shift();
    if (next instanceof Error) throw next;
    assert.ok(next, 'unexpected network request');
    return next;
  });
  globalThis.postMessage = event => events.push(event);
  if (cache) globalThis.caches = { open: async key => {
    assert.equal(key, 'sensevoice-' + info.DIGEST);
    return cache;
  } };
  t.after(() => { delete globalThis.caches; delete globalThis.postMessage; });
  return { ranges, events };
}

function partial(start, range = 'bytes ' + start + '-5/6') {
  return new Response(model.slice(start), { status: 206, headers: { 'Content-Range': range } });
}

function interrupted(error) {
  return new Response(new ReadableStream({
    pull(controller) {
      if (this.sent) return controller.error(error);
      controller.enqueue(model.slice(0, 2));
      this.sent = true;
    },
  }));
}

test('a broken stream and short read resume at exact byte offsets', async t => {
  const middle = new Response(model.slice(2, 4), { status: 206, headers: { 'Content-Range': 'bytes 2-5/6' } });
  const { ranges, events } = serve(t, [interrupted(new TypeError('network')), middle, partial(4)]);
  assert.deepEqual(await weights(info), model);
  assert.deepEqual(ranges, [null, 'bytes=2-', 'bytes=4-']);
  assert.deepEqual(events.filter(e => e.type === 'load').map(e => e.percent), [33, 66, 100]);
  assert.equal(events.at(-1).type, 'starting');
});

test('a full response to Range replaces the partial buffer, even without Cache Storage', async t => {
  const { ranges } = serve(t, [new Response('XX'), new Response(model)]);
  assert.deepEqual(await weights(info), model);
  assert.deepEqual(ranges, [null, 'bytes=2-']);
});

test('initial connection failure retries without an empty Range', async t => {
  const { ranges } = serve(t, [new TypeError('network'), new Response(model)]);
  assert.deepEqual(await weights(info), model);
  assert.deepEqual(ranges, [null, null]);
});

test('stalled downloads have a finite retry budget', async t => {
  const { ranges } = serve(t, Array.from({ length: 3 }, () => new Response('')));
  await assert.rejects(weights(info));
  assert.deepEqual(ranges, [null, null, null]);
});

test('cancellation, HTTP errors and oversized responses are final', async t => {
  const abort = new DOMException('Stopped', 'AbortError');
  const { ranges } = serve(t, [abort, interrupted(abort), new Response('', { status: 403 }), new Response('toolong')]);
  await assert.rejects(weights(info), { name: 'AbortError' });
  await assert.rejects(weights(info), { name: 'AbortError' });
  await assert.rejects(weights(info));
  await assert.rejects(weights(info));
  assert.deepEqual(ranges, [null, null, null, null]);
});

for (const range of ['bytes 1-5/6', 'bytes 2-5/7', 'bytes 2-6/6', '']) {
  test('reject a mismatched or absent range: ' + range, async t => {
    const { ranges } = serve(t, [new Response(model.slice(0, 2)), partial(2, range)]);
    await assert.rejects(weights(info));
    assert.deepEqual(ranges, [null, 'bytes=2-']);
  });
}

test('a cache hit avoids the network and reports cached progress', async t => {
  const { ranges, events } = serve(t, [], { match: async () => new Response(model) });
  assert.deepEqual(await weights(info), model);
  assert.deepEqual(ranges, []);
  assert.deepEqual(events, [{ type: 'load', percent: 100, cached: true }, { type: 'starting' }]);
});

test('corrupt and truncated cache entries are removed and replaced with verified bytes', async t => {
  const calls = [];
  const bad = [new Response('broken'), new Response('bad')];
  const { ranges } = serve(t, [new Response(model), new Response(model)], {
    match: async () => bad.shift(),
    delete: async key => calls.push(['delete', key]),
    put: async (key, value) => calls.push(['put', key, new Uint8Array(await value.arrayBuffer())]),
  });
  for (let i = 0; i < 2; i++) assert.deepEqual(await weights(info), model);
  assert.deepEqual(ranges, [null, null]);
  assert.deepEqual(calls, [['delete', url], ['put', url, model], ['delete', url], ['put', url, model]]);
});

test('wrong digest after resuming never starts the model or writes to cache', async t => {
  const put = t.mock.fn();
  const { events, ranges } = serve(t, [new Response('XX'), partial(2)], { match: async () => undefined, put });
  await assert.rejects(weights(info), /integrity/);
  assert.deepEqual(ranges, [null, 'bytes=2-']);
  assert.equal(put.mock.callCount(), 0);
  assert.ok(events.every(e => e.type !== 'starting'));
});

test('failed cache reads and writes do not prevent a verified download', async t => {
  const remove = t.mock.fn(async () => { throw new Error('read only'); });
  const save = t.mock.fn(async () => { throw new Error('quota'); });
  const { ranges, events } = serve(t, [new Response(model)], {
    match: async () => interrupted(new TypeError('cache read')),
    delete: remove,
    put: save,
  });
  assert.deepEqual(await weights(info), model);
  assert.deepEqual(ranges, [null]);
  assert.equal(remove.mock.callCount(), 1);
  assert.equal(save.mock.callCount(), 1);
  assert.deepEqual(events.map(e => e.cached), [true, false, undefined]);
});

test('an aborted cache read must not trigger a new download', async t => {
  const { ranges } = serve(t, [], {
    match: async () => interrupted(new DOMException('Stopped', 'AbortError')),
  });
  await assert.rejects(weights(info), { name: 'AbortError' });
  assert.deepEqual(ranges, []);
});
