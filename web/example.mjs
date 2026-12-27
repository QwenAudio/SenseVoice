// Captions exported by SenseVoice Web on the two encodings of the same
// FunClip recording. Codec delay affects the time boundaries.
const lines = ['这并不是告别，', '这是一个篇章的结束，', '也是新篇章的开始。'];
const formats = [
  {
    name: 'chapters.mp4',
    type: 'video/mp4; codecs="avc1.64001e, mp4a.40.2"',
    times: [[420, 2100], [3240, 5340], [6300, 8810]],
  },
  {
    name: 'chapters.webm',
    type: 'video/webm; codecs="vp9, opus"',
    times: [[420, 2160], [3180, 5340], [6300, 8810]],
  },
];

// The same recording, with successive phrases on the left, right and left.
// Saved from the two separate model runs on the 8 kHz stereo WAV.
export async function loadStereo(decode) {
  const response = await fetch('./example/alternating.wav');
  if (!response.ok) throw new Error('Stereo sample unavailable');
  const blob = await response.blob();
  const decoded = await decode(blob);
  if (decoded.numberOfChannels !== 2) throw new Error('Stereo audio required');
  const parts = [
    ['L', 420, 2160, lines[0]],
    ['R', 3240, 5040, '这是一个篇章的结束。'],
    ['L', 6300, 8810, lines[2]],
  ].map(([channel, from, to, text]) => ({
    channel, text, cues: [{ start: from / 1000, end: to / 1000, text }],
  }));
  return { name: 'alternating.wav', blob, decoded, parts };
}

export async function loadPreview(video, decode) {
  for (const { name, type, times } of formats) {
    if (!video.canPlayType(type)) continue;
    try {
      const response = await fetch('./example/' + name);
      if (!response.ok) continue;
      const blob = await response.blob();
      const decoded = await decode(blob);
      const cues = lines.map((text, i) => ({
        text, start: times[i][0] / 1000, end: times[i][1] / 1000,
      }));
      return { name, blob, decoded, parts: [{ text: lines.join(''), cues }] };
    } catch {
      // A browser may play a video without exposing its audio to Web Audio.
    }
  }
  throw new Error('Video sample unavailable');
}
