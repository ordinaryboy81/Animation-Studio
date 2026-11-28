"""
Konudan video: bir konu cümlesinden storyboard taslağı çıkarır ve hazır şablon sahnelerle projeyi kurar.

Akış (stüdyodaki "Konudan video" penceresi):
  1. istem(...)      konu, süre, dil ve kapanış çağrısından yerel dil modeli (Qwen3-4B, Chatterbox ortamında) için istem
  2. cozumle(metin)  modelin JSON cevabını temiz bir taslağa çevirir (bilinmeyen şablon, eksik alan, fazla süre düzeltilir)
  3. proje_yaz(...)  taslaktan video.yaml ve sahneler/NN_<sablon>.html dosyalarını yazar

Sahne dosyaları engine/vector/sablonlar.js'i kullanır; yazılar dil nesnesi ({ tr: "..." }) olduğu için
stüdyonun Çevir'i onları da çevirir. Claude sonradan bu dosyaları düz vektör sahnesi gibi düzenleyebilir.
"""
import json
import os
import re

# ------------------------------------------------------------------ renk temaları (kanalın görünümü)
TEMALAR = {
    "gece": {"ad": {"tr": "Gece mavisi", "en": "Night blue"}, "vurgu": "#ffd166", "ikinci": "#3ec7c0",
             "arkalar": [["#0b1430", "#1b2a5e"], ["#1d1147", "#3b2585"], ["#06303a", "#0e5a68"], ["#2a0f3d", "#5b1f63"], ["#10233f", "#24507a"]]},
    "okyanus": {"ad": {"tr": "Okyanus", "en": "Ocean"}, "vurgu": "#ffcf5c", "ikinci": "#ff8a9a",
                "arkalar": [["#052a3d", "#0b5a78"], ["#07384a", "#0f7286"], ["#0a2147", "#1a4a8a"], ["#043d3a", "#0b7266"]]},
    "gunbatimi": {"ad": {"tr": "Gün batımı", "en": "Sunset"}, "vurgu": "#ffd166", "ikinci": "#7ee0c3",
                  "arkalar": [["#2b1238", "#5c2350"], ["#3a1426", "#7a2e45"], ["#24163f", "#4b2b7a"], ["#3b1a12", "#7a3a1c"]]},
    "orman": {"ad": {"tr": "Orman", "en": "Forest"}, "vurgu": "#ffd166", "ikinci": "#ff9f6b",
              "arkalar": [["#0d2a1d", "#1d5a3c"], ["#132b12", "#2e5e24"], ["#0b2a2c", "#175a57"], ["#26300f", "#55631e"]]},
}

IKONLAR = ["kalp", "yildiz", "ev", "insan", "para", "saat", "telefon", "dunya", "ampul", "simsek", "damla", "yaprak", "ok",
           "tik", "carpi", "soru", "unlem", "konusma", "goz", "kilit", "takvim", "grafik", "ates", "ay", "gunes", "bulut",
           "kitap", "muzik", "hedef", "kalkan", "yatak", "kahve"]

