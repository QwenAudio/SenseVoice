import assert from 'node:assert/strict';
import test from 'node:test';
import { applyEdits, toSrt, toVtt, vttText } from '../decode.mjs';

const cue = (text, start = 0) => ({ start, end: start + 0.7, text });

test('a WebVTT file uses literal text, timestamps with dots and blank separators', () => {
  assert.equal(toVtt([cue('A & <b> --> B'), cue('你好。', 59.9998)]),
    'WEBVTT\n\n00:00:00.000 --> 00:00:00.700\nA &amp; &lt;b&gt; --&gt; B\n\n' +
    '00:01:00.000 --> 00:01:00.700\n你好。\n');
  assert.equal(vttText('<i> &lt;'), '&lt;i&gt; &amp;lt;');
});

test('edits preserve word spacing, punctuation and offsets across chunks', () => {
  const parts = [
    { text: 'Yes. Yes.', cues: [cue('Yes.'), cue('Yes.', 1)] },
    { text: '你好！继续。', cues: [cue('你好！', 6), cue('继续。', 7)] },
    { text: 'Plain', cues: [] },
  ];
  const copy = structuredClone(parts);
  const changed = applyEdits(parts, ['Yes.', ' No.\r\nMaybe. ', '可以！', '继续。']);
  assert.deepEqual(changed.map(p => p.text), ['Yes. No. Maybe.', '可以！继续。', 'Plain']);
  assert.equal(changed[1].cues[0].start, 6);
  assert.ok(toSrt(changed[0].cues).includes('No.\nMaybe.'));
  assert.equal(applyEdits(changed, ['A', 'B', 'C', 'D'])[0].text, 'A B');
  assert.deepEqual(parts, copy);
});

test('manual line breaks survive repeated edits without splitting cues or changing TXT', () => {
  const parts = [{ text: '甲乙。甲乙。', cues: [cue('甲乙。'), cue('甲乙。', 1)] }];
  const wrapped = applyEdits(parts, [' 甲\r\n \r\n乙。 ', '甲乙。']);
  assert.equal(wrapped[0].text, parts[0].text);
  assert.equal(toSrt(wrapped[0].cues),
    '1\n00:00:00,000 --> 00:00:00,700\n甲\n乙。\n\n2\n00:00:01,000 --> 00:00:01,700\n甲乙。\n');
  const again = applyEdits(wrapped, ['A & B\n<C>', '好。']);
  assert.equal(again[0].text, 'A & B <C>好。');
  assert.ok(toVtt(again[0].cues).includes('A &amp; B\n&lt;C&gt;\n\n00:00:01.000'));
  assert.deepEqual(applyEdits(again, ['甲乙。', '甲乙。']), parts);
});

test('empty or missing lines cannot silently remove a cue', () => {
  const parts = [{ text: 'Before', cues: [cue('Before')] }];
  assert.throws(() => applyEdits(parts, [' \n']), RangeError);
  assert.throws(() => applyEdits(parts, []), RangeError);
  assert.equal(parts[0].cues[0].text, 'Before');
});
