import { createRecognizer, offline, readClip } from './platform.mjs';
import { audioTracks, MAX_SECONDS, RATE } from './audio.mjs';
import { loadPreview, loadStereo } from './example.mjs';
import { applyEdits, mergeChannels, splitCaption, toSrt, toVtt, vttText } from './decode.mjs';
import { parseSubtitles } from './subtitles.mjs';

const demo = new URLSearchParams(location.search).get('demo');
const editor = demo === 'edit';
let subtitleName = '', importError = '', dirty = false;
const $ = id => document.getElementById(id);
const audio = $('audio');
const video = $('video');
let player = audio;
let captions;
let draft = null;
const canvas = $('wave');
const en = new Map([...document.querySelectorAll('[data-zh]')].map(el => [el, el.textContent]));
const playIcon = 'M7 4v16l13-8Z';
const pauseIcon = 'M6 5h4v14H6zM14 5h4v14h-4z';
let isZh = new URLSearchParams(location.search).get('lang') === 'zh';
const t = (english, chinese) => isZh ? chinese : english;
const clock = s => Math.floor(s / 60) + ':' + String(Math.floor(s % 60)).padStart(2, '0');
let source = null;
let sample;
let reloadSample = false;
let saved = false;
let stereoDemo = false;
let buffer = null;
let tracks;
let channel = 'mix';
const versions = new Map();
let worker, parts, busy = false, revision = 0;
let selectedName = '';
let status = '';
let percent = 0, ready = false;

function draw() {
  if (player === video) return;
  const ratio = Math.min(devicePixelRatio, 3);
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  if (!width || !height) return;
  canvas.width = width * ratio;
  canvas.height = height * ratio;
  if (!buffer) return;
  const g = canvas.getContext('2d');
  g.scale(ratio, ratio);
  const pos = player.currentTime / (player.duration || 1);
  const bars = Math.max(1, Math.floor(width / 4));
  const samples = buffer.length / bars;
  const peaks = new Float32Array(bars);
  for (let i = 0; i < bars; i++) {
    const stride = Math.max(1, Math.floor(samples / 600));
    for (let k = Math.floor(i * samples); k < (i + 1) * samples && k < buffer.length; k += stride) {
      peaks[i] = Math.max(peaks[i], Math.abs(buffer[k]));
    }
  }
  const max = Math.max(0.01, ...peaks);
  for (let i = 0; i < bars; i++) {
    const amplitude = 2 + Math.sqrt(peaks[i] / max) * (height - 2);
    g.fillStyle = i / bars < pos ? '#c7fb7a' : '#8bc7b7';
    g.fillRect(i * 4, (height - amplitude) / 2, 2.5, amplitude);
  }
}

function playState() {
  if (editor) return;
  $('symbol').setAttribute('d', player.paused ? playIcon : pauseIcon);
  $('play').ariaLabel = player.paused ? t('Play', '播放') : t('Pause', '暂停');
  $('duration').textContent = clock(player.currentTime) + ' / ' + clock(buffer ? buffer.length / RATE : 0);
  $('seek').value = 1000 * player.currentTime / (player.duration || 1);
  draw();
}

function setPreview(active) {
  if (active === saved) return;
  saved = active;
  document.body.classList.toggle('preview', active);
  // Keep the optional inference controls after the saved captions in tab order.
  if (active) $('result').after($('inference'));
  else $('drop').append($('inference'));
}

