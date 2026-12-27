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
      // Preserve the original transcript when wrapping text without spaces.
      const replacement = rows.join('') === plain ? plain : rows.join(' ');
      text += part.text.slice(cursor, start) + replacement;
      cursor = start + plain.length;
      if (rows.length === 1) return { ...rest, text: replacement };
      return { ...rest, text: rows.join('\n'), plain: replacement };
    });
    return { ...part, text: text + part.text.slice(cursor), cues };
  });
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