# ------------------------------------------------------------------ şablonlar: arayüzde ne görünür, model ne doldurur
# alanlar: (anahtar, tür, etiket) — tür: metin | ikon | sayi | liste | sayilar | taraf
SABLONLAR = {
    "kanca": {"ad": {"tr": "Açılış kancası", "en": "Opening hook"}, "sure": 5,
              "aciklama": {"tr": "Videonun ilk saniyeleri: merak uyandıran büyük bir cümle, altında bir ikon.",
                           "en": "The first seconds: one big curiosity line with an icon below it."},
              "alanlar": [("ust", "metin", "Küçük etiket"), ("baslik", "metin", "Başlık"), ("ikon", "ikon", "İkon")]},
    "sayi": {"ad": {"tr": "Büyük sayı", "en": "Big number"}, "sure": 5,
             "aciklama": {"tr": "Şaşırtıcı bir rakam ekranın ortasında sayarak büyür. Tarih, miktar, istatistik için.",
                          "en": "A surprising number counts up in the middle. For dates, amounts, statistics."},
             "alanlar": [("ust", "metin", "Üstteki yazı"), ("sayi", "sayi", "Sayı"), ("alt", "metin", "Alttaki yazı")]},
    "soru": {"ad": {"tr": "Soru", "en": "Question"}, "sure": 4,
             "aciklama": {"tr": "Büyük bir soru işareti ve izleyiciye sorulan soru. Kancadan sonra merakı ikiye katlar.",
                          "en": "A big question mark and the question to the viewer. Doubles the curiosity after the hook."},
             "alanlar": [("baslik", "metin", "Soru")]},
    "ikon": {"ad": {"tr": "İkon ve açıklama", "en": "Icon and explanation"}, "sure": 6,
             "aciklama": {"tr": "Bir fikri bir ikonla anlatır: üstte başlık, ortada ikon, altta kısa açıklama.",
                          "en": "Explains one idea with an icon: title on top, icon in the middle, a short note below."},
             "alanlar": [("baslik", "metin", "Başlık"), ("ikon", "ikon", "İkon"), ("alt", "metin", "Açıklama")]},
    "karsilastirma": {"ad": {"tr": "Karşılaştırma", "en": "Comparison"}, "sure": 6,
                      "aciklama": {"tr": "İki şeyi yan yana koyar: iki kart, ortada \"vs\" ya da \"≈\".",
                                   "en": "Puts two things side by side: two cards with \"vs\" or \"≈\" between them."},
                      "alanlar": [("baslik", "metin", "Başlık"), ("sol", "taraf", "Sol kart"), ("sag", "taraf", "Sağ kart"), ("orta", "duz", "Ortadaki işaret")]},
    "liste": {"ad": {"tr": "Madde listesi", "en": "Bullet list"}, "sure": 7,
              "aciklama": {"tr": "Üç kısa madde tik işaretleriyle sırayla gelir. Nedenler, adımlar, ipuçları için.",
                           "en": "Three short points arrive one by one with ticks. For reasons, steps, tips."},
              "alanlar": [("baslik", "metin", "Başlık"), ("maddeler", "liste", "Maddeler")]},
    "yuzde": {"ad": {"tr": "Yüzde halkası", "en": "Percentage ring"}, "sure": 5,
              "aciklama": {"tr": "Bir halka yüzdeye kadar dolar, ortada rakam sayar.",
                           "en": "A ring fills up to a percentage while the number counts in the middle."},
              "alanlar": [("baslik", "metin", "Başlık"), ("yuzde", "sayi", "Yüzde (0-100)"), ("alt", "metin", "Alttaki yazı")]},
    "grafik": {"ad": {"tr": "Çizgi grafik", "en": "Line chart"}, "sure": 6,
               "aciklama": {"tr": "Soldan sağa kendini çizen bir grafik. Artış ya da düşüş göstermek için.",
                            "en": "A chart that draws itself from left to right. To show a rise or a fall."},
               "alanlar": [("baslik", "metin", "Başlık"), ("degerler", "sayilar", "Değerler"), ("sol_etiket", "metin", "Sol etiket"), ("sag_etiket", "metin", "Sağ etiket")]},
    "alinti": {"ad": {"tr": "Alıntı", "en": "Quote"}, "sure": 6,
               "aciklama": {"tr": "Büyük tırnak işaretiyle bir söz ya da önemli bir cümle.",
                            "en": "A saying or a key sentence with a big quotation mark."},
               "alanlar": [("alinti", "metin", "Alıntı"), ("kim", "metin", "Kimin sözü")]},
    "kapanis": {"ad": {"tr": "Kapanış ve çağrı", "en": "Closing and call to action"}, "sure": 5,
                "aciklama": {"tr": "Son sahne: \"takip et\" gibi net bir çağrı, altta kaynaklar.",
                             "en": "The last scene: a clear call such as \"follow\", sources at the bottom."},
                "alanlar": [("ikon", "ikon", "İkon"), ("baslik", "metin", "Çağrı"), ("alt", "metin", "Alttaki yazı"), ("kaynak", "metin", "Kaynaklar")]},
}
# "ozel": şablonun yetmediği, Claude'a yazdırılacak sahne. O gelene kadar "ikon" şablonuyla yer tutar.
OZEL_YERINE = "ikon"
TEMEL_EFEKT = {"kanca": "whoosh", "sayi": "pop", "soru": "pop", "ikon": "pop", "karsilastirma": "whoosh",
               "liste": "tick", "yuzde": "tick", "grafik": "whoosh", "alinti": "whoosh", "kapanis": "sparkle"}
