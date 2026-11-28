"""
VoxCPM2 / Ahenk seslendirme işçisi.
Stüdyo bu betiği VoxCPM'in kendi Python ortamında (tts/vox) arka planda çalıştırır. Elle çalıştırmana gerek yok.

- VoxCPM2 (OpenBMB, Apache-2.0): 30 dil, 48 kHz. Ses örneğinden kopyalama ya da tarifle ses tasarlama
  ("(Sıcak, sakin, orta yaşlı kadın anlatıcı)Metin...").
- Ahenk (VoxCPM2 üzerine Türkçe LoRA, CC BY 4.0): akıcı Türkçe, kendi kadın sesiyle (f022) ve duygu talimatlarıyla.

Protokol voice_worker.py ile aynı: stdin'den satır satır JSON istek, stdout'a '@@' ile başlayan tek satır JSON cevap.
"""
import json
import os
import re
import sys
import traceback
import wave

CIKIS = sys.stdout
sys.stdout = sys.stderr          # kütüphane print'leri protokolü bozmasın


def gonder(d):
    CIKIS.write("@@" + json.dumps(d, ensure_ascii=False) + "\n")
    CIKIS.flush()


try:
    import numpy as np
    import torch
except Exception as e:  # noqa: BLE001
    gonder({"hata": f"PyTorch yüklenemedi: {e}"})
    sys.exit(1)

if torch.cuda.is_available():
    CIHAZ = "cuda"
elif getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
    CIHAZ = "mps"
else:
    CIHAZ = "cpu"
gonder({"hazir": True, "cihaz": CIHAZ, "gpu": torch.cuda.get_device_name(0) if CIHAZ == "cuda" else
        ("Apple GPU (MPS)" if CIHAZ == "mps" else None)})

TEMEL = "openbmb/VoxCPM2"
AHENK = "ozgurguler/ahenk-tts-tr"
MODEL = None
MODEL_AD = None          # "voxcpm" | "ahenk"
AHENK_ARAC = {}          # pick, compose, clean


def bellek_bosalt():
    import gc
    gc.collect()
    if CIHAZ == "cuda":
        torch.cuda.empty_cache()
    elif CIHAZ == "mps":
        torch.mps.empty_cache()


def yukle(ad):
    global MODEL, MODEL_AD
    from voxcpm import VoxCPM
    MODEL = None
    bellek_bosalt()
    if ad == "ahenk":
        from huggingface_hub import snapshot_download
        d = snapshot_download(AHENK, allow_patterns=["lora_*", "*.py", "instructions_tr.json", "config.json"])
        if d not in sys.path:
            sys.path.insert(0, d)
        try:
            from instruction_pick import compose, pick
            AHENK_ARAC.update(pick=pick, compose=compose)
        except Exception as e:  # noqa: BLE001
            print(f"Ahenk duygu yardımcısı yüklenemedi ({e}); duygu talimatı doğrudan eklenecek.")
        try:
            from pause_clean import clean
            AHENK_ARAC["clean"] = clean
        except Exception as e:  # noqa: BLE001
            print(f"Ahenk duraklama temizleyici yüklenemedi ({e}).")
        try:
            from voxcpm.model.voxcpm2 import LoRAConfig
        except ImportError:
            from voxcpm.model.voxcpm import LoRAConfig
        with open(os.path.join(d, "lora_config.json"), encoding="utf-8") as f:
            lc = LoRAConfig(**json.load(f)["lora_config"])
        MODEL = VoxCPM.from_pretrained(TEMEL, load_denoiser=False, optimize=False, lora_config=lc, lora_weights_path=d)
    else:
        MODEL = VoxCPM.from_pretrained(TEMEL, load_denoiser=False, optimize=False)
    MODEL_AD = ad


def _uret(**kw):
    """Kurulu VoxCPM sürümü bir parametreyi tanımıyorsa (seed, normalize...) onu çıkarıp tekrar dener."""
    for _ in range(6):
        try:
            return MODEL.generate(**kw)
        except TypeError as e:
            m = re.search(r"unexpected keyword argument '(\w+)'", str(e))
            if not m or m.group(1) not in kw:
                raise
            kw.pop(m.group(1))
    return MODEL.generate(**kw)


def turkce_duzelt(metin):
    """Sayıları, saatleri, kısaltmaları okunuşa çevirir (trnorm kuruluysa)."""
    try:
        import trnorm
        return trnorm.normalize(metin)
    except Exception:  # noqa: BLE001
        return metin


def parcala(metin, sinir=260):
    metin = re.sub(r"\s+", " ", metin).strip()
    if not metin:
        return []
    cumleler = [c.strip() for c in re.split(r"(?<=[.!?…;:])\s+", metin) if c.strip()]
    parcalar = []
    for c in cumleler:
        while len(c) > sinir:
            kes = c.rfind(",", 0, sinir)
            kes = kes if kes > 40 else c.rfind(" ", 0, sinir)
            kes = kes if kes > 0 else sinir
            parcalar.append(c[:kes + 1].strip()); c = c[kes + 1:].strip()
        if parcalar and (len(c) < 18 or len(parcalar[-1]) < 18) and len(parcalar[-1]) + len(c) < sinir:
            parcalar[-1] = parcalar[-1] + " " + c
        else:
            parcalar.append(c)
    return [p for p in parcalar if p]


