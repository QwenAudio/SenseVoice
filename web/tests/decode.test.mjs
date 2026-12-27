import test from 'node:test';
import assert from 'node:assert/strict';
import { applyEdits, decode, mergeChannels, toSrt } from '../decode.mjs';

const tags = ['<|en|>', '<|HAPPY|>', '<|Speech|>', '<|withitn|>'];

// Make a small vocabulary with the same blank and SentencePiece conventions.
function run(frames, { labels = tags, padding = [], duration = 10, splitChannel = false } = {}) {
  const sequence = [...labels, ...frames, ...padding];
  const tokens = [...new Set(['<unk>', ...sequence.filter(Boolean)])];
  const logits = new Float32Array(sequence.length * tokens.length).fill(-8);
  sequence.forEach((piece, index) => {
    logits[index * tokens.length + (piece ? tokens.indexOf(piece) : 0)] = -1;
  });
  return decode(logits, sequence.length - padding.length, tokens, duration, splitChannel);
}

test('read tags separately and collapse adjacent IDs before removing blanks', () => {
  const result = run(['▁Ha', '▁Ha', null, '▁Ha', '!', '<|/Speech|>', '</s>'], {
    padding: ['▁ignored'],
    duration: 0.38,
  });
  assert.deepEqual(result, {
    language: 'en', emotion: 'HAPPY', event: 'Speech', text: 'Ha Ha!',
    cues: [{ start: 0, end: 0.38, text: 'Ha Ha!' }],
  });
});

test('a missing tag does not shift the others or become text', () => {
  const result = run([null, '你', '好', '。'], {
    labels: ['<|zh|>', null, '<|Speech|>', '<|woitn|>'],
    duration: 0.21,
  });
  assert.equal(result.language, 'zh');
  assert.equal(result.emotion, '');
  assert.equal(result.event, 'Speech');
  assert.equal(result.text, '你好。');
  assert.deepEqual(result.cues, [{ start: 0.06, end: 0.21, text: '你好。' }]);
});

test('empty output has no subtitle even with non-speech tags', () => {
  const result = run([null, null, '<|BGM|>', '▁'], {
    labels: ['<|nospeech|>', '<|EMO_UNKNOWN|>', '<|BGM|>', '<|woitn|>'],
  });
  assert.equal(result.language, 'nospeech');
  assert.equal(result.event, 'BGM');
  assert.equal(result.text, '');
  assert.deepEqual(result.cues, []);
  assert.deepEqual(run([], { labels: [], duration: 0 }).cues, []);
  assert.deepEqual(run([], { labels: tags.slice(0, 3) }).cues, []);
});

test('preserve decimals, contractions and piece boundaries across sentences', () => {
  const result = run(['▁It', "'", 's', '▁', '3', '.', '5', '▁m', 'et', 'ers', '.',
                      '▁', 'Re', 'al', 'ly', '?', '!']);
  assert.equal(result.text, "It's 3.5 meters. Really?!");
  assert.deepEqual(result.cues.map(c => c.text), ["It's 3.5 meters.", 'Really?!']);
  assert.ok(result.cues[0].end <= result.cues[1].start);
});

test('separate clauses after a pause and keep closing punctuation with its line', () => {
  const result = run(['第', '一', '句', '。', '”', '下', '一', '句',
                      ...Array(15).fill(null), '完', '。'], { duration: 1.47 });
  assert.equal(result.text, '第一句。”下一句完。');
  assert.deepEqual(result.cues.map(c => c.text), ['第一句。”', '下一句', '完。']);
  assert.ok(result.cues[1].end < result.cues[2].start);
  assert.equal(result.cues[2].start, 1.38);
  assert.equal(result.cues[2].end, 1.47);
});

test('bound long lines without splitting English subwords or losing CJK text', () => {
  const chinese = run([...('这是一个没有标点的句子'.repeat(5))]);
  assert.ok(chinese.cues.length > 1);
  assert.equal(chinese.cues.map(c => c.text).join(''), chinese.text);
  const english = run(Array.from({ length: 16 }, () => ['▁walk', 'ing']).flat());
  assert.ok(english.cues.length > 1);
  assert.equal(english.cues.map(c => c.text).join(' '), 'walking '.repeat(16).trim());
});

test('validate the tensor against the vocabulary and valid length', () => {
  assert.throws(() => decode(new Float32Array(4), 2, ['<unk>', 'a', 'b'], 1), RangeError);
  assert.throws(() => decode(new Float32Array(4), 3, ['<unk>', 'a'], 1), RangeError);
});

test('SRT uses rounded milliseconds, numbered blocks and a blank separator', () => {
  assert.equal(toSrt([]), '');
  assert.equal(toSrt([
    { start: 0, end: 0.7779, text: '你好。' },
    { start: 59.9999, end: 3601.5, text: "It's 3.5 meters." },
  ]), "1\n00:00:00,000 --> 00:00:00,778\n你好。\n\n2\n00:01:00,000 --> 01:00:01,500\nIt's 3.5 meters.\n");
});


test('punctuation alone is not a transcript, but single numbers and letters are', () => {
  for (const piece of ['。', '!', '▁…']) {
    assert.equal(run([piece]).text, '');
    assert.deepEqual(run([piece]).cues, []);
  }
  for (const word of ['5', '嗯', '네', 'あ', 'I']) assert.equal(run([word]).text, word);
});

test('a delayed period on a split call cannot cover the next turn', () => {
  const frames = ['答', ...Array(40).fill(null), '。'];
  assert.equal(run(frames).cues[0].end, 2.7);
  const split = run(frames, { splitChannel: true });
  assert.deepEqual(split.cues, [{ text: '答。', start: 0, end: 0.24 }]);
  assert.equal(run(['答', '。'], { splitChannel: true }).cues[0].end, 0.3);
});

test('separate tracks keep overlaps, order and labels when edited', () => {
  const left = run(['一', '。', ...Array(18).fill(null), '三']);
  const right = run(['二', '。']);
  const merged = mergeChannels([left], [right]);
  assert.deepEqual(merged.map(p => [p.text, p.channel]), [['一。', 'L'], ['二。', 'R'], ['三', 'L']]);
  assert.equal(merged[0].cues[0].start, merged[1].cues[0].start);
  const changed = applyEdits(merged, ['a', 'b', 'c']);
  assert.deepEqual(changed.map(p => p.channel), ['L', 'R', 'L']);
  assert.deepEqual(changed[1].cues[0], { ...right.cues[0], text: 'b' });
  assert.equal(right.text, '二。');
  assert.deepEqual(mergeChannels([], [right]), [merged[1]]);
  assert.deepEqual(mergeChannels([], []), []);
});