DIL_AD = {"tr": "Turkish", "en": "English", "pl": "Polish", "de": "German", "es": "Spanish", "fr": "French", "pt": "Portuguese",
          "it": "Italian", "nl": "Dutch", "ru": "Russian"}


def bilgi():
    """Arayüz için şablon ve tema listesi."""
    return {"sablonlar": {k: {"ad": v["ad"], "aciklama": v["aciklama"], "sure": v["sure"],
                              "alanlar": [{"anahtar": a, "tur": t, "etiket": e} for a, t, e in v["alanlar"]]}
                          for k, v in SABLONLAR.items()},
            "temalar": {k: {"ad": v["ad"], "vurgu": v["vurgu"], "arkalar": v["arkalar"]} for k, v in TEMALAR.items()},
            "ikonlar": IKONLAR}


# ------------------------------------------------------------------ 1. istem
def istem(konu, sure, dil, cagri="", notlar=""):
    dil_ad = DIL_AD.get(dil, dil)
    sure = int(max(15, min(120, int(sure or 40))))
    n_az, n_cok = (4, 6) if sure <= 30 else (5, 7) if sure <= 50 else (6, 9)
    sab = "\n".join(f'- "{k}": {v["aciklama"]["en"]} Fields: ' + ", ".join(
        f'{a} ({"one of the icon names" if t == "ikon" else "list of 3 short strings" if t == "liste" else "list of 4-7 numbers" if t == "sayilar" else "object {ikon, ad, deger}" if t == "taraf" else "short symbol like vs or ≈" if t == "duz" else "number or short number text" if t == "sayi" else "short text"})'
        for a, t, _ in v["alanlar"]) for k, v in SABLONLAR.items())
    sistem = f"""You plan short faceless animated explainer videos (YouTube Shorts / Instagram Reels, Kurzgesagt-like).
Reply with ONE JSON object and nothing else. Every text the viewer reads or hears is in {dil_ad}.

JSON shape:
{{"baslik": "video title", "sahneler": [{{"sablon": "...", "sure": 5, "anlatim": "voice-over", "alanlar": {{...}}, "ozel": ""}}]}}

Scene templates:
{sab}

Icon names: {", ".join(IKONLAR)}

Rules:
- {n_az} to {n_cok} scenes, the durations ("sure", 3-9 seconds each) add up to about {sure} seconds.
- Scene 1 is "kanca" or "sayi" and must make people stop scrolling. The last scene is "kapanis".
- "anlatim" is what the narrator says: about 2 words per second of the scene (sure x 2), natural spoken {dil_ad}, write numbers as words.
- On-screen texts are much shorter than the voice-over: titles at most 6 words, list items at most 5 words.
- Only use facts you are sure of. Do not invent numbers.
- Use different templates; do not repeat the same template twice in a row.
- "ozel": leave empty. Only if a scene really needs a custom drawing that no template can show, describe that animation in one sentence there (still fill the fields).
- In "kapanis" put the call to action in "baslik" and short source names in "kaynak"."""
    kullanici = f"Topic: {konu.strip()}\nLength: about {sure} seconds\nCall to action at the end: {cagri.strip() or 'Follow for more'}"
    if notlar and notlar.strip():
        kullanici += f"\nNotes from the creator: {notlar.strip()}"
    return sistem, kullanici


