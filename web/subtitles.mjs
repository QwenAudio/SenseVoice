// Plain SRT and WebVTT. Reject unsupported blocks instead of losing them on export.
function seconds(stamp, vtt) {
  const match = /^(?:(\d{2,}):)?([0-5]\d):([0-5]\d)([.,])(\d{3})$/.exec(stamp);
  const [, hours, minutes, secs, decimal, fraction] = match || [];
  if (vtt ? decimal !== '.' : !hours || decimal !== ',') throw new RangeError('Invalid timestamp');
  const whole = Number(hours || 0) * 3600 + Number(minutes) * 60 + Number(secs);
  const ms = whole * 1000 + Number(fraction);
  if (!Number.isSafeInteger(ms) || Math.round(ms / 1000 * 1000) !== ms) {
    throw new RangeError('Timestamp out of range');
  }
  return ms / 1000;
}

const escapes = {
  amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: '\u00a0', lrm: '\u200e', rlm: '\u200f',
};

function caption(text, vtt) {
  if (/<\/?[a-z][^<>\n]*>|\{\\|^[ \t]*\d+:\d[^\n]*-->/im.test(text)) {
    throw new RangeError('Expected plain caption text');
  }
  if (!vtt) return text;
  if (/<|-->/.test(text)) throw new RangeError('Unsupported WebVTT markup');
  // Decode once. For example, &amp;lt; represents the literal string &lt;.
  return text.replace(/&([a-zA-Z0-9]+|#[xX]?[\da-fA-F]+);/g, (_, key) => {
    if (!Object.hasOwn(escapes, key)) throw new RangeError('Unsupported WebVTT escape');
    return escapes[key];
  });
}

export function parseSubtitles(text) {
  if (text.includes('\0')) throw new RangeError('Invalid subtitle file');
  const lines = text.replace(/^\uFEFF/, '').replace(/\r\n?/g, '\n').split('\n');
  const vtt = lines[0].trimEnd() === 'WEBVTT';
  if (vtt && lines[1]?.trim()) throw new RangeError('Expected a blank line after WEBVTT');
  const cues = [];
  let i = vtt ? 1 : 0;
  while (i < lines.length) {
    if (!lines[i].trim()) { i++; continue; }
    if (cues.length >= 2000) throw new RangeError('Too many captions');
    const first = lines[i++].trim();
    const hasId = vtt
      ? !first.includes('-->') && !/^(NOTE|STYLE|REGION)(\s|$)/.test(first)
      : /^\d+$/.test(first);
    const timing = (hasId ? lines[i++] : first)?.trim().split(/[ \t]+/);
    if (timing?.length !== 3 || timing[1] !== '-->') throw new RangeError('Expected a start and end time');
    const start = seconds(timing[0], vtt);
    const end = seconds(timing[2], vtt);
    if (start >= end || (cues.length && start < cues.at(-1).start)) throw new RangeError('Invalid caption order');
    const from = i;
    while (i < lines.length && lines[i].trim()) i++;
    const value = caption(lines.slice(from, i).join('\n'), vtt);
    if (!value.trim()) throw new RangeError('Missing caption text');
    cues.push({ start, end, text: value });
  }
  if (!cues.length) throw new RangeError('No captions');
  return cues;
}
