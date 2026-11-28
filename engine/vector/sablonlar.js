/*
 * Hazır sahne şablonları (vektör). Stüdyodaki "Konudan video" aracı sahne dosyalarını bunlarla yazar:
 *
 *   S.sahne("sayi", { sure: 5, arka: ["#0b1430", "#1b2a5e"], vurgu: "#ffd166", giris: "devir", cikis: "devir",
 *                     ust: { tr: "Mısır'da bulunan bal" }, sayi: "3000", alt: { tr: "yıllık ve hâlâ yenebilir" } });
 *
 * Şablonlar ve alanları (yazılar dil nesnesi: { tr: "..." }):
 *   kanca          ust (küçük etiket), baslik, ikon
 *   sayi           ust, sayi ("3000", "%40", "8 milyon"), alt
 *   soru           baslik
 *   ikon           ikon, baslik, alt
 *   karsilastirma  baslik, sol {ikon, ad, deger}, sag {ikon, ad, deger}, orta ("≈", "vs")
 *   liste          baslik, maddeler [metin, metin, metin]
 *   yuzde          baslik, yuzde (0-100), alt
 *   grafik         baslik, degerler [..], sol_etiket, sag_etiket
 *   alinti         alinti, kim
 *   kapanis        ikon, baslik, alt, kaynak
 * Ortak: sure, arka [renk, renk], vurgu, ikinci, giris (siyah | devir), cikis (devir | siyah), parcacik (true)
 */