# ------------------------------------------------------------------ 2. çözümleme
def _ilk_json(metin):
    metin = re.sub(r"<think>.*?</think>", "", metin or "", flags=re.S)
    metin = re.sub(r"```(?:json)?", "", metin)
    bas = metin.find("{")
    if bas < 0:
        raise ValueError("Model JSON yazmadı")
    derinlik, tirnak, kac = 0, False, False
    for i in range(bas, len(metin)):
        c = metin[i]
        if tirnak:
            if kac:
                kac = False
            elif c == "\\":
                kac = True
            elif c == '"':
                tirnak = False
        elif c == '"':
            tirnak = True
        elif c == "{":
            derinlik += 1
        elif c == "}":
            derinlik -= 1
            if derinlik == 0:
                ham = metin[bas:i + 1]
                try:
                    return json.loads(ham)
                except ValueError:
                    return json.loads(re.sub(r",\s*([}\]])", r"\1", ham))     # sondaki fazla virgül
    raise ValueError("Modelin cevabı yarım kaldı")


def _yazi(v, enfazla=140):
    if isinstance(v, dict):
        v = next((x for x in v.values() if isinstance(x, str)), "")
    if isinstance(v, (int, float)):
        v = str(v)
    return " ".join(str(v or "").split())[:enfazla]


def sahne_temizle(s):
    """Tek sahneyi doğrular; arayüzden gelen düzeltilmiş sahneler de buradan geçer."""
    sablon = s.get("sablon") if s.get("sablon") in SABLONLAR else "ikon"
    tanim = SABLONLAR[sablon]
    try:
        sure = float(s.get("sure") or tanim["sure"])
    except (TypeError, ValueError):
        sure = tanim["sure"]
    sure = round(max(3.0, min(12.0, sure)) * 2) / 2
    ham = s.get("alanlar") if isinstance(s.get("alanlar"), dict) else {}
    alanlar = {}
    for a, tur, _ in tanim["alanlar"]:
        v = ham.get(a, s.get(a))
        if tur == "ikon":
            v = _yazi(v, 20).lower()
            alanlar[a] = v if v in IKONLAR else {"kanca": "ampul", "soru": "soru", "kapanis": "kalp"}.get(sablon, "ampul")
        elif tur == "liste":
            liste = v if isinstance(v, list) else [x for x in re.split(r"[\n;]", _yazi(v, 400)) if x.strip()]
            alanlar[a] = [_yazi(x, 60) for x in liste if _yazi(x, 60)][:4] or ["…"]
        elif tur == "sayilar":
            liste = v if isinstance(v, list) else re.findall(r"-?\d+(?:[.,]\d+)?", str(v or ""))
            sayilar = []
            for x in liste:
                try:
                    sayilar.append(float(str(x).replace(",", ".")))
                except ValueError:
                    pass
            alanlar[a] = sayilar[:12] if len(sayilar) >= 2 else [1, 2, 3, 5]
        elif tur == "taraf":
            v = v if isinstance(v, dict) else {"ad": _yazi(v, 40)}
            ik = _yazi(v.get("ikon"), 20).lower()
            alanlar[a] = {"ikon": ik if ik in IKONLAR else "yildiz", "ad": _yazi(v.get("ad"), 40), "deger": _yazi(v.get("deger"), 30)}
        elif tur == "sayi":
            alanlar[a] = _yazi(v, 24)
        else:
            alanlar[a] = _yazi(v, 160 if a in ("alinti", "kaynak") else 90)
    ozel = _yazi(s.get("ozel"), 300)
    return {"sablon": sablon, "sure": sure, "anlatim": _yazi(s.get("anlatim"), 600), "alanlar": alanlar, "ozel": ozel}


def cozumle(metin, hedef_sure=None):
    d = _ilk_json(metin)
    sahneler = [sahne_temizle(s) for s in (d.get("sahneler") or []) if isinstance(s, dict)]
    if len(sahneler) < 2:
        raise ValueError("Model yeterince sahne yazmadı")
    if sahneler[-1]["sablon"] != "kapanis":
        sahneler.append(sahne_temizle({"sablon": "kapanis", "alanlar": {"baslik": "Takip et", "ikon": "kalp"}}))
    if hedef_sure:                        # toplam süre istenenden çok saparsa sahneleri orantılı ayarla
        top = sum(s["sure"] for s in sahneler)
        if top and abs(top - hedef_sure) / hedef_sure > 0.25:
            k = hedef_sure / top
            for s in sahneler:
                s["sure"] = round(max(3.0, min(12.0, s["sure"] * k)) * 2) / 2
    return {"baslik": _yazi(d.get("baslik"), 80), "sahneler": sahneler}


