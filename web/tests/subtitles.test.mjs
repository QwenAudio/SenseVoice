import assert from 'node:assert/strict';
import test from 'node:test';
import { toSrt, toVtt } from '../decode.mjs';
import { parseSubtitles } from '../subtitles.mjs';

test('SRT and WebVTT round-trip multilingual captions, line breaks and overlapping turns', () => {
  const cues = [
    { start: 0, end: 1.54, text: '[L] 你好，\n世界！' },
    { start: 0.975, end: 1.035, text: '[R] A &lt; B & 1 < 2' },
    { start: 360001.002, end: 360003, text: 'مرحبا 👋' },
  ];
  for (const encode of [toSrt, toVtt]) {
    assert.deepEqual(parseSubtitles('\uFEFF' + encode(cues).replaceAll('\n', '\r\n')), cues);
  }
});

test('FunASR SRT and its FFmpeg WebVTT conversion have the same timings', () => {
  const expected = [
    { start: 0.4, end: 1.54, text: '这并不是告别，' },
    { start: 3.16, end: 4.78, text: '这是一个篇章的结束，' },
  ];
  const srt = '1\n00:00:00,400 --> 00:00:01,540\n这并不是告别，\n\n' +
    '2\n00:00:03,160 --> 00:00:04,780\n这是一个篇章的结束，';
  const vtt = 'WEBVTT\n\n00:00.400 --> 00:01.540\n这并不是告别，\n\n' +
    '00:03.160 --> 00:04.780\n这是一个篇章的结束，';
  assert.deepEqual(parseSubtitles(srt), expected);
  assert.deepEqual(parseSubtitles(vtt), expected);
});

test('optional identifiers do not become caption text and only WebVTT decodes escapes', () => {
  const text = '<b> &lt; --> B';
  const cues = [{ start: 1, end: 2, text }];
  assert.deepEqual(parseSubtitles('WEBVTT\n\ncue A\n00:01.000 --> 00:02.000\n&lt;b&gt; &amp;lt; --&gt; B'), cues);
  assert.deepEqual(parseSubtitles(toVtt(cues)), cues);
  assert.equal(parseSubtitles('00:00:01,000 --> 00:00:02,000\n&lt;')[0].text, '&lt;');
});

test('a bad block fails the whole import instead of dropping text, styling or timestamps', () => {
  const first = '00:00:00,000 --> 00:00:01,000\none';
  const second = '00:00:01,000 --> 00:00:02,000\ntwo';
  for (const input of [
    '', ' ', '1', 'WEBVTT\n\n', 'WEBVTT\n00:00.000 --> 00:01.000\ntext',
    '00:00:00,000 --> 00:00:00,000\nzero', '00:00:02,000 --> 00:00:01,000\nbackwards',
    '00:60:00,000 --> 01:00:01,000\nminute', '00:00:00,000 --> 00:00:60,000\nsecond',
    'WEBVTT\n\n00:00.000 --> 00:01.000 align:end\ntext',
    'WEBVTT\n\n00:00.000 --> 00:01.000\n<i>styled</i>',
    'WEBVTT\n\nNOTE a comment\n\n00:00.000 --> 00:01.000\ntext',
    'WEBVTT\n\n00:00.000 --> 00:01.000\n&nbsp;', 'WEBVTT\n\n00:00.000 --> 00:01.000\n&unknown;',
    first + '\n\nbroken', first + '\n' + second, first + '\n\n' + second.replace('two', '  '),
    first + '\0', second + '\n\n' + first, first + '\n\n' + second.replace('two', '<b>two</b>'),
  ]) assert.throws(() => parseSubtitles(input), RangeError, input);
});

test('the import limit counts cues rather than identifiers or text lines', () => {
  const block = '00:00:00,000 --> 00:00:01,000\nA\nB\n\n';
  assert.equal(parseSubtitles(block.repeat(2000)).length, 2000);
  assert.throws(() => parseSubtitles(block.repeat(2001)), RangeError);
});
