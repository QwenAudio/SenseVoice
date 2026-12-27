// This smoke test needs only the web/ files and a local HTTP server.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');

async function check(browser) {
  const page = await browser.newPage({ acceptDownloads: true });
  const base = 'http://127.0.0.1:' + (process.env.PORT || 8080);
  const requests = [];
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request => {
    if (request.url().startsWith('http')) requests.push(request.url());
  });
  await page.goto(base + '/?demo=video&lang=zh');
  await page.waitForSelector('#result:visible', { timeout: 10000 });
  assert.equal(await page.locator('.cue').count(), 3);
  assert.equal(await page.locator('#title').textContent(), '预存字幕');
  const clip = page.locator('#video');
  await clip.evaluate(video => video.play());
  assert.ok(await clip.evaluate(video => video.videoWidth > 0));
  const calls = requests.length;
  assert.equal(requests.filter(url => /\.(mp4|webm)$/.test(url)).length, 1);
  assert.ok(requests.every(url => url.startsWith(base + '/') && !url.includes('/assets/') && !url.endsWith('worker.mjs')));
  await page.context().setOffline(true);
  await page.click('#edit');
  await page.locator('.cue textarea').nth(1).fill('Changed!\nSecond line');
  await page.click('#apply');
  assert.equal(await page.locator('.cue span').nth(1).innerText(), 'Changed!\nSecond line');
  assert.equal(await clip.evaluate(video => video.textTracks[0].cues[1].text), 'Changed!\nSecond line');
  await page.click('#edit');
  assert.equal(await page.locator('.cue textarea').nth(1).inputValue(), 'Changed!\nSecond line');
  await page.click('#cancel');
  await page.click('#locale');
  assert.equal(await page.locator('#title').textContent(), 'Saved captions');
  for (const id of ['srt', 'vtt', 'txt', 'download-example']) {
    const [file] = await Promise.all([page.waitForEvent('download'), page.click('#' + id)]);
    const data = await fs.readFile(await file.path());
    if (id === 'download-example') {
      assert.match(file.suggestedFilename(), /^chapters\.(mp4|webm)$/);
      assert.ok(data.length > 50000);
    } else {
      assert.equal(file.suggestedFilename(), 'chapters.' + id);
      assert.ok(data.toString().includes(id === 'txt' ? 'Changed! Second line' : 'Changed!\nSecond line'));
    }
  }
  assert.equal(requests.length, calls);
  await page.setInputFiles('#file', { name: 'chapters.mp4', mimeType: 'video/mp4', buffer: Buffer.alloc(0) });
  assert.ok(await page.isHidden('#result'));
  assert.ok(await page.isHidden('#video-info'));
  assert.ok(await page.isVisible('#status.error'));
  await page.context().setOffline(false);
  await page.goto(base + '/?demo=stereo&lang=zh');
  await page.waitForSelector('#result:visible');
  assert.equal(await page.inputValue('#channel'), 'both');
  assert.equal(await page.getAttribute('#download-example', 'download'), 'alternating.wav');
  assert.ok(requests.some(url => url.endsWith('/example/alternating.wav')));
  assert.ok(requests.every(url => !url.includes('/assets/') && !url.endsWith('worker.mjs')));
  await page.context().setOffline(true);
  await page.click('#edit');
  assert.ok(await page.isDisabled('#channel'));
  await page.locator('textarea').nth(1).fill('Right\nside');
  await page.click('#apply');
  await page.selectOption('#channel', 'left');
  assert.ok(await page.isHidden('#result'));
  await page.selectOption('#channel', 'both');
  await page.click('#locale');
  assert.equal(await page.locator('.cue span').nth(1).textContent(), '[R] Right\nside');
  const [file] = await Promise.all([page.waitForEvent('download'), page.click('#srt')]);
  assert.equal(file.suggestedFilename(), 'alternating-both.srt');
  assert.ok((await fs.readFile(await file.path(), 'utf8')).includes('[R] Right\nside'));
  assert.deepEqual(errors, []);
  console.log('Video and stereo previews, offline edits, exports and file switch passed.');
}

(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || undefined });
  try { await check(browser); } finally { await browser.close(); }
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