# ------------------------------------------------------------------ 3. proje dosyaları
DUZ_ALANLAR = {"ikon", "orta", "sayi", "yuzde"}       # çevrilmeyen alanlar (ikon adı, rakam, işaret)


def _js(v, dil, anahtar=None):
    """JS nesne sabiti. Yazılar { tr: "..." } olarak yazılır (stüdyonun çevirisi bunları bulur)."""
    if anahtar in DUZ_ALANLAR and not isinstance(v, (dict, list)):
        return json.dumps(str(v), ensure_ascii=False)
    if isinstance(v, dict):
        parcalar = [f"{k}: {_js(x, dil, k)}" for k, x in v.items() if x not in (None, "", [], {})]
        return "{ " + ", ".join(parcalar) + " }"
    if isinstance(v, list):
        return "[" + ", ".join(_js(x, dil) for x in v) + "]"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(int(v)) if float(v).is_integer() else str(v)
    return "{ " + dil + ": " + json.dumps(str(v), ensure_ascii=False) + " }"


def _yaml_dize(s):
    return json.dumps(str(s), ensure_ascii=False)


def storyboard(s, dil):
    a, t = s["alanlar"], s["sablon"]
    ad = SABLONLAR[t]["ad"].get(dil, SABLONLAR[t]["ad"]["tr"])
    ekranda = {
        "kanca": f'Büyük başlık "{a.get("baslik", "")}"' + (f', altında {a.get("ikon")} ikonu' if a.get("ikon") else ""),
        "sayi": f'Ortada büyük {a.get("sayi", "")}, üstünde "{a.get("ust", "")}", altında "{a.get("alt", "")}"',
        "soru": f'Soru işareti ve "{a.get("baslik", "")}"',
        "ikon": f'{a.get("ikon", "")} ikonu, başlık "{a.get("baslik", "")}"',
        "karsilastirma": f'İki kart: {(a.get("sol") or {}).get("ad", "")} ve {(a.get("sag") or {}).get("ad", "")}',
        "liste": "Maddeler: " + " · ".join(a.get("maddeler") or []),
        "yuzde": f'Yüzde halkası %{a.get("yuzde", "")}, başlık "{a.get("baslik", "")}"',
        "grafik": f'Çizgi grafik, başlık "{a.get("baslik", "")}"',
        "alinti": f'Alıntı: "{a.get("alinti", "")}"',
        "kapanis": f'Çağrı "{a.get("baslik", "")}", altta kaynaklar',
    }[t]
    gecis = "Videonun sonu: siyaha kararır" if t == "kapanis" else "Ana şekil büyüyüp sonraki sahnenin rengine dönüşür"
    sb = {"ekranda": ekranda, "hareket": f"Şablon: {ad}", "gecis": gecis}
    if s.get("ozel"):
        sb["hareket"] = "ÖZEL SAHNE (Claude yazacak): " + s["ozel"]
    return sb


