# SenseVoice

「[简体中文](./README_zh.md)」|「[English](./README.md)」|「日本語」|「[Türkçe](./README_tr.md)」

SenseVoiceSmall は中国語（普通話・広東語）、英語、日本語、韓国語の音声を文字に起こし、言語や感情、音響イベントを推定します。

**公開サンプルで試す**

- [何という地名が聞こえますか？](https://www.funasr.com/en/blog/speech-30-days/day-01.html) 6 秒間の中国語の音声を聞いてから、[Colab の CPU で同じ音声を文字起こし](https://colab.research.google.com/github/QwenAudio/SenseVoice/blob/main/examples/first_transcript.ipynb)して、地名を確認し、TXT を保存できます（教材は英語・中国語）。
- [1 本の録音で 2 人の発話を区別する](https://huggingface.co/spaces/FunAudioLLM/SenseVoice?demo=speakers) · **Label speakers on CPU** を押して、*I did go* と読む 2 つの箇所に同じ番号が付くか確認します。字幕を修正して SRT を保存できます。アップロードした音声はサーバーで処理されます。
- **[同じ言葉、違う声の調子](https://huggingface.co/spaces/FunAudioLLM/SenseVoice?demo=emotion)** · 同じ英文を読んだ 2 つの音声を聞いてみましょう。どちらが楽しそうに聞こえますか？ **Compare both on CPU** を押すと、書き起こしとモデルが予測した感情ラベルを並べて確認できます。インストールも録音のアップロードも不要です。
- [9 秒の動画で保存済みの字幕を編集](https://www.funasr.com/tools/sensevoice/?demo=video) · [左右のチャンネル別に字幕を編集](https://www.funasr.com/tools/sensevoice/?demo=stereo) · どちらも保存済みの字幕を使うため、モデルのダウンロードは不要です。4 秒で一時停止し、**Edit text** を選びます。2 つ目の字幕の「个」と「篇」の間にカーソルを置き、**Split here** を押します。**Apply edits** で確定すると SRT または WebVTT を保存できます。

**自分のファイルを端末上で処理する**

- [既存の SRT や WebVTT を校正](https://www.funasr.com/tools/sensevoice/?demo=edit) · 字幕と動画を開いて再生しながら修正できます。アップロードやモデルのダウンロードは不要です。
- **ブラウザで音声や動画を文字起こし**（最長 5 分、最大 32 MB）。端末内で処理し、修正後に TXT、SRT、WebVTT で保存できます。[対応形式とセルフホスト手順](./web/README.md)。
  - **[ウェブ版を開く](https://www.funasr.com/tools/sensevoice/)** · [Hugging Face ミラー](https://funaudiollm-sensevoice-web.static.hf.space/) · サンプルまたは手元のファイルを選びます。初回の文字起こし時に約 256 MB をダウンロードします。
  - **[オフライン版の ZIP をダウンロード](https://www.funasr.com/downloads/sensevoice/1a8d6c268544/SenseVoice-Offline.zip)**（約 245 MB）· すべて展開して `index.html` を開きます。[オフライン版の使い方](./web/portable/README.md)。
- **[Windows 10/11 x64 でオフラインで SRT 字幕を作成](https://www.funasr.com/en/deploy/llama-cpp.html#windows-subtitles)**。ZIP のハッシュを確認し、すべて展開して `FunASR.exe` を起動します。WAV、MP3、FLAC をドロップしてください。SenseVoiceSmall を同梱し、Python なしで CPU 上で動作します。
- **CPU で 6 秒の音声を書き起こす。** Linux または Apple シリコン搭載の Mac で [CLI をダウンロード](https://github.com/modelscope/FunASR/releases/tag/runtime-llamacpp-v0.2.6)し、[サンプルを実行](https://www.funasr.com/en/llama-cpp.html#sensevoice-cpu)します。Q8 モデル、音声区間検出モデル、音声ファイルの合計は約 256 MB です。`--srt` を付けると字幕を出力できます。マイクでリアルタイム字幕を試すには、[サーバーをソースからビルド](./runtime/llama.cpp/sensevoice-server/README.md#try-live-captions-on-cpu)してください。
- [Python と CPU で短い WAV を文字起こしする](#python-cpu)。リポジトリをクローンせずに、任意のフォルダーから実行できます。
- [Handy でデスクトップアプリに音声入力する](https://github.com/modelscope/FunASR/blob/main/docs/community_projects.md#handy) · 日本語、中国語（普通話・広東語）、英語、韓国語には **SenseVoice Small**（約 241 MiB）を選びます。

[Colab の CPU で LoRA を学習](https://colab.research.google.com/github/QwenAudio/SenseVoice/blob/main/examples/ms_swift/quickstart.ipynb)、または[ローカルで実行](examples/ms_swift/README.md)。4 件の公開音声で学習からアダプターの再読み込みまで試せます。

<div align="center">  
<img src="image/sensevoice2.png">
</div>
[//]: # (<div align="center"><img src="image/sensevoice2.png" width="700"/> </div>)
 
<div align="center">  
<h4>
<a href="https://www.funasr.com/en/"> ホームページ </a>
｜<a href="#最新动态"> 最新情報 </a>
｜<a href="#Benchmarks"> 性能評価 </a>
｜<a href="#环境安装"> 環境インストール </a>
｜<a href="#用法教程"> 使用方法チュートリアル </a>
｜<a href="#お問い合わせ"> お問い合わせ </a>
</h4>

モデルリポジトリ：[modelscope](https://www.modelscope.cn/models/iic/SenseVoiceSmall)，[huggingface](https://huggingface.co/FunAudioLLM/SenseVoiceSmall)，[GGUF](https://huggingface.co/FunAudioLLM/SenseVoiceSmall-GGUF)，[llama.cpp ガイド](https://www.funasr.com/llama-cpp.html)

オンライン体験：
[modelscope demo](https://www.modelscope.cn/studios/iic/SenseVoice), [huggingface space](https://huggingface.co/spaces/FunAudioLLM/SenseVoice)

</div>

> **SenseVoiceSmall**は中国語、広東語、英語、日本語、韓国語のASRと言語識別に対応し、感情・音声イベントタグも出力します。このモデル単体では話者 ID を付与しません。

- **誰がいつ話したかを知るには**、[CPU で SenseVoiceSmall、FSMN-VAD、CAM++ を組み合わせる](./README.md#speaker-diarization)か、[FunASR でインタビューを SRT に書き出します](https://www.funasr.com/en/docs/command-line.html#speakers-and-hotwords)。
- **2 本の録音の話者が同じか確かめたい場合**は、[Jev-Tiny の公開サンプルを聴いて](https://huggingface.co/spaces/FunAudioLLM/qwen-audio-jev?demo=tiny-speakers)、**Same speaker?** で **Decide with Tiny** を選びます。[Qwen-Audio-Jev の例](https://github.com/QwenAudio/Qwen-Audio-Jev/blob/main/examples/noul.json)では同じ話者である確率を推定します。本人確認には使えません。

<a name="核心功能"></a>
<!-- qwen-audio-guide:start -->
## Qwen Audio モデルガイド

<table>
<thead>
<tr>
<th align="left" scope="col" width="19%">分野</th>
<th align="left" scope="col" width="81%">モデルリポジトリ</th>
</tr>
</thead>
<tbody>
<tr>
<th align="left" scope="row">音声認識</th>
<td><a href="https://github.com/QwenAudio/Fun-ASR">Fun-ASR</a>（<a href="https://github.com/QwenAudio/Fun-ASR">Fun-ASR-Nano</a>、<a href="https://github.com/QwenAudio/Fun-ASR">Fun-ASR-MLT-Nano</a>） · <strong><a href="https://github.com/QwenAudio/SenseVoice">SenseVoice</a></strong></td>
</tr>
<tr>
<th align="left" scope="row">音声合成</th>
<td><a href="https://github.com/QwenAudio/CosyVoice">CosyVoice model</a>（<a href="https://github.com/QwenAudio/CosyVoice">Fun-CosyVoice 3.0</a>、<a href="https://github.com/QwenAudio/CosyVoice">CosyVoice 2.0</a>、<a href="https://github.com/QwenAudio/CosyVoice">CosyVoice 1.0</a>）</td>
</tr>
<tr>
<th align="left" scope="row">音声対話</th>
<td><a href="https://github.com/QwenAudio/Fun-Audio-Chat">Fun-Audio-Chat</a></td>
</tr>
<tr>
<th align="left" scope="row">音声理解・音声生成</th>
<td><a href="https://github.com/QwenAudio/ThinkSound">ThinkSound</a> · <a href="https://github.com/QwenAudio/FunCineForge">FunCineForge</a> · <a href="https://github.com/QwenAudio/FunMusic">FunMusic</a> · <a href="https://github.com/QwenAudio/OmniAudio">OmniAudio</a></td>
</tr>
</tbody>
</table>

> [!NOTE]
> **公式商用 API サービス** — 上記のオープンソースモデルに加え、チームは独自開発のクローズドソースのフラッグシップモデルも提供しています。用途に応じて、音声認識、音声合成、リアルタイム対話の API を選択できます。 <kbd>商用 API · 非公開</kbd>
> - **商用モデルシリーズ：** 音声認識：[Qwen-Audio-3.1 ASR シリーズ](https://docs.qwencloud.com/developer-guides/speech/speech-to-text-models) · 音声合成：[Qwen-Audio-3.1 TTS シリーズ](https://docs.qwencloud.com/developer-guides/speech/tts-models) · リアルタイム対話：[Qwen-Audio-3.1 Realtime シリーズ](https://docs.qwencloud.com/developer-guides/speech/s2s-models)
> - **API 接続・商用製品：** 有料 API ドキュメントは [QwenCloud](https://docs.qwencloud.com/developer-guides/getting-started/model-selection#speech) および [Alibaba Cloud Model Studio](https://www.alibabacloud.com/help/en/model-studio/models#speech)、商用アプリは [CosyVoice APP / PC / Studio](https://cosyvoice.net/?lang=en) <kbd>商用製品</kbd> をご覧ください。
<!-- qwen-audio-guide:end -->

# コア機能 🎯
**SenseVoice**は、高精度な多言語音声認識、感情認識、および音声イベント検出に焦点を当てています。
- **研究範囲と公開済みcheckpoint：** より広いSenseVoice研究では40万時間以上の学習データと50以上の言語対応が報告されています。公開済みのSenseVoiceSmall checkpointは中国語、広東語、英語、日本語、韓国語に対応し、下記のbenchmark比較は記載されたタスクと言語に限定されます。
- **リッチテキスト認識：** 
  - 優れた感情認識能力を持ち、テストデータで現在の最良の感情認識モデルの効果を達成および上回ります。
  - 音声イベント検出能力を提供し、音楽、拍手、笑い声、泣き声、咳、くしゃみなどのさまざまな一般的な人間とコンピュータのインタラクションイベントを検出します。
- **効率的な推論：** SenseVoiceSmallは非自己回帰エンドツーエンドフレームワークを採用し、低遅延で推論します。テスト条件と速度比較は下記のbenchmarkを参照してください。
- **簡単な微調整：** 便利な微調整スクリプトと戦略を提供し、ユーザーがビジネスシナリオに応じてロングテールサンプルの問題を簡単に解決できるようにします。
- **サービス展開：** マルチコンカレントリクエストをサポートする完全なサービス展開パイプラインを提供し、クライアントサイドの言語にはPython、C++、HTML、Java、C#などがあります。

<a name="最新动态"></a>
# 最新情報 🔥
- **現在のデプロイ経路：** [FunASR](https://pypi.org/project/funasr/) をインストールすると、SenseVoice の Python、OpenAI 互換サービス、コンテナ workflow を利用できます。[リリースノート](https://github.com/modelscope/FunASR/releases/latest) · [SenseVoice Releases](https://github.com/QwenAudio/SenseVoice/releases)
- **VAD なしの長時間音声：** `long_audio_no_vad.py` は有界の重複ウィンドウと raw chunk 出力を使うため、時間単位の録音を一度にモデルへ渡す必要がありません。[スクリプト ->](./long_audio_no_vad.py)
- **統合 diarization の選択肢：** FunASR ecosystem は OpenMOSS/MOSS-Transcribe-Diarize をサポートし、オフラインで転写、タイムスタンプ、匿名話者ラベルを返します。[デプロイガイド ->](https://www.funasr.com/en/deploy/moss-transcribe-diarize.html)

> 完全なバージョン履歴は [Releases](https://github.com/QwenAudio/SenseVoice/releases) を参照してください。

<a name="Benchmarks"></a>
# ベンチマーク 📝

## 多言語音声認識

オープンソースのベンチマークデータセット（AISHELL-1、AISHELL-2、Wenetspeech、Librispeech、Common Voiceを含む）でSenseVoiceとWhisperの多言語音声認識性能と推論効率を比較しました。中国語と広東語の認識効果において、SenseVoice-Smallモデルは明らかな効果の優位性を持っています。

<div align="center">  
<img src="image/asr_results1.png" width="400" /><img src="image/asr_results2.png" width="400" />
</div>

## 感情認識

現在、広く使用されている感情認識のテスト指標と方法が不足しているため、複数のテストセットでさまざまな指標をテストし、最近のベンチマークの複数の結果と包括的に比較しました。選択されたテストセットには、中国語/英語の両方の言語と、パフォーマンス、映画、自然な会話などのさまざまなスタイルのデータが含まれています。ターゲットデータの微調整を行わない前提で、SenseVoiceはテストデータで現在の最良の感情認識モデルの効果を達成および上回ることができました。

CASIA や RAVDESS でゼロショット評価を再現するには、[感情認識の評価手順](./benchmarks/ser/README.md)を参照してください。整形前の感情タグを使い、クラスごとの正解率の平均（UA）と全サンプルの正解率（WA）を報告します。

<div align="center">  
<img src="image/ser_table.png" width="1000" />
</div>

さらに、テストセットで複数のオープンソースの感情認識モデルを比較し、結果はSenseVoice-Largeモデルがほぼすべてのデータで最良の効果を達成し、SenseVoice-Smallモデルも多数のデータセットで他のオープンソースモデルを上回る効果を達成したことを示しています。

<div align="center">  
<img src="image/ser_figure.png" width="500" />
</div>

## イベント検出

SenseVoiceは音声データのみでトレーニングされていますが、イベント検出モデルとして単独で使用することもできます。環境音分類ESC-50データセットで、現在業界で広く使用されているBEATSおよびPANNモデルの効果と比較しました。SenseVoiceモデルはこれらのタスクで良好な効果を達成しましたが、トレーニングデータとトレーニング方法の制約により、イベント分類の効果は専門のイベント検出モデルと比較してまだ一定の差があります。

<div align="center">  
<img src="image/aed_figure.png" width="500" />
</div>

## 推論効率

下図のbenchmark設定では、SenseVoiceSmallは非自己回帰エンドツーエンドアーキテクチャを採用し、同程度のパラメータ数でWhisper-Smallより5倍以上、Whisper-Largeより15倍高速です。

<div align="center">  
<img src="image/inference.png" width="1000" />
</div>

<a name="python-cpu"></a>
# Python と CPU で短い音声を文字起こしする

新しい Python 環境を用意します。互換性のある PyTorch と torchaudio がすでに入っている場合は、最初のコマンドを省略できます。

```shell
python -m pip install torch torchaudio
python -m pip install funasr
```

```python
from funasr import AutoModel
from funasr.utils.postprocess_utils import rich_transcription_postprocess

model = AutoModel(model="iic/SenseVoiceSmall", device="cpu", disable_update=True)
audio = "https://isv-data.oss-cn-hangzhou.aliyuncs.com/ics/MaaS/ASR/test_audio/asr_example_en.wav"
result = model.generate(input=audio, language="auto", use_itn=True)
print(rich_transcription_postprocess(result[0]["text"]))
```

初回実行時に FunASR が ModelScope から SenseVoiceSmall をダウンロードします。約 2 秒の英語のサンプルでは `He tried to think how it could be.` と表示されます。自分の短い WAV ファイルを使う場合は、`audio` にそのパスを指定してください。長い録音には [FSMN-VAD による分割例](#用法教程)を参照してください。

[第 1 回の演習](./examples/first_transcript.ipynb)を手元で試すには、教材の WAV を作業ディレクトリに `day-01.wav` という名前で保存し、上の例で `audio = "day-01.wav"` に変更します。結果に「滨海新区」が含まれるか確認してください。

<a name="环境安装"></a>
# 環境インストール 🐍

以降の例ではリポジトリ内のソースコードを使用します。リポジトリのルートで次のコマンドを実行してください。

```shell
python -m pip install -r requirements.txt
```

このコマンドは互換性のある既存のパッケージを維持します。WebUI で英語や韓国語の発話の切れ目に空白が入らない場合は、`python -m pip install -U funasr` を実行して WebUI を再起動してください。

<a name="用法教程"></a>
# 使用方法 🛠️

## 推論

一般的な音声形式に対応しています。長時間の録音は、エンコーダへ送る前に分割する必要があります。以下の例では、その分割に FSMN-VAD を使用します。

```python
from funasr import AutoModel
from funasr.utils.postprocess_utils import rich_transcription_postprocess

model_dir = "iic/SenseVoiceSmall"


model = AutoModel(
    model=model_dir,
    trust_remote_code=True,
    remote_code="./model.py",  
    vad_model="fsmn-vad",
    vad_kwargs={"max_single_segment_time": 30000},
    device="cuda:0",
)

# en
res = model.generate(
    input=f"{model.model_path}/example/en.mp3",
    cache={},
    language="auto",  # "zh", "en", "yue", "ja", "ko", "nospeech"
    use_itn=True,
    batch_size_s=60,
    merge_vad=True,  #
    merge_length_s=15,
)
text = rich_transcription_postprocess(res[0]["text"])
print(text)
```

<details><summary>パラメータの説明（クリックして展開）</summary>

- `model_dir`：モデル名、またはローカルディスク上のモデルパス。
- `trust_remote_code`：
  - `True`は、modelコードの実装が`remote_code`からロードされることを意味し、`remote_code`は`model`コードの正確な位置を指定します（例：現在のディレクトリの`model.py`）。絶対パス、相対パス、およびネットワークURLをサポートします。
  - `False`は、modelコードの実装が[FunASR](https://github.com/modelscope/FunASR)内部に統合されたバージョンであることを意味し、この場合、現在のディレクトリの`model.py`を変更しても効果がありません。FunASR内部バージョンがロードされるためです。モデルコード[こちらを参照](https://github.com/modelscope/FunASR/tree/main/funasr/models/sense_voice)。
- `vad_model`：VAD（音声活動検出）を有効にすることを示します。VADの目的は、長い音声を短いクリップに分割することです。この場合、推論時間にはVADとSenseVoiceの合計消費が含まれ、エンドツーエンドの遅延を表します。SenseVoiceモデルの推論時間を個別にテストする場合は、VADモデルを無効にできます。
- `vad_kwargs`：VADモデルの設定を指定します。`max_single_segment_time`：`vad_model`による音声セグメントの最大長を示し、単位はミリ秒（ms）です。
- `use_itn`：出力結果に句読点と逆テキスト正規化が含まれるかどうか。
- `batch_size_s`：動的バッチの使用を示し、バッチ内の音声の合計長を秒（s）で測定します。
- `merge_vad`：VADモデルによって分割された短い音声フラグメントをマージするかどうか。マージ後の長さは`merge_length_s`で、単位は秒（s）です。
- `ban_emo_unk`：emo_unkラベルを無効にする。
</details>

### VAD なしの長時間音声

長い録音をまとめて `model.generate` に渡すと、エンコーダーのメモリが不足することがあります。VAD を使わない場合は [long_audio_no_vad.py](./long_audio_no_vad.py) を実行してください。FFmpeg で音声を読み込み、隣り合う区間が 2 秒ずつ重なるように 30 秒単位で処理します。

```bash
python long_audio_no_vad.py meeting.mp3 \
  --output meeting.txt \
  --window-seconds 30 \
  --overlap-seconds 2
```

分割結果の JSONL ファイルは `--chunks-output` で指定できます。どちらの出力オプションにもファイル名を指定し、入力音声、全文、分割結果にはそれぞれ異なるパスを使ってください。

FFmpeg がデコードエラーを報告した場合や、音声フレームを取得できなかった場合は、既存の出力ファイルを変更せずに終了します。音声フレームがあれば無音の録音も処理できます。

隣り合う区間の末尾と先頭で完全に一致する文字列だけを重複として除きます。重複を残すには `--no-dedupe` を指定してください。`meeting.chunks.jsonl` には各区間の認識結果と入力音声上の位置が記録されます。この位置は区間の境界を示し、単語の時刻は示しません。分割位置によって認識結果が変わることがあるため、発話の切れ目で分割できる場合は上の VAD を使う方法をお勧めします。

すべての入力が短い音声（30秒未満）であり、バッチ推論が必要な場合、推論効率を向上させるためにVADモデルを削除し、`batch_size`を設定できます。

```python
model = AutoModel(model=model_dir, trust_remote_code=True, device="cuda:0")

res = model.generate(
    input=f"{model.model_path}/example/en.mp3",
    cache={},
    language="auto", # "zh", "en", "yue", "ja", "ko", "nospeech"
    use_itn=True,
    batch_size=64, 
)
```

詳細な使用方法については、[ドキュメント](https://github.com/modelscope/FunASR/blob/main/docs/tutorial/README.md)を参照してください。

### 直接推論

任意の形式の音声入力をサポートし、入力音声の長さは30秒以下に制限されます。

```python
from model import SenseVoiceSmall
from funasr.utils.postprocess_utils import rich_transcription_postprocess

model_dir = "iic/SenseVoiceSmall"
m, kwargs = SenseVoiceSmall.from_pretrained(model=model_dir, device="cuda:0")
m.eval()

res = m.inference(
    data_in=f"{kwargs['model_path']}/example/en.mp3",
    language="auto", # "zh", "en", "yue", "ja", "ko", "nospeech"
    use_itn=False,
    ban_emo_unk=False,
    **kwargs,
)

text = rich_transcription_postprocess(res[0][0]["text"])
print(text)
```

### CPU で実行する（llama.cpp / GGUF）

[付属の中国語音声を書き起こす手順](./runtime/llama.cpp/README.md#your-first-transcript)では、C++ の認識プログラムをビルドし、SenseVoiceSmall の F16 モデルを 1 ファイルだけダウンロードして、出力を正解例と比較します。Python を使うのは任意のダウンロードツールだけです。認識には GPU も Python も必要ありません。

短いサンプルは VAD なしで処理できます。長い録音には [VAD の使い方](./runtime/llama.cpp/README.md#when-to-add-vad)、HTTP や WebSocket から音声を送る場合は[サーバーの手順](./runtime/llama.cpp/sensevoice-server/README.md)を参照してください。

[GGUF モデル](https://huggingface.co/FunAudioLLM/SenseVoiceSmall-GGUF) · [CPU ベンチマーク](./runtime/llama.cpp/BENCHMARKS.md)

## サービス展開

未完了

### エクスポートとテスト
<details><summary>CPU で ONNX と LibTorch を実行する</summary>

リポジトリのルートでどちらかのデモを実行します。初回実行時に必要なファイルをダウンロードします。
どちらも同じ英語の音声を文字起こしします。

#### ONNX

ONNX 用に新しい環境を作成する場合は Python 3.12 を推奨します。長い録音を扱う `onnx-asr` のサンプルには Python 3.11 以降が必要です。

```bash
python -m pip install "funasr-onnx>=0.4.12" "modelscope>=1.38.1"
python demo_onnx.py
```

[demo_onnx.py](./demo_onnx.py) は `quantize=True` を指定し、
[`iic/SenseVoiceSmall-onnx`](https://modelscope.cn/models/iic/SenseVoiceSmall-onnx)
から約 241 MB の量子化済みモデルを読み込みます。`iic/SenseVoiceSmall` からは
トークナイザーとサンプル音声だけを取得します。PyTorch のインストールやローカルでのエクスポートは不要です。

[onnx-asr](https://github.com/istupakov/onnx-asr) で長い録音を区間ごとに文字起こしするには、
[このリポジトリのアダプター](./demo_onnx_asr.py)を使います。まず英語のサンプルで試せます。

```bash
python -m pip install "funasr-onnx>=0.4.12" "modelscope>=1.38.1" "onnx-asr[hub]>=0.13.0"
python demo_onnx_asr.py --vad
```

手元の録音には `python demo_onnx_asr.py recording.wav --vad` を使います。`--vad` の初回使用時に
[Silero VAD](https://huggingface.co/istupakov/silero-vad-onnx)（約 2.2 MB）をダウンロードします。
各行には区間の開始時刻と終了時刻（秒）、認識結果が順に表示されます。30 秒以内の録音では `--vad` を省略できます。
オフラインでは音声ファイルと `--model-dir DIR` を指定し、区間検出には `silero_vad.onnx` を含むディレクトリを
`--vad-dir DIR` で指定してください。

#### LibTorch

```bash
python -m pip install -r requirements.txt "funasr-torch>=0.1.7"
python demo_libtorch.py
```

[demo_libtorch.py](./demo_libtorch.py) は初回実行時に `iic/SenseVoiceSmall` をダウンロードし、
モデルのディレクトリに `model.torchscript` を書き出します。
書き込み権限と、出力ファイル用に約 940 MB の空き容量が必要です。

出力に `50 pieces of gold.` が含まれることを確認してください。
両方のランタイムで数字の表記と句読点を制御するには `textnorm="withitn"` を使います。
`textnorm="woitn"` に変更すると、この音声では `fifty pieces of gold` になります。
上の `AutoModel.generate` の例では `use_itn` を使います。

</details>

### 展開

[LibreChat で SenseVoice を使って音声入力する（英語）](./examples/librechat/README.md) · [音声設定の YAML](./examples/librechat/stt.yaml)

### FastAPIを使った展開

依存パッケージをインストールしてから、リポジトリのルートでサーバーを起動します。
初回起動時には必要に応じて SenseVoiceSmall がダウンロードされます。
`auto` は CUDA が使える場合は GPU、それ以外は CPU を使います。CPU を指定するには
`SENSEVOICE_DEVICE=cpu` を設定します。

```bash
export SENSEVOICE_DEVICE=auto
python -m uvicorn api:app --host 127.0.0.1 --port 50000
```

起動が完了したら、別のターミナルでリポジトリのルートに移動し、付属の 6 秒間の音声を送信します。

```bash
curl -fsS -F 'files=@runtime/llama.cpp/tests/sample.wav' http://127.0.0.1:50000/api/v1/asr
```

応答の JSON で `result[0].clean_text` を確認してください。`@` の後のパスを自分の音声ファイルに
置き換えるか、[ローカルの API ドキュメント](http://127.0.0.1:50000/docs) からファイルを選択できます。

### Docker Compose で CPU 版を起動する

Linux x86-64 で、`--wait` に対応した Docker Compose v2 を使います。
リポジトリのルートで次のコマンドを実行すると、[CPU 版](./Dockerfile.cpu)をローカルでビルドできます。
CUDA やコンテナレジストリへのログインは不要です。初回はモデルを永続ボリュームにダウンロードするため、数分かかることがあります。

```bash
docker compose up --build --wait
curl -fsS -F 'files=@runtime/llama.cpp/tests/sample.wav' http://127.0.0.1:50000/api/v1/asr
```

`result[0].clean_text` に「滨海新区」が含まれることを確認します。
[ローカルの API 画面](http://127.0.0.1:50000/docs)から自分の音声も試せます。
ポートはローカルホストでのみ公開されます。`docker compose down` で停止してもモデルは保持されます。
最近の ModelScope では、初回の `model.pt` のダウンロードに最大 4 接続を使います。
`unhealthy` と表示されたら、`docker compose logs --tail 50 sensevoice` で進捗を確認します。
ダウンロードが進んでいる場合は、完了後に `docker compose ps` で状態を確認してください。
プロキシが範囲リクエストを拒否する場合は、環境変数 `MODELSCOPE_DOWNLOAD_PARALLEL_WORKERS=1` を設定してから、同じ起動コマンドを実行してください。

### 手元のモデルで CPU サーバーを起動する

信頼できる [SenseVoiceSmall](https://www.modelscope.cn/models/iic/SenseVoiceSmall) の
`model.pt`、`config.yaml`、`configuration.json`、`am.mvn`、`chn_jpn_yue_eng_ko_spectok.bpe.model`
を同じディレクトリに置きます。イメージのビルドにはネット接続が必要です。
ポート 50000 を空けてから以下を実行すると、モデルを読み取り専用でマウントできます。

```bash
export SENSEVOICE_HOST_MODEL_DIR="$HOME/models/SenseVoiceSmall"
docker compose -f docker-compose.yaml -f docker-compose.local.yaml up --build --wait
```

停止するには `docker compose -f docker-compose.yaml -f docker-compose.local.yaml down` を実行します。

### NVIDIA GPU 版

CPU 版を停止してポート 50000 を解放し、NVIDIA コンテナランタイムと CUDA 版の Dockerfile を使用します。

```bash
docker build -t sensevoice .
docker run --rm --gpus all -p 127.0.0.1:50000:50000 -v sensevoice-models:/models sensevoice
```

どちらもローカルビルドです。GitHub コンテナパッケージの取得には認証が必要です。

## 微調整

初めての方は [ms-swift で LoRA を学習して再読み込みする例](examples/ms_swift/README.md) をお試しください。以下は自分のデータで学習する手順です。

### トレーニング環境のインストール

```shell
python -m pip install -r requirements.txt
command -v sensevoice2jsonl funasr-train-ds torchrun
```

### データ準備

データ例
```text
{"key": "example_zh", "text_language": "<|zh|>", "emo_target": "<|NEUTRAL|>", "event_target": "<|Speech|>", "with_or_wo_itn": "<|withitn|>", "target": "开放时间早上9点至下午5点。", "source": "example/zh.mp3", "target_len": 14, "source_len": 561}
{"key": "example_en", "text_language": "<|en|>", "emo_target": "<|NEUTRAL|>", "event_target": "<|Speech|>", "with_or_wo_itn": "<|withitn|>", "target": "The tribal chieftain called for the boy and presented him with 50 pieces of gold.", "source": "example/en.mp3", "target_len": 15, "source_len": 717}
```
詳細は `data/train_example.jsonl` を参照してください。

<details><summary>データ準備の詳細</summary>

説明：
- `key`：音声ファイルのユニークID
- `source`：音声ファイルのパス
- `source_len`：音声ファイルのfbankフレーム数
- `target`：文字起こし結果
- `target_len`：target（文字起こし）の長さ
- `text_language`：音声ファイルの言語ID
- `emo_target`：音声ファイルの感情ラベル
- `event_target`：音声ファイルのイベントラベル
- `with_or_wo_itn`：句読点と逆テキスト正規化を含むかどうか

`train_text.txt`
```bash
BAC009S0764W0121 甚至出现交易几乎停滞的情况
BAC009S0916W0489 湖北一公司以员工名义贷款数十员工负债千万
asr_example_cn_en 所有只要处理 data 不管你是做 machine learning 做 deep learning 做 data analytics 做 data science 也好 scientist 也好通通都要都做的基本功啊那 again 先先对有一些>也许对
ID0012W0014 he tried to think how it could be
```
`train_wav.scp`
```bash
BAC009S0764W0121 https://isv-data.oss-cn-hangzhou.aliyuncs.com/ics/MaaS/ASR/test_audio/BAC009S0764W0121.wav
BAC009S0916W0489 https://isv-data.oss-cn-hangzhou.aliyuncs.com/ics/MaaS/ASR/test_audio/BAC009S0916W0489.wav
asr_example_cn_en https://isv-data.oss-cn-hangzhou.aliyuncs.com/ics/MaaS/ASR/test_audio/asr_example_cn_en.wav
ID0012W0014 https://isv-data.oss-cn-hangzhou.aliyuncs.com/ics/MaaS/ASR/test_audio/asr_example_en.wav
```
`train_text_language.txt`
言語IDは `<|zh|>`、`<|en|>`、`<|yue|>`、`<|ja|>`、および `<|ko|>`を含みます。
```bash
BAC009S0764W0121 <|zh|>
BAC009S0916W0489 <|zh|>
asr_example_cn_en <|zh|>
ID0012W0014 <|en|>
```
`train_emo.txt`
感情ラベルは、`<|HAPPY|>`、`<|SAD|>`、`<|ANGRY|>`、`<|NEUTRAL|>`、`<|FEARFUL|>`、`<|DISGUSTED|>` および `<|SURPRISED|>`を含みます。
```bash
BAC009S0764W0121 <|NEUTRAL|>
BAC009S0916W0489 <|NEUTRAL|>
asr_example_cn_en <|NEUTRAL|>
ID0012W0014 <|NEUTRAL|>
```
`train_event.txt`
イベントラベルは、 `<|BGM|>`、`<|Speech|>`、`<|Applause|>`、`<|Laughter|>`、`<|Cry|>`、`<|Sneeze|>`、`<|Breath|>` および `<|Cough|>`を含みます。
```bash
BAC009S0764W0121 <|Speech|>
BAC009S0916W0489 <|Speech|>
asr_example_cn_en <|Speech|>
ID0012W0014 <|Speech|>
```

SenseVoice のリポジトリ直下の `data/` に上記の 5 ファイルを置きます。検証用には別の音声を用意し、ファイル名の先頭を `train_` から `val_` に変えます。サンプルの URL をローカル音声の絶対パスに置き換え、各セット内で録音 ID を一致させてください。次の 2 つの変換方法から 1 つを選びます。5 ファイルがそろっている場合は次のコマンドを実行します。

```bash
(
  set -e
  for split in train val; do
    sensevoice2jsonl \
      ++scp_file_list="[data/${split}_wav.scp,data/${split}_text.txt,data/${split}_text_language.txt,data/${split}_emo.txt,data/${split}_event.txt]" \
      ++data_type_list="[source,target,text_language,emo_target,event_target]" \
      ++jsonl_file_out="data/${split}.jsonl"
  done
)
```

音声と書き起こしの 2 ファイルのみの場合、SenseVoice が言語、感情、イベントを推定します。学習前に推定結果を確認してください。

```bash
(
  set -e
  for split in train val; do
    sensevoice2jsonl \
      ++scp_file_list="[data/${split}_wav.scp,data/${split}_text.txt]" \
      ++data_type_list="[source,target]" \
      ++model_dir=iic/SenseVoiceSmall \
      ++jsonl_file_out="data/${split}.jsonl"
  done
)
```

</details>

### トレーニングの開始

自分の学習用・検証用リストを準備し、リポジトリ直下で実行します。LoRA の例で使う `data/*_example.jsonl` の音声パスは SenseVoiceSmall のモデルディレクトリを基準としています。以下のコマンドは割り当て済みの GPU を維持し、未指定の場合は GPU 0 を使います。

```bash
CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES-0}" TRAIN_DATA="$PWD/data/train.jsonl" VAL_DATA="$PWD/data/val.jsonl" bash finetune.sh
```

別のファイルを使う場合は `TRAIN_DATA` と `VAL_DATA` を変更してください。GPU を 2 枚使う場合は `CUDA_VISIBLE_DEVICES=0,1` を指定します。スクリプトは `funasr-train-ds` を探します。必要に応じて `TRAIN_TOOL` に `funasr/bin/train_ds.py` の絶対パスを指定してください。

## WebUI

```shell
python webui.py
```

ターミナルに表示されたローカル URL を開き、`en` のサンプルを選んで **Start** をクリックすると、文字起こしが始まります。SenseVoiceSmall のモデルに同梱されているサンプル（`zh`、`yue`、`en`、`ja`、`ko`）が表示されます。サンプルがない場合は、録音ファイルをアップロードするか、マイクを使ってください。

<div align="center"><img src="image/webui.png" width="700"/> </div>

## 注目すべきサードパーティの取り組み
- Triton (GPU) デプロイメントのベストプラクティス：Triton + TensorRT を使用し、FP32 でテスト。V100 GPU で加速比 526 を達成。FP16 のサポートは進行中です。[リポジトリ](https://github.com/modelscope/FunASR/blob/main/runtime/triton_gpu/README.md)
- Sherpa-onnx デプロイメントのベストプラクティス：SenseVoice を10種類のプログラミング言語（C++, C, Python, C#, Go, Swift, Kotlin, Java, JavaScript, Dart）で使用可能。また、iOS, Android, Raspberry Pi などのプラットフォームでも SenseVoice をデプロイできます。[リポジトリ](https://k2-fsa.github.io/sherpa/onnx/sense-voice/index.html)
- [Orca](https://github.com/stablyai/orca) では macOS、Linux、Windows で音声入力ができます。オフラインで使う前にアプリ内で SenseVoice モデルをダウンロードしてください。[v1.4.316](https://github.com/stablyai/orca/releases/tag/v1.4.316) は `transcribe-cpp` で GGUF モデルを読み込み、非ストリーミングで認識します。[v1.4.206 安定版](https://github.com/stablyai/orca/releases/tag/v1.4.206) には 中国語（普通話）、広東語、英語、日本語、韓国語を自動判別する [sherpa-onnx を使った実装](https://github.com/stablyai/orca/pull/7436) が含まれています。
- [SenseVoice.cpp](https://github.com/lovemefan/SenseVoice.cpp) GGMLに基づいて純粋なC/C++でSenseVoiceを推測し、3ビット、4ビット、5ビット、8ビット量子化などをサポートし、サードパーティの依存関係はありません。
- [streaming-sensevoice](https://github.com/pengzhendong/streaming-sensevoice) ストリーム型SenseVoiceは、チャンク（chunk）方式で推論を行います。擬似ストリーミング処理を実現するために、一部の精度を犠牲にして切り捨て注意機構（truncated attention）を採用しています。さらに、この技術はCTCプレフィックスビームサーチ（CTC prefix beam search）とホットワード強化機能もサポートしています。
- [OmniSenseVoice](https://github.com/lifeiteng/OmniSenseVoice) は、超高速推論とバッチ処理のために最適化されています。
- [SenseVoice Hotword](https://www.modelscope.cn/models/dengcunqin/SenseVoiceSmall_hotword)，ニューラルネットワークホットワード強化，[WeNetにおけるCPPNベースのニューラルネットワークホットワード強化のオープンソース](https://mp.weixin.qq.com/s/1QkIvh8j7rrUjRyWOgAvdA)。
## ライセンス

- このリポジトリのソースコードには [MIT ライセンス](./LICENSE) が適用されます。
- **SenseVoiceSmall の重みは商用利用できます**。[FunASR モデルライセンス v1.1](https://github.com/modelscope/FunASR/blob/414a50e35713c11d500c0dfe38741a028a8dfab3/MODEL_LICENSE) に従い、有料アプリやクラウドサービスでの利用、元の重みや変換後の重みの再配布が可能です。微調整後の重みは非公開のままにできます。出典と著者を明記し、SenseVoiceSmall のモデル名を保持してください。
- 第 3 条の解釈、アプリへの同梱、第三者による変換、クレジット表記例は [SenseVoiceSmall のモデルライセンス](./MODEL_LICENSE.md) をご覧ください。他のモデルについては各モデルカードをご確認ください。

# お問い合わせ

使用中に問題が発生した場合は、githubページで直接Issuesを提起できます。音声に興味のある方は、以下のDingTalkグループQRコードをスキャンしてコミュニティグループに参加し、交流と議論を行ってください。

|                          FunASR                          |
|:--------------------------------------------------------:|
| <img src="image/dingding_funasr.png" width="250"/></div> |
