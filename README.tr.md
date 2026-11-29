<p align="center"><img src="docs/logo.svg" width="96" alt="Animasyon Stüdyosu logosu"></p>

# Animasyon Stüdyosu

Kısa animasyonlu bilgi videoları (YouTube Shorts, Reels, TikTok) için ücretsiz, bilgisayarında çalışan bir stüdyo. Sahneleri Claude yazar; önizleme, seslendirme, çeviri, altyazı, müzik ve videonun kendisi senin bilgisayarında hazırlanır. Hiçbir şey internete yüklenmez, kullanım limiti yoktur.

![Animasyon Stüdyosu, açık tema](docs/ekran.png)

<table><tr>
<td width="50%"><img src="docs/ekran-koyu.png" alt="Koyu tema"><br><sub>Koyu tema: sağ üstteki Açık / Koyu düğmesiyle seçilir.</sub></td>
<td width="50%"><img src="docs/konu.png" alt="Konudan video"><br><sub>Konudan video: taslak bilgisayarında yazılır, projeyi oluşturmadan önce her sahneyi düzenleyebilirsin.</sub></td>
</tr><tr>
<td width="50%"><img src="docs/projeler.png" alt="Proje seçici"><br><sub>Proje seçici: kapak, sahne sayısı, süre; çöp kutusuyla proje silinir.</sub></td>
<td></td>
</tr></table>

Üç sahne tarzı var: **Vektör** (2D karakterler, yazı animasyonları, ikonlar, grafikler), **3D** (yumuşak ışıklı "kil" görünümlü sahneler) ve **Piksel art**. Eski projelerdeki **harita**, **resim** ve **kart** sahneleri de çalışmaya devam eder.

---

## Sistem gereksinimleri

Stüdyonun kendisi (önizleme, sahneler, video çizme) her güncel bilgisayarda çalışır. Yapay zekâ bölümleri de senin bilgisayarında çalıştığı için bellek ve Windows'ta tercihen NVIDIA ekran kartı ister.

| Bölüm | Windows (10/11, 64 bit) | Mac (macOS 11+) | Disk |
| --- | --- | --- | --- |
| Stüdyo, önizleme, video çizme | 8 GB bellek | 8 GB bellek, Apple Silicon ya da Intel | ~1 GB |
| Chatterbox seslendirme + Whisper kontrolü | 6 GB ya da daha fazla belleği olan NVIDIA önerilir; yoksa işlemciyle çok yavaş çalışır | Apple Silicon, en az 8 GB, önerilen 16 GB. Intel Mac'te çalışmaz | ~12 GB |
| Çeviri ve Konudan video (Qwen3-4B) | 8 GB ya da daha fazla belleği olan NVIDIA | Apple Silicon, 16 GB ya da daha fazla | ~8 GB |
| VoxCPM2 / Ahenk seslendirme | 8 GB ya da daha fazla belleği olan NVIDIA | Deneysel, çalışmayabilir; 24 GB ya da daha fazla | ~12 GB |
| Müzik üretici (ACE-Step) | 8 GB ya da daha fazla belleği olan NVIDIA | Apple Silicon, 16 GB ya da daha fazla | ~10 GB |

**Her şey için önerilen:** NVIDIA RTX 3060 (12 GB) ya da daha iyi ekran kartı ve 16 GB bellekli bir Windows bilgisayar, ya da 24 GB bellekli Apple Silicon Mac. Hepsi kurulunca yaklaşık 42 GB yer kaplar.

- **Stüdyo, yapay zekâ bölümlerini kurmadan önce bilgisayarını kontrol eder** (bellek, ekran kartı, boş disk) ve çok yavaş çalışacak ya da hiç çalışmayacaksa uyarır. Yine de kurabilirsin.
- **MacBook Air**'in fanı yoktur: uzun işler (seslendirme, müzik, video çizme) ısındıkça yavaşlar. 8 GB'lık Air'de stüdyo ve Chatterbox çalışır, çeviri ve müzik üretici çalışmaz.
- Yapay zekâ bölümleri olmadan da stüdyoyu kullanabilirsin: başka yerde hazırlanmış sesleri yükle, kendi müziğini seç.

---

## 1. Kurulum (Windows, tek seferlik, ~10 dakika)