(function () {
  const W = 1080;
  const ORTA = 540;

  function ortak(o, s) {
    const z = o.parcacik === false ? null : V.zerreler(s.kamera, 34, o.zerre ?? "#ffffff", o.tohum ?? 7);
    return z;
  }

  // Yazıyı ekrandan taşırmadan büyük tut: uzun başlıklarda boyut kendiliğinden küçülür
  function boyutAyarla(metin, taban, enAz) {
    const n = String(V.metin(metin) || "").length;
    if (n <= 18) return taban;
    return Math.max(enAz ?? taban * 0.62, Math.round(taban * Math.sqrt(18 / n)));
  }

  const SABLON = {
    kanca(o, s, r) {
      const vurgu = o.vurgu;
      if (o.ust) r.ust = V.g(s.ust);
      if (o.ust) r.etiket = V.etiket(r.ust, { metin: o.ust, boyut: 42, renk: vurgu, arka: vurgu, arkaOp: 0.16 });
      r.baslik = V.yazi(s.ust, { metin: o.baslik, x: ORTA, y: o.ikon ? 640 : 860, boyut: boyutAyarla(o.baslik, 104, 70), genislik: 920, degrade: true });
      if (o.ikon) r.ikon = V.ikon(s.kamera, o.ikon, { boyut: 340, renk: vurgu, ikinci: o.arka[0] });
      r.ciz = (t) => {
        if (r.ust) V.yer(r.ust, t, { x: ORTA, y: o.ikon ? 430 : 650, bas: 0.15, giris: "yukari" });
        r.baslik.anim(t, 0.3, "bulanik");
        if (r.ikon) V.yer(r.ikon.g, t, { x: ORTA, y: 1010, bas: 0.7, giris: "buyu", gs: 0.8, bekle: "suz" });
      };
      r.devir = () => (r.ikon ? r.ikon.g : r.baslik.g);
    },

    sayi(o, s, r) {
      const vurgu = o.vurgu;
      const metin = String(V.metin(o.sayi) ?? "");
      const m = metin.match(/^(\D*?)(\d[\d.,]*)(.*)$/);
      const hedef = m ? Number(m[2].replace(/[.,](?=\d{3}\b)/g, "").replace(",", ".")) : NaN;
      r.hale = V.el("circle", { r: 330, fill: vurgu, opacity: 0.1 }, s.kamera);
      r.hale2 = V.el("circle", { r: 250, fill: vurgu, opacity: 0.1 }, s.kamera);
      r.sayi = V.buyukSayi(s.kamera, { boyut: boyutAyarla(metin, 300, 150) * (metin.length > 6 ? 0.85 : 1), renk: vurgu });
      if (o.ust) r.ustY = V.yazi(s.ust, { metin: o.ust, x: ORTA, y: 470, boyut: boyutAyarla(o.ust, 62, 48), renk: "#ffffff", genislik: 900, agirlik: 700 });
      if (o.alt) r.altY = V.yazi(s.ust, { metin: o.alt, x: ORTA, y: 1260, boyut: boyutAyarla(o.alt, 64, 46), genislik: 900, degrade: true });
      r.ciz = (t) => {
        r.ustY && r.ustY.anim(t, 0.15, "bulanik");
        V.yer(r.hale, t, { op: 0.1, x: ORTA, y: 860, bas: 0.25, giris: "buyu", gs: 0.9, bekle: "nabiz", nabiz: 0.03 });
        V.yer(r.hale2, t, { op: 0.12, x: ORTA, y: 860, bas: 0.35, giris: "buyu", gs: 0.9 });
        V.yer(r.sayi.g, t, { x: ORTA, y: 860, bas: 0.35, giris: "zipla", gs: 0.6 });
        if (m && isFinite(hedef)) {
          const p = V.p(t, 0.4, Math.min(1.6, o.sure * 0.35), "cikis");
          const tam = Number.isInteger(hedef);
          const v = hedef * p;
          const yaz = tam ? Math.round(v).toLocaleString(V.dil === "en" ? "en-US" : "tr-TR") : v.toFixed(1).replace(".", V.dil === "en" ? "." : ",");
          r.sayi.yaz(m[1] + (p >= 1 ? m[2] : yaz) + m[3]);
        } else r.sayi.yaz(metin);
        r.altY && r.altY.anim(t, 1.1, "bulanik");
      };
      r.devir = () => r.hale;
    },

    soru(o, s, r) {
      const vurgu = o.vurgu;
      r.daire = V.el("circle", { r: 250, fill: vurgu, opacity: 0.14 }, s.kamera);
      r.ikon = V.ikon(s.kamera, o.ikon || "soru", { boyut: 360, renk: vurgu, ikinci: o.arka[0] });
      r.baslik = V.yazi(s.ust, { metin: o.baslik, x: ORTA, y: 1170, boyut: boyutAyarla(o.baslik, 88, 60), genislik: 900, degrade: true });
      r.ciz = (t) => {
        V.yer(r.daire, t, { op: 0.14, x: ORTA, y: 760, bas: 0.1, giris: "buyu", gs: 0.7, bekle: "nabiz", nabiz: 0.04 });
        V.yer(r.ikon.g, t, { x: ORTA, y: 760, bas: 0.25, giris: "zipla", bekle: "salla", aci: 5 });
        r.baslik.anim(t, 0.6, "bulanik");
      };
      r.devir = () => r.daire;
    },

    ikon(o, s, r) {
      const vurgu = o.vurgu;
      r.baslik = V.yazi(s.ust, { metin: o.baslik, x: ORTA, y: 420, boyut: boyutAyarla(o.baslik, 90, 62), genislik: 920, degrade: true });
      r.daire = V.el("circle", { r: 270, fill: "#ffffff", opacity: 0.07 }, s.kamera);
      r.ikon = V.ikon(s.kamera, o.ikon || "ampul", { boyut: 380, renk: vurgu, ikinci: o.arka[0] });
      if (o.alt) r.altY = V.yazi(s.ust, { metin: o.alt, x: ORTA, y: 1210, boyut: boyutAyarla(o.alt, 58, 44), renk: "#ffffff", genislik: 880, agirlik: 700 });
      r.ciz = (t) => {
        r.baslik.anim(t, 0.15, "bulanik");
        V.yer(r.daire, t, { op: 0.07, x: ORTA, y: 830, bas: 0.35, giris: "buyu", gs: 0.8 });
        V.yer(r.ikon.g, t, { x: ORTA, y: 830, bas: 0.5, giris: "zipla", bekle: "suz" });
        r.altY && r.altY.anim(t, 1.2, "bulanik");
      };
      r.devir = () => r.ikon.g;
    },

    karsilastirma(o, s, r) {
      const vurgu = o.vurgu, ikinci = o.ikinci;
      r.baslik = V.yazi(s.ust, { metin: o.baslik, x: ORTA, y: 380, boyut: boyutAyarla(o.baslik, 84, 60), genislik: 920, degrade: true });
      const kart = (taraf, renk) => {
        const g = V.g(s.kamera);
        V.el("rect", { x: -215, y: -300, width: 430, height: 600, rx: 48, fill: "#ffffff", opacity: 0.08 }, g);
        const ik = V.ikon(g, (taraf && taraf.ikon) || "yildiz", { boyut: 190, renk, ikinci: o.arka[0] });
        ik.g.setAttribute("transform", "translate(0 -140)");
        const ad = V.yazi(g, { metin: (taraf && taraf.ad) || "", x: 0, y: 60, boyut: boyutAyarla((taraf && taraf.ad) || "", 56, 38), genislik: 380, agirlik: 800 });
        const dg = V.yazi(g, { metin: (taraf && taraf.deger) || "", x: 0, y: 190, boyut: boyutAyarla((taraf && taraf.deger) || "", 64, 40), renk, genislik: 380, agirlik: 900 });
        return { g, ad, dg };
      };
      r.sol = kart(o.sol, vurgu);
      r.sag = kart(o.sag, ikinci);
      r.orta = V.g(s.kamera);
      V.el("circle", { r: 70, fill: vurgu }, r.orta);
      const om = V.el("text", { x: 0, y: 22, "text-anchor": "middle", "font-size": 64, "font-weight": 900, "font-family": "Nunito, sans-serif", fill: o.arka[0] }, r.orta);
      om.textContent = V.metin(o.orta) || "vs";
      r.ciz = (t) => {
        r.baslik.anim(t, 0.15, "bulanik");
        V.yer(r.sol.g, t, { x: 285, y: 920, bas: 0.45, giris: "sol", gs: 0.7, bekle: "suz", faz: 0 });
        V.yer(r.sag.g, t, { x: 795, y: 920, bas: 0.75, giris: "sag", gs: 0.7, bekle: "suz", faz: 2 });
        V.yer(r.orta, t, { x: ORTA, y: 920, bas: 1.35, giris: "zipla" });
      };
      r.devir = () => r.orta;
    },

    liste(o, s, r) {
      const vurgu = o.vurgu;
      const maddeler = (o.maddeler || []).slice(0, 4);
      r.baslik = V.yazi(s.ust, { metin: o.baslik, x: ORTA, y: 380, boyut: boyutAyarla(o.baslik, 84, 60), genislik: 920, degrade: true });
      const bas = 620, ara = maddeler.length > 3 ? 175 : 210;
      r.satirlar = maddeler.map((m, i) => {
        const g = V.g(s.ust);
        V.el("rect", { x: -440, y: -78, width: 880, height: 156, rx: 40, fill: "#ffffff", opacity: 0.07 }, g);
        const ik = V.ikon(g, "tik", { boyut: 92, renk: vurgu, ikinci: o.arka[0] });
        ik.g.setAttribute("transform", "translate(-360 0)");
        const y = V.yazi(g, { metin: m, x: -290, y: 20, boyut: boyutAyarla(m, 54, 40), genislik: 690, hiza: "sol", agirlik: 700, golge: false });
        return { g, ik, y };
      });
      const adim = Math.min(1.1, Math.max(0.55, (o.sure - 2.2) / Math.max(1, maddeler.length)));
      r.ciz = (t) => {
        r.baslik.anim(t, 0.15, "bulanik");
        r.satirlar.forEach((x, i) => V.yer(x.g, t, { x: ORTA, y: bas + i * ara, bas: 0.7 + i * adim, giris: "yukari", gs: 0.5 }));
      };
      r.devir = () => (r.satirlar.length ? r.satirlar[r.satirlar.length - 1].ik.g : r.baslik.g);
    },

    yuzde(o, s, r) {
      const vurgu = o.vurgu;
      const hedef = Math.max(0, Math.min(100, Number(String(V.metin(o.yuzde) ?? 0).replace(/[^\d.,]/g, "").replace(",", ".")) || 0));
      r.baslik = V.yazi(s.ust, { metin: o.baslik, x: ORTA, y: 400, boyut: boyutAyarla(o.baslik, 84, 60), genislik: 920, degrade: true });
      r.halka = V.halka(s.kamera, { r: 250, kalinlik: 56, renk: vurgu });
      r.sayi = V.buyukSayi(s.kamera, { boyut: 150, renk: "#ffffff" });
      if (o.alt) r.altY = V.yazi(s.ust, { metin: o.alt, x: ORTA, y: 1250, boyut: boyutAyarla(o.alt, 58, 44), genislik: 880, agirlik: 700 });
      r.ciz = (t) => {
        r.baslik.anim(t, 0.15, "bulanik");
        V.yer(r.halka.g, t, { x: ORTA, y: 840, bas: 0.3, giris: "buyu", gs: 0.7 });
        V.yer(r.sayi.g, t, { x: ORTA, y: 840, bas: 0.4, giris: "solma" });
        const p = V.p(t, 0.5, Math.min(1.8, o.sure * 0.4), "iki");
        r.halka.ayarla((hedef / 100) * p);
        r.sayi.yaz((V.dil === "tr" ? "%" : "") + Math.round(hedef * p) + (V.dil === "tr" ? "" : "%"));
        r.altY && r.altY.anim(t, 1.3, "bulanik");
      };
      r.devirXY = { x: ORTA, y: 840 };
    },

    grafik(o, s, r) {
      const vurgu = o.vurgu;
      let d = (o.degerler || []).map(Number).filter((x) => isFinite(x));
      if (d.length < 2) d = [1, 2, 3, 5];
      r.baslik = V.yazi(s.ust, { metin: o.baslik, x: ORTA, y: 380, boyut: boyutAyarla(o.baslik, 84, 60), genislik: 920, degrade: true });
      r.kap = V.g(s.kamera);
      r.grafik = V.cizgiGrafik(r.kap, { degerler: d, genislik: 800, yukseklik: 520, renk: vurgu, en_az: Math.min(0, ...d) });
      const et = (m, i, hiza) => {
        if (!m) return null;
        const n = r.grafik.nokta(i);
        return V.yazi(r.kap, { metin: m, x: n.x, y: n.y - 50, boyut: 46, hiza, agirlik: 800, genislik: 420 });
      };
      r.solE = et(o.sol_etiket, 0, "sol");
      r.sagE = et(o.sag_etiket, d.length - 1, "sag");
      r.ciz = (t) => {
        r.baslik.anim(t, 0.15, "bulanik");
        V.yer(r.kap, t, { x: 140, y: 1170, bas: 0.3, giris: "solma" });
        const p = V.p(t, 0.5, Math.max(1.5, o.sure * 0.5), "iki");
        r.grafik.ayarla(p);
        r.solE && r.solE.anim(t, 0.6, "bulanik");
        r.sagE && r.sagE.anim(t, 0.5 + Math.max(1.5, o.sure * 0.5), "bulanik");
      };
      r.devirXY = { x: 940, y: 650 };
    },

    alinti(o, s, r) {
      const vurgu = o.vurgu;
      r.tirnak = V.g(s.kamera);
      const te = V.el("text", { x: 0, y: 150, "text-anchor": "middle", "font-size": 380, "font-weight": 900, "font-family": "Nunito, sans-serif", fill: vurgu, opacity: 0.85 }, r.tirnak);
      te.textContent = "“";
      r.metin = V.yazi(s.ust, { metin: o.alinti, x: ORTA, y: 880, boyut: boyutAyarla(o.alinti, 80, 64), genislik: 900, agirlik: 800, satir: 1.25 });
      if (o.kim) r.kim = V.yazi(s.ust, { metin: o.kim, x: ORTA, y: 1210, boyut: 46, renk: vurgu, genislik: 880, agirlik: 700 });
      r.ciz = (t) => {
        V.yer(r.tirnak, t, { x: ORTA, y: 520, bas: 0.1, giris: "zipla", bekle: "suz" });
        r.metin.anim(t, 0.45, "bulanik");
        r.kim && r.kim.anim(t, 0.6 + Math.min(2, String(V.metin(o.alinti)).split(" ").length * 0.075), "bulanik");
      };
      r.devir = () => r.tirnak;
    },

    kapanis(o, s, r) {
      const vurgu = o.vurgu;
      r.daire = V.el("circle", { r: 230, fill: vurgu, opacity: 0.16 }, s.kamera);
      r.ikon = V.ikon(s.kamera, o.ikon || "kalp", { boyut: 300, renk: vurgu, ikinci: o.arka[0] });
      r.baslik = V.yazi(s.ust, { metin: o.baslik, x: ORTA, y: 1110, boyut: boyutAyarla(o.baslik, 96, 64), genislik: 920, degrade: true });
      if (o.alt) r.altY = V.yazi(s.ust, { metin: o.alt, x: ORTA, y: 1250, boyut: boyutAyarla(o.alt, 54, 42), renk: "#ffffff", genislik: 880, agirlik: 700 });
      if (o.kaynak) r.kaynak = V.yazi(s.ust, { metin: o.kaynak, x: ORTA, y: 1740, boyut: 30, renk: "#ffffff", genislik: 900, agirlik: 600, golge: false });
      r.ciz = (t) => {
        V.yer(r.daire, t, { op: 0.16, x: ORTA, y: 760, bas: 0.1, giris: "buyu", gs: 0.8, bekle: "nabiz", nabiz: 0.05 });
        V.yer(r.ikon.g, t, { x: ORTA, y: 760, bas: 0.3, giris: "zipla", bekle: "nabiz", nabiz: 0.06 });
        r.baslik.anim(t, 0.55, "bulanik");
        r.altY && r.altY.anim(t, 0.95, "bulanik");
        if (r.kaynak) { r.kaynak.anim(t, 1.2, "solma"); r.kaynak.g.setAttribute("opacity", (0.6 * Math.min(1, Math.max(0, (t - 1.2) / 0.6))).toFixed(3)); }
      };
      r.devir = () => r.ikon.g;
    },
  };
  SABLON.ozel = SABLON.ikon;           // Claude'a yazdırılacak sahnenin yer tutucusu

  window.S = {
    sablonlar: Object.keys(SABLON),
    sahne(ad, o) {
      const yap = SABLON[ad] || SABLON.ikon;
      if (!SABLON[ad]) V.uyar(`Bilinmeyen şablon: ${ad} (olanlar: ${Object.keys(SABLON).join(", ")})`);
      o = Object.assign({ sure: 5, arka: ["#0b1430", "#1b2a5e"], vurgu: "#ffd166", ikinci: "#3ec7c0", giris: "devir", cikis: "devir" }, o);
      const r = {};
      let zerre = null;
      const tanim = {
        sure: o.sure, arka: o.arka, giris: o.giris, cikis: o.cikis,
        kur(s) { zerre = ortak(o, s); yap(o, s, r); },
        ciz(t, s) {
          V.itme(t, { yakin: o.yakin ?? 1.06, hedefY: 0.48 });
          zerre && zerre.guncelle(t);
          r.ciz(t);
        },
      };
      if (o.cikis === "devir") {
        const nokta = { grafik: { x: 940, y: 650, r: 60 }, yuzde: { x: ORTA, y: 840, r: 220 } }[ad];
        tanim.devir = nokta ? Object.assign({ renk: o.vurgu, sure: 1.05 }, nokta)
          : { oge: () => (r.devir ? r.devir() : null), sure: 1.05 };
      }
      V.sahne(tanim);
    },
  };
})();
