import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import { toSrt, toVtt } from '../decode.mjs';
import { loadPreview } from '../example.mjs';

function serveClips(t) {
  return t.mock.method(globalThis, 'fetch', async path => {
    assert.match(path, /^\.\/example\/chapters\.(mp4|webm)$/);
    return new Response(await readFile(new URL('../' + path, import.meta.url)));
  });
}

for (const [ext, end, start] of [['mp4', '100', '240'], ['webm', '160', '180']]) {
  test('saved captions match the ' + ext + ' transcript', async t => {
    const fetch = serveClips(t);
    const video = { canPlayType: type => type.startsWith('video/' + ext) ? 'probably' : '' };
    const { name, parts, decoded } = await loadPreview(video, blob => blob.size);
    assert.equal(name, 'chapters.' + ext);
    assert.ok(decoded > 0);
    assert.equal(fetch.mock.callCount(), 1);
    assert.equal(parts[0].text, '这并不是告别，这是一个篇章的结束，也是新篇章的开始。');
    const { cues } = parts[0];
    const rows = [
      '00:00:00.420 --> 00:00:02.' + end + '\n这并不是告别，',
      '00:00:03.' + start + ' --> 00:00:05.340\n这是一个篇章的结束，',
      '00:00:06.300 --> 00:00:08.810\n也是新篇章的开始。',
    ];
    assert.equal(toVtt(cues).trim(), 'WEBVTT\n\n' + rows.join('\n\n'));
    assert.equal(toSrt(cues).trim(), rows.map((row, i) => (i + 1) + '\n' + row.replaceAll('.', ',')).join('\n\n'));
  });
}

test('if the first audio track cannot be decoded, try the other encoding', async t => {
  const fetch = serveClips(t);
  const { name } = await loadPreview({ canPlayType: () => 'maybe' }, blob => {
    if (fetch.mock.callCount() === 1) throw new Error('unsupported codec');
    return blob.size;
  });
  assert.equal(name, 'chapters.webm');
  assert.equal(fetch.mock.callCount(), 2);
});

test('unsupported video fails without fetching anything', async t => {
  const fetch = serveClips(t);
  await assert.rejects(loadPreview({ canPlayType: () => '' }), /unavailable/);
  assert.equal(fetch.mock.callCount(), 0);
});