**En kolayı:** [Releases](../../releases) sayfasından `Animation-Studio-Setup-x.y.z-x64.exe` dosyasını indirip çalıştır (Mac için `macOS.zip`). Windows "bilgisayarınız korundu" derse **Ek bilgi → Yine de çalıştır**. Masaüstündeki **Animation Studio** simgesiyle aç; ilk açılış gerekli paketleri kendisi indirir. Aşağıdaki adımlar sadece kaynak koddan çalıştırmak isteyenler için.

1. **Python**: https://www.python.org/downloads/ adresinden indir. Kurarken **"Add python.exe to PATH"** kutusunu işaretle.
2. **ffmpeg**: Başlat menüsünde "Terminal" (veya PowerShell) aç ve şunu yaz:
   ```
   winget install Gyan.FFmpeg
   ```
   Sonra terminali kapatıp yeniden aç.
3. Bu klasörü bir yere çıkar. Gerekli Python paketlerini `Start.bat` ilk açılışta kendisi kurar.

## Yenilikler 1.5: yeni tasarım, koyu tema ve kendi penceresi

- **Alet paneli tasarımı**: stüdyo bir cihaz gibi görünür. Sahneler cihazın tuşları, önizleme cihazın ekranı, zaman çizelgesi bir cetvel, "Video oluştur" büyük turuncu bir tuş. Yeni logo ve uygulama simgesi.
- **Proje seçici ve silme**: projeler küçük kapak resmi, sahne sayısı, süre ve video sayısıyla listelenir. Çöp kutusu düğmesi projeyi sesleri ve videolarıyla birlikte bilgisayarından kalıcı olarak siler (önce onay sorar).
- **Açık ve koyu tema**: sağ üstteki **Açık / Koyu** düğmesiyle seçilir ve hatırlanır. İlk açılışta bilgisayarının ayarına uyar.
- **Kendi penceresi**: stüdyo tarayıcı sekmesi yerine sekmesiz, adres çubuksuz kendi penceresinde açılır. Pencereyi kapatınca stüdyo da kapanır; süren bir video işi varsa arka planda biter.
- **Yazı tipleri programla gelir**: Hanken Grotesk ve Martian Mono (ikisi de açık lisanslı). Her bilgisayarda aynı görünür, internet gerekmez.
- **Konudan video** penceresindeki örnekler seçtiğin dilde görünür (Türkçe, İngilizce, Lehçe, Almanca, İspanyolca, Fransızca, Portekizce). İngilizce arayüzde kelime sayacı ve ikon adları da İngilizce.

## Yenilikler 1.4: konudan video, akıcı Türkçe ses, ses tasarlama ve müzik üretici

