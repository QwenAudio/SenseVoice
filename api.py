# Set the device with environment, default is cuda:0
# export SENSEVOICE_DEVICE=cuda:1

import os
import re
from pathlib import Path
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse
from typing_extensions import Annotated
from typing import List
from enum import Enum
import soundfile as sf
import torch
import torchaudio
from model import SenseVoiceSmall
from funasr.utils.postprocess_utils import rich_transcription_postprocess
from io import BytesIO
from utils.device_env import resolve_sensevoice_device

TARGET_FS = 16000


class Language(str, Enum):
    auto = "auto"
    zh = "zh"
    en = "en"
    yue = "yue"
    ja = "ja"
    ko = "ko"
    nospeech = "nospeech"


def _load_model():
    device = resolve_sensevoice_device()
    directory = os.environ.get("SENSEVOICE_MODEL_DIR")
    if directory is None:
        return SenseVoiceSmall.from_pretrained(model="iic/SenseVoiceSmall", device=device)
    if not directory.strip():
        raise ValueError("SENSEVOICE_MODEL_DIR must point to a local SenseVoiceSmall snapshot.")

    root = Path(directory).expanduser().resolve()
    required = ("configuration.json", "config.yaml", "model.pt", "am.mvn",
                "chn_jpn_yue_eng_ko_spectok.bpe.model")
    for name in required:
        path = root / name
        if not path.is_file() or not path.stat().st_size:
            raise FileNotFoundError(f"SENSEVOICE_MODEL_DIR is missing a non-empty {name} in {root}")

    # Use the model registered by this checkout. Never import code from the mounted directory.
    from funasr import AutoModel

    return AutoModel.build_model(
        model=str(root), device=device, init_param=str(root / "model.pt"), trust_remote_code=False,
    )


m, kwargs = _load_model()
m.eval()

regex = r"<\|.*?\|>"

app = FastAPI()


@app.get("/", response_class=HTMLResponse)
async def root():
    return """
    <!DOCTYPE html>
    <html>
        <head>
            <meta charset=utf-8>
            <title>Api information</title>
        </head>
        <body>
            <a href='./docs'>Documents of API</a>
        </body>
    </html>
    """


def _decode_upload(data: bytes):
    try:
        audio, sample_rate = torchaudio.load(BytesIO(data))
    except (ImportError, RuntimeError):
        # Recent torchaudio requires optional TorchCodec even for PCM WAV.
        try:
            samples, sample_rate = sf.read(BytesIO(data), dtype="float32", always_2d=True)
        except sf.SoundFileError as error:
            raise HTTPException(status_code=400, detail="Cannot decode audio. Upload a WAV or MP3 file.") from error
        audio = torch.from_numpy(samples.T)  # channels, frames, as returned by torchaudio.load
    if not audio.numel():
        raise HTTPException(status_code=400, detail="The audio file is empty.")
    if not torch.isfinite(audio).all():
        raise HTTPException(status_code=400, detail="The audio file contains non-finite samples.")
    return audio, sample_rate


@app.post("/api/v1/asr")
async def turn_audio_to_text(
    files: Annotated[List[UploadFile], File(description="wav or mp3 audios in 16KHz")],
    keys: Annotated[str, Form(description="one name per audio file, separated by commas")] = None,
    lang: Annotated[Language, Form(description="language of audio content")] = "auto",
    use_itn: Annotated[bool, Form(description="apply inverse text normalization")] = False,
    output_timestamp: Annotated[
        bool, Form(description="return words and matching [start_ms, end_ms] pairs for each file")
    ] = False,
):
    if not keys:
        key = [f.filename for f in files]
    else:
        key = keys.split(",")
        if len(key) != len(files) or any(not name.strip() for name in key):
            raise HTTPException(
                status_code=400,
                detail="Provide one non-empty entry in keys per file, separated by commas.",
            )

    audios = []
    active = []
    results = [None] * len(files)
    for index, file in enumerate(files):
        data_or_path_or_list, audio_fs = _decode_upload(await file.read())

        duration_ms = data_or_path_or_list.shape[-1] * 1000 // audio_fs

        # transform to target sample
        if audio_fs != TARGET_FS:
            resampler = torchaudio.transforms.Resample(orig_freq=audio_fs, new_freq=TARGET_FS)
            data_or_path_or_list = resampler(data_or_path_or_list)

        mono = data_or_path_or_list.mean(0)
        # An all-zero waveform can produce a word and a spurious alignment.
        # Do not apply a loudness threshold to quiet recordings.
        if not mono.any():
            item = {"key": key[index], "text": "", "raw_text": "", "clean_text": ""}
            if output_timestamp:
                item.update(words=[], timestamp=[])
            results[index] = item
            continue
        active.append((index, duration_ms))
        audios.append(mono)

    if not audios:
        return {"result": results}

    # Keep alignment request-local, even when the model's defaults include it.
    inference_options = dict(kwargs, output_timestamp=output_timestamp)
    res = m.inference(
        data_in=audios,
        language=lang or "auto",
        use_itn=use_itn,
        ban_emo_unk=False,
        key=[key[index] for index, _ in active],
        fs=TARGET_FS,
        **inference_options,
    )
    rows = res[0] if res and res[0] else []
    if not rows and len(active) == len(files):
        return {"result": []}
    if len(rows) != len(active):
        raise HTTPException(status_code=500, detail="Unexpected number of transcriptions.")
    for (index, duration_ms), item in zip(active, rows):
        # The final CTC frame may extend past the end of a short recording.
        if output_timestamp and item.get("timestamp"):
            start, end = item["timestamp"][-1]
            if start >= duration_ms:
                # No room for the last word. Keep the text without a partial alignment.
                item.update(words=[], timestamp=[])
            elif end > duration_ms:
                item["timestamp"][-1] = [start, duration_ms]
        item["raw_text"] = item["text"]
        item["clean_text"] = re.sub(regex, "", item["text"], 0, re.MULTILINE)
        item["text"] = rich_transcription_postprocess(item["text"])
        results[index] = item
    return {"result": results}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=50000)
