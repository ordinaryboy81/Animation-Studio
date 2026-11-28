"""
Chatterbox seslendirme yöneticisi: kurulum, güncelleme, geri alma ve ses üretimi.
Stüdyo (studio.py) bunu kullanır; elle çalıştırmana gerek yok.

Yapı (hepsi stüdyo klasörünün içinde, 'tts/' altında):
  tts/env/          Chatterbox'un kendi Python 3.11 ortamı (stüdyonun Python'una dokunmaz)
  tts/env_old/      bir önceki sürüm (güncelleme kötü giderse tek tıkla geri dönülür)
  tts/model/        Hugging Face model dosyaları (~3 GB, ilk üretimde iner)
  tts/sesler/       ses kütüphanesi: <ses>/ornek.wav + bilgi.json (klonlama örnekleri, şablonlar)
  tts/surum.json    kurulu sürüm bilgisi
  tts/ayarlar.json  ses ayarları
  tts/vox/          VoxCPM2 + Ahenk'in kendi Python ortamı (isteğe bağlı ikinci seslendirme motoru)
  tts/vox_old/      VoxCPM'in bir önceki sürümü
  tts/vox_surum.json
"""
import json
import os
import platform
import shutil
import subprocess
import sys
import threading
import time
import urllib.request

KOK = os.path.dirname(os.path.abspath(__file__))
TTS = os.path.join(KOK, "tts")
ORTAM = os.path.join(TTS, "env")
YENI = os.path.join(TTS, "env_new")
ESKI = os.path.join(TTS, "env_old")
SURUM = os.path.join(TTS, "surum.json")
SURUM_ESKI = os.path.join(TTS, "surum_old.json")
AYAR = os.path.join(TTS, "ayarlar.json")
REFERANS = os.path.join(TTS, "referans")
HF = os.path.join(TTS, "model")
ISCI_BETIK = os.path.join(KOK, "engine", "voice_worker.py")
VOX = os.path.join(TTS, "vox")                     # VoxCPM2 / Ahenk ortamı
VOX_YENI = os.path.join(TTS, "vox_new")
VOX_ESKI = os.path.join(TTS, "vox_old")
VOX_SURUM = os.path.join(TTS, "vox_surum.json")
VOX_SURUM_ESKI = os.path.join(TTS, "vox_surum_old.json")
VOX_BETIK = os.path.join(KOK, "engine", "voxcpm_worker.py")
GIZLI = 0x08000000 if os.name == "nt" else 0

REPO = "resemble-ai/chatterbox"
PERTH = "resemble-ai/Perth"
MAC = sys.platform == "darwin"
TORCH_SECENEK = ["auto"] if MAC else ["cu126", "cu128", "auto"]   # Windows: ekran kartı görünene kadar sırayla denenir
VOX_TORCH = ["auto"] if MAC else ["cu128", "cu126", "auto"]
VOX_PAKETLER = ["voxcpm", "soundfile", "scipy", "setuptools<81", "torch>=2.7,<2.10", "torchaudio>=2.7,<2.10"]
TRNORM = "https://github.com/ozguradmin/ahenk-turkish-tts/archive/refs/heads/main.zip"   # Türkçe sayı/saat okunuşu
# Seslendirme motorları: chatterbox (23 dil, MIT) · voxcpm (VoxCPM2, 30 dil, ses tasarımı, Apache-2.0)
# · ahenk (VoxCPM2 üzerine Türkçe LoRA, CC BY 4.0: videonun açıklamasına "Ses: Ahenk (Özgür Güler)" yaz)
MOTORLAR = ("chatterbox", "voxcpm", "ahenk")
VOX_DILLER = ["ar", "da", "de", "el", "en", "es", "fi", "fr", "he", "hi", "id", "it", "ja", "km", "ko", "lo", "ms", "my",
              "nl", "no", "pl", "pt", "ru", "sv", "sw", "th", "tl", "tr", "vi", "zh"]
AHENK_DUYGULAR = [["", "Doğal"], ["calm", "Sakin"], ["cheerful", "Neşeli"], ["surprised", "Şaşkın"],
                  ["empathetic", "Empatik"], ["sad", "Üzgün"], ["angry", "Kızgın"]]
ANLATIM_UZ = (".mp3", ".wav", ".m4a", ".ogg", ".aac", ".flac")
REF_UZ = (".mp3", ".wav", ".m4a", ".mp4", ".ogg", ".aac", ".flac", ".webm", ".opus")
BOSTA_KAPAT_SN = 600                              # 10 dk kullanılmazsa model GPU'dan çıkarılır
VARSAYILAN_AYAR = {"model": "", "duygu": 0.5, "cfg": 0.5, "sicaklik": 0.8, "otomatik_kontrol": True, "otomatik_tekrar": True,
                   "motor": "chatterbox", "vox_cfg": 2.0, "vox_adim": 10, "ahenk_duygu": "", "tarif": ""}
KONTROL_ESIK = 0.95      # Whisper'ın duyduğu ile senaryonun benzerliği bunun altındaysa sahne "şüpheli"

IS = {"calisiyor": False, "tur": None, "asama": "", "yuzde": 0, "log": [], "hata": None, "biten": 0, "toplam": 0}
_DUR = {"istek": False, "p": None}


class Durduruldu(Exception):
    pass


# ------------------------------------------------------------------ yardımcılar
def ortam_py(k):
    return os.path.join(k, "Scripts", "python.exe") if os.name == "nt" else os.path.join(k, "bin", "python")


def _env():
    return dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1", HF_HOME=HF,
                HF_HUB_DISABLE_SYMLINKS_WARNING="1", UV_NO_PROGRESS="1", PYTHONWARNINGS="ignore",
                PYTORCH_ENABLE_MPS_FALLBACK="1")


def _log(metin):
    for s in metin.replace("\r", "\n").split("\n"):
        s = s.rstrip()
        if s:
            IS["log"].append(s)
    if len(IS["log"]) > 400:
        del IS["log"][:-300]


def _json(yol, varsayilan=None):
    try:
        with open(yol, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return varsayilan


def _json_yaz(yol, veri):
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=2)


def kurulu():
    return os.path.isfile(ortam_py(ORTAM)) and os.path.isfile(SURUM)


def surum():
    return _json(SURUM) if kurulu() else None


def _sil(yol):
    if os.path.isdir(yol):
        shutil.rmtree(yol, ignore_errors=True)
    return not os.path.exists(yol)


def _calistir(arglar):
    """Komutu çalıştırır, çıktısını canlı olarak kayıtlara yazar, çıkış kodunu döndürür."""
    _log("$ " + " ".join(os.path.basename(a) if i == 0 else a for i, a in enumerate(arglar)))
    p = subprocess.Popen(arglar, cwd=KOK, env=_env(), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, creationflags=GIZLI)
    _DUR["p"] = p
    kalan = ""
    while True:
        parca = p.stdout.read1(4096)
        if not parca:
            break
        kalan += parca.decode("utf-8", "replace")
        if "\n" in kalan or "\r" in kalan:
            kes = max(kalan.rfind("\n"), kalan.rfind("\r"))
            _log(kalan[:kes]); kalan = kalan[kes + 1:]
    if kalan:
        _log(kalan)
    kod = p.wait()
    _DUR["p"] = None
    if _DUR["istek"]:
        raise Durduruldu()
    return kod


def _sil_dosya(yol):
    try:
        if yol and os.path.isfile(yol):
            os.remove(yol)
    except OSError:
        pass


def _sureci_oldur(p):
    if not p or p.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], creationflags=GIZLI, capture_output=True)
    else:
        p.kill()


# ------------------------------------------------------------------ GitHub (güncelleme kontrolü)
_GH = {"zaman": 0, "son": None, "yenilikler": {}}


