([简体中文](./README_zh.md)|[English](./README.md)|[日本語](./README_ja.md)|Türkçe)


# Giriş

SenseVoiceSmall; Mandarin, Kantonca, İngilizce, Japonca ve Korece kayıtları yazıya döker. Bir kayıttaki dili, duyguyu ve ses olaylarını da tahmin edebilir.

**Herkese açık kayıtları deneyin**

- [Hangi yer adını duydunuz?](https://www.funasr.com/en/blog/speech-30-days/day-01.html) Altı saniyelik Mandarin Çincesi kaydını dinleyin. [Aynı kaydı Colab’da CPU ile yazıya dökün](https://colab.research.google.com/github/QwenAudio/SenseVoice/blob/main/examples/first_transcript.ipynb), yer adını kontrol edin ve TXT dosyasını indirin. Ders İngilizce ve Çince olarak sunuluyor.
- [Tek kayıtta iki konuşmacıyı etiketleyin](https://huggingface.co/spaces/FunAudioLLM/SenseVoice?demo=speakers) · **Label speakers on CPU** seçeneğini işaretleyin. *I did go* ifadesinin iki okunuşu aynı kimliği alıyor mu? Etiketleri düzenleyip SRT dosyasını indirin. Space, yüklenen dosyaları kendi sunucusunda işler.
- **[Aynı sözler, farklı ton](https://huggingface.co/spaces/FunAudioLLM/SenseVoice?demo=emotion)** · Aynı cümlenin iki okunuşunu dinleyin. Hangisi daha mutlu geliyor? Yazıya dökümleri ve tahmin edilen duygu etiketlerini yan yana görmek için **Compare both on CPU** seçeneğini işaretleyin. Yükleme veya kurulum gerekmez.
- [9 saniyelik videoda kayıtlı altyazıları düzenleyin](https://www.funasr.com/tools/sensevoice/?demo=video) · [Sol ve sağ etiketli stereo yazıya dökümü düzenleyin](https://www.funasr.com/tools/sensevoice/?demo=stereo) · Model indirmeye gerek yok. 4. saniyede duraklatın ve **Edit text** seçeneğini seçin. İmleci ikinci altyazıdaki 个 ile 篇 arasına getirin, **Split here** ardından **Apply edits** seçeneğini seçin. SRT veya WebVTT olarak kaydedin.

**Kendi dosyalarınızı yerelde kullanın**

- [Mevcut bir SRT veya WebVTT dosyasını gözden geçirin](https://www.funasr.com/tools/sensevoice/?demo=edit) · Altyazılarınızı ve isteğe bağlı olarak videoyu bırakın. Dosya yüklemeden, model indirmeden veya yeniden yazıya dökmeden bir satırı yeniden oynatın, düzeltin veya bölün.
- **Ses veya videoyu tarayıcınızda yerelde yazıya dökün** (en fazla 5 dakika ve 32 MB). Metni düzenleyip TXT, SRT veya WebVTT olarak kaydedin. [Biçimler ve kendi sunucunuzda barındırma](./web/README.md).
  - **[Web uygulamasını açın](https://www.funasr.com/tools/sensevoice/)** · [Hugging Face alternatifi](https://funaudiollm-sensevoice-web.static.hf.space/) · Örneği deneyin veya bir dosya bırakın. İlk yazıya döküm yaklaşık 256 MB indirir.
  - **[Çevrimdışı ZIP dosyasını indirin](https://www.funasr.com/downloads/sensevoice/1a8d6c268544/SenseVoice-Offline.zip)** (yaklaşık 245 MB) · Her şeyi çıkarın ve `index.html` dosyasını açın. [Çevrimdışı kılavuz](./web/portable/README.md).
- **[Windows 10/11 x64 üzerinde çevrimdışı SRT altyazısı oluşturun](https://www.funasr.com/en/deploy/llama-cpp.html#windows-subtitles)** · ZIP dosyasını doğrulayın, çıkarın ve `FunASR.exe` uygulamasını açın. Bir WAV, MP3 veya FLAC bırakın. Uygulama SenseVoiceSmall içerir ve Python olmadan CPU üzerinde çalışır.
- **CPU'nuzda altı saniyelik konuşmayı deneyin.** Linux veya Apple silicon üzerinde [CLI'yi indirin](https://github.com/modelscope/FunASR/releases/tag/runtime-llamacpp-v0.2.6) ve [örneği yazıya dökün](https://www.funasr.com/en/llama-cpp.html#sensevoice-cpu). Q8 modeli, ses etkinliği algılayıcısı ve WAV toplam yaklaşık 256 MB tutar. Altyazı için `--srt` ekleyin. Mikrofon için [canlı altyazı sunucusunu derleyin](./runtime/llama.cpp/sensevoice-server/README.md#try-live-captions-on-cpu).
- Herhangi bir klasörden [Python ile CPU üzerinde bir WAV dosyasını yazıya dökün](#python-ile-cpu-üzerinde-kısa-bir-wav-dosyasını-yazıya-dökme). Depoyu klonlamanız gerekmez.
- [Handy ile bir masaüstü uygulamaya dikte edin](https://github.com/modelscope/FunASR/blob/main/docs/community_projects.md#handy) · Mandarin, Kantonca, İngilizce, Japonca veya Korece için **SenseVoice Small** (yaklaşık 241 MiB) seçin.

[Colab'da CPU üzerinde küçük bir LoRA eğitin](https://colab.research.google.com/github/QwenAudio/SenseVoice/blob/main/examples/ms_swift/quickstart.ipynb) veya [yerelde çalıştırın](examples/ms_swift/README.md). Dört herkese açık klip, eğitimden bağdaştırıcıyı yeniden yüklemeye kadar sizi götürür.

<div align="center">  
<img src="image/sensevoice2.png">
</div>

[//]: # (<div align="center"><img src="image/sensevoice.png" width="700"/> </div>)

<div align="center">  
<h4>
<a href="https://www.funasr.com/en/"> Ana sayfa </a>
｜<a href="#yenilikler-"> Yenilikler </a>
｜<a href="#karşılaştırmalar-"> Karşılaştırmalar </a>
｜<a href="#gereksinimler"> Kurulum </a>
｜<a href="#kullanım"> Kullanım </a>
｜<a href="#topluluk"> Topluluk </a>
</h4>

Model deposu:
[modelscope](https://www.modelscope.cn/models/iic/SenseVoiceSmall), [huggingface](https://huggingface.co/FunAudioLLM/SenseVoiceSmall), [makale](https://arxiv.org/abs/2407.04051)

Çevrimiçi demo:
[modelscope demo](https://www.modelscope.cn/studios/iic/SenseVoice), [huggingface space](https://huggingface.co/spaces/FunAudioLLM/SenseVoice)


</div>

> **SenseVoiceSmall**; Mandarin, Kantonca, İngilizce, Japonca ve Korece için ASR ile dil kimliği sunar; buna duygu ve ses olayı etiketleri de eşlik eder. Tek başına konuşmacı kimliği atamaz.

- **Kim ne zaman konuştu?** [SenseVoiceSmall'u FSMN-VAD ve CAM++ ile CPU üzerinde çalıştırın](#konuşmacı-ayrımı) veya [FunASR ile bir röportajı SRT olarak kaydedin](https://www.funasr.com/en/docs/command-line.html#speakers-and-hotwords).
- **İki klipte aynı konuşmacı mı var?** Jev-Tiny içinde **Same speaker?** altında [iki herkese açık klibi deneyin](https://huggingface.co/spaces/FunAudioLLM/qwen-audio-jev?demo=tiny-speakers), ardından **Decide with Tiny** seçeneğini işaretleyin. [Qwen-Audio-Jev örneği](https://github.com/QwenAudio/Qwen-Audio-Jev/blob/main/examples/noul.json) eşleşme olasılığını tahmin eder. Bir kişinin kimliğini kanıtlayamaz.


<a name="Highligts"></a>
# Öne Çıkanlar 🎯
**SenseVoice**; yüksek doğruluklu çok dilli konuşma tanıma, konuşma duygu tanıma ve ses olayı tespitine odaklanır.
- **Araştırma kapsamı ve yayımlanan checkpoint:** Daha geniş SenseVoice çalışması 400,000 saatten fazla eğitim ve 50'den fazla dil desteği bildirir. Yukarıda bağlantısı verilen yayımlanmış SenseVoiceSmall checkpoint'i Mandarin, Kantonca, İngilizce, Japonca ve Korece destekler; aşağıdaki karşılaştırma sonuçları göreve ve dile özgüdür.
- **Zengin yazıya döküm:** 
  - Test verisinde güncel en iyi duygu tanıma modellerinin başarımına ulaşan ve onu aşan güçlü duygu tanıma yetenekleri sunar.
  - bgm, alkış, kahkaha, ağlama, öksürük ve hapşırık gibi yaygın insan-bilgisayar etkileşimi olaylarını kapsayan ses olayı tespiti sağlar.
- **Verimli çıkarım:** SenseVoiceSmall, düşük gecikmeli çıkarım için özbağlanımsız uçtan uca bir çerçeve kullanır; kurulum ve karşılaştırma için aşağıdaki bölüme bakın.
- **Kolay ince ayar:** Kullanıcıların iş senaryolarına göre uzun kuyruk örnek sorunlarını kolayca ele alabilmesi için kullanışlı ince ayar betikleri ve stratejileri sunar.
- **Servis dağıtımı:** Çok eşzamanlı istekleri destekleyen bir servis dağıtım hattı sunar; istemci dilleri arasında Python, C++, HTML, Java ve C# bulunur.

<a name="updates"></a>
<a name="What's News"></a>
# Yenilikler 🔥
- **Güncel dağıtım yolu:** SenseVoice Python, OpenAI uyumlu servis ve konteyner iş akışları için [FunASR](https://pypi.org/project/funasr/) kurun. [Sürüm notları](https://github.com/modelscope/FunASR/releases/latest) · [SenseVoice sürümleri](https://github.com/QwenAudio/SenseVoice/releases)
- **VAD olmadan uzun ses:** `long_audio_no_vad.py` sınırlı örtüşen pencereler kullanır ve ham parça çıktılarını korur; böylece saat ölçeğindeki kayıtlar sınırsız tek bir GPU ayırması gerektirmez. [Çalıştırın ->](./long_audio_no_vad.py)
- **Tümleşik konuşmacı ayrımı alternatifi:** Daha geniş FunASR ekosistemi, harici VAD ve konuşmacı modellerini birleştirmeden çevrimdışı yazıya döküm, zaman damgaları ve anonim konuşmacı etiketleri için OpenMOSS/MOSS-Transcribe-Diarize desteği sunar. [Dağıtım kılavuzu ->](https://www.funasr.com/en/deploy/moss-transcribe-diarize.html)

> Tam sürüm geçmişi için [Releases](https://github.com/QwenAudio/SenseVoice/releases) sayfasına bakın.

<a name="Benchmarks"></a>
# Karşılaştırmalar 📝

## Çok Dilli Konuşma Tanıma
SenseVoice ile Whisper'ın çok dilli konuşma tanıma başarımını AISHELL-1, AISHELL-2, Wenetspeech, LibriSpeech ve Common Voice dahil açık kaynak karşılaştırma veri kümelerinde karşılaştırdık. Çince ve Kantonca tanımada SenseVoice-Small modelinin avantajları vardır.

<div align="center">  
<img src="image/asr_results1.png" width="400" /><img src="image/asr_results2.png" width="400" />
</div>

## Konuşma Duygu Tanıma

Konuşma duygu tanıma için yaygın kullanılan karşılaştırmaların ve yöntemlerin şu an eksik olması nedeniyle, birden fazla test kümesinde çeşitli ölçütlerle değerlendirme yaptık ve yakın dönem karşılaştırmalarından çok sayıda sonuçla kapsamlı bir karşılaştırma gerçekleştirdik. Seçilen test kümeleri hem Çince hem İngilizce veri içerir; performanslar, filmler ve doğal konuşmalar gibi birden fazla üslubu kapsar. Hedef veri üzerinde ince ayar yapmadan SenseVoice, güncel en iyi konuşma duygu tanıma modellerinin başarımına ulaşabildi ve onu aşabildi.

Yeniden üretilebilir sıfır örnekli bir CASIA veya RAVDESS yeniden çalıştırması için [SER değerlendirme sözleşmesini](./benchmarks/ser/README.md) kullanın. Biçimlendirilmiş yazıya döküm metninden etiket türetmek yerine ham SenseVoice duygu etiketini okur ve hem UA hem WA bildirir.

<div align="center">  
<img src="image/ser_table.png" width="1000" />
</div>

Ayrıca test kümelerinde birden fazla açık kaynak konuşma duygu tanıma modelini karşılaştırdık; sonuçlar SenseVoice-Large modelinin neredeyse tüm veri kümelerinde en iyi başarımı elde ettiğini, SenseVoice-Small modelinin de veri kümelerinin çoğunda diğer açık kaynak modelleri aştığını gösteriyor.

<div align="center">  
<img src="image/ser_figure.png" width="500" />
</div>

## Ses Olayı Tespiti

Yalnızca konuşma verisiyle eğitilmiş olsa da SenseVoice yine de bağımsız bir olay tespit modeli olarak çalışabilir. Çevresel ses sınıflandırma veri kümesi ESC-50 üzerindeki başarımını yaygın kullanılan sektör modelleri BEATS ve PANN ile karşılaştırdık. SenseVoice modeli bu görevlerde kayda değer sonuçlar elde etti. Ancak eğitim verisi ve yöntemdeki sınırlamalar nedeniyle olay sınıflandırma başarımında uzman AED modellerine göre bazı farklar vardır.

<div align="center">  
<img src="image/aed_figure.png" width="500" />
</div>

## Hesaplama Verimliliği

Aşağıda gösterilen karşılaştırma kurulumunda SenseVoiceSmall özbağlanımsız uçtan uca bir mimari kullanır ve benzer parametre sayısında Whisper-Small'dan 5 kattan fazla, Whisper-Large'dan 15 kat daha hızlı çalışır.

<div align="center">  
<img src="image/inference.png" width="1000" />
</div>


<a name="python-cpu"></a>
# Python ile CPU üzerinde kısa bir WAV dosyasını yazıya dökme

Yeni bir Python ortamı kullanın veya uyumlu PyTorch ve torchaudio paketleriniz zaten varsa ilk komutu atlayın.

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

İlk çalıştırmada FunASR, SenseVoiceSmall modelini ModelScope'tan indirir. İki saniyelik örnekte `He tried to think how it could be.` çıktısını arayın. Kendi kısa WAV dosyanızı kullanmak için `audio` değerini yerel yoluna ayarlayın. Daha uzun kayıtlar için [FSMN-VAD ile bölütlemeye](#kullanım) bakın.

[İlk dersteki alıştırmayı](./examples/first_transcript.ipynb) bilgisayarınızda denemek için dersteki WAV dosyasını çalışma dizininize `day-01.wav` adıyla kaydedin. Yukarıdaki örnekte `audio = "day-01.wav"` ayarını kullanın ve çıktıda `滨海新区` ifadesini arayın.

<a name="Install"></a>
# Gereksinimler

Aşağıdaki örnekler bu depodaki kaynak dosyaları kullanır. Bu komutu depo kökünden çalıştırın.

```shell
python -m pip install -r requirements.txt
```

Bu komut uyumlu paketleri korur. WebUI, duraklamalar arasında İngilizce veya Korece sözcükleri birleştirirse FunASR'yi `python -m pip install -U funasr` ile yükseltin ve WebUI'yi yeniden başlatın.

<a name="Usage"></a>
# Kullanım

## Çıkarım

Yaygın ses biçimlerini destekler. Uzun kayıtlar kodlayıcıya gönderilmeden önce
bölütlenmelidir; aşağıdaki örnek bu bölütleme için FSMN-VAD kullanır.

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

<details><summary>Parametre açıklaması (genişletmek için tıklayın)</summary>

- `model_dir`: Modelin adı veya modelin yerel diskteki yolu.
- `trust_remote_code`:
  - `True` olduğunda modelin kod uygulamasının `remote_code` konumundan yüklendiği anlamına gelir; bu, `model` kodunun tam yerini belirtir (örneğin geçerli dizindeki `model.py`). Mutlak yolları, göreli yolları ve ağ URL'lerini destekler.
  - `False` olduğunda modelin kod uygulamasının [FunASR](https://github.com/modelscope/FunASR) içindeki tümleşik sürüm olduğunu gösterir. Bu durumda geçerli dizindeki `model.py` üzerinde yapılan değişiklikler etkili olmaz; çünkü yüklenen sürüm FunASR içindeki sürümdür. Model kodu için [görüntülemek üzere buraya tıklayın](https://github.com/modelscope/FunASR/tree/main/funasr/models/sense_voice).
- `vad_model`: VAD'nin (Voice Activity Detection) etkinleştirildiğini gösterir. VAD'nin amacı uzun sesi daha kısa kliplere bölmektir. Bu durumda çıkarım süresi hem VAD hem SenseVoice toplam tüketimini içerir ve uçtan uca gecikmeyi temsil eder. SenseVoice modelinin çıkarım süresini ayrı test etmek isterseniz VAD modeli kapatılabilir.
- `vad_kwargs`: VAD modeli yapılandırmalarını belirtir. `max_single_segment_time`: `vad_model` tarafından yapılan ses bölütlemesinin azami süresini gösterir; birim milisaniyedir (ms).
- `use_itn`: Çıktı sonucunun noktalama ve ters metin normalleştirmesi içerip içermediği.
- `batch_size_s`: Dinamik toplu işlemenin kullanıldığını gösterir; toplu işteki sesin toplam süresi saniye (s) cinsinden ölçülür.
- `merge_vad`: VAD modelinin böldüğü kısa ses parçalarının birleştirilip birleştirilmeyeceği; birleştirilen uzunluk `merge_length_s` olup saniye (s) cinsindendir.
- `ban_emo_unk`: `emo_unk` belirtecinin çıktısının yasaklanıp yasaklanmayacağı.
</details>

### VAD olmadan uzun ses

Saatlik bir dalga biçimini tek bir `model.generate` çağrısına vermek, kodlayıcı
belleğinin ses dosyası boyutunun çok ötesine çıkmasına yol açabilir. VAD kabul edilebilir değilse
bunun yerine sınırlı bellekli başvuru betiğini kullanın. ffmpeg üzerinden çözer,
SenseVoice'u sabit 30 saniyelik pencerelerde 2 saniye örtüşmeyle çalıştırır ve
bir VAD modeli yapılandırmaz:

```bash
python long_audio_no_vad.py meeting.mp3 \
  --output meeting.txt \
  --window-seconds 30 \
  --overlap-seconds 2
```

Farklı bir JSONL dosyası seçmek için `--chunks-output` kullanın. Her iki çıktı seçeneği de dosya adı alır. Girdi sesini, yazıya dökümü ve parça kayıtlarını üç ayrı yolda tutun.

FFmpeg bir çözme hatası bildirirse veya hiç ses karesi döndürmezse betik her iki çıktıya da dokunmaz. Sessiz ses yine girdi sayılır.

Birleştirilmiş yazıya döküm, yalnızca bitişik pencere
sınırlarında birebir yinelenen metni kaldırır. `meeting.chunks.jsonl` her ham model yanıtını ve pencere
kaymasını saklar; böylece eşleşmeyen çıktı sessizce atılmaz; birebir örtüşme kaldırmayı bile kapatmak için `--no-dedupe`
geçirin. Pencere kaymaları girdi sınırlarını tanımlar,
sözcük zaman damgalarını değil. Bu yol tüm kaydı kapsayan kodlayıcı OOM durumunu önler, ancak sabit
sınırlar bir kesimin çevresindeki tanımayı yine değiştirebilir. İçeriğe dayalı bölütleme kabul edilebilirse
yukarıdaki VAD hattı önerilen varsayılan olarak kalır.

### Konuşmacı Ayrımı

İki kişilik bir kayıt için dosyayı `interview.wav` olarak kaydedin ve FunASR ile CPU PyTorch kurduktan sonra aşağıdakini çalıştırın. İlk çalıştırma üç model indirir. FSMN-VAD konuşmayı bulur, SenseVoiceSmall onu yazıya döker ve CAM++ kümeleme için konuşmacı gömmeleri sağlar. Ses bilgisayarınızda kalır.

```python
from funasr import AutoModel
from funasr.utils.postprocess_utils import rich_transcription_postprocess

model = AutoModel(
    model="iic/SenseVoiceSmall",
    vad_model="fsmn-vad",
    vad_kwargs={"max_single_segment_time": 30000, "max_end_silence_time": 350},
    spk_model="cam++",
    spk_mode="vad_segment",
    device="cpu",
    disable_update=True,
)
result = model.generate(
    input="interview.wav",
    cache={},
    language="auto",
    use_itn=True,
    merge_vad=False,
    preset_spk_num=2,
)
turns = result[0].get("sentence_info", []) if result else []
for turn in turns:
    text = rich_transcription_postprocess(turn["text"])
    print(f"{turn['start'] / 1000:.2f}s  Speaker {turn['spk']}  {text}")
```

Kısa bir duraklamayla ayrılan iki kişinin farklı etiket alabilmesi için `merge_vad=False` değerini koruyun. Bu örnek bir konuşma parçasını bitirmek için 350 ms sessizlik kullanır. Konuşmacı sayısı bilinmiyorsa `preset_spk_num` değerini atlayın. Yanlış sayı tek bir sesi birkaç kimliğe bölebilir. Kimlikler yalnızca kayıt içinde geçerlidir. Kısa veya örtüşen turları kulakla denetleyin.

<details>
<summary>Deponun model.py dosyasıyla noktalama ve sözcük zamanlaması kullanın</summary>

Sözcükleri noktalamaya göre gruplamak için bu ikinci örneği güncel ve güvenilir bir SenseVoice kopyasından çalıştırın. Yerel `model.py` dosyasını ve ek CT-Transformer noktalama modelini yükler. Yalnızca FunASR paketini yükseltmek kopyayı değiştirmez.

```python
from funasr import AutoModel
from funasr.utils.postprocess_utils import rich_transcription_postprocess

model = AutoModel(
    model="iic/SenseVoiceSmall",
    trust_remote_code=True,
    remote_code="./model.py",
    vad_model="fsmn-vad",
    vad_kwargs={"max_single_segment_time": 30000, "max_end_silence_time": 350},
    spk_model="cam++",
    punc_model="ct-punc",
    spk_mode="punc_segment",
    device="cpu",
    disable_update=True,
)
result = model.generate(
    input="interview.wav",
    cache={},
    language="auto",
    use_itn=True,
    merge_vad=False,
    output_timestamp=True,
    preset_spk_num=2,
)
turns = result[0].get("sentence_info", []) if result else []
for turn in turns:
    text = rich_transcription_postprocess(turn["text"])
    print(f"{turn['start'] / 1000:.2f}s  Speaker {turn['spk']}  {text}")
```

`output_timestamp=True` olduğunda `timestamp`, `words` ile bire bir hizalanmış
`[start_ms, end_ms]` çiftlerini içerir. Bu deponun eski kopyaları
`[token, start_seconds, end_seconds]` üçlüleri döndürüyordu; bunlar
FunASR'nin VAD zaman damgası birleştirmesiyle uyumsuzdur. Doğrudan çağıranlar artık belirteci veya
sözcüğü `timestamp[i][0]` içinden değil `words` içinden okumalıdır. Bkz. [demo2.py](./demo2.py).

</details>

### Kısa kliplerin toplu yazıya dökülmesi

Yalnızca yazıya döküm için, her kayıt 30 saniyeden kısaysa VAD'yi atlayabilirsiniz. `batch_size` değerini cihazınıza uyacak şekilde ayarlayın.
```python
model = AutoModel(model=model_dir, trust_remote_code=True, device="cuda:0")

res = model.generate(
    input=f"{model.model_path}/example/en.mp3",
    cache={},
    language="zh", # "zh", "en", "yue", "ja", "ko", "nospeech"
    use_itn=False,
    batch_size=64, 
)
```

Daha fazla kullanım için [belgelere](https://github.com/modelscope/FunASR/blob/main/docs/tutorial/README.md) bakın

### Doğrudan çıkarım

Herhangi bir biçimdeki ses girdisini destekler; girdi süresi 30 saniye veya daha kısadır.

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

### Dışa aktarma ve test
<details><summary>CPU üzerinde ONNX ve LibTorch</summary>

Depo kökünden bir demo seçin. Her ikisi de aynı İngilizce kaydı yazıya döker ve
ilk kullanımda gerekli dosyaları indirir.

#### ONNX

Yeni bir ONNX ortamı için Python 3.12 kullanın. İsteğe bağlı `onnx-asr` örneği Python 3.11 veya üzerini gerektirir.

```bash
python -m pip install "funasr-onnx>=0.4.12" "modelscope>=1.38.1"
python demo_onnx.py
```

[demo_onnx.py](./demo_onnx.py), 241 MB nicemlenmiş grafiği
[`iic/SenseVoiceSmall-onnx`](https://modelscope.cn/models/iic/SenseVoiceSmall-onnx) kaynağından
`quantize=True` ile yükler. Yalnızca `iic/SenseVoiceSmall` içinden tokenizer ve örneği alır.
PyTorch ve yerel dışa aktarmayı atlayabilirsiniz.

Daha uzun kayıtları [onnx-asr](https://github.com/istupakov/onnx-asr) ile yazıya dökmek için
[bu depodaki bağdaştırıcıyı](./demo_onnx_asr.py) kullanın. Önce İngilizce klibi deneyin.

```bash
python -m pip install "funasr-onnx>=0.4.12" "modelscope>=1.38.1" "onnx-asr[hub]>=0.13.0"
python demo_onnx_asr.py --vad
```

Kendi kaydınız için `python demo_onnx_asr.py recording.wav --vad` çalıştırın. `--vad` ilk kullanımda
[Silero VAD](https://huggingface.co/istupakov/silero-vad-onnx) (2.2 MB) indirir.
Her satır parçanın başlangıç ve bitişini saniye cinsinden, ardından yazıya dökümü gösterir. En fazla 30 saniyelik
tek bir klip için `--vad` seçeneğini atlayın. Çevrimdışı kullanım için yerel bir kayıt, `--model-dir DIR`
ve isteğe bağlı olarak `silero_vad.onnx` içeren `--vad-dir DIR` geçirin.

#### LibTorch

```bash
python -m pip install -r requirements.txt "funasr-torch>=0.1.7"
python demo_libtorch.py
```

[demo_libtorch.py](./demo_libtorch.py) ilk çalıştırmada `iic/SenseVoiceSmall` indirir ve
`model.torchscript` dışa aktarır. Model dizininin yazma erişimine ve bu dosya için yaklaşık
940 MB ek alana ihtiyacı vardır.

Çıktıda `50 pieces of gold.` ifadesini arayın. Her iki bağımsız çalışma zamanı da
sayı biçimlendirmesi ve noktalama için `textnorm="withitn"` kullanır. Bu klipte
`fifty pieces of gold` almak için `textnorm="woitn"` deneyin. `use_itn` seçeneği yukarıdaki
`AutoModel.generate` örneklerine aittir.

</details>

### CPU / uç cihazda çalıştırma — llama.cpp / GGUF (GPU yok, Python yok)

[Birlikte gelen WAV dosyasını CPU üzerinde yazıya dökün](./runtime/llama.cpp/README.md#your-first-transcript). Kılavuz C++ tanıyıcıyı derler, tek bir SenseVoiceSmall F16 GGUF dosyası kullanır ve yazıya dökümü verilen başvuruyla karşılaştırır. Python, tanıyıcı tarafından değil isteğe bağlı indirme aracı tarafından kullanılır.

Kısa örnek ses etkinliği algılayıcısı gerektirmez. Daha uzun kayıtlar için [VAD ne zaman eklenir](./runtime/llama.cpp/README.md#when-to-add-vad) bölümüne bakın. Sesi HTTP veya WebSocket üzerinden gönderen bir uygulama için [sunucu kılavuzunu](./runtime/llama.cpp/sensevoice-server/README.md) kullanın.

[Sürümler](https://github.com/QwenAudio/SenseVoice/releases) · [GGUF ağırlıkları](https://huggingface.co/FunAudioLLM/SenseVoiceSmall-GGUF) · [FunASR GGUF kılavuzu](https://www.funasr.com/llama-cpp.html) · [CPU karşılaştırmaları](./runtime/llama.cpp/BENCHMARKS.md)

## Servis

[LibreChat'te SenseVoice ile dikte edin](./examples/librechat/README.md) · [Konuşma yapılandırmasını kopyalayın](./examples/librechat/stt.yaml)

### FastAPI ile dağıtım

Gereksinimleri kurduktan sonra sunucuyu depo kökünden başlatın.
İlk başlatma gerekirse SenseVoiceSmall indirir. `auto`, CUDA varsa onu kullanır
ve yoksa CPU'ya düşer. CPU'yu zorlamak için `SENSEVOICE_DEVICE=cpu` ayarlayın.

```bash
export SENSEVOICE_DEVICE=auto
python -m uvicorn api:app --host 127.0.0.1 --port 50000
```

Başlatmanın bitmesini bekleyin. Depo kökündeki ikinci bir terminalde
birlikte gelen altı saniyelik kaydı gönderin.

```bash
curl -fsS -F 'files=@runtime/llama.cpp/tests/sample.wav' http://127.0.0.1:50000/api/v1/asr
```

JSON yanıtında `result[0].clean_text` arayın. Kendi kaydınızı yazıya dökmek için
`@` sonrasındaki yolu değiştirin veya tarayıcınızda bir dosya seçmek için [yerel API belgelerini](http://127.0.0.1:50000/docs)
açın.

## 🐳 Docker Desteği

### Docker Compose ile CPU

Depo kökünden `--wait` destekli Docker Compose v2 kullanın.
Bu, Linux x86-64 üzerinde [CPU imajını](./Dockerfile.cpu) kaynaktan derler.
Yalnızca Docker gerekir. İlk başlatma SenseVoiceSmall'u adlandırılmış bir
birime indirir ve birkaç dakika sürebilir.

```bash
docker compose up --build --wait
curl -fsS -F 'files=@runtime/llama.cpp/tests/sample.wav' http://127.0.0.1:50000/api/v1/asr
```

`result[0].clean_text` içinde `滨海新区` bulunduğunu denetleyin. Kendi dosyanızı denemek için
[API belgelerini](http://127.0.0.1:50000/docs) açın. Bağlantı noktası
localhost'a bağlıdır. Önbellekteki modeli korumak için `docker compose down` ile durdurun.
`model.pt` dosyasının ilk indirilmesi, güncel ModelScope istemcilerinde en fazla dört bağlantı kullanır.
Servis `unhealthy` bildirirse `docker compose logs --tail 50 sensevoice` çıktısını denetleyin.
İndirme sürerken bitmesini bekleyin ve `docker compose ps` çıktısını denetleyin.
Bir vekil aralık isteklerini reddederse kabuğunuzda `MODELSCOPE_DOWNLOAD_PARALLEL_WORKERS=1` ayarlayın ve aynı başlatma komutunu yeniden çalıştırın.

### CPU sunucusunu yerel ağırlıklarla başlatma

Sunucu ModelScope'a ulaşamıyorsa eksiksiz ve güvenilir bir
[SenseVoiceSmall anlık görüntüsünü](https://www.modelscope.cn/models/iic/SenseVoiceSmall)
`$HOME/models/SenseVoiceSmall` konumuna kopyalayın. `model.pt`, `config.yaml`, `configuration.json`,
`am.mvn` ve `chn_jpn_yue_eng_ko_spectok.bpe.model` dosyalarını doğrudan o dizine yerleştirin. İmajı
çevrimiçiyken derleyin. Çalıştırmadan önce 50000 numaralı bağlantı noktasını kullanan servisi durdurun.

```bash
docker build -f Dockerfile.cpu -t sensevoice-cpu .
docker run --rm --pull=never -p 127.0.0.1:50000:50000 \
  --mount "type=bind,source=$HOME/models/SenseVoiceSmall,target=/weights,readonly" \
  -e SENSEVOICE_MODEL_DIR=/weights sensevoice-cpu
```

Aynı klasörü Compose ile kullanmak için `docker run` **yerine** bunu çalıştırın.
Geçersiz kılma, anlık görüntüyü salt okunur bağlar ve klasör yoksa başarısız olur.

```bash
export SENSEVOICE_HOST_MODEL_DIR="$HOME/models/SenseVoiceSmall"
docker compose -f docker-compose.yaml -f docker-compose.local.yaml up --build --wait
```

Servisi `docker compose -f docker-compose.yaml -f docker-compose.local.yaml down` ile durdurun.

Aynı WAV isteğini başka bir terminalden gönderin. Bağlama salt okunurdur.
Docker dışındaki FastAPI için Uvicorn'u başlatmadan önce `export SENSEVOICE_MODEL_DIR="$HOME/models/SenseVoiceSmall"`
ayarlayın. Dizin eksikse başlatma, eksik dosya adıyla başarısız olur. Varsayılan model indirmesini kullanmak için değişkeni kaldırın.

### NVIDIA GPU

NVIDIA konteyner çalışma zamanı ile CUDA Dockerfile kullanın. 50000 numaralı bağlantı noktasını boşaltmak için önce CPU
servisini durdurun.

```bash
docker build -t sensevoice .
docker run --rm --gpus all -p 127.0.0.1:50000:50000 -v sensevoice-models:/models sensevoice
```

Her iki yol da yerelde derler. Yayımlanan GitHub konteyner paketi kimlik doğrulaması gerektirir.

## İnce ayar

İlk çalıştırma için [ms-swift ile bir LoRA eğitin ve yeniden yükleyin](examples/ms_swift/README.md). Aşağıdaki kabuk tarifi kendi veriniz üzerinde eğitim içindir.

### Gereksinimler

```shell
python -m pip install -r requirements.txt
command -v sensevoice2jsonl funasr-train-ds torchrun
```

### Eğitim ve doğrulama verisini hazırlama

Veri örnekleri

```text
{"key": "example_zh", "text_language": "<|zh|>", "emo_target": "<|NEUTRAL|>", "event_target": "<|Speech|>", "with_or_wo_itn": "<|withitn|>", "target": "开放时间早上9点至下午5点。", "source": "example/zh.mp3", "target_len": 14, "source_len": 561}
{"key": "example_en", "text_language": "<|en|>", "emo_target": "<|NEUTRAL|>", "event_target": "<|Speech|>", "with_or_wo_itn": "<|withitn|>", "target": "The tribal chieftain called for the boy and presented him with 50 pieces of gold.", "source": "example/en.mp3", "target_len": 15, "source_len": 717}
```

Tam başvuru: `data/train_example.jsonl`

<details><summary>Veri hazırlama ayrıntıları</summary>

Açıklama：
- `key`: ses dosyasının benzersiz kimliği
- `source`：ses dosyasının yolu
- `source_len`：ses dosyasının fbank kare sayısı
- `target`：yazıya döküm
- `target_len`：hedefin uzunluğu
- `text_language`：ses dosyasının dil kimliği
- `emo_target`：ses dosyasının duygu etiketi
- `event_target`：ses dosyasının olay etiketi
- `with_or_wo_itn`：noktalama ve ters metin normalleştirmesi içerip içermediği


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

Dil kimlikleri `<|zh|>`、`<|en|>`、`<|yue|>`、`<|ja|>` ve `<|ko|>` değerlerini içerir.

```bash
BAC009S0764W0121 <|zh|>
BAC009S0916W0489 <|zh|>
asr_example_cn_en <|zh|>
ID0012W0014 <|en|>
```

`train_emo.txt`

Duygu etiketleri `<|HAPPY|>`、`<|SAD|>`、`<|ANGRY|>`、`<|NEUTRAL|>`、`<|FEARFUL|>`、`<|DISGUSTED|>` ve `<|SURPRISED|>` değerlerini içerir.

```bash
BAC009S0764W0121 <|NEUTRAL|>
BAC009S0916W0489 <|NEUTRAL|>
asr_example_cn_en <|NEUTRAL|>
ID0012W0014 <|NEUTRAL|>
```

`train_event.txt`

Olay etiketleri `<|BGM|>`、`<|Speech|>`、`<|Applause|>`、`<|Laughter|>`、`<|Cry|>`、`<|Sneeze|>`、`<|Breath|>` ve `<|Cough|>` değerlerini içerir.

```bash
BAC009S0764W0121 <|Speech|>
BAC009S0916W0489 <|Speech|>
asr_example_cn_en <|Speech|>
ID0012W0014 <|Speech|>
```

SenseVoice depo kökünden yukarıdaki beş listeyi `data/` içine koyun. Aynı dosya adlarıyla, `train_` yerine `val_` ile başlayan ayrı bir doğrulama kümesi hazırlayın. Örnek URL'leri mutlak ses yollarıyla değiştirin. Her bölüm için listeler arasında eşleşen kimlikler kullanın. Tek bir dönüştürme yöntemi seçin. Beş listenin tümü varsa bu komutu kullanın.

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

Yalnızca ses ve yazıya döküm listeleriyle SenseVoice dil, duygu ve olay etiketlerini tahmin eder. Eğitimden önce bu tahminleri gözden geçirin.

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

### Eğitimi başlatma

Kendi bildirimlerinizle depo kökünden çalıştırın. `data/*_example.jsonl` içindeki yollar, LoRA örneği için SenseVoiceSmall model dizinine görelidir. Aşağıdaki komut atanmış GPU'ları korur ve varsayılan olarak GPU 0 kullanır.

```bash
CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES-0}" TRAIN_DATA="$PWD/data/train.jsonl" VAL_DATA="$PWD/data/val.jsonl" bash finetune.sh
```

Diğer bildirim yolları için `TRAIN_DATA` ve `VAL_DATA` kullanın. İki GPU üzerinde çalıştırmak için `CUDA_VISIBLE_DEVICES=0,1` ayarlayın. Betik `funasr-train-ds` arar. Bir eğitmen belirtmek için `TRAIN_TOOL` değerini `funasr/bin/train_ds.py` dosyasının mutlak yoluna ayarlayın.

## WebUI

```shell
python webui.py
```

Yerel URL'yi açın, `en` örneğini seçin ve yazıya dökmek için **Start** düğmesine tıklayın. WebUI, SenseVoiceSmall model indirmesindeki kullanılabilir klipleri kullanır (`zh`, `yue`, `en`, `ja`, `ko`). Kopyanızda örnek yoksa bir kayıt yükleyin veya mikrofonu kullanın.

<div align="center"><img src="image/webui.png" width="700"/> </div>


## Dikkat Çeken Üçüncü Taraf Çalışmalar
- Triton (GPU) dağıtımında en iyi uygulamalar: Triton + TensorRT kullanımı, FP32 ile test edildi, 526 hızlanma oranı V100 GPU üzerinde elde edildi. FP16 desteği sürüyor. [Depo](https://github.com/modelscope/FunASR/blob/main/runtime/triton_gpu/README.md)
- Sherpa-onnx dağıtımında en iyi uygulamalar: SenseVoice'u 10 programlama dilinde kullanmayı destekler: C++, C, Python, C#, Go, Swift, Kotlin, Java, JavaScript ve Dart. Ayrıca SenseVoice'u iOS, Android ve Raspberry Pi gibi platformlarda dağıtmayı destekler. [Depo](https://k2-fsa.github.io/sherpa/onnx/sense-voice/index.html)
- [Orca](https://github.com/stablyai/orca); macOS, Linux ve Windows üzerinde yerel dikteyi destekler. Çevrimdışı çalışmadan önce Orca içinde SenseVoice modelini indirin. [v1.4.316](https://github.com/stablyai/orca/releases/tag/v1.4.316), akışsız tanıma için `transcribe-cpp` ile GGUF kullanır. [Özgün sherpa-onnx tümleştirmesi](https://github.com/stablyai/orca/pull/7436), [v1.4.206 kararlı sürümünde](https://github.com/stablyai/orca/releases/tag/v1.4.206) Mandarin, Kantonca, İngilizce, Japonca ve Korecenin otomatik algılanmasını destekler.
- [SenseVoice.cpp](https://github.com/lovemefan/SenseVoice.cpp). GGML tabanlı saf C/C++ ile SenseVoice çıkarımı; üçüncü taraf bağımlılık olmadan 3-bit, 4-bit, 5-bit, 8-bit nicemleme vb. destekler.
- [streaming-sensevoice](https://github.com/pengzhendong/streaming-sensevoice) çıkarımı parçalar halinde işler. Sözde akış elde etmek için kesilmiş dikkat mekanizması kullanır ve bir miktar doğruluktan ödün verir. Ayrıca bu teknoloji CTC önek ışın araması ve sıcak sözcük güçlendirme özelliklerini destekler.
- [OmniSenseVoice](https://github.com/lifeiteng/OmniSenseVoice) yıldırım hızında çıkarım ve toplu işleme için iyileştirilmiştir. 
- [SenseVoice Hotword](https://www.modelscope.cn/models/dengcunqin/SenseVoiceSmall_hotword)，Sinir Ağı Sıcak Sözcük Güçlendirme，[Contextualized End-to-End Speech Recognition with Contextual Phrase Prediction Network](https://mp.weixin.qq.com/s/1QkIvh8j7rrUjRyWOgAvdA)。
<!-- qwen-audio-guide:start -->
## Qwen Audio Model Rehberi

<table>
<thead>
<tr>
<th align="left" scope="col" width="19%">Kategori</th>
<th align="left" scope="col" width="81%">Model depoları</th>
</tr>
</thead>
<tbody>
<tr>
<th align="left" scope="row">Konuşmadan metne</th>
<td><a href="https://github.com/QwenAudio/Fun-ASR">Fun-ASR</a>（<a href="https://github.com/QwenAudio/Fun-ASR">Fun-ASR-Nano</a>、<a href="https://github.com/QwenAudio/Fun-ASR">Fun-ASR-MLT-Nano</a>） · <strong><a href="https://github.com/QwenAudio/SenseVoice">SenseVoice</a></strong></td>
</tr>
<tr>
<th align="left" scope="row">Metinden konuşmaya</th>
<td><a href="https://github.com/QwenAudio/CosyVoice">CosyVoice model</a>（<a href="https://github.com/QwenAudio/CosyVoice">Fun-CosyVoice 3.0</a>、<a href="https://github.com/QwenAudio/CosyVoice">CosyVoice 2.0</a>、<a href="https://github.com/QwenAudio/CosyVoice">CosyVoice 1.0</a>）</td>
</tr>
<tr>
<th align="left" scope="row">Sesli konuşma</th>
<td><a href="https://github.com/QwenAudio/Fun-Audio-Chat">Fun-Audio-Chat</a></td>
</tr>
<tr>
<th align="left" scope="row">Ses kararları ve üretim</th>
<td><a href="https://github.com/QwenAudio/ThinkSound">ThinkSound</a> · <a href="https://github.com/QwenAudio/FunCineForge">FunCineForge</a> · <a href="https://github.com/QwenAudio/FunMusic">FunMusic</a> · <a href="https://github.com/QwenAudio/OmniAudio">OmniAudio</a></td>
</tr>
</tbody>
</table>

<p><strong>İlgili araçlar</strong> · <a href="https://github.com/modelscope/FunASR">FunASR</a> · <a href="https://github.com/modelscope/FunClip">FunClip</a></p>

> [!NOTE]
> **Resmi ticari API servisleri** — Yukarıdaki açık kaynak modellere ek olarak ekip, bağımsız geliştirilmiş kapalı kaynak amiral gemisi modeller sunar. Konuşma tanıma, konuşma sentezi veya gerçek zamanlı konuşma için bir API seçin. <kbd>Ücretli API · Kapalı kaynak</kbd>
> - **Ticari model serileri:** Konuşma tanıma: [Qwen-Audio-3.1 ASR serisi](https://docs.qwencloud.com/developer-guides/speech/speech-to-text-models) · Konuşma sentezi: [Qwen-Audio-3.1 TTS serisi](https://docs.qwencloud.com/developer-guides/speech/tts-models) · Gerçek zamanlı konuşma: [Qwen-Audio-3.1 Realtime serisi](https://docs.qwencloud.com/developer-guides/speech/s2s-models)
> - **Ücretli API ve ticari uygulamalar:** API fiyatlandırması ve belgeler için [QwenCloud](https://docs.qwencloud.com/developer-guides/getting-started/model-selection#speech) ile [Alibaba Cloud Model Studio](https://www.alibabacloud.com/help/en/model-studio/models#speech) sayfalarına bakın; ticari uygulamaları [CosyVoice APP, PC ve Studio](https://cosyvoice.net/?lang=en) üzerinde deneyin <kbd>Ticari uygulama</kbd>.
<!-- qwen-audio-guide:end -->

## Lisans

- Bu depodaki kaynak kod [MIT License](./LICENSE) ile lisanslanmıştır.
- **SenseVoiceSmall ağırlıkları ticari olarak kullanılabilir**; koşullar [FunASR Model Open Source License Agreement v1.1](https://github.com/modelscope/FunASR/blob/414a50e35713c11d500c0dfe38741a028a8dfab3/MODEL_LICENSE) içindedir. Ücretli uygulamalar veya barındırılan servisler çalıştırabilir, özgün veya dönüştürülmüş ağırlıkları dağıtabilir ve ince ayarlı ağırlıkları gizli tutabilirsiniz. Kaynağa ve yazarlara atıf verin ve SenseVoiceSmall adını koruyun.
- §3, uygulama dağıtımı ve üçüncü taraf dönüşümleri için [SenseVoiceSmall model lisansı ve atıf örneğine](./MODEL_LICENSE.md) bakın. Diğer modeller için ilgili model kartını denetleyin.

<a name="Community"></a>
# Topluluk
Kullanımda sorunlarla karşılaşırsanız github sayfasında doğrudan Issue açabilirsiniz.

İletişim ve tartışma için topluluk grubuna katılmak üzere aşağıdaki DingTalk grup QR kodunu da tarayabilirsiniz.

|                          FunASR                          |
|:--------------------------------------------------------:|
| <img src="image/dingding_funasr.png" width="250"/></div> |

<a href="https://star-history.dera.page/#QwenAudio/SenseVoice&modelscope/FunASR&QwenAudio/Fun-ASR&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://star-history.dera.page/svg?repos=QwenAudio/SenseVoice,modelscope/FunASR,QwenAudio/Fun-ASR&type=Date&theme=dark" />
    <source media="(prefers-color-scheme: light)" srcset="https://star-history.dera.page/svg?repos=QwenAudio/SenseVoice,modelscope/FunASR,QwenAudio/Fun-ASR&type=Date" />
    <img alt="Yıldız geçmişi grafiği" src="https://star-history.dera.page/svg?repos=QwenAudio/SenseVoice,modelscope/FunASR,QwenAudio/Fun-ASR&type=Date" />
  </picture>
</a>
