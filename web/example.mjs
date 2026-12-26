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