def _gh(yol):
    istek = urllib.request.Request("https://api.github.com" + yol, headers={
        "User-Agent": "animasyon-studyosu", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(istek, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def son_surum(zorla=False):
    if not zorla and _GH["son"] and time.time() - _GH["zaman"] < 1800:
        return _GH["son"]
    try:
        c = _gh(f"/repos/{REPO}/commits/master")
        _GH["son"] = {"sha": c["sha"], "tarih": c["commit"]["committer"]["date"],
                      "mesaj": c["commit"]["message"].strip().splitlines()[0]}
        _GH["zaman"] = time.time()
    except Exception as e:  # noqa: BLE001
        if not _GH["son"]:
            return {"hata": f"GitHub'a ulaşılamadı ({e})"}
    return _GH["son"]


def yenilikler():
    s, son = surum(), son_surum()
    if not s or "sha" not in son or s["sha"] == son["sha"]:
        return []
    anahtar = (s["sha"], son["sha"])
    if anahtar not in _GH["yenilikler"]:
        try:
            c = _gh(f"/repos/{REPO}/compare/{s['sha']}...{son['sha']}")
            _GH["yenilikler"][anahtar] = [{"mesaj": x["commit"]["message"].strip().splitlines()[0],
                                           "tarih": x["commit"]["committer"]["date"]} for x in c.get("commits", [])][::-1][:20]
        except Exception as e:  # noqa: BLE001
            return [{"mesaj": f"Liste alınamadı: {e}", "tarih": ""}]
    return _GH["yenilikler"][anahtar]


# ------------------------------------------------------------------ ayarlar ve ses örnekleri
def ayarlar():
    a = dict(VARSAYILAN_AYAR, **(_json(AYAR, {}) or {}))
    modeller = (surum() or {}).get("modeller") or []
    if a["model"] not in modeller:
        a["model"] = modeller[-1] if modeller else ""      # en yeni model
    return a


def ayar_kaydet(v):
    a = ayarlar()
    for k in ("duygu", "cfg", "sicaklik"):
        if k in v:
            a[k] = max(0.0, min(2.0, float(v[k])))
    for k in ("otomatik_kontrol", "otomatik_tekrar"):
        if k in v:
            a[k] = bool(v[k])
    if "model" in v:
        a["model"] = str(v["model"])
    if "ceviri_model" in v:
        a["ceviri_model"] = str(v["ceviri_model"]).strip()
    if v.get("motor") in MOTORLAR:
        a["motor"] = v["motor"]
    if "vox_cfg" in v:
        a["vox_cfg"] = round(max(1.0, min(3.5, float(v["vox_cfg"]))), 2)
    if "vox_adim" in v:
        a["vox_adim"] = int(max(4, min(30, int(float(v["vox_adim"])))))
    if "ahenk_duygu" in v and v["ahenk_duygu"] in [d for d, _ in AHENK_DUYGULAR]:
        a["ahenk_duygu"] = v["ahenk_duygu"]
    if "tarif" in v:
        a["tarif"] = " ".join(str(v["tarif"]).split())[:300]
    _json_yaz(AYAR, a)
    return a


# ------------------------------------------------------------------ ses kütüphanesi
# tts/sesler/<id>/ornek.wav + bilgi.json {"ad", "tur": yuklenen|sablon|kopya, "oran"}
# "hazir" = Chatterbox'un kendi sesi (örnek dosyası yok, klonlama yapılmaz)
SESLER = os.path.join(TTS, "sesler")
HAZIR_ORNEK = os.path.join(SESLER, "_hazir_ornek.wav")
SABLONLAR = [("Hazır ses · kalın", 0.87), ("Hazır ses · çok kalın", 0.78), ("Hazır ses · ince", 1.12)]
SABLON_METNI = ("Hello, and welcome. Today we are going to explore a fascinating story, step by step. "
                "Some of it may surprise you, so stay with me until the very end.")


def _ses_klasoru(ses_id):
    if not ses_id or not all(c.isalnum() or c in "-_" for c in ses_id) or ses_id.startswith("_"):
        raise ValueError("Geçersiz ses")
    return os.path.join(SESLER, ses_id)


def ses_ornegi(ses_id):
    """Klonlama için kullanılacak örnek dosya; 'hazir' için None."""
    if ses_id == "hazir":
        return None
    yol = os.path.join(_ses_klasoru(ses_id), "ornek.wav")
    return yol if os.path.isfile(yol) else None


def _gocur():
    """Eski düzen (tts/referans/<dil>.wav) varsa kütüphaneye taşır."""
    if not os.path.isdir(REFERANS):
        return
    a = _json(AYAR, {}) or {}
    for f in os.listdir(REFERANS):
        ad, uz = os.path.splitext(f)
        if uz != ".wav" or ad.startswith("_"):
            continue
        sid = "eski-" + ad
        os.makedirs(os.path.join(SESLER, sid), exist_ok=True)
        os.replace(os.path.join(REFERANS, f), os.path.join(SESLER, sid, "ornek.wav"))
        _json_yaz(os.path.join(SESLER, sid, "bilgi.json"),
                  {"ad": "Ses örneği (genel)" if ad == "genel" else f"Ses örneği ({ad.upper()})", "tur": "yuklenen"})
        a.setdefault("sesler", {})["*" if ad == "genel" else ad] = sid
    _json_yaz(AYAR, a)
    shutil.rmtree(REFERANS, ignore_errors=True)


def ses_listesi(ses_suresi):
    _gocur()
    hz = ((_json(AYAR, {}) or {}).get("hazir_ses") or {})
    motor = (_json(AYAR, {}) or {}).get("motor", "chatterbox")
    liste = [{"id": "hazir", "ad": "Hazır ses (Chatterbox)" if motor == "chatterbox" else "Hazır ses (tarife göre)", "tur": "hazir", "hiz": float(hz.get("hiz", 1.0)),
              "duraklama": float(hz.get("duraklama", 0.3)),
              "url": f"/tts-ses/_hazir?v={os.path.getmtime(HAZIR_ORNEK)}" if os.path.isfile(HAZIR_ORNEK) else None,
              "sure": ses_suresi(HAZIR_ORNEK) if os.path.isfile(HAZIR_ORNEK) else 0}]
    if os.path.isdir(SESLER):
        digerleri = []
        for sid in os.listdir(SESLER):
            yol = os.path.join(SESLER, sid, "ornek.wav")
            if sid.startswith("_") or not os.path.isfile(yol):
                continue
            b = _json(os.path.join(SESLER, sid, "bilgi.json"), {}) or {}
            digerleri.append({"id": sid, "ad": b.get("ad") or sid, "tur": b.get("tur", "yuklenen"), "oran": b.get("oran"),
                              "tarif": b.get("tarif"),
                              "hiz": float(b.get("hiz", 1.0)), "duraklama": float(b.get("duraklama", 0.3)),
                              "url": f"/tts-ses/{sid}?v={os.path.getmtime(yol)}", "sure": ses_suresi(yol),
                              "zaman": os.path.getmtime(yol)})
        sira = {"yuklenen": 0, "tasarim": 1, "kopya": 2, "sablon": 3}
        liste += sorted(digerleri, key=lambda x: (sira.get(x["tur"], 3), x["ad"].lower()))
    return liste


VARSAYILAN_TEMPO = 4.5     # Chatterbox'ın konuşma temposu (hece/sn civarı, ölçülen)


def konusma_temposu(yol):
    """Kayıttaki konuşma temposunu ölçer: konuşulan saniye başına hece tepesi ve ortalama duraklama.
    Döndürür {tempo, duraklama} ya da None."""
    try:
        import numpy as np
        p = subprocess.run(["ffmpeg", "-v", "error", "-i", yol, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                           capture_output=True, creationflags=GIZLI)
        x = np.frombuffer(p.stdout, np.int16).astype(np.float32) / 32768
        if len(x) < 16000 * 3:
            return None
        X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / 16000)
        X[(f < 300) | (f > 3000)] = 0                      # konuşma bandı
        y = np.fft.irfft(X, len(x))
        hop = 160
        e = np.sqrt(np.convolve(y * y, np.ones(400) / 400, "same"))[::hop]
        db = 20 * np.log10(e + 1e-6); esik = db.max() - 35
        aktif = (db > esik).mean() * len(x) / 16000
        duraklar, c = [], 0
        for v in db <= esik:
            if v: c += 1
            else:
                if c * hop / 16000 > 0.25: duraklar.append(c * hop / 16000)
                c = 0
        sm = np.convolve(e, np.ones(9) / 9, "same")
        enaz = 10 ** ((esik + 12) / 20); belirgin = sm.max() * 0.06; ara = int(0.11 * 16000 / hop)
        tepeler, son = 0, -ara
        for i in range(1, len(sm) - 1):
            if sm[i] >= sm[i - 1] and sm[i] > sm[i + 1] and sm[i] > enaz and i - son >= ara:
                sol = sm[max(0, i - ara * 2):i].min(); sag = sm[i + 1:i + ara * 2].min() if i + 1 < len(sm) else 0
                if sm[i] - max(sol, sag) > belirgin:
                    tepeler += 1; son = i
        if aktif < 2:
            return None
        return {"tempo": round(float(tepeler / aktif), 2), "duraklama": round(float(sum(duraklar) / len(duraklar)), 2) if duraklar else 0.3}
    except Exception:  # noqa: BLE001
        return None


def tempo_onerisi(olcum):
    """Ölçülen tempoya göre önerilen hız ve duraklama."""
    if not olcum:
        return {"hiz": 1.0, "duraklama": 0.3}
    hiz = max(0.7, min(1.1, olcum["tempo"] / VARSAYILAN_TEMPO))
    return {"hiz": round(hiz * 20) / 20, "duraklama": round(max(0.2, min(0.7, olcum["duraklama"])) * 20) / 20}


def ses_ayari(ses_id):
    """Bir sesin konuşma hızı ve cümle arası duraklaması."""
    if ses_id == "hazir":
        b = (_json(AYAR, {}) or {}).get("hazir_ses") or {}
    else:
        b = _json(os.path.join(_ses_klasoru(ses_id), "bilgi.json"), {}) or {}
    return {"hiz": float(b.get("hiz", 1.0)), "duraklama": float(b.get("duraklama", 0.3))}


def ses_ayari_kaydet(ses_id, hiz, duraklama):
    hiz = max(0.6, min(1.3, float(hiz))); duraklama = max(0.0, min(1.5, float(duraklama)))
    if ses_id == "hazir":
        a = _json(AYAR, {}) or {}
        a["hazir_ses"] = {"hiz": hiz, "duraklama": duraklama}
        _json_yaz(AYAR, a)
    else:
        if not ses_ornegi(ses_id):
            raise ValueError("Ses bulunamadı")
        yol = os.path.join(_ses_klasoru(ses_id), "bilgi.json")
        b = _json(yol, {}) or {}
        b.update(hiz=hiz, duraklama=duraklama)
        _json_yaz(yol, b)


def _yeni_id(ad):
    tablo = str.maketrans("çğıöşüÇĞİÖŞÜ ", "cgiosuCGIOSU-")
    taban = "".join(c for c in ad.translate(tablo).lower() if c.isalnum() or c == "-")
    while "--" in taban:
        taban = taban.replace("--", "-")
    taban = taban[:24].strip("-") or "ses"
    sid, i = taban, 2
    while os.path.exists(os.path.join(SESLER, sid)):
        sid, i = f"{taban}-{i}", i + 1
    return sid


def _ffmpeg(arglar):
    p = subprocess.run(["ffmpeg", "-y", "-v", "error"] + arglar, capture_output=True, text=True, creationflags=GIZLI)
    if p.returncode != 0:
        raise ValueError("Ses dosyası işlenemedi: " + (p.stderr.strip().splitlines() or ["?"])[-1])


def ses_ekle(ad, uz, veri):
    """Yüklenen kaydı kütüphaneye ekler: mono 24 kHz wav, en fazla 30 sn, baş/son sessizlik kırpılır."""
    ad = (ad or "").strip()[:60] or "Yeni ses"
    os.makedirs(SESLER, exist_ok=True)
    ham = os.path.join(SESLER, "_yukleme" + uz)
    with open(ham, "wb") as f:
        f.write(veri)
    sid = _yeni_id(ad)
    k = os.path.join(SESLER, sid)
    os.makedirs(k)
    try:
        _ffmpeg(["-i", ham, "-t", "30", "-ac", "1", "-ar", "24000", "-af",
                 "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                 "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                 "highpass=f=70,loudnorm=I=-18:TP=-2:LRA=11", "-ar", "24000", os.path.join(k, "ornek.wav")])
    except ValueError:
        shutil.rmtree(k, ignore_errors=True)
        raise
    finally:
        os.remove(ham)
    olcum = konusma_temposu(os.path.join(k, "ornek.wav"))
    _json_yaz(os.path.join(k, "bilgi.json"), dict({"ad": ad, "tur": "yuklenen", "olcum": olcum}, **tempo_onerisi(olcum)))
    return sid


def ses_turet(kaynak, oran, ad=None, tur="kopya"):
    """Bir sesin daha kalın (<1) ya da daha ince (>1) kopyasını oluşturur. Klonlama bu örnekten yapılacağı için
    sonuç doğal bir ses olur; sadece ton ve ses rengi kayar."""
    oran = float(oran)
    if not 0.6 <= oran <= 1.5:
        raise ValueError("Oran 0.6 ile 1.5 arasında olmalı (0.85 = daha kalın, 1.1 = daha ince).")
    kaynak_yol = HAZIR_ORNEK if kaynak == "hazir" else ses_ornegi(kaynak)
    if not kaynak_yol or not os.path.isfile(kaynak_yol):
        raise ValueError("Hazır sesin örneği henüz yok. Önce 'Hazır şablonları oluştur'a bas."
                         if kaynak == "hazir" else "Kaynak ses bulunamadı.")
    if not ad:
        kaynak_ad = next((x["ad"] for x in ses_listesi(lambda y: 0) if x["id"] == kaynak), "Ses")
        ad = f"{kaynak_ad} · {'kalın' if oran < 1 else 'ince'} ({oran:g})"
    sid = _yeni_id(ad)
    k = os.path.join(SESLER, sid)
    os.makedirs(k)
    try:   # hızı koruyarak tonu ve ses rengini birlikte kaydır
        _ffmpeg(["-i", kaynak_yol, "-af", f"asetrate={round(24000 * oran)},aresample=24000,atempo={1 / oran:.5f}",
                 "-ac", "1", os.path.join(k, "ornek.wav")])
    except ValueError:
        shutil.rmtree(k, ignore_errors=True)
        raise
    _json_yaz(os.path.join(k, "bilgi.json"), {"ad": ad, "tur": tur, "oran": oran, "kaynak": kaynak})
    return sid


def ses_yeniden_adlandir(ses_id, ad):
    if not ses_ornegi(ses_id):
        raise ValueError("Ses bulunamadı")
    yol = os.path.join(_ses_klasoru(ses_id), "bilgi.json")
    b = _json(yol, {}) or {}
    b["ad"] = (ad or "").strip()[:60] or b.get("ad") or ses_id
    _json_yaz(yol, b)


def ses_sil(ses_id):
    k = _ses_klasoru(ses_id)
    if os.path.isdir(k):
        shutil.rmtree(k)
    a = _json(AYAR, {}) or {}
    a["sesler"] = {d: s for d, s in (a.get("sesler") or {}).items() if s != ses_id}
    _json_yaz(AYAR, a)


def _proje_secim_yolu(klasor):
    return os.path.join(klasor, "ses", "chatterbox.json")


def secili_ses(klasor, dil):
    """Öncelik: bu projede bu dil için seçilen → bu dil için varsayılan → genel varsayılan → hazır ses."""
    _gocur()
    var = lambda s: s == "hazir" or bool(s and ses_ornegi(s))
    proje = (_json(_proje_secim_yolu(klasor), {}) or {}) if klasor else {}
    if var(proje.get(dil)):
        return proje[dil], "proje"
    genel = (_json(AYAR, {}) or {}).get("sesler") or {}
    for anahtar in (dil, "*"):
        if var(genel.get(anahtar)):
            return genel[anahtar], "varsayilan"
    return "hazir", "varsayilan"


def ses_sec(klasor, dil, ses_id, varsayilan=False):
    if ses_id != "hazir" and not ses_ornegi(ses_id):
        raise ValueError("Ses bulunamadı")
    if varsayilan:
        a = _json(AYAR, {}) or {}
        a.setdefault("sesler", {})[dil] = ses_id
        _json_yaz(AYAR, a)
    yol = _proje_secim_yolu(klasor)
    d = _json(yol, {}) or {}
    d[dil] = ses_id
    _json_yaz(yol, d)


# ------------------------------------------------------------------ işçi (modeli GPU'da tutan arka plan süreci)
class Isci:
    def __init__(self, betik=ISCI_BETIK, ortam=ORTAM, ad="Seslendirme motoru"):
        self.betik, self.ortam, self.ad = betik, ortam, ad
        self.p = None
        self.kilit = threading.Lock()
        self.son = time.time()
        self.model = None
        self.whisper = False
        self.bilgi = {}

    def acik(self):
        return self.p is not None and self.p.poll() is None

    def baslat(self):
        if self.acik():
            return
        self.model = None
        self.whisper = False
        self.p = subprocess.Popen([ortam_py(self.ortam), "-u", self.betik], cwd=TTS, env=_env(), stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=GIZLI)
        threading.Thread(target=self._stderr, args=(self.p,), daemon=True).start()
        c = self._oku()
        if c.get("hata"):
            self.durdur()
            raise RuntimeError(c["hata"])
        self.bilgi = c
        if c.get("cihaz") == "cpu":
            _log("UYARI: Ekran kartı kullanılamıyor, işlemciyle (yavaş) üretilecek.")

    def _stderr(self, p):
        kalan = ""
        while True:
            parca = p.stderr.read1(4096)
            if not parca:
                break
            kalan += parca.decode("utf-8", "replace")
            if "\n" in kalan or "\r" in kalan:
                kes = max(kalan.rfind("\n"), kalan.rfind("\r"))
                _log(kalan[:kes]); kalan = kalan[kes + 1:]

    def _oku(self):
        while True:
            satir = self.p.stdout.readline()
            if not satir:
                raise RuntimeError(f"{self.ad} beklenmedik şekilde kapandı. Ayrıntı için Kayıtlar'a bak.")
            s = satir.decode("utf-8", "replace").strip()
            if s.startswith("@@"):
                return json.loads(s[2:])
            if s:
                _log(s)

    def istek(self, d):
        self.p.stdin.write((json.dumps(d, ensure_ascii=False) + "\n").encode("utf-8"))
        self.p.stdin.flush()
        c = self._oku()
        self.son = time.time()
        return c

    def durdur(self):
        p, self.p, self.model, self.whisper = self.p, None, None, False
        if p and p.poll() is None:
            try:
                p.stdin.write(b'{"is":"kapat"}\n'); p.stdin.flush()
                p.wait(timeout=5)
            except Exception:  # noqa: BLE001
                _sureci_oldur(p)


ISCI = Isci(ad="Chatterbox")
VOX_ISCI = Isci(VOX_BETIK, VOX, "VoxCPM")


def _bosta_bekci():
    while True:
        time.sleep(60)
        for isci in (ISCI, VOX_ISCI):
            if isci.acik() and not IS["calisiyor"] and time.time() - isci.son > BOSTA_KAPAT_SN:
                with isci.kilit:
                    isci.durdur()


def tum_iscileri_durdur():
    for isci in (ISCI, VOX_ISCI):
        isci.durdur()


def arkaplan_baslat():
    threading.Thread(target=_bosta_bekci, daemon=True).start()


# ------------------------------------------------------------------ durum
def durum(kontrol=0, ses_suresi=None, klasor=None, dil=None):
    s = surum()
    son = son_surum(zorla=kontrol == 2) if (kontrol or _GH["son"]) else None
    d = {"kurulu": bool(s), "surum": s, "son": son, "eski_var": os.path.isfile(ortam_py(ESKI)),
         "eski_surum": _json(SURUM_ESKI) if os.path.isfile(ortam_py(ESKI)) else None,
         "guncelleme_var": bool(s and son and son.get("sha") and son["sha"] != s.get("sha")),
         "is": dict(IS, log=IS["log"][-200:]), "isci_acik": ISCI.acik(),
         "ayar": ayarlar(), "modeller": (s or {}).get("modeller") or [], "diller": (s or {}).get("diller") or [],
         "gpu": (s or {}).get("gpu")}
    vs = vox_surum()
    vson = vox_son_surum(zorla=kontrol == 2) if (kontrol or _VOX_SON["son"]) else None
    d["vox"] = {"kurulu": bool(vs), "surum": vs, "son": vson, "eski_var": os.path.isfile(ortam_py(VOX_ESKI)),
                "eski_surum": _json(VOX_SURUM_ESKI) if os.path.isfile(ortam_py(VOX_ESKI)) else None,
                "guncelleme_var": bool(vs and vson and vson.get("surum") and vson["surum"] != vs.get("surum")),
                "isci_acik": VOX_ISCI.acik()}
    motor = d["ayar"]["motor"]
    d["motor"] = motor
    d["ahenk_duygular"] = AHENK_DUYGULAR
    d["motor_diller"] = {"chatterbox": d["diller"], "voxcpm": VOX_DILLER, "ahenk": VOX_DILLER}
    d["uretim_hazir"] = bool(s) if motor == "chatterbox" else bool(vs)
    d["uretim_diller"] = d["motor_diller"][motor]
    if ses_suresi:
        d["sesler"] = ses_listesi(ses_suresi)
        d["hazir_ornek"] = os.path.isfile(HAZIR_ORNEK)
        d["sablon_var"] = any(x["tur"] == "sablon" for x in d["sesler"])
    if dil:
        d["secili"], d["secim_kaynak"] = secili_ses(klasor, dil)
    return d


def _is_baslat(tur):
    if IS["calisiyor"]:
        raise ValueError("Chatterbox şu an başka bir iş yapıyor, bitmesini bekle.")
    _DUR["istek"] = False
    IS.update(calisiyor=True, tur=tur, asama="Başlıyor…", yuzde=0, log=[], hata=None, biten=0, toplam=0)


def durdur():
    _DUR["istek"] = True
    _sureci_oldur(_DUR.get("p"))


# ------------------------------------------------------------------ kurulum / güncelleme
def _dogrula(k):
    kod = ("import json,torch,chatterbox.mtl_tts as m;"
           "ms=sorted([x for x in getattr(m,'MULTILINGUAL_T3_MODELS',{}) if x[:1]=='v' and x[1:].isdigit()],key=lambda x:int(x[1:]));"
           "print('@@'+json.dumps({'torch':torch.__version__,'cuda':torch.cuda.is_available(),"
           "'mps':bool(getattr(torch.backends,'mps',None) and torch.backends.mps.is_available()),"
           "'gpu':torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,"
           "'modeller':ms,'diller':sorted(m.SUPPORTED_LANGUAGES)}))")
    p = subprocess.run([ortam_py(k), "-c", kod], cwd=TTS, env=_env(), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=600, creationflags=GIZLI)
    for s in p.stdout.splitlines():
        if s.startswith("@@"):
            return json.loads(s[2:])
    _log(p.stdout + p.stderr)
    return None


def kur_baslat():
    _is_baslat("kurulum")
    threading.Thread(target=_kurulum_isi, daemon=True).start()


def _kurulum_isi():
    guncelleme = kurulu()
    try:
        os.makedirs(TTS, exist_ok=True)
        uv = [sys.executable, "-m", "uv"]
        IS.update(asama="Kurulum aracı (uv) hazırlanıyor…", yuzde=2)
        if _calistir(uv + ["--version"]) != 0:
            if _calistir([sys.executable, "-m", "pip", "install", "--upgrade", "uv"]) != 0:
                raise RuntimeError("Kurulum aracı (uv) kurulamadı. İnternet bağlantını kontrol et.")
        else:
            _calistir([sys.executable, "-m", "pip", "install", "--upgrade", "--quiet", "uv"])

        IS.update(asama="Chatterbox'un en son sürümü bulunuyor…", yuzde=5)
        son = son_surum(zorla=True)
        if "sha" not in son:
            raise RuntimeError(son.get("hata", "Son sürüm bulunamadı"))
        perth = _gh(f"/repos/{PERTH}/commits/master")["sha"]
        _log(f"Chatterbox: {son['sha'][:7]} ({son['tarih'][:10]}) – {son['mesaj']}")

        IS.update(asama="Ayrı Python 3.11 ortamı hazırlanıyor…", yuzde=8)
        if not _sil(YENI):
            raise RuntimeError("Eski yarım kalmış kurulum klasörü (tts/env_new) silinemedi. Stüdyoyu kapatıp aç, tekrar dene.")
        if _calistir(uv + ["venv", "--python", "3.11", YENI]) != 0:
            raise RuntimeError("Python 3.11 ortamı oluşturulamadı.")

        ov = os.path.join(TTS, "override.txt")
        with open(ov, "w", encoding="utf-8") as f:   # Perth'i git kurulumu gerektirmeden zip olarak al
            f.write(f"resemble-perth @ https://github.com/{PERTH}/archive/{perth}.zip\n")
        paketler = [f"chatterbox-tts @ https://github.com/{REPO}/archive/{son['sha']}.zip", "setuptools<81"]
        bilgi = None
        for i, secenek in enumerate(TORCH_SECENEK):
            IS.update(asama=("Paketler indirilip kuruluyor" + ((" (ilk kurulumda ~1 GB, 5-15 dk)" if MAC else " (ilk kurulumda ~3 GB, 10-25 dk)") if not guncelleme else "")
                             + f" · PyTorch {secenek}…"), yuzde=15 + i * 5)
            arg = uv + ["pip", "install", "--python", ortam_py(YENI), "--override", ov, "--torch-backend", secenek] + paketler
            if i:
                arg += ["--reinstall-package", "torch", "--reinstall-package", "torchaudio"]
            if _calistir(arg) != 0:
                _log(f"! '{secenek}' ile kurulamadı, başka seçenek deneniyor.")
                continue
            IS.update(asama="Kurulum kontrol ediliyor (ekran kartı testi)…", yuzde=85)
            bilgi = _dogrula(YENI)
            if bilgi and MAC:
                if bilgi.get("mps"):
                    bilgi["gpu"] = "Apple GPU (MPS)"
                else:
                    bilgi["gpu"] = "İşlemci (yavaş)"
                    _log("UYARI: Apple GPU (MPS) kullanılamıyor, sesler işlemciyle (yavaş) üretilecek.")
                break
            if bilgi and bilgi.get("cuda"):
                break
            _log("! Ekran kartı (CUDA) görünmüyor, başka PyTorch derlemesi deneniyor.")
            bilgi = None
        if not bilgi and MAC and platform.machine() == "x86_64":
            raise RuntimeError("Intel işlemcili Mac'lerde Chatterbox'un ihtiyaç duyduğu PyTorch sürümü yok. "
                               "Seslendirmeyi Windows bilgisayarda yap; stüdyonun geri kalanı bu Mac'te çalışır.")
        if not bilgi:
            raise RuntimeError("Kurulum tamamlanamadı. Ayrıntı için Kayıtlar'a bak. Eski sürümün olduğu gibi duruyor."
                               if guncelleme else "Kurulum tamamlanamadı. Ayrıntı için Kayıtlar'a bak.")

        IS.update(asama="Yeni sürüm devreye alınıyor…", yuzde=95)
        with ISCI.kilit:
            ISCI.durdur()
            time.sleep(1)
            if os.path.isdir(ORTAM):
                if not _sil(ESKI):
                    raise RuntimeError("tts/env_old silinemedi. Stüdyoyu kapatıp açınca tekrar dene.")
                os.rename(ORTAM, ESKI)
                if os.path.isfile(SURUM):
                    shutil.copyfile(SURUM, SURUM_ESKI)
            os.rename(YENI, ORTAM)
        _json_yaz(SURUM, {"sha": son["sha"], "tarih": son["tarih"], "mesaj": son["mesaj"], "perth": perth,
                          "torch": bilgi["torch"], "gpu": bilgi["gpu"], "modeller": bilgi["modeller"],
                          "diller": bilgi["diller"], "kurulum": time.strftime("%Y-%m-%dT%H:%M:%S")})
        IS.update(asama=f"Chatterbox {'güncellendi' if guncelleme else 'kuruldu'} ✓ (sürüm {son['tarih'][:10]})", yuzde=100)
    except Durduruldu:
        IS.update(hata="Kurulum durduruldu. Mevcut sürüm (varsa) olduğu gibi duruyor.", asama="Durduruldu")
        _sil(YENI)
    except Exception as e:  # noqa: BLE001
        IS.update(hata=str(e), asama="Hata")
        _log(f"HATA: {e}")
    finally:
        IS["calisiyor"] = False


def geri_al():
    """Son güncellemeyi geri alır (env <-> env_old yer değiştirir; tekrar basınca yeniye döner)."""
    if IS["calisiyor"]:
        raise ValueError("Önce süren işin bitmesini bekle.")
    if not os.path.isfile(ortam_py(ESKI)):
        raise ValueError("Geri dönülecek önceki sürüm yok.")
    with ISCI.kilit:
        ISCI.durdur()
        time.sleep(1)
        gecici = os.path.join(TTS, "env_tmp")
        _sil(gecici)
        os.rename(ORTAM, gecici)
        os.rename(ESKI, ORTAM)
        os.rename(gecici, ESKI)
        a, b = _json(SURUM), _json(SURUM_ESKI)
        if b:
            _json_yaz(SURUM, b)
        if a:
            _json_yaz(SURUM_ESKI, a)
    return surum()


# ------------------------------------------------------------------ Whisper: kontrol ve kelime zamanları
import difflib
import re as _re


def _norm(w, dil):
    if dil == "tr":
        w = w.replace("İ", "i").replace("I", "ı")
    return _re.sub(r"[^\w]", "", w.lower())


def hizala(metin, duyulan, dil):
    """Senaryodaki kelimeleri Whisper'ın duyduğu kelimelerle eşleştirir.
    Döndürür: benzerlik (0-1), eksik (okunmayan kelimeler), fazla (senaryoda olmayan), kelimeler (senaryo kelimeleri + zamanlar)."""
    sw = [w for w in _re.sub(r"\s+", " ", metin or "").strip().split(" ") if w]
    sn = [_norm(w, dil) for w in sw]
    wn = [_norm(k["w"], dil) for k in duyulan]
    if not sw:
        return {"benzerlik": 1.0, "eksik": [], "fazla": [], "kelimeler": duyulan}
    eslesme = {}
    sm = difflib.SequenceMatcher(None, sn, wn, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                eslesme[i1 + k] = j1 + k
        elif op == "replace":    # ek farkları ("kalbi" / "kalbin") benzer sayılır
            for k in range(min(i2 - i1, j2 - j1)):
                if difflib.SequenceMatcher(None, sn[i1 + k], wn[j1 + k]).ratio() >= 0.75:
                    eslesme[i1 + k] = j1 + k
    sayilan = [i for i, w in enumerate(sn) if w and not _re.search(r"\d", w)]   # rakamlar ("%6") okunuşla farklı yazılır
    tutan = [i for i in sayilan if i in eslesme]
    benzerlik = len(tutan) / len(sayilan) if sayilan else 1.0
    kullanilan = set(eslesme.values())
    eksik = [sw[i] for i in sayilan if i not in eslesme]
    fazla = [duyulan[j]["w"] for j in range(len(duyulan)) if j not in kullanilan and len(wn[j]) >= 3]
    # zamanlar: eşleşen kelime Whisper'ın zamanını alır, eşleşmeyenler komşular arasında paylaştırılır
    if not eslesme:
        return {"benzerlik": round(benzerlik, 3), "eksik": eksik, "fazla": fazla, "kelimeler": duyulan}
    zaman = [None] * len(sw)
    for i, j in eslesme.items():
        zaman[i] = [duyulan[j]["bas"], duyulan[j]["son"]]
    toplam = duyulan[-1]["son"] if duyulan else 0
    i = 0
    while i < len(sw):
        if zaman[i] is not None:
            i += 1; continue
        j = i
        while j < len(sw) and zaman[j] is None:
            j += 1
        bas = zaman[i - 1][1] if i > 0 else max(0.0, (zaman[j][0] if j < len(sw) else toplam) - 0.3 * (j - i))
        son = zaman[j][0] if j < len(sw) else max(bas + 0.3 * (j - i), toplam)
        uz = [max(1, len(w)) for w in sw[i:j]]; ad = (son - bas) / sum(uz) if sum(uz) else 0
        t = bas
        for k, u in zip(range(i, j), uz):
            zaman[k] = [round(t, 3), round(t + u * ad, 3)]; t += u * ad
        i = j
    return {"benzerlik": round(benzerlik, 3), "eksik": eksik, "fazla": fazla,
            "kelimeler": [{"w": w, "bas": z[0], "son": z[1]} for w, z in zip(sw, zaman)]}


def kontrol_yolu(ses_yolu):
    return os.path.splitext(ses_yolu)[0] + ".kelimeler.json"


def uretim_yolu(klasor, dil):
    return os.path.join(klasor, "ses", dil, "uretim.json")


def uretim_oku(klasor, dil):
    """Chatterbox'ın hangi sesi hangi metinden ürettiği: {hedef: {"metin", "zaman"}}. Metin sonradan değişirse ses 'eskimiş' sayılır."""
    return _json(uretim_yolu(klasor, dil)) or {}


def kontrol_oku(ses_yolu):
    """Sesin güncel Whisper kontrol sonucu (ses dosyası sonradan değiştiyse None)."""
    k = _json(kontrol_yolu(ses_yolu))
    if not k or abs(k.get("ses_zaman", 0) - os.path.getmtime(ses_yolu)) > 1:
        return None
    return k


def _whisper(ses_yolu, dil, metin):
    """İşçi açıkken çağrılır: sesi yazıya döker, senaryoyla karşılaştırır, sonucu sesin yanına yazar."""
    if not ISCI.whisper:
        IS["asama"] = "Whisper yükleniyor… (ilk seferde ~1,6 GB iner)"
    c = ISCI.istek({"is": "yazi", "ses": ses_yolu, "dil": dil})
    if c.get("hata"):
        raise RuntimeError("Whisper: " + c["hata"])
    ISCI.whisper = True
    h = hizala(metin, c["kelimeler"], dil)
    sonuc = {"ses_zaman": os.path.getmtime(ses_yolu), "dil": dil, "duyulan": c["metin"], "senaryo": metin, **h}
    _json_yaz(kontrol_yolu(ses_yolu), sonuc)
    return sonuc


def kontrol_baslat(klasor, dil, isler):
    """isler: [(ses_yolu, metin, etiket)] — mevcut sesleri Whisper ile kontrol eder."""
    if not kurulu():
        raise ValueError("Whisper, Chatterbox'ın ortamını kullanır: önce Chatterbox'u kur.")
    if not isler:
        raise ValueError("Kontrol edilecek ses yok.")
    _is_baslat("kontrol")
    IS["toplam"] = len(isler)
    threading.Thread(target=_kontrol_isi, args=(dil, isler), daemon=True).start()


def _kontrol_isi(dil, isler):
    try:
        sorunlu = 0
        with ISCI.kilit:
            if not ISCI.acik():
                IS["asama"] = "Motor başlatılıyor…"
                ISCI.baslat()
            for i, (yol, metin, etiket) in enumerate(isler):
                if _DUR["istek"]:
                    raise Durduruldu()
                if ISCI.whisper:
                    IS["asama"] = f"{etiket} dinleniyor ({i + 1}/{len(isler)})…"
                s = _whisper(yol, dil, metin)
                if s["benzerlik"] < KONTROL_ESIK:
                    sorunlu += 1
                _log(f"{'✓' if s['benzerlik'] >= KONTROL_ESIK else '⚠'} {etiket}: %{round(100 * s['benzerlik'])}"
                     + (f" · eksik: {', '.join(s['eksik'][:8])}" if s["eksik"] else ""))
                IS.update(biten=i + 1, yuzde=round(100 * (i + 1) / len(isler)))
        IS["asama"] = "Kontrol bitti ✓ " + (f"{sorunlu} sahnede sorun var" if sorunlu else "hepsi senaryoyla uyuşuyor")
    except Durduruldu:
        IS.update(hata="Kontrol durduruldu.", asama="Durduruldu")
    except Exception as e:  # noqa: BLE001
        IS.update(hata=str(e), asama="Hata")
        _log(f"HATA: {e}")
    finally:
        IS["calisiyor"] = False


# ------------------------------------------------------------------ çeviri
def ceviri_baslat(isler, kaynak, kaydet, dil_ad):
    """isler: [(hedef, tur, anahtar, metin)]; kaydet(hedef, tur, anahtar, ceviri) her sonuçta çağrılır."""
    if not kurulu():
        raise ValueError("Çeviri, Chatterbox'ın ortamını kullanır: önce Chatterbox'u kur.")
    if not isler:
        raise ValueError("Çevrilecek yeni metin yok (hepsi zaten çevrilmiş ya da senaryoda yazılı).")
    _is_baslat("ceviri")
    IS["toplam"] = len(isler)
    threading.Thread(target=_ceviri_isi, args=(isler, kaynak, kaydet, dil_ad), daemon=True).start()


def _ceviri_isi(isler, kaynak, kaydet, dil_ad):
    try:
        model = ayarlar().get("ceviri_model") or None
        with ISCI.kilit:
            if not ISCI.acik():
                IS["asama"] = "Motor başlatılıyor…"
                ISCI.baslat()
            IS["asama"] = "Çeviri modeli yükleniyor… (ilk seferde ~8 GB iner)"
            try:
                for i, (hedef, tur, anahtar, metin) in enumerate(isler):
                    if _DUR["istek"]:
                        raise Durduruldu()
                    c = ISCI.istek({"is": "cevir", "metin": metin, "tur": tur, "model": model,
                                    "kaynak_ad": dil_ad.get(kaynak, kaynak), "hedef_ad": dil_ad.get(hedef, hedef)})
                    ISCI.model, ISCI.whisper = None, False      # çeviri için boşaltıldılar
                    if c.get("hata"):
                        raise RuntimeError("Çeviri: " + c["hata"])
                    kaydet(hedef, tur, anahtar, c["metin"])
                    _log(f"{hedef.upper()} {'sahne ' + anahtar if tur == 'anlatim' else 'yazı'}: {c['metin']}")
                    IS.update(biten=i + 1, yuzde=round(100 * (i + 1) / len(isler)),
                              asama=f"Çevriliyor ({i + 1}/{len(isler)})…")
            finally:
                if ISCI.acik():
                    ISCI.istek({"is": "cevir_bitti"})
        IS["asama"] = f"Çeviri bitti ✓ {len(isler)} metin. Gözden geçirip istersen düzelt."
    except Durduruldu:
        IS.update(hata="Çeviri durduruldu.", asama="Durduruldu")
    except Exception as e:  # noqa: BLE001
        IS.update(hata=str(e), asama="Hata")
        _log(f"HATA: {e}")
    finally:
        IS["calisiyor"] = False


# ------------------------------------------------------------------ ses üretimi
def uret_baslat(klasor, dil, isler):
    """isler: [(hedef, metin, etiket)] — hedef '01', '02'... ya da 'tam'."""
    ses_id, _ = secili_ses(klasor, dil)
    motor = ayarlar()["motor"]
    if motor == "chatterbox":
        if not kurulu():
            raise ValueError("Chatterbox kurulu değil.")
        diller = (surum() or {}).get("diller") or []
        if diller and dil not in diller:
            raise ValueError(f"Chatterbox '{dil}' dilini desteklemiyor.")
    else:
        if not vox_kurulu():
            raise ValueError("VoxCPM kurulu değil. Ses ayarları → Motor bölümünden tek tıkla kur ya da Chatterbox'a dön.")
        if dil not in VOX_DILLER:
            raise ValueError(f"VoxCPM '{dil}' dilini desteklemiyor.")
    if not isler:
        raise ValueError("Üretilecek metin yok (sesi olmayan ve metni olan sahne bulunamadı).")
    _is_baslat("uretim")
    IS["toplam"] = len(isler)
    threading.Thread(target=_uretim_isi, args=(klasor, dil, isler, ses_id, motor), daemon=True).start()


def sablon_baslat():
    """Hazır sesin örneğini üretir ve ondan kalın/ince şablon sesler türetir."""
    if not kurulu():
        raise ValueError("Chatterbox kurulu değil.")
    _is_baslat("sablon")
    IS["toplam"] = 1 + len(SABLONLAR)
    threading.Thread(target=_sablon_isi, daemon=True).start()


def _sablon_isi():
    try:
        os.makedirs(SESLER, exist_ok=True)
        with ISCI.kilit:
            if not ISCI.acik():
                IS["asama"] = "Seslendirme motoru başlatılıyor…"
                ISCI.baslat()
            ayar = dict(ayarlar(), duygu=0.5, cfg=0.5, sicaklik=0.7)
            IS["asama"] = "Hazır sesin örneği kaydediliyor…" if ISCI.model == ayar["model"] else "Model yükleniyor…"
            gecici = os.path.join(SESLER, "_hazir_yeni.wav")
            c = ISCI.istek({"is": "uret", "metin": SABLON_METNI, "dil": "en", "cikti": gecici, "ayar": ayar,
                            "referans": None, "referans_zaman": None})
            if c.get("hata"):
                raise RuntimeError(c["hata"])
            ISCI.model = ayar["model"]
            os.replace(gecici, HAZIR_ORNEK)
        IS.update(biten=1, yuzde=40)
        mevcut = {x.get("oran") for x in ses_listesi(lambda y: 0) if x["tur"] == "sablon"}
        for i, (ad, oran) in enumerate(SABLONLAR):
            IS["asama"] = f"Şablon hazırlanıyor: {ad}"
            if oran not in mevcut:
                ses_turet("hazir", oran, ad, tur="sablon")
            IS.update(biten=2 + i, yuzde=40 + round(60 * (i + 1) / len(SABLONLAR)))
        IS["asama"] = "Şablon sesler hazır ✓ Dinleyip beğendiklerine istediğin adı verebilirsin."
    except Exception as e:  # noqa: BLE001
        IS.update(hata=str(e), asama="Hata")
        _log(f"HATA: {e}")
    finally:
        IS["calisiyor"] = False


def _whisper_hazir():
    """Otomatik kontrol için Chatterbox ortamındaki işçiyi (Whisper) açar; Chatterbox kurulu değilse False."""
    if not kurulu():
        return False
    if not ISCI.acik():
        ISCI.baslat()
    return True


def _uretim_isi(klasor, dil, isler, ses_id, motor="chatterbox"):
    kilitler = []
    try:
        ayar = ayarlar()
        if motor == "ahenk" and dil != "tr":
            _log(f"Ahenk yalnızca Türkçe; {dil.upper()} için VoxCPM2 kullanılıyor.")
            motor = "voxcpm"
        vox = motor != "chatterbox"
        isci = VOX_ISCI if vox else ISCI
        model_anahtar = motor if vox else ayar["model"]
        ref = None if motor == "ahenk" else ses_ornegi(ses_id)
        sa = ses_ayari(ses_id)
        for k_ in ((VOX_ISCI.kilit, ISCI.kilit) if vox else (ISCI.kilit,)):
            k_.acquire(); kilitler.append(k_)
        if True:
            if vox and ISCI.acik() and ISCI.model:       # Chatterbox modeli GPU'yu boşuna doldurmasın
                ISCI.durdur()
            if not isci.acik():
                IS["asama"] = f"{'VoxCPM' if vox else 'Seslendirme motoru'} başlatılıyor…"
                isci.baslat()
            kontrol_var = ayar.get("otomatik_kontrol", True)
            if vox and kontrol_var and not kurulu():
                _log("Whisper kontrolü için Chatterbox kurulu olmalı; kontrol atlanıyor.")
                kontrol_var = False
            if motor == "ahenk":
                _log("Ses: Ahenk (kendi Türkçe kadın sesi"
                     + (f", duygu: {dict(AHENK_DUYGULAR).get(ayar.get('ahenk_duygu'), '')}" if ayar.get("ahenk_duygu") else "") + ")")
            else:
                _log(f"Ses: {next((x['ad'] for x in ses_listesi(lambda y: 0) if x['id'] == ses_id), ses_id)}"
                     + (f" · motor: VoxCPM2" if vox else ""))
                if vox and not ref and not ayar.get("tarif"):
                    _log("İpucu: hazır seste VoxCPM her sahnede farklı bir ses seçebilir. Ses ayarları → 'Ses tasarla' ile sabit bir ses oluştur.")
            k = os.path.join(klasor, "ses", dil)
            os.makedirs(k, exist_ok=True)
            for i, (hedef, metin, etiket) in enumerate(isler):
                if _DUR["istek"]:
                    raise Durduruldu()
                if isci.model != model_anahtar:
                    IS["asama"] = ("Model yükleniyor… (ilk seferde ~5 GB iner, birkaç dakika sürebilir)" if vox else
                                   "Model yükleniyor… (ilk seferde ~3 GB iner, birkaç dakika sürebilir)")
                else:
                    IS["asama"] = f"{etiket} seslendiriliyor ({i + 1}/{len(isler)})…"
                hedef_yol = os.path.join(k, hedef + ".wav")
                deneme, en_iyi = 0, None
                while True:
                    deneme += 1
                    gecici = os.path.join(k, f"_{hedef}_yeni{deneme}.wav")
                    c = isci.istek({"is": "uret", "metin": metin, "dil": dil, "cikti": gecici, "ayar": ayar, "duraklama": sa["duraklama"],
                                    "referans": ref, "referans_zaman": os.path.getmtime(ref) if ref else None,
                                    "motor": motor, "tarif": ayar.get("tarif") if not ref else None})
                    if c.get("hata"):
                        raise RuntimeError(c["hata"])
                    isci.model = model_anahtar
                    if abs(sa["hiz"] - 1) > 0.01:     # tonu bozmadan yavaşlat/hızlandır
                        yavas = gecici[:-4] + "_hiz.wav"
                        _ffmpeg(["-i", gecici, "-filter:a", f"atempo={sa['hiz']:.3f}", yavas])
                        os.replace(yavas, gecici)
                        c["sure"] = round(c["sure"] / sa["hiz"], 2)
                    sonuc = None
                    if kontrol_var:
                        try:
                            IS["asama"] = f"{etiket} Whisper ile kontrol ediliyor…" if ISCI.whisper else IS["asama"]
                            _whisper_hazir()
                            sonuc = _whisper(gecici, dil, metin)
                        except Exception as e:  # noqa: BLE001
                            _log(f"Whisper kontrolü yapılamadı: {e}")
                    puan = sonuc["benzerlik"] if sonuc else 1.0
                    if en_iyi is None or puan > en_iyi[0]:
                        if en_iyi:
                            _sil_dosya(en_iyi[1]); _sil_dosya(kontrol_yolu(en_iyi[1]))
                        en_iyi = (puan, gecici, c, sonuc)
                    else:
                        _sil_dosya(gecici); _sil_dosya(kontrol_yolu(gecici))
                    if puan >= KONTROL_ESIK or not ayar.get("otomatik_tekrar", True) or deneme >= 2:
                        break
                    _log(f"⚠ {etiket}: Whisper %{round(100 * puan)} duydu, eksik: {', '.join(sonuc['eksik'][:6])} → bir kez daha üretiliyor")
                    IS["asama"] = f"{etiket} yeniden üretiliyor (kelime atlanmış)…"
                puan, gecici, c, sonuc = en_iyi
                for uz in ANLATIM_UZ:
                    eski = os.path.join(k, hedef + uz)
                    if os.path.isfile(eski):
                        os.remove(eski)
                os.replace(gecici, hedef_yol)
                _sil_dosya(kontrol_yolu(gecici))
                if sonuc:   # kontrol sonucu son dosyanın zamanıyla
                    sonuc["ses_zaman"] = os.path.getmtime(hedef_yol)
                    _json_yaz(kontrol_yolu(hedef_yol), sonuc)
                else:
                    _sil_dosya(kontrol_yolu(hedef_yol))
                kayit = uretim_oku(klasor, dil)
                kayit[hedef] = {"metin": metin, "zaman": os.path.getmtime(hedef_yol)}
                _json_yaz(uretim_yolu(klasor, dil), kayit)
                _log(f"{'✓' if puan >= KONTROL_ESIK else '⚠'} {etiket}: {c['sure']:.1f} sn" + (f" · Whisper %{round(100 * puan)}" if sonuc else ""))
                IS["biten"] = i + 1
                IS["yuzde"] = round(100 * (i + 1) / len(isler))
        IS["asama"] = f"Bitti ✓ {len(isler)} ses üretildi" + (" (işlemciyle)" if isci.bilgi.get("cihaz") == "cpu" else "")
    except Durduruldu:
        IS.update(hata=f"Durduruldu ({IS['biten']}/{IS['toplam']} hazır).", asama="Durduruldu")
    except Exception as e:  # noqa: BLE001
        IS.update(hata=str(e), asama="Hata")
        _log(f"HATA: {e}")
    finally:
        for k_ in reversed(kilitler):
            k_.release()
        IS["calisiyor"] = False


# ------------------------------------------------------------------ VoxCPM2 / Ahenk (ikinci seslendirme motoru)
_VOX_SON = {"zaman": 0, "son": None}


def vox_kurulu():
    return os.path.isfile(ortam_py(VOX)) and os.path.isfile(VOX_SURUM)


def vox_surum():
    return _json(VOX_SURUM) if vox_kurulu() else None


def vox_son_surum(zorla=False):
    """PyPI'daki en son voxcpm sürümü."""
    if not zorla and _VOX_SON["son"] and time.time() - _VOX_SON["zaman"] < 1800:
        return _VOX_SON["son"]
    try:
        istek = urllib.request.Request("https://pypi.org/pypi/voxcpm/json", headers={"User-Agent": "animasyon-studyosu"})
        with urllib.request.urlopen(istek, timeout=15) as r:
            d = json.loads(r.read().decode("utf-8"))
        v = d["info"]["version"]
        dosyalar = d.get("releases", {}).get(v) or []
        _VOX_SON["son"] = {"surum": v, "tarih": (dosyalar[0].get("upload_time_iso_8601") if dosyalar else "") or ""}
        _VOX_SON["zaman"] = time.time()
    except Exception as e:  # noqa: BLE001
        if not _VOX_SON["son"]:
            return {"hata": f"PyPI'a ulaşılamadı ({e})"}
    return _VOX_SON["son"]


def _vox_dogrula(k):
    kod = ("import json,torch,importlib.metadata as md;import voxcpm;"
           "print('@@'+json.dumps({'torch':torch.__version__,'cuda':torch.cuda.is_available(),"
           "'mps':bool(getattr(torch.backends,'mps',None) and torch.backends.mps.is_available()),"
           "'gpu':torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,"
           "'surum':md.version('voxcpm')}))")
    p = subprocess.run([ortam_py(k), "-c", kod], cwd=TTS, env=_env(), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=600, creationflags=GIZLI)
    for s in p.stdout.splitlines():
        if s.startswith("@@"):
            return json.loads(s[2:])
    _log(p.stdout + p.stderr)
    return None


def vox_kur_baslat():
    _is_baslat("vox_kurulum")
    threading.Thread(target=_vox_kurulum_isi, daemon=True).start()


def _uv():
    uv = [sys.executable, "-m", "uv"]
    if _calistir(uv + ["--version"]) != 0:
        if _calistir([sys.executable, "-m", "pip", "install", "--upgrade", "uv"]) != 0:
            raise RuntimeError("Kurulum aracı (uv) kurulamadı. İnternet bağlantını kontrol et.")
    return uv


def _vox_kurulum_isi():
    guncelleme = vox_kurulu()
    try:
        os.makedirs(TTS, exist_ok=True)
        IS.update(asama="Kurulum aracı (uv) hazırlanıyor…", yuzde=2)
        uv = _uv()
        IS.update(asama="VoxCPM'in en son sürümü bulunuyor…", yuzde=5)
        son = vox_son_surum(zorla=True)
        if "surum" not in son:
            raise RuntimeError(son.get("hata", "Son sürüm bulunamadı"))
        _log(f"VoxCPM {son['surum']}")
        IS.update(asama="Ayrı Python 3.11 ortamı hazırlanıyor…", yuzde=8)
        if not _sil(VOX_YENI):
            raise RuntimeError("Yarım kalmış kurulum klasörü (tts/vox_new) silinemedi. Stüdyoyu kapatıp aç, tekrar dene.")
        if _calistir(uv + ["venv", "--python", "3.11", VOX_YENI]) != 0:
            raise RuntimeError("Python 3.11 ortamı oluşturulamadı.")
        ov = os.path.join(TTS, "vox_override.txt")
        with open(ov, "w", encoding="utf-8") as f:   # torchcodec gerekmiyor (ses librosa ile okunuyor), Windows'ta sorun çıkarıyor
            f.write('torchcodec ; sys_platform == "never"\n')
        paketler = [f"voxcpm=={son['surum']}"] + VOX_PAKETLER[1:]
        bilgi = None
        for i, secenek in enumerate(VOX_TORCH):
            IS.update(asama=("Paketler indirilip kuruluyor" + (" (ilk kurulumda ~3 GB, 10-25 dk)" if not guncelleme else "")
                             + f" · PyTorch {secenek}…"), yuzde=15 + i * 5)
            arg = uv + ["pip", "install", "--python", ortam_py(VOX_YENI), "--override", ov, "--torch-backend", secenek] + paketler
            if i:
                arg += ["--reinstall-package", "torch", "--reinstall-package", "torchaudio"]
            if _calistir(arg) != 0:
                _log(f"! '{secenek}' ile kurulamadı, başka seçenek deneniyor.")
                continue
            IS.update(asama="Kurulum kontrol ediliyor (ekran kartı testi)…", yuzde=80)
            bilgi = _vox_dogrula(VOX_YENI)
            if bilgi and MAC:
                bilgi["gpu"] = "Apple GPU (MPS)" if bilgi.get("mps") else "İşlemci (yavaş)"
                break
            if bilgi and bilgi.get("cuda"):
                break
            _log("! Ekran kartı (CUDA) görünmüyor, başka PyTorch derlemesi deneniyor.")
            bilgi = None
        if not bilgi:
            raise RuntimeError("Kurulum tamamlanamadı. Ayrıntı için Kayıtlar'a bak."
                               + (" Eski sürümün olduğu gibi duruyor." if guncelleme else ""))
        IS.update(asama="Türkçe okunuş yardımcısı (trnorm) kuruluyor…", yuzde=88)
        if _calistir(uv + ["pip", "install", "--python", ortam_py(VOX_YENI), "--no-deps", TRNORM]) != 0:
            _log("! trnorm kurulamadı; sayılar ve saatler olduğu gibi okunacak (çeviri zaten yazıyla yazıyor).")

        IS.update(asama="Yeni sürüm devreye alınıyor…", yuzde=95)
        with VOX_ISCI.kilit:
            VOX_ISCI.durdur()
            time.sleep(1)
            if os.path.isdir(VOX):
                if not _sil(VOX_ESKI):
                    raise RuntimeError("tts/vox_old silinemedi. Stüdyoyu kapatıp açınca tekrar dene.")
                os.rename(VOX, VOX_ESKI)
                if os.path.isfile(VOX_SURUM):
                    shutil.copyfile(VOX_SURUM, VOX_SURUM_ESKI)
            os.rename(VOX_YENI, VOX)
        _json_yaz(VOX_SURUM, {"surum": bilgi.get("surum") or son["surum"], "tarih": son.get("tarih", ""),
                              "torch": bilgi["torch"], "gpu": bilgi["gpu"], "kurulum": time.strftime("%Y-%m-%dT%H:%M:%S")})
        IS.update(asama=f"VoxCPM {'güncellendi' if guncelleme else 'kuruldu'} ✓ (sürüm {son['surum']}). "
                        "Model (~5 GB) ilk seslendirmede iner.", yuzde=100)
    except Durduruldu:
        IS.update(hata="Kurulum durduruldu. Mevcut sürüm (varsa) olduğu gibi duruyor.", asama="Durduruldu")
        _sil(VOX_YENI)
    except Exception as e:  # noqa: BLE001
        IS.update(hata=str(e), asama="Hata")
        _log(f"HATA: {e}")
    finally:
        IS["calisiyor"] = False


def vox_geri_al():
    if IS["calisiyor"]:
        raise ValueError("Önce süren işin bitmesini bekle.")
    if not os.path.isfile(ortam_py(VOX_ESKI)):
        raise ValueError("Geri dönülecek önceki sürüm yok.")
    with VOX_ISCI.kilit:
        VOX_ISCI.durdur()
        time.sleep(1)
        gecici = os.path.join(TTS, "vox_tmp")
        _sil(gecici)
        os.rename(VOX, gecici)
        os.rename(VOX_ESKI, VOX)
        os.rename(gecici, VOX_ESKI)
        a, b = _json(VOX_SURUM), _json(VOX_SURUM_ESKI)
        if b:
            _json_yaz(VOX_SURUM, b)
        if a:
            _json_yaz(VOX_SURUM_ESKI, a)
    return vox_surum()


# ------------------------------------------------------------------ ses tasarımı (VoxCPM2: tarif → kütüphanede sabit ses)
TASARIM_METNI = {
    "tr": "Merhaba, ben anlatıcınız. Bugün sizi kısa ama ilginç bir yolculuğa çıkarıyorum. Hazırsanız başlayalım.",
    "en": "Hello, I'm your narrator. Today I'm taking you on a short but fascinating journey. If you're ready, let's begin.",
    "pl": "Cześć, jestem waszym narratorem. Dzisiaj zabieram was w krótką, ale fascynującą podróż. Zaczynajmy.",
}


def tasarla_baslat(tarif, dil, ad):
    tarif = " ".join(str(tarif or "").split()).strip("() ")[:300]
    if not tarif:
        raise ValueError("Sesi tarif et (örn: sıcak, sakin, orta yaşlı kadın anlatıcı, hafif gülümseyen).")
    if not vox_kurulu():
        raise ValueError("Ses tasarımı VoxCPM2 ile yapılır: önce VoxCPM'i kur.")
    _is_baslat("tasarim")
    IS.pop("yeni_ses", None)
    IS["toplam"] = 1
    threading.Thread(target=_tasarim_isi, args=(tarif, dil if dil in VOX_DILLER else "en", (ad or "").strip() or tarif[:40]),
                     daemon=True).start()


def _tasarim_isi(tarif, dil, ad):
    try:
        os.makedirs(SESLER, exist_ok=True)
        with VOX_ISCI.kilit:
            if ISCI.acik() and ISCI.model:
                with ISCI.kilit:
                    ISCI.durdur()
            if not VOX_ISCI.acik():
                IS["asama"] = "VoxCPM başlatılıyor…"
                VOX_ISCI.baslat()
            IS["asama"] = "Ses tasarlanıyor…" if VOX_ISCI.model == "voxcpm" else "Model yükleniyor… (ilk seferde ~5 GB iner)"
            gecici = os.path.join(SESLER, "_tasarim.wav")
            c = VOX_ISCI.istek({"is": "uret", "motor": "voxcpm", "metin": TASARIM_METNI.get(dil, TASARIM_METNI["en"]),
                                "dil": dil, "cikti": gecici, "ayar": dict(ayarlar(), tohum=0), "duraklama": 0.35,
                                "referans": None, "tarif": tarif})
            if c.get("hata"):
                raise RuntimeError(c["hata"])
            VOX_ISCI.model = "voxcpm"
        sid = _yeni_id(ad)
        k = os.path.join(SESLER, sid)
        os.makedirs(k)
        try:
            _ffmpeg(["-i", gecici, "-ac", "1", "-ar", "24000", "-af", "loudnorm=I=-18:TP=-2:LRA=11", "-ar", "24000",
                     os.path.join(k, "ornek.wav")])
        except ValueError:
            shutil.rmtree(k, ignore_errors=True)
            raise
        finally:
            _sil_dosya(gecici)
        olcum = konusma_temposu(os.path.join(k, "ornek.wav"))
        _json_yaz(os.path.join(k, "bilgi.json"), {"ad": ad[:60], "tur": "tasarim", "tarif": tarif, "dil": dil, "olcum": olcum,
                                                  "hiz": 1.0, "duraklama": 0.3})
        IS.update(biten=1, yuzde=100, asama=f"Ses tasarlandı ✓ \"{ad[:60]}\" kütüphanede. Dinle; beğenmezsen tarifi değiştirip tekrar dene.")
        IS["yeni_ses"] = sid
    except Exception as e:  # noqa: BLE001
        IS.update(hata=str(e), asama="Hata")
        _log(f"HATA: {e}")
    finally:
        IS["calisiyor"] = False


# ------------------------------------------------------------------ konudan video: senaryo taslağı (yerel dil modeli)
def senaryo_baslat(konu, sure, dil, cagri="", notlar=""):
    """Konu cümlesinden storyboard taslağı çıkarır. Sonuç IS["taslak"] içine yazılır."""
    if not kurulu():
        raise ValueError("Taslağı yazan dil modeli Chatterbox'ın ortamında çalışır: önce Seslendirme → Chatterbox'u kur.")
    konu = " ".join(str(konu or "").split())
    if len(konu) < 3:
        raise ValueError("Videonun konusunu bir cümleyle yaz (örn: Bal neden hiç bozulmaz?).")
    _is_baslat("senaryo")
    IS.pop("taslak", None)
    IS["toplam"] = 1
    threading.Thread(target=_senaryo_isi, args=(konu, sure, dil, cagri, notlar), daemon=True).start()


def _senaryo_isi(konu, sure, dil, cagri, notlar):
    import writer
    try:
        sistem, mesaj = writer.istem(konu, sure, dil, cagri, notlar)
        model = ayarlar().get("ceviri_model") or None
        with ISCI.kilit:
            if not ISCI.acik():
                IS["asama"] = "Motor başlatılıyor…"
                ISCI.baslat()
            IS.update(asama="Dil modeli yükleniyor… (ilk seferde ~8 GB iner)", yuzde=10)
            try:
                hata = None
                for deneme in range(2):
                    if _DUR["istek"]:
                        raise Durduruldu()
                    IS.update(asama="Storyboard yazılıyor…" if not deneme else "Cevap düzgün değildi, bir kez daha yazılıyor…",
                              yuzde=30 + 30 * deneme)
                    c = ISCI.istek({"is": "sohbet", "sistem": sistem, "mesaj": mesaj, "model": model,
                                    "sicaklik": 0.6 if not deneme else 0.3})
                    ISCI.model, ISCI.whisper = None, False
                    if c.get("hata"):
                        raise RuntimeError("Dil modeli: " + c["hata"])
                    try:
                        taslak = writer.cozumle(c["metin"], float(sure or 40))
                        break
                    except (ValueError, KeyError, TypeError) as e:
                        hata = e
                        _log(f"Cevap okunamadı ({e}):\n{c['metin'][:1500]}")
                else:
                    raise RuntimeError(f"Dil modeli geçerli bir taslak yazamadı ({hata}). Tekrar dene ya da konuyu biraz açarak yaz.")
            finally:
                if ISCI.acik():
                    ISCI.istek({"is": "cevir_bitti"})
        IS["taslak"] = taslak
        IS.update(biten=1, yuzde=100,
                  asama=f"Taslak hazır ✓ {len(taslak['sahneler'])} sahne. Okuyup düzelt, sonra Projeyi oluştur'a bas.")
    except Durduruldu:
        IS.update(hata="Taslak yazımı durduruldu.", asama="Durduruldu")
    except Exception as e:  # noqa: BLE001
        IS.update(hata=str(e), asama="Hata")
        _log(f"HATA: {e}")
    finally:
        IS["calisiyor"] = False
