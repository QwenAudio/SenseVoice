import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { stat } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { join, resolve } from 'node:path';
import { parseArgs } from 'node:util';
import { RATE, audible, windowSamples } from '../../web/audio.mjs';
import { splitPcm } from './segments.mjs';

async function* decode(file) {
  const child = spawn('ffmpeg', [
    '-nostdin', '-loglevel', 'error', '-xerror', '-protocol_whitelist', 'file,pipe',
    '-i', resolve(file), '-map', '0:a:0', '-ac', '1', '-ar', String(RATE), '-f', 's16le', 'pipe:1',
  ], { stdio: ['ignore', 'pipe', 'inherit'] });
  // Track spawn failures even while the consumer is still reading stdout.
  const done = once(child, 'close').catch(error => error);
  try {
    yield* child.stdout;
    const status = await done;
    if (status instanceof Error) throw status;
    if (status[0] !== 0) throw new Error('FFmpeg failed to decode the recording');
  } finally {
    if (child.exitCode === null && !child.signalCode) child.kill();
    await done;
  }
}

async function main() {
  const { values, positionals } = parseArgs({
    allowPositionals: true,
    options: {
      'max-seconds': { type: 'string', default: '12' },
      language: { type: 'string', default: 'auto' },
      help: { type: 'boolean' },
    },
  });
  const usage = 'node examples/node/transcribe.mjs MODEL_DIR RECORDING '
    + '[--max-seconds 8..25] [--language auto|zh|en|ja|ko|yue]';
  if (values.help) return console.log(usage);
  if (positionals.length !== 2) throw new Error(usage);
  const [directory, file] = positionals;
  const seconds = Number(values['max-seconds']);
  windowSamples(seconds);
  const { language } = values;
  if (!['auto', 'zh', 'en', 'ja', 'ko', 'yue'].includes(language)) throw new Error(usage);
  const model = join(directory, 'model.int8.onnx');
  const tokens = join(directory, 'tokens.txt');
  for (const path of [file, model, tokens]) {
    const info = await stat(path);
    if (!info.isFile() || info.size === 0) throw new Error(`Expected a nonempty file at ${path}`);
  }

  const { OfflineRecognizer } = createRequire(import.meta.url)('sherpa-onnx-node');
  const recognizer = new OfflineRecognizer({
    featConfig: { sampleRate: RATE, featureDim: 80 },
    modelConfig: {
      senseVoice: { model, language, useInverseTextNormalization: 1 },
      tokens, numThreads: 4, provider: 'cpu', debug: 0,
    },
  });
  let count = 0;
  for await (const { start, samples } of splitPcm(decode(file), seconds)) {
    let text = '';
    if (audible(samples)) {
      const stream = recognizer.createStream();
      stream.acceptWaveform({ sampleRate: RATE, samples });
      recognizer.decode(stream);
      text = recognizer.getResult(stream).text.trim();
    }
    // Retain empty intervals so callers can reconstruct the original timeline.
    const row = { start_s: start / RATE, end_s: (start + samples.length) / RATE, text };
    if (!process.stdout.write(JSON.stringify(row) + '\n')) await once(process.stdout, 'drain');
    count++;
  }
  if (!count) throw new Error('The recording contains no audio samples');
}

main().catch(error => {
  console.error(error.message);
  process.exitCode = 1;
});
