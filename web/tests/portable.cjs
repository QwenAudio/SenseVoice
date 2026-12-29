// Run node tests/portable.cjs /path/to/extracted to test the actual file:// app.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');

async function save(page, type, name) {
  const [file] = await Promise.all([
    page.waitForEvent('download'),
    page.click('#' + type),
  ]);
  assert.equal(file.suggestedFilename(), name + '.' + type);
  return fs.readFile(await file.path(), 'utf8');
}

async function transcribe(page) {
  await page.click('#run');
  await page.waitForSelector('#result:visible, #status.error', { timeout: 180000 });
  assert.ok(await page.isVisible('#result'), await page.textContent('#status'));
  const lines = await page.locator('.cue span').allTextContents();
  assert.ok(lines.length);
  return lines.join('');
}

async function check(browser, folder) {
  const context = await browser.newContext({ offline: true, acceptDownloads: true });
  const network = [], errors = [];
  context.on('request', request => {
    if (/^https?:/.test(request.url())) network.push(request.url());
  });
  context.on('page', page => {
    page.on('pageerror', error => errors.push(error.message));
    page.on('websocket', socket => network.push(socket.url()));
  });

  const page = await context.newPage();
  const url = pathToFileURL(path.resolve(folder, 'index.html')).href;
  await page.goto(url);
  assert.equal(await page.evaluate(() => navigator.onLine), false);
  const sample = '我想问我在滨海新区有房。';
  assert.equal(await transcribe(page), sample);
  assert.equal((await save(page, 'txt', 'sensevoice')).trim(), sample);

  // A different recording must replace the built-in sample without a network fetch.
  const wav = await fs.readFile(path.join(__dirname, '../example/alternating.wav'));
  await page.setInputFiles('#file', { name: 'local clip.wav', mimeType: 'audio/wav', buffer: wav });
  await page.waitForSelector('#channel:visible');
  const text = await transcribe(page);
  assert.notEqual(text, sample);
  assert.match(text, /告别/);
  const srt = await save(page, 'srt', 'local clip');
  assert.match(srt, /^1\n00:00:/);
  assert.equal(await transcribe(page), text);
  assert.equal(await save(page, 'srt', 'local clip'), srt);
  assert.match(await save(page, 'vtt', 'local clip'), /^WEBVTT\n\n00:00:/);

  await page.click('#locale');
  const [editor] = await Promise.all([page.waitForEvent('popup'), page.click('#editor')]);
  await editor.waitForSelector('#open-subtitles:visible');
  assert.equal(editor.url(), url + '?demo=edit&lang=zh');
  assert.equal(await editor.textContent('#open-subtitles'), '打开字幕');
  await editor.setInputFiles('#subtitles', {
    name: 'local clip.srt', mimeType: 'text/plain', buffer: Buffer.from(srt),
  });
  await editor.click('#edit');
  const first = editor.locator('.cue textarea').first();
  await first.fill('校对完成');
  await editor.click('#locale');
  assert.equal(await first.inputValue(), '校对完成');
  await editor.click('#apply');
  assert.match(await save(editor, 'srt', 'local clip-edited'), /\n校对完成\n/);

  const [preview] = await Promise.all([editor.waitForEvent('popup'), editor.click('#try-clip')]);
  await preview.waitForSelector('#result:visible');
  assert.equal(preview.url(), url + '?demo=video');
  assert.equal(await preview.locator('.cue').count(), 3);
  await preview.locator('#video').evaluate(video => video.play());
  await preview.waitForFunction(() => document.querySelector('#video').currentTime > 0);
  assert.deepEqual(errors, []);
  assert.deepEqual(network, []);
  await context.close();
  console.log('Offline sample, repeated local transcription, exports, editing and video playback passed.');
}

(async () => {
  if (!process.argv[2]) throw new Error('Pass the extracted folder containing index.html.');
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH });
  try { await check(browser, process.argv[2]); } finally { await browser.close(); }
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
