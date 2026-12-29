// SenseVoiceSmall prepends four classification frames to its 60 ms LFR steps.
const PREFIX = 4;
const STEP_MS = 60;
const cjk = /[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}]/u;
const closing = /^[.,!?:;。？！、，：；…）】」』”’)\]]/u;
const sentenceEnd = /[.?!。？！…][）】」』”’")\]]*$/u;

function winner(logits, offset, width) {
  let best = 0;
  for (let id = 1; id < width; id++) {
    if (logits[offset + id] > logits[offset + best]) best = id;
  }
  return best;
}

function subtitles(pieces, duration, splitChannel) {
  const cues = [];
  let start = 0;
  let last = 0;
  let line = '';

  function finish(limit) {
    // CTC peaks are estimates, not forced alignment. Hold the final word for
    // four extra frames where possible, without covering the next line.
    const end = Math.min(duration, limit, (last + 4 * STEP_MS) / 1000);
    if (line && end > start / 1000) {
      cues.push({ start: start / 1000, end, text: line });
    }
  }

  for (const { text, time } of pieces) {
    const boundary = text.startsWith(' ') || cjk.test(text) || cjk.test(line.slice(-1));
    if (line && boundary && !closing.test(text.trimStart()) && (
      sentenceEnd.test(line) || time - last >= 720 || time - start >= 5000 ||
      line.length + text.length > (cjk.test(line) ? 22 : 42)
    )) {
      finish(time / 1000);
      line = '';
    }
    // A trailing period can peak at the very end of a long silent channel.
    // Keep it with its words without stretching their caption across the gap.
    if (splitChannel && line && time - last >= 1500 &&
        closing.test(text.trim()) && /^\p{P}+$/u.test(text.trim())) {
      line += text;
      continue;
    }
    if (!line) start = time;
    line += line ? text : text.trimStart();
    last = time;
  }
  finish(duration);
  return cues;
}

/** Decode a single [1, T, vocabulary] tensor, ignoring padding past length. */
export function decode(logits, length, tokens, duration, splitChannel = false) {
  const width = tokens.length;
  if (!width || logits.length % width || !Number.isInteger(length) ||
      length < 0 || length > logits.length / width) {
    throw new RangeError('Invalid CTC length or vocabulary size');
  }

  const labels = ['', '', ''];
  const pieces = [];
  let previous = 0;
  let space = false;
  for (let frame = 0; frame < length; frame++) {
    const id = winner(logits, frame * width, width);
    if (frame < PREFIX) {
      if (frame < labels.length && id) {
        labels[frame] = tokens[id].match(/^<\|([^|]+)\|>$/)?.[1] ?? '';
      }
      continue;
    }

    // Collapse runs before removing blanks. A blank separates duplicate words.
    const repeat = id === previous;
    previous = id;
    if (!id || repeat) continue;
    const token = tokens[id];
    if (token === '<s>' || token === '</s>' || token.startsWith('<|')) continue;
    const piece = token.replaceAll('▁', ' ');
    if (!piece.trim()) {
      space = true;
      continue;
    }
    const word = piece.trimStart();
    const separated = (space || piece.startsWith(' ')) && !closing.test(word);
    const text = separated && pieces.length ? ' ' + word : word;
    pieces.push({ text, time: (frame - PREFIX) * STEP_MS });
    space = false;
  }
  // Very short clips can produce only a sentence terminator.
  if (!pieces.some(piece => /[\p{L}\p{N}]/u.test(piece.text))) pieces.length = 0;
  const [language, emotion, event] = labels;
  return {
    text: pieces.map(piece => piece.text).join(''),
    language, emotion, event,
    cues: subtitles(pieces, duration, splitChannel),
  };
}

// Preserve each channel’s timestamps, including overlapping speech. Keep the
// channel outside editable text so corrections cannot drop a line’s label.
export function mergeChannels(left, right) {
  function rows(parts, channel) {
    return parts.flatMap(part => part.cues.map(cue => ({
      ...part, channel, text: cue.text, cues: [cue],
    })));
  }
  return [...rows(left, 'L'), ...rows(right, 'R')]
    .sort((a, b) => a.cues[0].start - b.cues[0].start);
}

function clock(seconds) {
  const ms = Math.round(seconds * 1000);
  const pad = n => String(n).padStart(2, '0');
  return pad(Math.floor(ms / 3600000)) + ':' + pad(Math.floor(ms / 60000) % 60) +
    ':' + pad(Math.floor(ms / 1000) % 60) + ',' + String(ms % 1000).padStart(3, '0');
}

export function toSrt(cues) {
  return cues.map(({ start, end, text }, index) =>
    [index + 1, clock(start) + ' --> ' + clock(end), text, ''].join('\n')
  ).join('\n');
}

// The decoder trims the first space of a cue. Recover the original separators
// from the transcript, since a pause isn't always a word boundary.
export function applyEdits(parts, lines) {
  let i = 0;
  return parts.map(part => {
    let cursor = 0;
    let text = '';
    const cues = part.cues.map(cue => {
      // A blank line would end the cue in SRT and WebVTT.
      const rows = lines[i++]?.split(/[\r\n]+/).map(row => row.trim()).filter(Boolean);
      if (!rows?.length) throw new RangeError('Missing caption text');
      const { plain = cue.text, ...rest } = cue;
      const start = part.text.indexOf(plain, cursor);
      if (start < 0) throw new RangeError('Caption outside transcript');
      const wrapped = rows.join('\n');
      const joined = rows.join('');
      // Punctuation edits should keep the separator of an existing wrap.
      const keepJoined = cue.text.replaceAll('\n', '') === cue.plain &&
        wrapped.replace(/\p{P}/gu, '') === cue.text.replace(/\p{P}/gu, '');
      const replacement = joined === plain || keepJoined ? joined : rows.join(' ');
      text += part.text.slice(cursor, start) + replacement;
      cursor = start + plain.length;
      if (rows.length === 1) return { ...rest, text: replacement };
      return { ...rest, text: wrapped, plain: replacement };
    });
    return { ...part, text: text + part.text.slice(cursor), cues };
  });
}

// index counts displayed captions. offset uses the textarea's UTF-16 cursor.
// The two exported cues must share a boundary even after rounding to milliseconds.
export function splitCaption(parts, index, offset, seconds) {
  if (!Number.isInteger(index) || index < 0) throw new RangeError('Invalid caption');
  const at = parts.findIndex(part => {
    if (index < part.cues.length) return true;
    index -= part.cues.length;
    return false;
  });
  if (at < 0) throw new RangeError('Invalid caption');
  const part = parts[at];
  const cue = part.cues[index];
  const ms = Math.round(seconds * 1000);
  if (!(Math.round(cue.start * 1000) < ms && ms < Math.round(cue.end * 1000))) {
    throw new RangeError('Pause inside the caption');
  }
  if (!Number.isInteger(offset) || offset <= 0 || offset >= cue.text.length ||
      /[\uDC00-\uDFFF]/.test(cue.text[offset])) {
    throw new RangeError('Invalid cursor position');
  }
  if (typeof Intl.Segmenter === 'function' &&
      new Intl.Segmenter().segment(cue.text).containing(offset).index !== offset) {
    throw new RangeError('Split between characters');
  }
  const separator = cue.text.replaceAll('\n', '') === cue.plain ? '' : ' ';
  function half(value, start, end) {
    const text = value.trim();
    if (!text) throw new RangeError('Both captions need text');
    const next = { start, end, text };
    if (text.includes('\n')) next.plain = text.replaceAll('\n', separator);
    return next;
  }
  const first = half(cue.text.slice(0, offset), cue.start, ms / 1000);
  const second = half(cue.text.slice(offset), ms / 1000, cue.end);
  const result = parts.slice();
  if (part.channel) {
    // mergeChannels stores one cue per part. A turn on the other channel
    // may start between the two halves, including during overlapping speech.
    const row = c => ({ ...part, text: c.plain ?? c.text, cues: [c] });
    result.splice(at, 1, row(first), row(second));
    return result.sort((a, b) => a.cues[0].start - b.cues[0].start);
  }
  const cues = part.cues.slice();
  cues.splice(index, 1, first, second);
  result[at] = { ...part, cues };
  return result;
}

export function vttText(text) {
  return text.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
}

export function toVtt(cues) {
  const stamp = time => clock(time).replace(',', '.');
  return 'WEBVTT\n\n' + cues.map(({ start, end, text }) =>
    [stamp(start) + ' --> ' + stamp(end), vttText(text), ''].join('\n')
  ).join('\n');
}