function updateEditor() {
  $('headline').textContent = t('Edit SRT and WebVTT.', '校对 SRT 和 WebVTT 字幕');
  $('subtitle').textContent = t(
    'Open a subtitle file. Add the recording to check a line or split it while paused. No uploads or model downloads.',
    '打开已有字幕，可添加原片回听、暂停拆句。文件留在本机，无需下载模型。');
  $('editor').href = offline ? t('index.html', 'index.html?lang=zh') : t('./', './?lang=zh');
  $('try-clip').href = t('?demo=video', '?demo=video&lang=zh');
  $('editor').textContent = t('Transcribe a recording instead', '用录音生成新字幕');
  $('file-label').textContent = t('Add media', '添加音视频');
  $('caption-name').textContent = subtitleName;
  $('title').textContent = t('Captions', '字幕');
  $('import-error').textContent = ({
    files: t('Choose one SRT or VTT, one media file, or one of each.', '请选择一份字幕、一份音视频，或两者各一份。'),
    captions: t('Check the file. Use plain UTF-8 SRT or WebVTT without styles, up to 1 MB and 2,000 cues.',
      '请检查文件。仅支持不带样式的 UTF-8 纯文本 SRT 或 WebVTT，最大 1 MB，最多 2,000 条。'),
    media: t('Cannot play this media. Try another format. You can still edit the text.',
      '当前浏览器无法播放此文件。请更换格式，或继续修改字幕文字。'),
  })[importError] || '';
  $('open-subtitles').disabled = !!draft;
  $('drop').classList.toggle('waiting', !parts);
  $('player').hidden = !source;
  $('listen-tip').textContent = source
    ? t('Click a time to listen. Save your edits before leaving.', '点击时间可回听。离开前请下载修改后的文件。')
    : t('Add the matching media to play from a timestamp. Save a copy before leaving this page.',
    '添加对应的音视频后，点击时间可回听。离开前请下载修改后的文件。');
}

// Playback uses a local object URL. No PCM buffers or transcription model are needed.
function attachMedia(file) {
  player.pause();
  syncCaptions([]);
  player.removeAttribute('src');
  player.load();
  if (source) URL.revokeObjectURL(source);
  source = URL.createObjectURL(file);
  selectedName = file.name;
  player = file.type.startsWith('video/') || /\.(mp4|mov|webm)$/i.test(file.name) ? video : audio;
  video.hidden = player !== video;
  audio.hidden = player !== audio;
  player.src = source;
}

