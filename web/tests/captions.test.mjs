import assert from 'node:assert/strict';
import test from 'node:test';
import { applyEdits, mergeChannels, splitCaption, toSrt, toVtt, vttText } from '../decode.mjs';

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

test('correcting punctuation before or after wrapping gives the same transcript', () => {
  const text = '这是一个篇章的结束，';
  const parts = [{ text, cues: [cue(text)] }];
  const wrapped = applyEdits(parts, ['这是一个\n篇章的结束，']);
  const corrected = applyEdits(parts, ['这是一个篇章的结束。']);
  const lines = ['这是一个\n篇章的结束。'];
  const result = applyEdits(wrapped, lines);
  assert.equal(result[0].text, corrected[0].text);
  assert.deepEqual(result, applyEdits(corrected, lines));

  const spaced = applyEdits([{ text: 'One two', cues: [cue('One two')] }], ['One\ntwo']);
  assert.equal(applyEdits(spaced, ['One\ntwo.'])[0].text, 'One two.');
});

test('empty or missing lines cannot silently remove a cue', () => {
  const parts = [{ text: 'Before', cues: [cue('Before')] }];
  assert.throws(() => applyEdits(parts, [' \n']), RangeError);
  assert.throws(() => applyEdits(parts, []), RangeError);
  assert.equal(parts[0].cues[0].text, 'Before');
});

test('a split keeps the transcript and neighbors and shares one rounded millisecond boundary', () => {
  const parts = [
    { text: 'Before', cues: [cue('Before')] },
    { text: 'Untimed', cues: [] },
    { text: 'Yes. Yes. No!', language: 'en', cues: [cue('Yes.', 1), cue('Yes. No!', 2)] },
  ];
  const copy = structuredClone(parts);
  const split = splitCaption(parts, 2, 4, 2.3456);
  assert.deepEqual(parts, copy);
  assert.deepEqual(split.slice(0, 2), parts.slice(0, 2));
  assert.equal(split[2].text, 'Yes. Yes. No!');
  assert.equal(split[2].language, 'en');
  const [previous, first, second] = split[2].cues;
  assert.deepEqual(previous, cue('Yes.', 1));
  assert.equal(first.end, 2.346);
  assert.equal(second.start, first.end);
  assert.equal(toSrt(split[2].cues.slice(1)),
    '1\n00:00:02,000 --> 00:00:02,346\nYes.\n\n2\n00:00:02,346 --> 00:00:02,700\nNo!\n');
  assert.equal(toVtt(split[2].cues.slice(1)),
    'WEBVTT\n\n00:00:02.000 --> 00:00:02.346\nYes.\n\n00:00:02.346 --> 00:00:02.700\nNo!\n');
  assert.equal(applyEdits(split, ['Before', 'Yes.', 'Maybe.', 'Later.'])[2].text, 'Yes. Maybe. Later.');
});

test('splitting wrapped captions uses the textarea cursor and preserves plain text across edits', () => {
  const parts = [{ text: '甲乙😀丙丁。', cues: [cue('甲乙😀丙丁。')] }];
  const wrapped = applyEdits(parts, ['甲\n乙😀丙丁。']);
  const split = splitCaption(wrapped, 0, '甲\n乙😀'.length, 0.4);
  assert.deepEqual(split[0].cues.map(c => c.text), ['甲\n乙😀', '丙丁。']);
  assert.equal(split[0].text, '甲乙😀丙丁。');
  assert.equal(applyEdits(split, ['甲\n乙😀', '再见。'])[0].text, '甲乙😀再见。');

  const english = applyEdits([{ text: 'A B C', cues: [cue('A B C')] }], ['A\nB C']);
  const again = splitCaption(english, 0, 3, 0.5);
  assert.equal(applyEdits(again, ['A\nB', 'D'])[0].text, 'A B D');
});

test('split call captions stay in time order across overlapping channels', () => {
  const parts = mergeChannels(
    [{ text: 'Hello there', cues: [cue('Hello there')] }],
    [{ text: 'Hi', cues: [cue('Hi', 0.2)] }],
  );
  const copy = structuredClone(parts);
  const split = splitCaption(parts, 0, 5, 0.4);
  assert.deepEqual(parts, copy);
  assert.deepEqual(split.map(p => [p.channel, p.text, p.cues.length]), [
    ['L', 'Hello', 1], ['R', 'Hi', 1], ['L', 'there', 1],
  ]);
  assert.deepEqual(split[1], parts[1]);
  assert.equal(split[0].cues[0].end, 0.4);
  assert.equal(split[2].cues[0].start, 0.4);
  assert.equal(split[2].cues[0].end, 0.7);
  assert.deepEqual(applyEdits(split, ['One', 'Two', 'Three']).map(p => p.text), ['One', 'Two', 'Three']);
});

test('invalid splits cannot discard text, break a surrogate pair or create empty intervals', () => {
  const parts = [{ text: 'A😀B', cues: [cue('A😀B', 1)] }];
  const copy = structuredClone(parts);
  for (const offset of [-1, 0, 0.5, 2, 4, 5, NaN]) {
    assert.throws(() => splitCaption(parts, 0, offset, 1.3), RangeError);
  }
  for (const text of [' A', 'A ']) {
    assert.throws(() => splitCaption([{ text, cues: [cue(text)] }], 0, 1, 0.3), RangeError);
  }
  for (const time of [0, 1, 1.0004, 1.6996, 1.7, 2, NaN, Infinity]) {
    assert.throws(() => splitCaption(parts, 0, 1, time), RangeError);
  }
  for (const index of [-1, 1]) {
    assert.throws(() => splitCaption(parts, index, 1, 1.3), RangeError);
  }
  assert.deepEqual(parts, copy);
});

test('a split keeps combining marks and joined emoji together', {
  skip: typeof Intl.Segmenter !== 'function',
}, () => {
  const word = 'Cafe\u0301';
  const emoji = '👩\u200d💻';
  const text = word + emoji;
  const parts = [{ text, cues: [cue(text)] }];
  for (const prefix of ['Cafe', word + '👩', word + '👩\u200d']) {
    assert.throws(() => splitCaption(parts, 0, prefix.length, 0.3), RangeError);
  }
  const split = splitCaption(parts, 0, word.length, 0.3);
  assert.deepEqual(split[0].cues.map(c => c.text), [word, emoji]);
});
