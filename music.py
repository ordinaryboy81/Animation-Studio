"""
Arka plan müziği üretici: ACE-Step 1.5 (MIT lisanslı, ticari kullanıma uygun) bilgisayarında çalışır.
Stüdyo (studio.py) bunu kullanır; elle çalıştırmana gerek yok.

Yapı (stüdyo klasörünün içinde, 'music_engine/' altında):
  music_engine/ace/        ACE-Step'in kaynak kodu + kendi Python ortamı (.venv) + modelleri (checkpoints/)
  music_engine/ace_old/    bir önceki sürüm (güncelleme kötü giderse geri dönülür)
  music_engine/surum.json  kurulu sürüm bilgisi

Üretilen müzikler projenin 'muzik/' klasörüne yazılır ve "Arka müzik" listesinde kendiliğinden görünür.
"""
import io
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import zipfile

KOK = os.path.dirname(os.path.abspath(__file__))
MK = os.path.join(KOK, "music_engine")
_ESKI_MK = os.path.join(KOK, "muzik_motoru")        # ilk deneme sürümündeki klasör adı: varsa yeni yerine taşı
if os.path.isdir(_ESKI_MK) and not os.path.exists(MK):
    try:
        os.rename(_ESKI_MK, MK)
    except OSError:
        pass
ACE = os.path.join(MK, "ace")
ACE_YENI = os.path.join(MK, "ace_new")
ACE_ESKI = os.path.join(MK, "ace_old")
SURUM = os.path.join(MK, "surum.json")
SURUM_ESKI = os.path.join(MK, "surum_old.json")
REPO = "ace-step/ACE-Step-1.5"
DAL = "main"
PORT = 8019
GIZLI = 0x08000000 if os.name == "nt" else 0
BOSTA_KAPAT_SN = 600
TABAN = f"http://127.0.0.1:{PORT}"

# Hazır tarifler: kanalın anlatımlı videoları için sakin, sözsüz altlıklar
TARIFLER = [
    ["Merak", "curious ambient documentary underscore, soft analog synth pads, gentle plucked arpeggios, light glockenspiel, warm, 90 bpm, instrumental"],
    ["Uzay", "cinematic space ambient, slow evolving pads, shimmering textures, deep soft bass, awe and wonder, 70 bpm, instrumental"],
    ["Sıcak / duygusal", "warm emotional piano and soft strings, intimate, hopeful, gentle, 80 bpm, instrumental"],
    ["Neşeli", "playful upbeat explainer music, marimba, pizzicato strings, light percussion, bright, 110 bpm, instrumental"],
    ["Gerilim", "subtle suspense underscore, low pulsing synth, ticking percussion, mysterious, 95 bpm, instrumental"],
    ["Lo-fi", "lofi chill beat, dusty drums, mellow electric piano, vinyl crackle, relaxed, 80 bpm, instrumental"],
]

MIS = {"calisiyor": False, "tur": None, "asama": "", "yuzde": 0, "log": [], "hata": None, "dosyalar": []}
_DUR = {"istek": False, "p": None}
SUNUCU = {"p": None, "son": 0.0, "kilit": threading.Lock()}


class Durduruldu(Exception):
    pass


def _log(metin):
    for s in str(metin).replace("\r", "\n").split("\n"):
        s = s.rstrip()
        if s:
            MIS["log"].append(s)
    if len(MIS["log"]) > 400:
        del MIS["log"][:-300]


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


def _env():
    return dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1", UV_NO_PROGRESS="1",
                HF_HUB_DISABLE_SYMLINKS_WARNING="1", PYTORCH_ENABLE_MPS_FALLBACK="1",
                ACESTEP_API_PORT=str(PORT), ACESTEP_API_HOST="127.0.0.1")


def _calisma_env():
    """Sunucu için ortam: kaynak kodu (ve içindeki nano-vllm) yolun başında, klasör taşınmış olsa bile çalışır."""
    yollar = [ACE, os.path.join(ACE, "acestep", "third_parts", "nano-vllm")]
    e = _env()
    e["PYTHONPATH"] = os.pathsep.join(yollar + ([e["PYTHONPATH"]] if e.get("PYTHONPATH") else []))
    e["VIRTUAL_ENV"] = os.path.join(ACE, ".venv")
    return e


def _venv_py(k):
    return os.path.join(k, ".venv", "Scripts", "python.exe") if os.name == "nt" else os.path.join(k, ".venv", "bin", "python")


def kurulu():
    return os.path.isfile(_venv_py(ACE)) and os.path.isfile(SURUM)


def surum():
    return _json(SURUM) if kurulu() else None


