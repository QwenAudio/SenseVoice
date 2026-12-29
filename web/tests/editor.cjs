// Serve web/ on localhost and run node tests/editor.cjs. No model assets needed.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const { chromium } = require('playwright');
const base = 'http://127.0.0.1:' + (process.env.PORT || 8080);
const srt = '1\n00:00:00,400 --> 00:00:01,540\n这并不是告别，\n\n' +
  '2\n00:00:03,160 --> 00:00:04,780\nFirst & second\n\n' +
  '3\n00:00:06,280 --> 00:00:07,720\n也是新篇章的开始。\n';
const file = (name, text) => ({ name, mimeType: 'text/plain', buffer: Buffer.from(text) });

async function test(browser, lang, width) {
  const page = await browser.newPage({ viewport: { width, height: 850 } });
  page.setDefaultTimeout(6000);
  const requests = [], errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('request', req => { if (/^https?:/.test(req.url())) requests.push(req.url()); });
  await page.goto(base + '/?demo=edit&lang=' + lang);
  await page.waitForSelector('#open-subtitles:visible');
  assert.ok(requests.every(url => url.startsWith(base + '/') && !/worker|assets|example\//.test(url)));
  const before = requests.length;
  await page.context().setOffline(true);
  const input = page.locator('#subtitles');
  const lines = page.locator('.cue span');
  const clip = page.locator('#video');
  const download = async ext => {
    const [dl] = await Promise.all([page.waitForEvent('download'), page.click('#' + ext)]);
    assert.equal(dl.suggestedFilename(), 'recording-edited.' + ext);
    return fs.readFile(await dl.path(), 'utf8');
  };
  await input.setInputFiles(file('recording.srt', srt));
  await lines.first().waitFor();
  assert.equal(await lines.count(), 3);
  assert.equal(await download('srt'), srt);
  assert.equal(await page.locator('.cue button').first().isDisabled(), true);
  await page.locator('#file').setInputFiles('example/chapters.webm');
  await page.waitForFunction(() => document.querySelector('#video')?.readyState > 0);
  await page.locator('.cue button').nth(1).click();
  await page.waitForFunction(() => document.querySelector('#video').textTracks[0]?.activeCues?.length);
  await clip.evaluate(el => { el.pause(); el.currentTime = 4; });
  await page.click('#edit');
  assert.equal(await page.locator('#open-subtitles').isDisabled(), true);
  const edit = page.locator('textarea').nth(1);
  await edit.fill('New & text\nsecond');
  await page.click('#locale');
  assert.equal(await edit.inputValue(), 'New & text\nsecond');
  await page.click('#apply');
  assert.equal(await lines.nth(1).innerText(), 'New & text\nsecond');
  assert.equal(await clip.evaluate(el => el.textTracks[0].cues[1].text), 'New &amp; text\nsecond');
  const vtt = await download('vtt');
  assert.ok(vtt.includes('00:00:03.160 --> 00:00:04.780\nNew &amp; text\nsecond'));
  assert.ok((await download('txt')).includes('New & text second'));
  for (const bad of ['oops', Buffer.from([255]), 'x'.repeat(1000001)]) {
    await input.setInputFiles(file('bad.srt', bad));
    await page.waitForFunction(() => document.querySelector('#import-error').textContent);
    assert.equal(await lines.nth(1).innerText(), 'New & text\nsecond');
  }
  page.on('dialog', d => d.accept());
  await input.setInputFiles(file('copy.vtt', vtt));
  await page.waitForFunction(() => document.querySelector('#caption-name').textContent.includes('copy.vtt'));
  assert.equal(await lines.nth(1).innerText(), 'New & text\nsecond');
  await page.click('#edit');
  await edit.evaluate(el => el.setSelectionRange(5, 5));
  await page.locator('.split').nth(1).click();
  assert.equal(await page.locator('textarea').count(), 4);
  await page.click('#cancel');
  assert.equal(await lines.count(), 3);
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1));
  assert.equal(requests.length, before);
  assert.deepEqual(errors, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    await test(browser, 'en', 1365);
    await test(browser, 'zh', 360);
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