async function openFiles(list) {
  if (draft || !list.length) return;
  const mine = ++revision;
  importError = '';
  const files = Array.from(list);
  if (files.length > 2) {
    importError = 'files';
    return update();
  }
  const subs = files.filter(file => /\.(srt|vtt)$/i.test(file.name));
  const media = files.filter(file => !subs.includes(file));
  if (subs.length > 1 || media.length > 1 || media.some(file =>
    !/^(audio|video)\//.test(file.type) && !/\.(wav|mp3|m4a|ogg|webm|flac|mp4|mov)$/i.test(file.name))) {
    importError = 'files';
    return update();
  }
  if (subs.length) {
    const file = subs[0];
    let times;
    try {
      if (file.size > 1_000_000) throw new RangeError();
      const bytes = await file.arrayBuffer();
      if (mine !== revision || draft) return;
      times = parseSubtitles(new TextDecoder('utf-8', { fatal: true }).decode(bytes));
    } catch {
      if (mine !== revision) return;
      importError = 'captions';
      return update();
    }
    if (dirty && !confirm(t('Replace your edited captions?', '确定替换已修改的字幕吗？'))) return;
    subtitleName = file.name;
    dirty = false;
    parts = times.map(cue => ({ text: cue.text, cues: [cue] }));
  }
  if (media.length) attachMedia(media[0]);
  update();
  if (parts) showResult(false);
}

function update(next = status, value = 0) {
  status = next;
  percent = value;
  const messages = {
    preview: t('Cannot open the preview. Try the audio sample or choose your own clip.', '无法打开样例。请试用录音示例或选择自己的文件。'),
    read: t('Reading audio…', '正在读取录音…'),
    sampleLoad: offline
      ? t('Could not read the sample. Extract the full ZIP or choose a file.', '无法读取示例，请完整解压 ZIP 或选择本机文件。')
      : t('Could not download the sample. Check your connection and retry, or choose a file.', '示例下载失败，请检查网络后重试，或选择本机文件。'),
    sampleDecode: t('Could not decode the sample. Retry or choose a WAV or MP3 file.', '无法解码录音示例，请重试或选择 WAV、MP3 文件。'),
    invalid: t('Cannot decode this recording. Try a WAV or MP3 file.', '无法解码，请试用 WAV 或 MP3 文件。'),
    video: t('Cannot read the audio track. Try a video with sound in another browser, or choose a WAV or MP3.', '无法读取音轨，请确认视频有声音，换浏览器重试，或选择 WAV、MP3 文件。'),
    limit: t('Choose a clip between 0.25 seconds and 5 minutes, up to 32 MB.', '请选择 0.25 秒至 5 分钟、最大 32 MB 的文件。'),
    download: t('Downloading the model…', '正在下载模型…'),
    load: t('Loading the model from this browser…', '正在读取浏览器缓存的模型…'),
    starting: t('Starting the local model…', '正在启动本地模型…'),
    run: t('Transcribing on this device…', '正在本机转写…'),
    none: t('No speech detected. Try another recording.', '没有识别到语音，请换一段录音。'),
    left: t('No speech on the left. Try the right channel.', '左声道未识别到语音，请试试右声道。'),
    right: t('No speech on the right. Try the left channel.', '右声道未识别到语音，请试试左声道。'),
    cancelled: t('Transcription stopped.', '已停止转写。'),
    insecure: t('Open this page over HTTPS or on localhost before transcribing.', '请通过 HTTPS 或 localhost 打开本页后再转写。'),
    engine: t('Could not load the model. Check your connection and retry in a recent desktop browser.', '模型未能加载，请检查网络后用新版桌面浏览器重试。'),
    inference: t('Transcription failed. Try a shorter clip or reload the page.', '转写失败，请尝试更短的录音或刷新页面。'),
    playing: t('Playback unavailable. Choose another audio format.', '播放失败，请尝试其他录音格式。'),
  };
  if (offline) {
    messages.load = messages.download = t('Reading the offline model…', '正在读取离线模型…');
    messages.engine = t('Cannot load the offline model. Extract the entire ZIP, then reopen index.html in a desktop browser. If that fails, download a fresh ZIP.',
      '无法加载离线模型。请完整解压 ZIP，用桌面浏览器重新打开 index.html。若仍失败，请重新下载压缩包。');
    messages.insecure = t('Open index.html in a recent desktop browser.', '请用新版桌面浏览器打开 index.html。');
    $('notice').textContent = t('Offline edition. Your files and the speech model stay on this computer.',
      '离线版。录音和模型均留在本机。');
  }
  const measured = status === 'download' || status === 'load' || (status === 'run' && percent > 0);
  $('status').textContent = (messages[status] || '') + (measured ? ' ' + percent + '%' : '');
  const retrySample = status === 'sampleLoad' || status === 'sampleDecode';
  $('status').classList.toggle('error', retrySample || ['invalid','video','preview','limit','insecure','engine','inference','playing'].includes(status));
  $('progress').hidden = !busy;
  if (measured) $('progress').value = percent;
  else $('progress').removeAttribute('value');
  $('run').disabled = !buffer || !!draft;
  $('choose').disabled = busy || !!draft;
  $('sample').disabled = busy || !!draft;
  $('sample').hidden = !selectedName && !retrySample;
  $('sample').textContent = retrySample
    ? t('Retry sample', '重试示例')
    : t(en.get($('sample')), $('sample').dataset.zh);
  $('preview').disabled = busy || !!draft;
  $('preview').hidden = saved;
  $('video-info').hidden = !saved && !stereoDemo;
  $('formats').hidden = editor || saved || stereoDemo;
  $('cut-video').hidden = stereoDemo;
  $('download-example').textContent = stereoDemo ? t('Download WAV', '下载 WAV') : t('Download video', '下载样片');
  if (stereoDemo) {
    $('headline').textContent = t('Transcribe a split call.', '分声道转写通话录音');
    $('subtitle').textContent = t('This 8 kHz example alternates one voice between left [L] and right [R]. Edit the saved captions without a model download, or choose your own stereo file.', '这段 8 kHz 样例将同一个人的语音交替放在左 [L]、右 [R] 声道。可直接修改预存字幕，无需下载模型。也可选择自己的双声道录音。');
  } else if (saved) {
    $('headline').textContent = t('Edit video captions.', '校对视频字幕');
    $('subtitle').textContent = t('Play the clip, correct a line and save the subtitles. This preview uses saved results and skips the model download.', '播放样片、修改文字、导出字幕。预览使用已保存的识别结果，无需下载模型。');
  } else {
    for (const id of ['headline', 'subtitle']) {
      const element = $(id);
      element.textContent = t(en.get(element), element.dataset.zh);
    }
  }
  $('title').textContent = saved ? t('Saved captions', '预存字幕') : t('Transcript', '转写结果');
  if (offline) $('edition').textContent = t('OFFLINE EDITION', '本机离线版');
  $('locale').textContent = t('中文', 'English');
  $('locale').lang = t('zh', 'en');
  $('language').disabled = busy;
  $('channel-picker').hidden = $('channel-info').hidden = !tracks?.left;
  $('channel').disabled = busy || !!draft;
  if (tracks?.left) $('title').textContent += ' · ' + $('channel').selectedOptions[0].textContent;
  $('name').textContent = selectedName || t('Mandarin sample', '普通话示例');
  $('run-label').textContent = busy ? t('Stop', '停止')
    : saved && stereoDemo ? t('Run model on WAV', '用模型重新转写')
    : saved ? t('Run model on video', '用模型重新转写')
    : selectedName ? t('Transcribe', '开始转写') : t('Transcribe sample', '转写示例');
  $('play').disabled = $('seek').disabled = !buffer;
  $('notice').hidden = ready && !offline;
  if (editor) {
    $('preview').hidden = $('sample').hidden = true;
    updateEditor();
  } else $('editor').href = t('?demo=edit', '?demo=edit&lang=zh');
  playState();
}

function translate() {
  document.documentElement.lang = isZh ? 'zh' : 'en';
  for (const [el, original] of en) el.textContent = t(original, el.dataset.zh);
  $('python').href = 'https://github.com/QwenAudio/SenseVoice' + t('', '/blob/main/README_zh.md') + '#python-cpu';
  $('docs').href = 'https://www.funasr.com/' + t('en/', '') + 'docs/';
  $('seek').ariaLabel = t('Playback position', '播放位置');
  update(status, percent);
  if (parts) showResult(false);
}

function syncCaptions(times) {
  const disabled = captions?.mode === 'disabled';
  if (captions) {
    if (disabled) captions.mode = 'hidden';
    for (const cue of Array.from(captions.cues)) captions.removeCue(cue);
    if (disabled) captions.mode = 'disabled';
  }
  if (player !== video || !times.length || !window.VTTCue) return;
  if (!captions) {
    captions = video.addTextTrack('captions', 'SenseVoice');
    captions.mode = 'showing';
  }
  for (const cue of times) {
    captions.addCue(new VTTCue(cue.start, cue.end, vttText(cue.text)));
  }
}

async function decode(blob) {
  const bytes = await blob.arrayBuffer();
  return new OfflineAudioContext(1, 1, RATE).decodeAudioData(bytes);
}

async function select(file, preview = '') {
  if (busy || draft) return;
  const mine = ++revision;
  player.pause();
  syncCaptions([]);
  video.hidden = true;
  $('transport').hidden = false;
  player.removeAttribute('src');
  player.load();
  if (source) URL.revokeObjectURL(source);
  source = null;
  stereoDemo = false;
  setPreview(false);
  $('download-example').removeAttribute('href');
  selectedName = preview ? 'FunClip' : file?.name || '';
  const isVideo = preview === 'video' || file && (file.type.startsWith('video/') ||
    (!file.type && /\.(mp4|webm|mov)$/i.test(file.name)));
  player = isVideo ? video : audio;
  versions.clear();
  channel = $('channel').value = 'mix';
  tracks = parts = buffer = null;
  $('result').hidden = true;
  $('lines').replaceChildren();
  update('read');
  if (file && (!file.size || file.size > 32_000_000)) return update('limit');
  const isSample = !file && !preview;
  let sampleBlob = sample;
  try {
    if (isSample && !sampleBlob) sampleBlob = await readClip('./assets/sample.wav', reloadSample);
    const example = preview === 'stereo' ? await loadStereo(decode)
      : preview === 'video' ? await loadPreview(video, decode) : null;
    if (mine !== revision) return;
    const blob = example?.blob || file || sampleBlob;
    const decoded = example?.decoded || await decode(blob);
    if (mine !== revision) return;
    if (decoded.duration < 0.25 || decoded.duration > MAX_SECONDS) {
      if (!isSample) return update('limit');
      throw new Error('Invalid sample duration');
    }
    // Keep only a decodable sample for offline replay.
    if (isSample) {
      sample = sampleBlob;
      reloadSample = false;
    }
    const decodedTracks = audioTracks(decoded);
    buffer = decodedTracks.mix;
    stereoDemo = preview === 'stereo';
    if (file || stereoDemo) tracks = decodedTracks;
    source = URL.createObjectURL(blob);
    player.src = source;
    video.hidden = !isVideo;
    $('transport').hidden = !!isVideo;
    if (example) {
      setPreview(true);
      selectedName = example.name;
      $('download-example').href = source;
      $('download-example').download = selectedName;
      parts = example.parts;
      if (stereoDemo) {
        channel = $('channel').value = 'both';
        versions.set(channel, parts);
      }
      showResult(false);
    }
    update('');
  } catch {
    if (mine !== revision) return;
    if (isSample) {
      sample = null;
      reloadSample = true;
      return update(sampleBlob ? 'sampleDecode' : 'sampleLoad');
    }
    update(preview ? 'preview' : isVideo ? 'video' : 'invalid');
  }
}

const label = p => p.channel ? '[' + p.channel + '] ' : '';
const cues = (source = parts) => source.flatMap(p => p.channel
  ? [{ ...p.cues[0], text: label(p) + p.cues[0].text }] : p.cues);
const text = () => parts.filter(p => p.text).map(p => label(p) + p.text).join('\n');

function editDraft(source) {
  return { parts: source, lines: source.flatMap(p => p.cues.map(cue => cue.text)) };
}

function splitAtCursor(index, words, cue, note) {
  player.pause();
  const seconds = player.currentTime;
  const ms = Math.round(seconds * 1000);
  if (!(ms > Math.round(cue.start * 1000) && ms < Math.round(cue.end * 1000))) {
    note.textContent = t(
      'Pause between ' + cue.start.toFixed(3) + ' and ' + cue.end.toFixed(3) + ' seconds.',
      '请在 ' + cue.start.toFixed(3) + ' 至 ' + cue.end.toFixed(3) + ' 秒之间暂停。');
    return;
  }
  if ($('apply').disabled) {
    note.textContent = t('Fill in the empty captions first.', '请先补全空白字幕。');
    return;
  }
  try {
    if (words.selectionStart !== words.selectionEnd) throw new RangeError('Select a point');
    // applyEdits trims lines and removes empty ones. Map the cursor into that text.
    const left = words.value.slice(0, words.selectionStart)
      .split('\n').map(line => line.trim()).filter(Boolean).join('\n');
    const edited = applyEdits(draft.parts, draft.lines);
    const split = splitCaption(edited, index, left.length, seconds);
    if (editor) {
      // The other speaker may start between the two halves of a caption.
      const times = cues(split).sort((a, b) => a.start - b.start);
      draft = editDraft(times.map(cue => ({ text: cue.plain ?? cue.text, cues: [cue] })));
    } else draft = editDraft(split);
  } catch (error) {
    if (!(error instanceof RangeError)) throw error;
    note.textContent = t('Place the cursor between two characters.', '请把光标放在两个字之间。');
    words.focus();
    return;
  }
  showResult(false);
  const field = $('lines').querySelectorAll('textarea')[index];
  field.focus();
  field.setSelectionRange(field.value.length, field.value.length);
  $('copied').textContent = t('Split at ', '已拆分于 ') + (ms / 1000).toFixed(3) + t(' s.', ' 秒。');
}

function showResult(scroll) {
  $('lines').replaceChildren();
  $('tags').replaceChildren();
  $('copied').textContent = '';
  $('result').hidden = !text();
  if (!text()) return update(channel === 'left' || channel === 'right' ? channel : 'none');
  const labels = {
    zh: t('Mandarin','普通话'), yue: t('Cantonese','粤语'), en: t('English','英语'),
    ja: t('Japanese','日语'), ko: t('Korean','韩语'), Speech: t('Speech','语音'),
    NEUTRAL: t('Neutral','中性'), HAPPY: t('Happy','开心'), ANGRY: t('Angry','生气'), SAD: t('Sad','难过'),
  };
  for (const field of ['language', 'emotion', 'event']) {
    for (const value of new Set(parts.map(p => p[field]))) {
      if (!value || value === 'EMO_UNKNOWN' || value === 'nospeech') continue;
      const tag = document.createElement('span');
      tag.textContent = labels[value] || value;
      $('tags').append(tag);
    }
  }
  const times = cues(draft?.parts);
  syncCaptions(times);
  for (const id of ['edit', 'copy', 'txt', 'srt', 'vtt']) $(id).hidden = !!draft;
  for (const id of ['apply', 'cancel', 'editing']) $(id).hidden = !draft;
  $('srt').disabled = $('vtt').disabled = $('edit').disabled = !times.length;
  $('apply').disabled = !!draft?.lines.some(line => !line.trim());
  if (!times.length) $('lines').textContent = text();
  for (const [index, cue] of times.entries()) {
    const row = document.createElement('div');
    const link = document.createElement('button');
    row.className = 'cue';
    link.textContent = clock(cue.start);
    link.ariaLabel = t('Play from ', '从此处播放 ') + link.textContent;
    link.disabled = editor && (!source || !!player.error);
    link.onclick = () => { player.currentTime = cue.start; play(); };
    const words = document.createElement(draft ? 'textarea' : 'span');
    words.dir = 'auto';
    if (draft) {
      row.classList.add('editing');
      link.textContent = cue.start.toFixed(3) + t(' s', ' 秒');
      if (channel === 'both') link.textContent += ' · ' + draft.parts[index].channel;
      link.ariaLabel = t('Play from ', '从此处播放 ') + link.textContent;
      words.rows = 2;
      words.value = draft.lines[index];
      words.ariaLabel = t('Caption ', '字幕 ') + (index + 1);
      words.oninput = () => {
        draft.lines[index] = words.value;
        note.textContent = '';
        $('copied').textContent = '';
        words.setAttribute('aria-invalid', String(!words.value.trim()));
        $('apply').disabled = draft.lines.some(line => !line.trim());
      };
      words.setAttribute('aria-invalid', String(!words.value.trim()));
      const split = document.createElement('button');
      split.className = 'split';
      split.hidden = link.disabled;
      if (editor && times.length >= 2000) {
        split.disabled = true;
        split.title = t('Up to 2,000 captions', '最多 2,000 条字幕');
      }
      split.textContent = t('Split here', '在此拆分');
      split.ariaLabel = t('Split here, caption ', '在此拆分字幕 ') + (index + 1);
      const note = document.createElement('small');
      note.setAttribute('role', 'alert');
      split.onclick = () => splitAtCursor(index, words, cue, note);
      row.append(link, words, split, note);
    } else {
      words.textContent = cue.text;
      row.append(link, words);
    }
    $('lines').append(row);
  }
  if (scroll) {
    $('title').focus({ preventScroll: true });
    $('result').scrollIntoView({ block: 'nearest' });
  }
}

function stop(message) {
  worker?.terminate();
  worker = null;
  busy = ready = false;
  if (tracks?.left && versions.has(channel)) {
    parts = versions.get(channel);
    showResult(false);
  }
  update(message);
}

function transcribe() {
  if (busy) return stop('cancelled');
  if (!buffer) return;
  if (!globalThis.crypto?.subtle) return update('insecure');
  busy = true;
  setPreview(false);
  player.pause();
  syncCaptions([]);
  parts = null;
  $('result').hidden = true;
  update(ready ? 'run' : 'download');
  try {
    worker ??= createRecognizer();
    // Reuse one session. Transfer one copy at a time so the original channels
    // remain available for replays and subsequent transcriptions.
    let left;
    const send = samples => {
      try {
        const pcm = samples.slice();
        worker.postMessage({
          pcm, language: Number($('language').value), splitChannel: channel !== 'mix',
        }, [pcm.buffer]);
      } catch { stop('engine'); }
    };
    worker.onerror = () => stop('engine');
    worker.onmessage = ({ data }) => {
      if (data.type === 'error') return stop(data.stage === 'load' ? 'engine' : 'inference');
      if (data.type === 'load') return update(data.cached ? 'load' : 'download', data.percent);
      if (data.type === 'run') {
        ready = true;
        if (channel === 'both') return update('run', (left ? 50 : 0) + Math.floor(data.percent / 2));
      }
      if (data.type !== 'done') return update(data.type, data.percent);
      if (channel === 'both' && !left) {
        left = data.parts;
        return send(tracks.right);
      }
      busy = false;
      parts = left ? mergeChannels(left, data.parts) : data.parts;
      if (tracks?.left) versions.set(channel, parts);
      update('');
      showResult(true);
    };
    send(channel === 'mix' ? buffer : channel === 'both' ? tracks.left : tracks[channel]);
  } catch { stop('engine'); }
}

function save(kind) {
  const value = kind === 'vtt' ? toVtt(cues()) : kind === 'srt' ? toSrt(cues()) : text() + '\n';
  const type = kind === 'vtt' ? 'text/vtt' : 'text/plain';
  const blob = new Blob([value], { type: type + ';charset=utf-8' });
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  const suffix = editor ? '-edited' : channel === 'mix' ? '' : '-' + channel;
  link.download = ((editor ? subtitleName : selectedName).replace(/\.[^.]+$/, '') || 'sensevoice') + suffix + '.' + kind;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 15000);
}