def kirp(a, sr, esik=0.012, pay=0.04):
    pencere = max(1, int(sr * 0.01))
    if len(a) < pencere * 4:
        return a
    enerji = np.sqrt(np.convolve(a * a, np.ones(pencere) / pencere, mode="same"))
    ses = np.where(enerji > esik)[0]
    if not len(ses):
        return a
    bas = max(0, ses[0] - int(sr * pay)); son = min(len(a), ses[-1] + int(sr * pay * 2))
    return a[bas:son]


def wav_yaz(yol, ses, sr):
    ses = np.clip(ses, -1.0, 1.0)
    with wave.open(yol, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((ses * 32767).astype("<i2").tobytes())


def uret(d):
    ayar = d.get("ayar") or {}
    motor = "ahenk" if d.get("motor") == "ahenk" else "voxcpm"
    if MODEL is None or MODEL_AD != motor:
        yukle(motor)
    sr = int(MODEL.tts_model.sample_rate)
    dil = d.get("dil") or "tr"
    ref = d.get("referans") or None
    tarif = " ".join(str(d.get("tarif") or "").split()).strip("() ")
    duygu = str(ayar.get("ahenk_duygu") or "").strip()
    tohum = ayar.get("tohum")
    tohum = int(tohum) if tohum not in (None, "", 0) else 1234     # sabit tohum: sahneler arası ses daha tutarlı
    kw_ortak = {"cfg_value": float(ayar.get("vox_cfg", 2.0)), "inference_timesteps": int(ayar.get("vox_adim", 10)),
                "normalize": False}
    if motor == "ahenk":
        kw_ortak["inference_timesteps"] = max(kw_ortak["inference_timesteps"], 16)

    sessizlik = np.zeros(int(sr * max(0.0, float(d.get("duraklama", 0.3)))), dtype=np.float32)
    parcalar, ilk_ref = [], None
    gecici_ref = d["cikti"][:-4] + "_ref.wav"
    try:
        for i, p in enumerate(parcala(d["metin"])):
            if dil == "tr":
                p = turkce_duzelt(p)
            kw = dict(kw_ortak, seed=tohum)
            torch.manual_seed(tohum)
            if motor == "ahenk":
                metin = p
                if duygu:
                    if "pick" in AHENK_ARAC:
                        try:
                            talimat, mt = AHENK_ARAC["pick"](duygu, p, "tr")
                            metin = AHENK_ARAC["compose"](talimat, mt)
                        except Exception as e:  # noqa: BLE001
                            print(f"Ahenk duygu seçilemedi ({e}), düz okunuyor.")
                    else:
                        metin = f"({duygu}){p}"
                kw["text"] = metin
            elif ref:                                   # kütüphanedeki sesi kopyala
                kw.update(text=p, reference_wav_path=ref)
            elif ilk_ref:                               # tarifle tasarlanan sesi ilk cümleden sonra sabit tut
                kw.update(text=p, reference_wav_path=ilk_ref)
            else:
                kw["text"] = f"({tarif}){p}" if tarif else p
            wav = _uret(**kw)
            a = np.asarray(wav, dtype=np.float32).squeeze()
            if motor == "ahenk" and "clean" in AHENK_ARAC:
                try:
                    a = np.asarray(AHENK_ARAC["clean"](a, sr)[0], dtype=np.float32).squeeze()
                except Exception as e:  # noqa: BLE001
                    print(f"Duraklama temizliği atlandı: {e}")
            a = kirp(a, sr)
            if motor != "ahenk" and not ref and ilk_ref is None and len(a) > sr * 2:
                wav_yaz(gecici_ref, a, sr)
                ilk_ref = gecici_ref
            if i:
                parcalar.append(sessizlik)
            parcalar.append(a)
    finally:
        if os.path.isfile(gecici_ref):
            try:
                os.remove(gecici_ref)
            except OSError:
                pass
    if not parcalar:
        return {"hata": "Metin boş"}
    ses = np.concatenate(parcalar)
    wav_yaz(d["cikti"], ses, sr)
    return {"tamam": True, "sure": round(len(ses) / sr, 2), "sr": sr}


def bosalt():
    global MODEL, MODEL_AD
    MODEL, MODEL_AD = None, None
    bellek_bosalt()
    return {"tamam": True}


for satir in sys.stdin:
    satir = satir.strip()
    if not satir:
        continue
    try:
        istek = json.loads(satir)
        if istek.get("is") == "kapat":
            break
        if istek.get("is") == "uret":
            gonder(uret(istek))
        elif istek.get("is") == "bosalt":
            gonder(bosalt())
        else:
            gonder({"hata": "Bilinmeyen istek"})
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        mesaj = f"{type(e).__name__}: {e}"
        if "out of memory" in str(e).lower():
            mesaj = "Ekran kartı belleği yetmedi. Başka bir program (oyun, video üretimi) GPU kullanıyorsa kapatıp tekrar dene."
        gonder({"hata": mesaj})