- **Konudan video** (üst menüde): konuyu bir cümleyle yaz, süreyi, dili ve sondaki çağrıyı seç, **Taslak çıkar**'a bas. Bilgisayarındaki dil modeli (çeviride kullanılan Qwen, internetsiz) storyboard'u ve seslendirme metnini 1-3 dakikada yazar.
- Taslaktaki her sahne hazır bir şablondur: açılış kancası, büyük sayı, soru, ikon ve açıklama, karşılaştırma, madde listesi, yüzde halkası, çizgi grafik, alıntı, kapanış. Yazıyı, şablonu, süreyi ve sırayı değiştirebilir, sahne ekleyip silebilirsin. Seslendirme kutusunun yanında o süreye kaç kelime sığdığı yazar.
- **Projeyi oluştur** dediğinde sahneler seçtiğin renk temasıyla kurulur; sahne geçişleri ve ses efektleri hazır gelir. Sonra ▶ ile önizle, Seslendirme → Eksikleri üret, Video oluştur.
- Şablonun yetmediği bir sahneyi "Claude'a özel çizdir" ile işaretle ve ne istediğini bir cümleyle yaz. Sahne şimdilik şablonla yer tutar; Claude'a "özel sahneleri yaz" demen yeter. Videonun geri kalanı için Claude'a gerek kalmaz.
- Chatterbox kurulu değilse **Boş taslakla başla** ile metinleri kendin yazabilirsin.
- **Seslendirme motoru seçimi** (Seslendirme penceresi → **Motor**): **Chatterbox**, **VoxCPM2** ya da **Ahenk**. VoxCPM2 ve Ahenk birlikte tek tıkla kurulur (**VoxCPM'i kur**, ~12 GB, `tts/vox` klasöründe ayrı Python ortamı; Chatterbox'a dokunmaz). Güncelleme ve **Önceki sürüm** düğmeleri Chatterbox'takiyle aynı çalışır.
  - **Ahenk**: VoxCPM2 üzerine eğitilmiş, doğal ve akıcı Türkçe kadın sesi. Ses ayarlarından duygu seçilir (sakin, neşeli, şaşkın, empatik, üzgün, kızgın). TR dışındaki diller kendiliğinden VoxCPM2 ile okunur. Lisansı CC BY 4.0: Ahenk'li videoların açıklamasına **"Ses: Ahenk TTS (Özgür Güler)"** yaz.
  - **VoxCPM2**: 30 dil, 48 kHz. Kütüphanedeki sesleri kopyalar ya da sesi **tarifle tasarlar**: Ses ayarları → *Ses tarifi* kutusuna "sıcak, sakin, orta yaşlı kadın anlatıcı" gibi yaz, **Ses tasarla**'ya bas; ses kütüphaneye sabit bir ses olarak eklenir, her sahnede aynı kalır.
  - Whisper kontrolü ve çeviri yeni motorlarla da çalışır (Chatterbox'ın ortamını kullanırlar, Chatterbox kurulu kalmalı).
- **Müzik üretici** (Video Oluştur → Arka müzik → **Müzik üret…**): ACE-Step 1.5 bilgisayarında telifsiz arka müzik üretir (MIT lisanslı, ticari kullanıma uygun). İlk seferde **Müzik üreticiyi kur** (~10 GB, `music_engine/` klasörü). Hazır tariflerden birine bas ya da kendin yaz (İngilizce en iyisi), süreyi ve kaç tane istediğini seç. Üretilen dosyalar projenin `muzik/` klasörüne yazılır; ▶ ile dinle, **Bunu kullan** ile arka müzik yap.

## Yenilikler 1.2: 3D, piksel art ve otomatik güncelleme

- **Üç tarz**: stüdyoda **Yeni proje** derken tarzı seçersin: **Vektör** (2D, `tur: vektor`), **3D** (`tur: uc`, tarayıcıda Three.js ile yumuşak ışıklı "kil" görünümlü sahneler) ya da **Piksel art** (`tur: piksel`, 180x320 gerçek piksel tuvali, kısıtlı palet, piksel fontlar, yürüyen karakterler). Tarz `video.yaml` içindeki `stil:` alanında durur, Claude yeni sahneleri o tarzda yazar.
- **Otomatik güncelleme**: stüdyo açılırken GitHub'daki sürüme bakar. Yeni sürüm varsa neler değiştiğini gösterip sorar; **Şimdi güncelle** dersen indirir, kurar ve kendini yeniden başlatır. Projeler, sesler ve ayarlar korunur. Elle bakmak için: Kılavuz → Güncellemeleri denetle.

## Yenilikler: Vektör animasyon ve yeni stüdyo

- **Vektör sahneler** (`tur: vektor`) en akıcı ve keskin animasyon türüdür. Tarayıcıda SVG ile çizilir.
- Stüdyoda vektör sahneler **video üretmeden canlı oynatılır**: ▶ düğmesi, boşluk tuşu, ← → ile 1 sn ileri/geri, alttaki şeride tıklayarak sahneye atlama.
- Sağ panelden dil, format, kalite, **arka müzik ve ses seviyesi** seçilir. "Video Oluştur" yüzdeli ilerleme gösterir, istersen "Durdur" ile kesebilirsin.
- Oluşan videolar aynı panelde listelenir, ▶ ile izlenir.
- Video kaydı için bilgisayardaki **Microsoft Edge** kullanılır (Windows'ta zaten yüklü). Edge yoksa Chrome kullanılır.

## Seslendirme

Üstteki **Seslendirme** düğmesi:
1. Dili seç. Her sahnenin seslendirme metni orada. **Kopyala** ile alıp kullandığın ses platformuna yapıştır, ses dosyasını üret.
2. **Yükle** ile dosyayı ekle (mp3, wav, m4a). **Sahne sahne** yüklemek en iyi senkronu verir. İstersen **Tek dosya** ile tüm videoyu tek seferde de yükleyebilirsin.
3. Önizlemede ses görüntüyle birlikte çalar. Video Oluştur'da sese eklenir, arka müzik otomatik kısılır. Ses sahneden uzunsa o sahne otomatik uzar.
Dosyalar `projects/<proje>/ses/<dil>/` klasörüne kaydedilir (01.mp3, 02.mp3... ya da tam.mp3).

## 2. Stüdyoyu açmak

**`Start.bat` dosyasına çift tıkla.** İlk açılışta eksik paketleri kendisi kurar, sonra **Animasyon Stüdyosu** kendi penceresinde açılır. Siyah pencereyi kapatma, stüdyo onunla birlikte çalışıyor.

- **Sol taraf:** videonun senaryosu. Yazıları ve sahneleri burada değiştirip **Kaydet**'e basıyorsun (Ctrl+S).
- **Önizleme:** kaydırıcıyla bir saniye seç ve bırak, o anın görüntüsü çıkar. Dil ve format (dikey/yatay/kare) de buradan seçilir.
- **Video Oluştur:** dilleri seç ve bas. Bitince video sayfada oynar, dosyası da "Videolar klasörü"ndedir. "Hızlı taslak" daha çabuk ama biraz daha düşük kalite üretir.
- **+ Yeni proje:** açık olan projeyi kopyalayıp yeni bir proje başlatır.

Program değişmeyen sahneleri tekrar çizmez. Bir yazıyı düzeltirsen sadece o sahne yeniden üretilir.

<details><summary>İstersen komut satırından da kullanabilirsin</summary>

```
python render.py projects/kahve/video.yaml --dil hepsi --format yatay
```
Diğer seçenekler: `--kare 5.5` (tek kare), `--sahne 2`, `--taslak`, `--yeniden`.
</details>

**Simgeyle açmak (Windows):** klasördeki **Animation Studio.exe**'ye çift tıkla. Siyah komut penceresi açılmaz, stüdyo doğrudan kendi penceresinde açılır (sekme ve adres çubuğu olmadan); ilk çalıştırmada masaüstüne ve Başlat menüsüne kısayol koyar. Bir şey indirmesi gerekirse (ilk kurulumdaki paketler) kısa süreliğine bir pencere açılır ve kendiliğinden kapanır. Pencereyi kapatınca stüdyo da kapanır; süren bir video işi varsa iş bitene kadar arka planda devam eder. Sağ üstteki **Çıkış** düğmesi de stüdyoyu kapatır. Sorun olursa kayıtlar `veri/studyo.log` dosyasındadır; `Start.bat` eskisi gibi çalışır.

**Arayüz dili ve kılavuz:** sağ üstteki **TR / EN** düğmesi arayüzü Türkçe ya da İngilizce yapar. Yanındaki **Kılavuz**, Claude'u bağlamaktan videoyu oluşturmaya kadar adımları iki dilde anlatır; stüdyo ilk açıldığında kendiliğinden gösterilir.

## 3. Kendi videon

1. Stüdyoda **+ Yeni proje** butonuna bas ve bir isim ver (örneğin `piri-reis`).
2. **Resimler klasörü** butonuyla klasörü aç, resimlerini oraya koy ve senaryoyu stüdyoda düzenle. `template.yaml` dosyasında tüm seçenekler açıklamalı olarak var.
3. Önizlemeyle birkaç kareye bak, beğenince videoyu üret.

**İpuçları**
- Harita konumları **[boylam, enlem]** sırasıyla yazılır. Google Maps'te sağ tıklayınca çıkan sayıların *tersi*: İstanbul `41.01, 28.98` → `[28.98, 41.01]`.
- Konumlar 0 ile 1 arası oranlardır: `x: 0.5, y: 0.1` = ortada, üstte.
- Resim katmanları: arka katman normal resim olabilir. Üstteki katmanlar **arka planı şeffaf PNG** olmalı ki alttaki görünsün. Canva, Photopea (ücretsiz, tarayıcıda) veya yapay zeka resim araçlarından gelebilir.
- `derinlik`: 0 = uzakta (az hareket eder), 1 = önde (çok hareket eder).
- yaml'da girintiler (boşluklar) önemli. Tab değil boşluk kullan. Bir hata çıkarsa önce girintilere bak.

## 4. Seslendirme ve diller

Her sahneye dil başına bir ses dosyası verebilirsin:
```yaml
ses: {tr: ses/tr/01.wav, en: ses/en/01.wav}
```
Ses sahneden uzunsa sahne kendiliğinden uzar. Arka müzik için:
```yaml
muzik: {dosya: muzik/arka.mp3, ses: 0.15}
```
(Telifsiz müzik için YouTube Studio → Ses Kitaplığı.)

**Hangi platformda nasıl kullanılır?**
- **Shorts / Reels / TikTok:** Her dil için ayrı video üret (`--dil hepsi`). Ekrandaki yazılar da o dilde olur.
- **YouTube uzun video:** Tek video yükleyip diğer dilleri **ek ses kanalı** olarak ekleyebilirsin. Program seslendirmeli her dil için `..._sadece_ses.m4a` dosyası da çıkarır. Bunu YouTube Studio'da videonun "Altyazılar → Ses" bölümüne yüklersin. Bu durumda ekran yazıları tek dilde kalır, o yüzden uzun videolarda ekran yazısını az tut (sayılar, yer adları).

## 5. Chatterbox: bilgisayarında yapay zeka seslendirme

**Seslendirme** penceresinin üstünde **Chatterbox** çubuğu var.

**İlk kurulum (tek seferlik):** **⬇ Chatterbox'u kur** düğmesine bas. Yaklaşık 10 GB yer kaplar, internet hızına göre 15-30 dakika sürer. Stüdyonun kendi Python'una dokunmaz; Chatterbox `tts/env` klasöründe kendi ayrı Python 3.11 ortamına kurulur. İlk ses üretiminde model dosyaları (~3 GB) bir kez iner (`tts/model`).

**Ses üretmek:**
- **Eksikleri üret**: sesi olmayan sahnelerin hepsini seslendirir.
- Her sahnedeki **Chatterbox ile üret / Yeniden üret**: sadece o sahne.
- **Hepsini yeniden**: o dildeki tüm sahne seslerini baştan üretir.
- Sesler `ses/<dil>/01.wav, 02.wav...` olarak kaydedilir, önizlemede ve videoda otomatik kullanılır. Beğenmezsen yeniden üret, her seferinde biraz farklı çıkar.
- Desteklenen diller: tr, en, pl, pt, es ve 18 dil daha.

**Sesler (ses seçimi ve Ses ayarları → Ses kütüphanesi):**
- Chatterbox'un tek bir hazır sesi var. Farklı sesler **ses örneğiyle (klonlama)** yapılır: 10-20 sn'lik bir kayıttan o sesin cinsiyetini, kalınlığını ve tarzını taklit eder.
- **Hazır şablonları oluştur**: hazır sesten **kalın**, **çok kalın** ve **ince** şablon sesler türetir. Dinle, beğendiklerine ✏ ile istediğin adı ver (örn. "Kadın anlatıcı", "Kalın erkek").
- **Mikrofonla kaydet**: stüdyonun içinde kendi sesini kaydedersin. Dil seç, ekrandaki kısa metni (TR, EN, PL, PT, ES) video anlatır gibi oku, durdur, dinle, isim verip kütüphaneye ekle. Ses seviyesi göstergesi çok sessiz ya da çok yüksek konuşursan uyarır. İlk seferde tarayıcı mikrofon izni ister.
- **⬆ Dosyadan ekle**: başka yerde kaydettiğin bir dosyayı (mp3, wav, m4a...) isimle kütüphaneye ekler. Kayıt seslendirilecek dilde olursa en iyi sonuç çıkar.
- ****: herhangi bir sesin daha kalın (0.8-0.9) ya da daha ince (1.1-1.2) kopyasını oluşturur.
- **TR/EN/PL sesi** listesi: bu projede o dil için hangi sesin kullanılacağını seçer. **★ Varsayılan yap** yeni projelerde de o sesi kullanır. Seçim sadece bundan sonra üretilen seslendirmeleri etkiler.
- Ayarlar: **Duygu / canlılık**, **Örneğe bağlılık / tempo** (kayıt başka dildeyse 0.3 dene), **Çeşitlilik** ve **Model** (en yenisi önerilir).

**Güncelleme (tek tık):**
- Stüdyo açılınca Chatterbox'un yeni sürümü olup olmadığına kendisi bakar. Varsa Seslendirme düğmesinde **güncelleme** etiketi çıkar.
- **Neler değişti?** son kurduğundan beri yapılan değişiklikleri listeler. **Güncelle** düğmesi yeni sürümü ayrı bir klasöre kurar, ekran kartıyla test eder, sorun yoksa eskisiyle yer değiştirir. Kurulum yarıda kalırsa ya da hata verirse eski sürümün çalışmaya devam eder.
- **↩ Önceki sürüm** son güncellemeyi geri alır. Tekrar basarsan yeni sürüme döner.
- **Güncellemeye bak** ile istediğin an kontrol edebilirsin.

Model 10 dakika kullanılmazsa ekran kartı belleğinden otomatik çıkarılır. Chatterbox her sese duyulmayan bir filigran (watermark) ekler.

## 6. Mac'te kullanım

Stüdyo Mac'te de çalışır. Mac ile Windows birbirinden bağımsızdır: her bilgisayarda kendi stüdyo klasörün ve projelerin olur.

1. `animasyon_mac.zip` dosyasını Mac'te istediğin yere çıkar (örneğin Belgeler).
2. **`Start.command`** dosyasına **sağ tıkla → Aç** (ilk seferde macOS "tanımlanamayan geliştirici" uyarısı verir, "Aç" de). Sonraki seferlerde çift tıklaman yeterli.
3. İlk açılışta gerekenleri kendisi kurar: Python ortamı (`.mac_ortam`), paketler, Chrome yoksa Chromium. ffmpeg yoksa Homebrew ile kurmayı teklif eder (Mac şifreni ister).
4. Chatterbox'u Mac'te ayrıca kurman gerekir (Seslendirme → ⬇ Chatterbox'u kur, ~1 GB + model ~3 GB). Apple çipli (M1-M4) Mac'lerde Apple GPU ile çalışır, Windows'taki RTX 4080'den daha yavaştır. Intel Mac'lerde Chatterbox çalışmaz, stüdyonun geri kalanı çalışır.

Ses kütüphanesi (`tts/sesler`) zip'in içinde gelir. Mac'te kaydettiğin sesleri Windows'a taşımak istersen `tts/sesler` klasörünü kopyalaman yeterli.


## 7. Storyboard, sahne geçişleri ve el yapımı his

- **Storyboard** (üst menü): video çizmeden her sahnenin ortasından ve geçiş anından birer kare çıkarır, numaralı kartlarda seslendirme metni ve storyboard notlarıyla gösterir. "3'ten 4'e geçiş olmadı" gibi notları numarayla vermek kolaylaşır. Tek sayfalık hali: `cikti/storyboard/storyboard.jpg`.
- **Dönüşümlü geçişler:** sahneler siyaha kararmak yerine birbirine dönüşür: bir nesne (kalp, daire, kart) büyüyüp ekranı kaplar ve bir sonraki sahnenin rengine döner.
- **Yazılar** kelime kelime bulanıktan netleşerek gelir. **Kamera** tek yönde, başta hızlı sonra yavaş yaklaşır.
- **El yapımı his ve kukla:** saniyede 12 poz, çizgi titremesi, çıkartma gölgesi; saydam PNG bir karakteri pinlerle oynatma (el sallama, baş eğme, nefes). Pin koordinatları için: `python tools/grid.py resim.png izgara.png`.
- Claude bu kuralları `CLAUDE.md` dosyasından okur ve her yeni videoda önce storyboard hazırlayıp onayını bekler.

## 8. Whisper: seslendirme kontrolü ve altyazı

- Chatterbox her sahneyi ürettikten sonra **Whisper** (bilgisayarında çalışan konuşma tanıma) sesi dinler ve senaryoyla karşılaştırır. Sahne kartında **✓ Whisper %100** ya da **⚠ %78 · eksik: …** görünür (üstüne gelince Whisper'ın ne duyduğunu gösterir).
- Bir kelime atlanmışsa sahne **bir kez otomatik yeniden üretilir**, iyi olan tutulur. İkisi de Ses ayarları'ndan kapatılabilir.
- Kendi yüklediğin sesler için **Whisper kontrolü** düğmesi (Shift+tık: hepsini yeniden kontrol eder).
- Whisper ayrı kurulum istemez, Chatterbox'ın ortamını kullanır. İlk kullanımda model (~1,6 GB) bir kez iner.
- **Altyazı:** Video Oluştur'daki **"Altyazıyı videoya göm"** ile konuşulan kelimenin sarı yandığı Shorts tarzı altyazı eklenir. YouTube'a ayrıca yüklemek için `cikti/<proje>_<dil>.srt` her zaman yazılır. Konum/boyut: `video.yaml`'da `altyazi: {konum: 0.72, boyut: 96, vurgu: "#ffd166"}`.
- **Sahneye sığdırma:** Ses sahneden uzunsa her sahne kartındaki **Sığdır** seçimi devreye girer: *Otomatik* sesi en fazla %20 hızlandırır, yetmezse sahneyi biraz uzatır; *Hızlandır* %40'a kadar hızlandırır (sahne süresi değişmez); *Sahneyi uzat* sese dokunmaz. Ses dosyası değişmez, hız önizlemede ve videoda uygulanır, ton bozulmaz. Önizleme artık videodaki sürelerle oynar, sesin bir sonraki sahnede yarıda kesilmesi bitti.
- **▶ Dinle** düğmesi çalarken **■ Durdur** olur; başka bir sesi açınca ya da pencereyi kapatınca çalan durur.

## 9. Çeviri (bilgisayarında, internetsiz)

- Seslendirme penceresinde **Çevir** → kaynak dili seç (ör. TR), hedef dilleri işaretle; yeni bir dil için **+ dil ekle** (PT, ES, DE…). **Çevirmeye başla**.
- Seslendirme metinleri **ve** sahnelerdeki ekran yazıları çevrilir. Model ilk seferde bir kez iner (~8 GB, Qwen3-4B, Apache 2.0 lisanslı, üyelik/giriş istemez), sonra internetsiz çalışır. Chatterbox'ın ortamını kullanır; ayrı kurulum yok.
- Çevrilen sahnelerde metin kutusu düzenlenebilir: düzeltip kutudan çıkınca kaydedilir. Sonra o dilde **Eksikleri üret** → Whisper kontrol eder → **Sığdır** süreyi ayarlar.
- Çeviriler senaryoyu değiştirmez, projedeki `ceviri.json`'a yazılır. Senaryoda bir dil zaten yazılıysa o kullanılır. Kaynak metni sonradan değiştirirsen **Önceki çevirileri yenile** ile yeniden çevir (elle düzelttiklerin de yenilenir).
- Çeviri modeli Ses ayarları dosyasında (`tts/ayarlar.json` → `ceviri_model`) değiştirilebilir.

## 10. Hız ve kolaylıklar

- **Daha hızlı video:** sahneler parçalara bölünüp bütün işlemci çekirdeklerinde aynı anda çizilir. **Hızlı taslak** yarı çözünürlükte yakalar (deneme için), **Yüksek** tam kalitedir.
- **Önce eksik sesleri üret** (Video Oluştur'un üstünde): sesi olmayan ya da metni değişmiş sahneler Chatterbox ile seslendirilir, sonra video çizilir. Tek tıkla metinden videoya.
- **Metni yerinde düzelt:** Seslendirme penceresinde her sahnenin metni yazılabilir bir kutudur; kutudan çıkınca kaydedilir. Kelime sayacı sahneye sığıp sığmadığını gösterir. Metni değişen sahnede **✎ Metin değişti, ses eski** yazar; **Eksikleri üret** onu da yeniler.
- **Ses karışımı:** konuşma sırasında müzik kendiliğinden kısılır, cümle aralarında ve sonda yükselir; videonun ses düzeyi YouTube/Instagram ölçüsüne (-14 LUFS) ayarlanır. Müzik kaydırıcısı konuşma olmayan yerlerdeki düzeydir.
- **Kare:** önizlemedeki anı resim olarak `cikti` klasörüne kaydeder (kapak resmi için).
- **Kısayollar:** Boşluk oynat/durdur · ←/→ 1 sn (Shift ile 0,1 sn) · ↑/↓ önceki/sonraki sahne · Home başa · Esc pencereyi kapat.

---
Fontlar: DejaVu (serbest lisans, `fonts/LICENSE-DejaVu.txt`). Harita verisi: Natural Earth (kamu malı).