function play() {
  const mine = revision;
  player.play().catch(error => {
    if (error.name !== 'AbortError' && mine === revision && !busy) update('playing');
  });
}

// Audio-only WebM files can arrive with a video MIME type.
video.addEventListener('loadedmetadata', () => {
  if (player !== video || video.videoWidth || video.videoHeight || !source || video.currentSrc !== source) return;
  video.removeAttribute('src');
  video.load();
  player = audio;
  player.src = source;
  video.hidden = true;
  if (editor) audio.hidden = false;
  else $('transport').hidden = false;
  playState();
});
$('locale').onclick = () => { isZh = !isZh; translate(); };
$('channel').onchange = () => {
  setPreview(false);
  channel = $('channel').value;
  parts = versions.get(channel);
  syncCaptions([]);
  $('result').hidden = true;
  update('');
  if (parts) showResult(false);
};
$('run').onclick = transcribe;
for (const kind of ['txt', 'srt', 'vtt']) $(kind).onclick = () => save(kind);
$('edit').onclick = () => {
  if (editor) ++revision;
  draft = editDraft(parts);
  update();
  showResult(false);
  $('lines').querySelector('textarea')?.focus();
};
$('cancel').onclick = $('apply').onclick = event => {
  if (event.currentTarget.id === 'apply') {
    parts = applyEdits(draft.parts, draft.lines);
    if (editor) dirty = true;
    if (tracks?.left) versions.set(channel, parts);
  }
  draft = null;
  update();
  showResult(false);
  $('edit').focus();
};
$('copy').onclick = async () => {
  try {
    await navigator.clipboard.writeText(text());
    $('copied').textContent = t('Transcript copied.', '已复制文字。');
  } catch {
    $('copied').textContent = t('Copy unavailable. Select the text or save TXT.', '请选中文字复制，或下载 TXT。');
  }
};
$('play').onclick = () => player.paused ? play() : player.pause();
$('seek').oninput = e => {
  if (Number.isFinite(player.duration)) player.currentTime = e.target.value * player.duration / 1000;
};
for (const event of ['timeupdate', 'play', 'pause', 'loadedmetadata']) {
  audio.addEventListener(event, playState);
  video.addEventListener(event, playState);
}
new ResizeObserver(draw).observe(canvas);
$('choose').onclick = () => $('file').click();
$('file').onchange = e => {
  const file = e.target.files[0];
  if (editor) openFiles(e.target.files);
  else if (file) select(file);
  e.target.value = '';
};
$('sample').onclick = () => select(null);
$('preview').onclick = () => select(null, 'video');
for (const event of ['dragover','drop']) window.addEventListener(event, e => e.preventDefault());
$('drop').ondragover = () => { if (!busy && !draft) $('drop').classList.add('hover'); };
$('drop').ondragleave = () => $('drop').classList.remove('hover');
$('drop').ondrop = e => {
  $('drop').classList.remove('hover');
  if (editor) return openFiles(e.dataTransfer.files);
  const file = e.dataTransfer.files[0];
  if (file) select(file);
};
if (editor) {
  document.body.classList.add('preview', 'local-editor');
  $('open-subtitles').hidden = $('import-info').hidden = false;
  $('media-label').hidden = $('inference').hidden = $('duration').hidden = $('transport').hidden = true;
  $('try-clip').hidden = false;
  audio.controls = true;
  $('open-subtitles').onclick = () => $('subtitles').click();
  $('subtitles').onchange = event => {
    openFiles(event.target.files);
    event.target.value = '';
  };
  for (const el of [audio, video]) el.addEventListener('error', () => {
    if (el !== player || !source || el.currentSrc !== source) return;
    importError = 'media';
    updateEditor();
    if (parts) showResult(false);
  });
}
translate();
if (!editor) select(null, demo === 'video' || demo === 'stereo' ? demo : '');