def proje_yaz(hedef, ad, taslak, dil="tr", tema="gece", konu="", diller=None):
    """Taslaktan proje klasörünü kurar. hedef var olmamalı."""
    tm = TEMALAR.get(tema) or TEMALAR["gece"]
    sahneler = [sahne_temizle(s) for s in taslak.get("sahneler") or []]
    if not sahneler:
        raise ValueError("Taslakta sahne yok")
    diller = diller or ([dil] + [x for x in ("en", "pl", "tr") if x != dil])[:3]
    os.makedirs(os.path.join(hedef, "sahneler"))
    satirlar = ["# Konudan video aracıyla oluşturuldu" + (f": {konu.strip().rstrip('.?!')}" if konu else ""),
                "# Sahneler engine/vector/sablonlar.js şablonlarını kullanır; yazılar sahneler/*.html içinde.",
                "# \"ozel:\" satırı olan sahneleri Claude'a yazdırabilirsin: \"özel sahneleri yaz\" demen yeter.",
                f"ad: {ad}", "stil: vektor", f"diller: [{', '.join(diller)}]", "format: dikey", "fps: 30",
                f"renk_temasi: {tema if tema in TEMALAR else 'gece'}   # Konudan video renkleri (sahne dosyalarına yazıldı)", "", "sahneler:"]
    for i, s in enumerate(sahneler):
        no = i + 1
        t = s["sablon"]
        dosya = f"sahneler/{no:02d}_{t}.html"
        arka = tm["arkalar"][i % len(tm["arkalar"])]
        son = no == len(sahneler)
        o = dict(sure=s["sure"], arka=arka, vurgu=tm["vurgu"], ikinci=tm["ikinci"],
                 giris="siyah" if no == 1 else "devir", cikis="siyah" if son else "devir")
        govde = ",\n  ".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in o.items())
        alan = ",\n  ".join(f"{k}: {_js(v, dil, k)}" for k, v in s["alanlar"].items() if v not in (None, "", [], {}))
        html = f"""<!doctype html><html><head><meta charset="utf-8"><title>{no:02d}_{t}</title>
<link rel="stylesheet" href="../../../engine/vector/vector.css"></head><body>
<script src="../../../engine/vector/vector.js"></script>
<script src="../../../engine/vector/sablonlar.js"></script>
<script>
// Şablon sahne: {SABLONLAR[t]['ad']['tr']}. Yazıları ve renkleri buradan değiştirebilirsin.
S.sahne("{'ozel' if s.get('ozel') else t}", {{
  {govde},
  {alan},
}});
</script></body></html>
"""
        with open(os.path.join(hedef, dosya), "w", encoding="utf-8", newline="\n") as f:
            f.write(html)
        sb = storyboard(s, dil)
        satirlar += ["  - tur: vektor", f"    baslik: {_yaml_dize(SABLONLAR[t]['ad'].get(dil, SABLONLAR[t]['ad']['tr']))}",
                     f"    dosya: {dosya}", f"    sure: {s['sure']:g}", f"    sablon: {t}"]
        if s.get("ozel"):
            satirlar.append(f"    ozel: {_yaml_dize(s['ozel'])}")
        if s.get("anlatim"):
            satirlar += ["    anlatim:", f"      {dil}: {_yaml_dize(s['anlatim'])}"]
        satirlar += ["    storyboard:"] + [f"      {k}: {_yaml_dize(v)}" for k, v in sb.items()]
        efekt = []
        ses = TEMEL_EFEKT.get(t)
        if ses:
            efekt.append(f"{{t: {0.45 if t != 'kanca' else 0.25}, ses: {ses}, seviye: 0.3}}")
        if not son:
            efekt.append(f"{{t: {max(0.5, s['sure'] - 0.95):g}, ses: whoosh, seviye: 0.25}}")
        satirlar += ["    efektler:"] + [f"      - {e}" for e in efekt]
    with open(os.path.join(hedef, "video.yaml"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(satirlar) + "\n")
    return len(sahneler)


# ------------------------------------------------------------------ modelsiz başlangıç (dil modeli yoksa ya da elle yazmak istenirse)
def bos_taslak(konu, sure, dil, cagri=""):
    en = dil == "en"
    k = konu.strip().rstrip("?") or ("Topic" if en else "Konu")
    sahneler = [
        {"sablon": "kanca", "sure": 5, "anlatim": "", "alanlar": {"baslik": konu.strip(), "ikon": "ampul"}},
        {"sablon": "soru", "sure": 4, "anlatim": "", "alanlar": {"baslik": ("Why?" if en else "Peki neden?")}},
        {"sablon": "ikon", "sure": 6, "anlatim": "", "alanlar": {"baslik": ("First reason" if en else "Birinci neden"), "ikon": "ampul", "alt": ""}},
        {"sablon": "ikon", "sure": 6, "anlatim": "", "alanlar": {"baslik": ("Second reason" if en else "İkinci neden"), "ikon": "kalkan", "alt": ""}},
        {"sablon": "kapanis", "sure": 5, "anlatim": "", "alanlar": {"baslik": cagri or ("Follow for more" if en else "Takip et"), "ikon": "kalp", "kaynak": ""}},
    ]
    return {"baslik": k, "sahneler": [sahne_temizle(s) for s in sahneler]}