def _sil(yol):
    if os.path.isdir(yol):
        shutil.rmtree(yol, ignore_errors=True)
    return not os.path.exists(yol)


def _sureci_oldur(p):
    if not p or p.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], creationflags=GIZLI, capture_output=True)
    else:
        p.kill()


def _akit(p):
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


def _calistir(arglar, cwd=KOK):
    _log("$ " + " ".join(os.path.basename(a) if i == 0 else a for i, a in enumerate(arglar)))
    p = subprocess.Popen(arglar, cwd=cwd, env=_env(), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, creationflags=GIZLI)
    _DUR["p"] = p
    _akit(p)
    kod = p.wait()
    _DUR["p"] = None
    if _DUR["istek"]:
        raise Durduruldu()
    return kod


# ------------------------------------------------------------------ GitHub
_GH = {"zaman": 0, "son": None}


def _indir(url, zaman_asimi=30):
    istek = urllib.request.Request(url, headers={"User-Agent": "animasyon-studyosu", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(istek, timeout=zaman_asimi) as r:
        return r.read()


def son_surum(zorla=False):
    if not zorla and _GH["son"] and time.time() - _GH["zaman"] < 1800:
        return _GH["son"]
    try:
        c = json.loads(_indir(f"https://api.github.com/repos/{REPO}/commits/{DAL}", 15).decode("utf-8"))
        _GH["son"] = {"sha": c["sha"], "tarih": c["commit"]["committer"]["date"],
                      "mesaj": c["commit"]["message"].strip().splitlines()[0]}
        _GH["zaman"] = time.time()
    except Exception as e:  # noqa: BLE001
        if not _GH["son"]:
            return {"hata": f"GitHub'a ulaşılamadı ({e})"}
    return _GH["son"]


def durum(kontrol=0):
    s = surum()
    son = son_surum(zorla=kontrol == 2) if (kontrol or _GH["son"]) else None
    return {"kurulu": bool(s), "surum": s, "son": son, "eski_var": os.path.isfile(_venv_py(ACE_ESKI)),
            "eski_surum": _json(SURUM_ESKI) if os.path.isfile(_venv_py(ACE_ESKI)) else None,
            "guncelleme_var": bool(s and son and son.get("sha") and son["sha"] != s.get("sha")),
            "is": dict(MIS, log=MIS["log"][-200:]), "sunucu_acik": sunucu_acik(), "tarifler": TARIFLER}


def _is_baslat(tur):
    if MIS["calisiyor"]:
        raise ValueError("Müzik üretici şu an başka bir iş yapıyor, bitmesini bekle.")
    _DUR["istek"] = False
    MIS.update(calisiyor=True, tur=tur, asama="Başlıyor…", yuzde=0, log=[], hata=None, dosyalar=[])


def durdur():
    _DUR["istek"] = True
    _sureci_oldur(_DUR.get("p"))


# ------------------------------------------------------------------ kurulum / güncelleme
def kur_baslat():
    _is_baslat("kurulum")
    threading.Thread(target=_kurulum_isi, daemon=True).start()


def _kurulum_isi():
    guncelleme = kurulu()
    try:
        os.makedirs(MK, exist_ok=True)
        uv = [sys.executable, "-m", "uv"]
        MIS.update(asama="Kurulum aracı (uv) hazırlanıyor…", yuzde=2)
        if _calistir(uv + ["--version"]) != 0 and _calistir([sys.executable, "-m", "pip", "install", "--upgrade", "uv"]) != 0:
            raise RuntimeError("Kurulum aracı (uv) kurulamadı. İnternet bağlantını kontrol et.")
        MIS.update(asama="ACE-Step'in en son sürümü bulunuyor…", yuzde=5)
        son = son_surum(zorla=True)
        if "sha" not in son:
            raise RuntimeError(son.get("hata", "Son sürüm bulunamadı"))
        _log(f"ACE-Step 1.5: {son['sha'][:7]} ({son['tarih'][:10]}) – {son['mesaj']}")
        if not _sil(ACE_YENI):
            raise RuntimeError("Yarım kalmış kurulum klasörü (music_engine/ace_new) silinemedi. Stüdyoyu kapatıp aç, tekrar dene.")
        MIS.update(asama="Kaynak kod indiriliyor…", yuzde=8)
        veri = _indir(f"https://github.com/{REPO}/archive/{son['sha']}.zip", 300)
        if _DUR["istek"]:
            raise Durduruldu()
        with zipfile.ZipFile(io.BytesIO(veri)) as z:
            ust = z.namelist()[0].split("/")[0]
            gecici = os.path.join(MK, "_acilan")
            _sil(gecici)
            z.extractall(gecici)
        os.rename(os.path.join(gecici, ust), ACE_YENI)
        _sil(gecici)
        MIS.update(asama="Paketler indirilip kuruluyor" + ("" if guncelleme else " (ilk kurulumda ~4 GB, 10-25 dk)") + "…", yuzde=15)
        if _calistir(uv + ["sync"], cwd=ACE_YENI) != 0:
            raise RuntimeError("Paketler kurulamadı. Ayrıntı için Kayıtlar'a bak."
                               + (" Eski sürümün olduğu gibi duruyor." if guncelleme else ""))
        MIS.update(asama="Kurulum kontrol ediliyor…", yuzde=85)
        kod = ("import json,torch;print('@@'+json.dumps({'torch':torch.__version__,'cuda':torch.cuda.is_available(),"
               "'mps':bool(getattr(torch.backends,'mps',None) and torch.backends.mps.is_available()),"
               "'gpu':torch.cuda.get_device_name(0) if torch.cuda.is_available() else None}))")
        p = subprocess.run([_venv_py(ACE_YENI), "-c", kod], cwd=ACE_YENI, env=_env(), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=600, creationflags=GIZLI)
        bilgi = next((json.loads(s[2:]) for s in p.stdout.splitlines() if s.startswith("@@")), None)
        if not bilgi:
            _log(p.stdout + p.stderr)
            raise RuntimeError("Kurulum doğrulanamadı. Ayrıntı için Kayıtlar'a bak.")
        gpu = bilgi.get("gpu") or ("Apple GPU (MPS)" if bilgi.get("mps") else "İşlemci (yavaş)")
        if not bilgi.get("cuda") and not bilgi.get("mps"):
            _log("UYARI: Ekran kartı kullanılamıyor, müzik işlemciyle (çok yavaş) üretilecek.")

        MIS.update(asama="Yeni sürüm devreye alınıyor…", yuzde=95)
        sunucu_durdur()
        time.sleep(1)
        if os.path.isdir(ACE):
            eski_model = os.path.join(ACE, "checkpoints")      # inmiş modelleri yeni sürüme taşı (tekrar inmesin)
            if os.path.isdir(eski_model) and not os.path.exists(os.path.join(ACE_YENI, "checkpoints")):
                shutil.move(eski_model, os.path.join(ACE_YENI, "checkpoints"))
            if not _sil(ACE_ESKI):
                raise RuntimeError("music_engine/ace_old silinemedi. Stüdyoyu kapatıp açınca tekrar dene.")
            os.rename(ACE, ACE_ESKI)
            if os.path.isfile(SURUM):
                shutil.copyfile(SURUM, SURUM_ESKI)
        os.rename(ACE_YENI, ACE)
        MIS.update(asama="Son ayarlar yapılıyor…", yuzde=97)    # klasör adı değişti: proje bağlantılarını yeni yere göre yenile
        if _calistir(uv + ["sync", "--reinstall-package", "ace-step"], cwd=ACE) != 0:
            _log("! Bağlantılar yenilenemedi; stüdyo yine de doğrudan kaynak klasöründen çalıştırır.")
        _json_yaz(SURUM, {"sha": son["sha"], "tarih": son["tarih"], "mesaj": son["mesaj"], "torch": bilgi["torch"],
                          "gpu": gpu, "kurulum": time.strftime("%Y-%m-%dT%H:%M:%S")})
        MIS.update(asama=f"Müzik üretici {'güncellendi' if guncelleme else 'kuruldu'} ✓ Modeller (~5 GB) ilk üretimde iner.", yuzde=100)
    except Durduruldu:
        MIS.update(hata="Kurulum durduruldu. Mevcut sürüm (varsa) olduğu gibi duruyor.", asama="Durduruldu")
        _sil(ACE_YENI)
    except Exception as e:  # noqa: BLE001
        MIS.update(hata=str(e), asama="Hata")
        _log(f"HATA: {e}")
    finally:
        MIS["calisiyor"] = False


def geri_al():
    if MIS["calisiyor"]:
        raise ValueError("Önce süren işin bitmesini bekle.")
    if not os.path.isfile(_venv_py(ACE_ESKI)):
        raise ValueError("Geri dönülecek önceki sürüm yok.")
    sunucu_durdur()
    time.sleep(1)
    model = os.path.join(ACE, "checkpoints")
    if os.path.isdir(model) and not os.path.exists(os.path.join(ACE_ESKI, "checkpoints")):
        shutil.move(model, os.path.join(ACE_ESKI, "checkpoints"))
    gecici = os.path.join(MK, "ace_tmp")
    _sil(gecici)
    os.rename(ACE, gecici)
    os.rename(ACE_ESKI, ACE)
    os.rename(gecici, ACE_ESKI)
    a, b = _json(SURUM), _json(SURUM_ESKI)
    if b:
        _json_yaz(SURUM, b)
    if a:
        _json_yaz(SURUM_ESKI, a)
    return surum()


# ------------------------------------------------------------------ yerel sunucu (acestep-api)
def sunucu_acik():
    p = SUNUCU["p"]
    return bool(p and p.poll() is None)


def _istek(yol, veri=None, zaman_asimi=30):
    govde = json.dumps(veri).encode("utf-8") if veri is not None else None
    r = urllib.request.Request(TABAN + yol, data=govde, headers={"Content-Type": "application/json"} if govde else {})
    with urllib.request.urlopen(r, timeout=zaman_asimi) as c:
        return c.read()


def _saglikli():
    try:
        d = json.loads(_istek("/health", zaman_asimi=5).decode("utf-8"))
        return (d.get("data") or {}).get("status") == "ok" or d.get("status") == "ok"
    except Exception:  # noqa: BLE001
        return False


def sunucu_baslat():
    if sunucu_acik() and _saglikli():
        return
    if not sunucu_acik():
        if _saglikli():      # başka bir yerden açık kalmış sunucu
            return
        # "uv run acestep-api" kullanılmaz: Windows'ta betik başlatıcısı (.exe) kurulduğu klasörün yolunu içinde
        # taşır, klasör yeniden adlandırılınca "uv trampoline failed to canonicalize script path" hatası verir.
        # Ortamın kendi Python'u ile modülü doğrudan çalıştırıyoruz; kaynak klasörü de yola ekleniyor.
        kom = [_venv_py(ACE), "-c", "import sys; from acestep.api_server import main; sys.exit(main())"]
        _log("$ acestep-api")
        p = subprocess.Popen(kom, cwd=ACE, env=_calisma_env(), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, creationflags=GIZLI)
        SUNUCU["p"] = p
        threading.Thread(target=_akit, args=(p,), daemon=True).start()
    bitis = time.time() + 45 * 60       # ilk açılışta modeller iner
    while time.time() < bitis:
        if _DUR["istek"]:
            raise Durduruldu()
        if not sunucu_acik():
            raise RuntimeError("Müzik üretici açılamadı. Ayrıntı için Kayıtlar'a bak.")
        if _saglikli():
            SUNUCU["son"] = time.time()
            return
        time.sleep(3)
    raise RuntimeError("Müzik üretici çok uzun süre açılmadı.")


def sunucu_durdur():
    p, SUNUCU["p"] = SUNUCU["p"], None
    _sureci_oldur(p)


def _bosta_bekci():
    while True:
        time.sleep(60)
        if sunucu_acik() and not MIS["calisiyor"] and time.time() - SUNUCU["son"] > BOSTA_KAPAT_SN:
            sunucu_durdur()


def arkaplan_baslat():
    threading.Thread(target=_bosta_bekci, daemon=True).start()


# ------------------------------------------------------------------ üretim
def _dosya_adi(tarif):
    tablo = str.maketrans("çğıöşüÇĞİÖŞÜ ", "cgiosuCGIOSU-")
    taban = "".join(c for c in tarif.translate(tablo).lower() if c.isalnum() or c == "-")
    taban = re.sub(r"-+", "-", taban)[:28].strip("-") or "muzik"
    return "uretilen-" + taban


def uret_baslat(klasor, tarif, sure, adet=1, sozler="", adim=8, dil="en"):
    if not kurulu():
        raise ValueError("Müzik üretici kurulu değil.")
    tarif = " ".join(str(tarif or "").split())[:500]
    if not tarif:
        raise ValueError("Nasıl bir müzik istediğini yaz ya da hazır tariflerden birini seç.")
    sure = int(max(10, min(600, float(sure or 60))))
    adet = int(max(1, min(4, int(adet or 1))))
    _is_baslat("uretim")
    threading.Thread(target=_uretim_isi, args=(klasor, tarif, sure, adet, (sozler or "").strip(), int(adim or 8),
                                               re.sub(r"[^a-z]", "", str(dil or "en"))[:3] or "en"),
                     daemon=True).start()


def _sonuc_dosyalari(cevap):
    """query_result cevabından üretilen dosya yollarını çıkarır (sürümler arası küçük farklara dayanıklı)."""
    veri = cevap.get("data", cevap)
    girdiler = veri if isinstance(veri, list) else (veri.get("list") or veri.get("results") or [veri])
    for g in girdiler:
        durum_ = g.get("status")
        sonuc = g.get("result")
        if isinstance(sonuc, str) and sonuc.strip():
            try:
                sonuc = json.loads(sonuc)
            except ValueError:
                sonuc = None
        return durum_, ([x.get("file") or x.get("path") or x.get("url") for x in sonuc if isinstance(x, dict)]
                        if isinstance(sonuc, list) else []), g
    return None, [], {}


def _uretim_isi(klasor, tarif, sure, adet, sozler, adim, dil="en"):
    try:
        MIS["asama"] = "Müzik üretici açılıyor… (ilk seferde modeller iner, 5-20 dk)"
        sunucu_baslat()
        MIS.update(asama=f"{adet} müzik üretiliyor ({sure} sn)…", yuzde=10)
        _log(f"Tarif: {tarif}")
        istek = {"prompt": tarif, "lyrics": sozler or "[Instrumental]", "audio_duration": sure, "batch_size": adet,
                 "audio_format": "wav", "inference_steps": max(1, min(20, adim)), "thinking": False}
        if sozler:
            istek["vocal_language"] = dil
        c = json.loads(_istek("/release_task", istek, 60).decode("utf-8"))
        tid = (c.get("data") or {}).get("task_id") or c.get("task_id")
        if not tid:
            raise RuntimeError("Müzik üretici görevi kabul etmedi: " + json.dumps(c, ensure_ascii=False)[:300])
        bas = time.time()
        while True:
            if _DUR["istek"]:
                raise Durduruldu()
            time.sleep(2)
            SUNUCU["son"] = time.time()
            d = json.loads(_istek("/query_result", {"task_id_list": [tid]}, 30).decode("utf-8"))
            st, dosyalar, g = _sonuc_dosyalari(d)
            if st == 1:
                break
            if st == 2:
                raise RuntimeError("Müzik üretilemedi: " + str(g.get("error") or g.get("message") or "bilinmeyen hata"))
            gecen = time.time() - bas
            MIS["yuzde"] = min(90, 10 + int(gecen / max(20, sure * 0.6) * 80))
            if gecen > 3600:
                raise RuntimeError("Müzik üretimi çok uzun sürdü.")
        hedef_k = os.path.join(klasor, "muzik")
        os.makedirs(hedef_k, exist_ok=True)
        taban = _dosya_adi(tarif)
        yazilan = []
        for yol in dosyalar:
            if not yol:
                continue
            url = yol if yol.startswith("/") else "/v1/audio?path=" + urllib.parse.quote(yol, safe="")
            if yol.startswith("http"):
                url = re.sub(r"^https?://[^/]+", "", yol)
            veri = _istek(url, zaman_asimi=120)
            ic = urllib.parse.parse_qs(urllib.parse.urlparse(url).query).get("path", [url.split("?")[0]])[0]
            uz = os.path.splitext(ic)[1].lower()
            uz = uz if uz in (".wav", ".mp3", ".flac", ".ogg") else ".wav"
            i = 1
            while os.path.exists(os.path.join(hedef_k, f"{taban}-{i}{uz}")):
                i += 1
            ad = f"{taban}-{i}{uz}"
            with open(os.path.join(hedef_k, ad), "wb") as f:
                f.write(veri)
            if uz == ".flac":         # stüdyonun listesi flac göstermiyor: wav'a çevir
                wav = ad[:-5] + ".wav"
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(hedef_k, ad), os.path.join(hedef_k, wav)],
                               capture_output=True, creationflags=GIZLI)
                if os.path.isfile(os.path.join(hedef_k, wav)):
                    os.remove(os.path.join(hedef_k, ad)); ad = wav
            _json_yaz(os.path.join(hedef_k, ad + ".json"), {"tarif": tarif, "sure": sure, "sozler": sozler,
                                                             "motor": "ACE-Step 1.5", "zaman": time.strftime("%Y-%m-%dT%H:%M:%S")})
            yazilan.append("muzik/" + ad)
            _log(f"✓ {ad}")
        if not yazilan:
            raise RuntimeError("Müzik üretildi ama dosyası alınamadı. Ayrıntı için Kayıtlar'a bak.")
        MIS.update(yuzde=100, dosyalar=yazilan,
                   asama=f"Bitti ✓ {len(yazilan)} müzik projenin 'muzik' klasöründe. Arka müzik listesinden seçebilirsin.")
    except Durduruldu:
        MIS.update(hata="Müzik üretimi durduruldu.", asama="Durduruldu")
    except Exception as e:  # noqa: BLE001
        MIS.update(hata=str(e), asama="Hata")
        _log(f"HATA: {e}")
    finally:
        MIS["calisiyor"] = False
