// Optional smoke test against the prepared local demo. See web/README.md.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const { chromium } = require('playwright');

async function check(browser) {
  const context = await browser.newContext({ acceptDownloads: true });
  const page = await context.newPage();
  const errors = [];
  const calls = [];
  page.on('pageerror', error => errors.push(error.message));
  context.on('request', request => {
    const url = new URL(request.url());
    if (url.protocol !== 'blob:' && url.protocol !== 'data:') {
      calls.push([request.method(), url.origin, url.pathname, url.search]);
    }
  });

  const base = 'http://127.0.0.1:' + (process.env.PORT || 8080);
  const sample = path.join(__dirname, '../assets/sample.wav');
  const expected = '我想问我在滨海新区有房。';

  async function run(transcript = expected) {
    await page.click('#run');
    await page.waitForSelector('#result:visible, #status.error', { timeout: 120000 });
    assert.ok(await page.isVisible('#result'), await page.textContent('#status'));
    const lines = await page.locator('.cue span').allTextContents();
    assert.ok(lines.length);
    if (transcript) assert.equal(lines.join(''), transcript);
  }
  async function save(extension) {
    const [file] = await Promise.all([
      page.waitForEvent('download'),
      page.click('#' + extension),
    ]);
    assert.ok(file.suggestedFilename().endsWith('.' + extension));
    return fs.readFile(await file.path(), 'utf8');
  }

  // A failed request and a broken WAV must both allow a fresh request.
  let attempts = 0;
  await page.route('**/assets/sample.wav', route => route.fulfill(++attempts === 1
    ? { status: 503 }
    : { contentType: 'audio/wav', body: 'not a WAV' }), { times: 2 });
  await page.goto(base);
  await page.waitForSelector('#status.error');
  assert.match(await page.textContent('#status'), /download the sample/i);
  assert.ok(await page.isDisabled('#run'));
  assert.ok(await page.isVisible('#sample'));
  await page.click('#locale');
  assert.equal(await page.textContent('#sample'), '重试示例');
  await page.click('#sample');
  await page.waitForSelector('#status.error');
  assert.match(await page.textContent('#status'), /解码/);
  await page.click('#locale');
  await page.click('#sample');
  await page.waitForSelector('#run:enabled');
  assert.ok(await page.isHidden('#sample'));
  await run();
  assert.equal((await save('txt')).trim(), expected);
  assert.match(await save('srt'), /00:00:0\d,\d{3} --> .*\n我/);
  assert.match(await save('vtt'), /^WEBVTT\n\n00:00:0\d\.\d{3} --> .*\n我/);
  await page.locator('.cue button').last().click();
  await page.waitForFunction(() => !document.querySelector('audio').paused);
  const count = calls.length;
  await context.setOffline(true);
  await page.setInputFiles('#file', sample);
  await page.waitForSelector('#result[hidden]', { state: 'attached' });
  await run();
  assert.ok(await page.isHidden('#channel'));
  const stereo = await fs.readFile(path.join(__dirname, '../example/alternating.wav'));
  const upload = () => page.setInputFiles('#file', {
    name: 'local.wav', mimeType: 'audio/wav', buffer: stereo,
  });
  await upload();
  await page.waitForSelector('#channel:visible');
  assert.equal(await page.inputValue('#channel'), 'mix');
  await page.selectOption('#channel', 'both');
  await run(null);
  const combined = await save('srt');
  const sides = await page.locator('.cue span').allTextContents();
  assert.deepEqual(sides.map(line => line.slice(0, 3)), ['[L]', '[R]', '[L]']);
  for (const [key, label] of [['left', '[L]'], ['right', '[R]']]) {
    await page.selectOption('#channel', key);
    await run(sides.filter(line => line.startsWith(label)).map(line => line.slice(4)).join(''));
  }
  // Zero just the right side of the sample’s PCM16 stereo WAV.
  for (let i = 46; i < stereo.length; i += 4) stereo.writeInt16LE(0, i);
  await upload();
  await page.waitForSelector('#channel:visible');
  assert.equal(await page.inputValue('#channel'), 'mix');
  await page.selectOption('#channel', 'right');
  assert.ok(await page.isHidden('#result'));
  await page.click('#run');
  await page.waitForSelector('#channel:enabled');
  assert.ok(await page.isHidden('#result'));
  assert.match(await page.textContent('#status'), /No speech on the right/);
  await page.selectOption('#channel', 'left');
  await run(null);
  const video = process.env.VIDEO_SAMPLE;
  if (video) {
    assert.match(await page.getAttribute('#file', 'accept'), /\.mp4/);
    await page.setInputFiles('#file', video);
    await page.waitForSelector('#video:visible');
    await run(null);
    await page.evaluate(() => { document.querySelector('video').textTracks[0].mode = 'disabled'; });
  }
  const first = page.locator('.cue textarea').first();
  const caption = '更正 <A & B>';
  await page.click('#edit');
  await first.fill(' ');
  assert.ok(await page.isDisabled('#apply'));
  assert.ok(await page.isDisabled('#run'));
  await first.fill(caption);
  await page.click('#locale');
  assert.equal(await first.inputValue(), caption);
  await page.click('#apply');
  await page.click('#edit');
  await first.fill('discard this change');
  await page.click('#cancel');
  assert.equal(await page.locator('.cue span').first().textContent(), caption);
  assert.ok((await save('txt')).startsWith(caption));
  assert.ok((await save('srt')).includes('\n' + caption + '\n'));
  const escaped = '更正 &lt;A &amp; B&gt;';
  assert.ok((await save('vtt')).includes('\n' + escaped + '\n'));
  if (video) {
    const native = await page.evaluate(() => {
      const track = document.querySelector('video').textTracks[0];
      const mode = track.mode;
      track.mode = 'showing';
      return [mode, track.cues[0].text, track.cues.length];
    });
    assert.deepEqual(native, ['disabled', escaped, await page.locator('.cue').count()]);
  }
  await page.click('#sample');
  await run();
  assert.ok(await page.isHidden('#video'));
  await page.evaluate(() => {
    document.querySelector('.cue button').click();
    document.querySelector('audio').pause();
  });
  await page.waitForFunction(() => document.querySelector('audio').paused);
  assert.equal(await page.textContent('#status'), '');
  assert.equal(calls.length, count);
  await context.setOffline(false);
  await page.reload();
  await run();
  assert.equal(calls.filter(([, , p]) => p.endsWith('.onnx')).length, 1);
  for (const [method, origin, , query] of calls) {
    assert.deepEqual([method, origin, query], ['GET', base, '']);
  }
  await page.goto(base + '/?demo=stereo');
  await page.waitForSelector('#result:visible');
  assert.equal(await save('srt'), combined);
  assert.deepEqual(errors, []);
  console.log('Sample, editing, downloads, playback, offline input and cached model passed.');
}

(async () => {
  const browser = await chromium.launch();
  try { await check(browser); } finally { await browser.close(); }
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
