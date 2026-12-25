/* Biznes ilovasi — Pro egasining o'z do'koni; bepul odamga xuddi shu ekranlar
   NAMUNA ma'lumot bilan. Namunada serverga hech narsa ketmaydi: `ol()` javobni
   shu fayldagi `NAMUNA` dan oladi, ya'ni ko'rsatish kodi bitta.
   Himoya qoidalari admin paneldan (WEB_PANEL.md), har biri o'z joyida izohlangan. */
'use strict';
(() => {
const WA = window.Telegram && window.Telegram.WebApp;
// Telegram skripti oddiy brauzerda ham `WebApp` yasaydi — haqiqiysi `initData` li.
const tg = WA && WA.initData ? WA : null;
const $ = (id) => document.getElementById(id);
/* Bitta bo'lakdagi xato butun ilovani o'ldirmasin. */
function qism(nom, fn) { try { return fn(); } catch (e) { console.error('[ilova] ' + nom, e); return undefined; } }
const versiya = (v) => !!tg && typeof tg.isVersionAtLeast === 'function' && tg.isVersionAtLeast(v);

/* ══ HTML — FAQAT h`…` ORQALI ══════════════════════════════════════
   ⛔️ Mijozning ismi va xabarini begona odam yozgan. h`…` ichidagi HAR ${…}
   o'zi ekranlanadi; ekranlanmaydigani — boshqa h`…` natijasi. Sahifaga esa
   faqat `qoy()` yozadi va oddiy satrni rad etadi: `x()` ni unutib
   qo'yish mumkin emas (`test_web_ega.py` 10). */
class Html { constructor(s) { this.s = s; } }
const x = (s) => String(s).replace(/[&<>"'`]/g, (c) => `&#${c.charCodeAt(0)};`);
const bolak = (v) => (v instanceof Html ? v.s : Array.isArray(v) ? v.map(bolak).join('') : v === null || v === undefined || v === false ? '' : x(v));
const h = (q, ...v) => new Html(q.reduce((a, s, i) => a + bolak(v[i - 1]) + s));
function qoy(e, html) {
  if (!(html instanceof Html)) throw new TypeError('faqat h`` natijasi');
  e.innerHTML = html.s;
}

// U+00A0: «890 000» qator oxirida ikkiga bo'linmasin.
const son = (n) => String(n).replace(/\D/g, '').slice(0, 10).replace(/\B(?=(\d{3})+$)/g, '\u00a0');
const oddiyJoy = (s) => String(s).replace(/\u00a0/g, ' ');
const SOM = 'so‘m';
const birlik = (m) => (m.birlik === '$' ? '$' : SOM);
const katta = (s) => (s ? s[0].toUpperCase() + s.slice(1) : '');

const S = { men: {}, namuna: false, kirdi: false, tab: 'bugun', d: {}, xom: {}, vaqt: {}, joy: {}, narx: {}, nom: '', soat: null, karta: null, yopiq: false,
  filtr: { soz: '', tur: '', kop: 100 }, qoralama: new Map(), navbat: {} };

const ikon = (d) => h`<svg class="ikon" viewBox="0 0 24 24" aria-hidden="true">${d}</svg>`;
const I = {
  bugun: h`<circle cx="12" cy="12" r="8.500"/><path d="M12 7v5l3.500 2"/>`,
  mijozlar: h`<circle cx="9" cy="8" r="3.500"/><path d="M2.500 20c.6-3.600 3.100-5.500 6.500-5.500s5.900 1.900 6.500 5.500M16 4.800a3.500 3.500 0 0 1 0 6.400M18.500 15c1.700.8 2.700 2.500 3 5"/>`,
  biznesim: h`<path d="M4 9.500 5.500 4h13L20 9.500M4 9.500a2.700 2.700 0 0 0 5.300 0 2.700 2.700 0 0 0 5.400 0 2.700 2.700 0 0 0 5.300 0M5.500 12.500V20h13v-7.500M10 20v-4.500h4V20"/>`,
  ong: h`<path d="M9 5l7 7-7 7"/>`, qidir: h`<circle cx="11" cy="11" r="6.500"/><path d="M16 16l4.500 4.500"/>`,
  fayl: h`<path d="M12 4v11M7.500 11l4.500 4.500 4.500-4.500M5 20h14"/>`, plus: h`<path d="M12 5v14M5 12h14"/>`,
  tel: h`<path d="M6 3.500h3l1.500 4.500-2 1.500a12 12 0 0 0 6 6l1.500-2 4.500 1.500v3a2 2 0 0 1-2 2A16.500 16.500 0 0 1 4 5.500a2 2 0 0 1 2-2z"/>`,
  chat: h`<path d="M4 5h16v11H10l-5 4v-4H4z"/>`, yubor: h`<path d="M12 19V5M6 11l6-6 6 6"/>`,
  oyna: h`<path d="M8 5v14l11-7z"/>`, bor: h`<path d="M5 12.500l4.500 4.500L19 7.500"/>`, toxta: h`<path d="M8 5v14M16 5v14"/>`,
};

/* ══ NAMUNA ════════════════════════════════════════════════════════ */
const NAMUNA = (() => {
  const V = [
    [0, '00:34', 'Zuhra', 'palto 48 razmer bormi?', 'Ha, bor. Narxi 890 000 so‘m.'],
    [1, '01:12', 'Akmal', 'sviter qanaqa rangda?', 'Kulrang va qora rangda bor.'],
    [2, '02:17', 'Nigora', 'oq ko‘ylak 40 razmer bormi?', 'Ha, bor. Narxi 189 000 so‘m.'],
    [5, '05:48', 'Rustam', 'nechada ochilasizlar?', 'Har kuni 09:00 da ochamiz.'],
    [6, '06:50', 'Shahlo', 'yetkazib berasizlarmi?', 'Ha, Toshkent bo‘ylab 25 000 so‘m.'],
    [7, '07:26', 'Olim', 'jun sviter qancha?', 'Jun sviter 320 000 so‘m.'],
    [8, '08:41', 'Laylo', 'do‘kon qayerda?', 'Chilonzorda, 9-mavzeda.'],
    [9, '09:15', 'Farruh', 'nechagacha ochiqsizlar?', 'Bugun soat 20:00 gacha.'],
    [10, '10:22', 'Zilola', 'palto 46 razmer bormi?', 'Ha, 46 va 48 razmerlari bor.'],
    [11, '11:05', 'Sardor', 'ulgurji olsam qancha tushadi?', 'Buni aniqlab, sizga yozaman.', 1],
    [12, '12:31', 'Jasur', 'qora sviter bormi?', 'Ha, bor. Narxi 320 000 so‘m.'],
    [13, '13:48', 'Madina', 'paltoni yetkazib berasizmi?', 'Ha, Toshkent bo‘ylab 25 000 so‘m.'],
    [14, '14:20', 'Dilnoza', '44 razmeri ham bormi?', 'Buni aniqlab, sizga yozaman.', 1],
    [15, '15:10', 'Umida', 'oq ko‘ylak qancha?', 'Oq ko‘ylak 189 000 so‘m.'],
  ];
  const soni = [4, 3, 1, 0, 0, 1, 2, 3, 3, 5, 7, 4, 7, 5, 4, 1];
  const ochiq = Array.from({ length: 24 }, (_, h) => h >= 9 && h < 20);
  const voqealar = {};
  for (const [h, vaqt, ism, savol, javob, uzat] of V) voqealar[h] = { vaqt, ism, savol, javob, uzat: !!uzat, ochiq: ochiq[h] };
  const odam = (chat_id, ism, tur, qiziqish, vaqt, tel, kut) => ({ chat_id, ism, tur, qiziqish, vaqt, tel, kut: !!kut });
  const mijozlar = [
    odam('1', 'Dilnoza', 'Oq ko‘ylak', 'Oq ko‘ylak, 44 razmer', '14:20', '+998900001234', 1),
    odam('2', 'Sardor', 'Qishki palto', 'Qishki palto, ulgurji narx', '11:05', '+998900007782', 1),
    odam('3', 'Umida', 'Oq ko‘ylak', 'Oq ko‘ylak narxi', '15:10', ''),
    odam('4', 'Madina', 'Yetkazish', 'Paltoni yetkazib berish', '13:48', '+998900004410'),
    odam('5', 'Jasur', 'Jun sviter', 'Jun sviter, qora', '12:31', ''),
    odam('6', 'Zilola', 'Qishki palto', 'Qishki palto, 46 razmer', '10:22', '+998900003051'),
    odam('7', 'Olim', 'Jun sviter', 'Jun sviter narxi', '07:26', ''),
    odam('8', 'Shahlo', 'Yetkazish', 'Toshkent bo‘ylab yetkazish', '06:50', '+998900009926'),
    odam('9', 'Nigora', 'Oq ko‘ylak', 'Oq ko‘ylak, 40 razmer', '02:17', ''),
  ];
  let kutayotgan = [
    { id: 1, chat_id: '1', ism: 'Dilnoza', savol: '44 razmeri ham bormi?', vaqt: '14:20' },
    { id: 2, chat_id: '2', ism: 'Sardor', savol: 'ulgurji olsam qancha tushadi?', vaqt: '11:05' }];
  let qatorlar = [
    { i: 9, tur: 'malumot', kalit: 'nomi', nom: 'Nomi', prefiks: 'Do‘kon nomi: ', qiymat: 'Nafosat kiyim' },
    { i: 0, tur: 'mahsulot', nom: 'Qishki palto', narx: '890 000', birlik: 'so\'m', izoh: '46, 48 razmer', matn: 'Qishki palto — 890 000 so‘m (46, 48 razmer)' },
    { i: 1, tur: 'mahsulot', nom: 'Oq ko‘ylak', narx: '189 000', birlik: 'so\'m', izoh: '40, 42, 46 razmer', matn: 'Oq ko‘ylak — 189 000 so‘m (40, 42, 46 razmer)' },
    { i: 2, tur: 'mahsulot', nom: 'Jun sviter', narx: '320 000', birlik: 'so\'m', izoh: 'kulrang, qora', matn: 'Jun sviter — 320 000 so‘m (kulrang, qora)' },
    { i: 3, tur: 'malumot', kalit: 'yetkazish', nom: 'Yetkazish', prefiks: 'Yetkazib berish: ', qiymat: 'Toshkent bo‘ylab 25 000 so‘m' },
    { i: 4, tur: 'malumot', kalit: 'manzil', nom: 'Manzil', prefiks: 'Manzil: ', qiymat: 'Chilonzor, 9-mavze' },
    { i: 5, tur: 'malumot', kalit: 'vaqt', nom: 'Ish vaqti', prefiks: 'Ish vaqti: ', qiymat: 'Har kuni 09:00–20:00' }];
  const suhbat = (id) => {
    const m = mijozlar.find((o) => o.chat_id === id) || mijozlar[0];
    const v = V.find((q) => q[2] === m.ism);
    return [{ mijoz: true, matn: 'Assalomu alaykum!', kun: 'Bugun', soat: v[1] }, { mijoz: false, matn: 'Va alaykum assalom! Qanday yordam beray?', kun: 'Bugun', soat: v[1] },
      { mijoz: true, matn: v[3], kun: 'Bugun', soat: v[1] }, { mijoz: false, matn: v[4], kun: 'Bugun', soat: v[1] }];
  };
  return (yol, tana) => {
    if (yol === 'bugun') {
      return { hozir: 15, ochiq, voqealar, avto: 48, tasdiq: 0, yopiqda: 17, oy: 'dekabr', oy_javob: 1184, oy_mijoz: 212,
        nomi: S.nom, bilim_bor: true, kutayotgan, sana: '',
        kunlar: [31, 38, 35, 44, 52, 47, 40, 58, 61, 55, 63, 72, 66, 48].map((soni, i) => ({ soni, kun: `${i + 12}-dekabr` })),
        soatlar: Array.from({ length: 24 }, (_, h) => ({ soni: soni[h] || 0, uzat: h === 11 || h === 14 })) };
    }
    if (yol === 'mijozlar') {
      return { mijozlar: mijozlar.map((m) => ({ ...m, savol: (kutayotgan.find((k) => k.chat_id === m.chat_id) || {}).savol || '' })), pufaklar: [{ nom: 'Qishki palto', soni: 64 }, { nom: 'Oq ko‘ylak', soni: 48 },
        { nom: 'Jun sviter', soni: 31 }, { nom: 'Yetkazish', soni: 22 }] };
    }
    if (yol === 'biznesim') {
      if (tana) {
        for (const a of tana.amallar) {
          if ('yangi' in a) qatorlar.push({ i: Math.max(...qatorlar.map((q) => q.i)) + 1, tur: 'mahsulot', nom: a.yangi.nom, narx: a.yangi.narx, birlik: 'so\'m', izoh: a.yangi.izoh, matn: `${a.yangi.nom} — ${a.yangi.narx} so‘m` });
          else if ('qosh' in a) {
            const q = QOSHILADI.find((o) => a.qosh.startsWith(o[2])), i = Math.max(...qatorlar.map((o) => o.i)) + 1;
            qatorlar.push(q ? { i, tur: 'malumot', kalit: q[0], nom: q[1], prefiks: q[2], qiymat: a.qosh.slice(q[2].length), matn: a.qosh } : { i, tur: 'boshqa', matn: a.qosh });
          }
          else if (a.ochir) qatorlar = qatorlar.filter((q) => q.i !== a.i);
          else qatorlar = qatorlar.map((q) => (q.i !== a.i ? q : 'narx' in a ? { ...q, narx: a.narx } : { ...q, matn: a.matn, qiymat: q.prefiks ? a.matn.replace(q.prefiks, '') : a.matn }));
        }
      }
      return { versiya: '', belgi: 300, chegara: 4000, qatorlar };
    }
    const [, id, amal] = yol.split('/');
    if (amal === 'javob') {
      kutayotgan = kutayotgan.filter((k) => k.chat_id !== id);
      mijozlar.forEach((m) => { if (m.chat_id === id) m.kut = false; });
      return { ok: true, eslab: tana.id !== null };
    }
    if (amal === 'bot') return { ok: true, yoniq: tana.yoniq };
    if (id && !amal) {
      const m = mijozlar.find((o) => o.chat_id === id), k = kutayotgan.find((q) => q.chat_id === id);
      return { ism: m.ism, tel: m.tel, qiziqish: m.qiziqish, havola: '', kanal: 'Telegram', bot_yoniq: true, yozsa_boladi: true, suhbat: suhbat(id),
        savol: k ? { id: k.id, matn: k.savol, vaqt: k.vaqt, qoralama: false, tayyor: id === '1' ? ['Ha, 44 razmeri ham bor.', '44 razmeri hozircha yo‘q.'] : ['Ulgurji 10 tadan boshlab, donasi 750 000 so‘m.'] } : null };
    }
    return { ok: true };
  };
})();

/* ══ SERVER ════════════════════════════════════════════════════════ */
class Xato extends Error { constructor(matn, q = {}) { super(matn); Object.assign(this, { tana: {} }, q); } }

async function ol(yol, tana) {
  if (S.namuna) return structuredClone(NAMUNA(yol, tana));
  const bekor = new AbortController(), soat = setTimeout(() => bekor.abort(), 30000);
  let r;
  try {
    r = await fetch('/api/ega/' + yol, {
      method: tana ? 'POST' : 'GET', body: tana ? JSON.stringify(tana) : undefined, signal: bekor.signal, credentials: 'omit', cache: 'no-store',
      headers: { 'X-Telegram-Init-Data': tg ? tg.initData : '', ...(tana ? { 'Content-Type': 'application/json' } : {}) },
    });
  } catch {
    // ⚠️ Javob kelmadi ≠ bajarilmadi: so'rov serverga yetgan bo'lishi mumkin.
    throw new Xato('Internet uzildi. Ulanishni tekshirib, qayta urinib ko‘ring.', { noaniq: true });
  } finally { clearTimeout(soat); }
  const j = await r.json().catch(() => ({}));
  if (r.ok) return j;
  // Eskirgan imzo «Qayta urinish» bilan tuzalmaydi — aniq aytib, yopishni taklif qilamiz.
  if (r.status === 401) { darvoza('Sahifa eskirdi', 'Ilova uzoq ochiq turgan. Yopib, botdan qayta oching.', 'Ilovani yopish', yop); throw new Xato('Sahifa eskirdi.', { jim: true }); }
  if (r.status === 403) { darvoza('Ilova hali ochilmagan', 'Bu akkaunt uchun ilova hozircha yopiq.', 'Yopish', yop); throw new Xato('Ilova yopiq.', { jim: true }); }
  if (r.status === 402) { boshla(); throw new Xato('Pro muddati tugagan. Endi namuna ko‘rsatilyapti.'); }
  // 502 — ikki xil: bizniki (Telegram rad etdi, `error` bor) va Railway'niki (javob yo'q, natija noma'lum).
  const noaniq = r.status >= 500 && !(r.status === 502 && j.error);
  throw new Xato(noaniq ? 'Serverda xato chiqdi. Birozdan keyin qayta urinib ko‘ring.' : j.error || 'Bajarilmadi. Qayta urinib ko‘ring.',
    { tana: j, noaniq });
}
/* Kechikkan eski javob yangisining ustiga yozilmasin. */
const navbatOl = (k) => (S.navbat[k] = (S.navbat[k] || 0) + 1);

/* Tugma birinchi `await` dan OLDIN o'chadi: ikki bosish ikki so'rov bo'lmasin
   (server ham tekshiradi: `@bir_marta`, savolni atomik egallash). */
async function band(tugma, ish) {
  if (tugma.disabled) return;
  tugma.disabled = true;
  try { await ish(); } catch (e) { xatoAyt(e); } finally { tugma.disabled = false; }
}
function xatoAyt(e) {
  if (!(e instanceof Xato)) { console.error('[ilova]', e); e = new Xato('Kutilmagan xato. Ilovani yopib, qayta oching.'); }
  if (!e.jim) toast(e.message, { xato: true });
}

/* ══ TELEGRAM ══════════════════════════════════════════════════════ */
/* Tema Telegram'dan; tepa va past ranglari CSS o'zgaruvchisining hisoblangan qiymati. */
function tema() {
  const t = tg && tg.colorScheme;
  if (t === 'light' || t === 'dark') document.documentElement.dataset.tema = t;
  if (!tg) return;
  const st = getComputedStyle(document.documentElement);
  sarlavha = '?'; tepaHolati();
  qism('rang', () => tg.setBackgroundColor(st.getPropertyValue('--void').trim()));
  qism('rang', () => versiya('7.10') && tg.setBottomBarColor(st.getPropertyValue('--void').trim()));
}
function olcham() {
  const d = document.documentElement.style, a = (tg && tg.safeAreaInset) || {}, b = (tg && tg.contentSafeAreaInset) || {};
  if (tg && tg.viewportStableHeight) d.setProperty('--vh', tg.viewportStableHeight + 'px');
  const tepa = (a.top || 0) + (b.top || 0), past = (a.bottom || 0) + (b.bottom || 0);
  if (tepa) d.setProperty('--tepa', tepa + 'px');
  if (past) d.setProperty('--past', past + 'px');
  // iPhone klaviaturasi sahifani qisqartirmaydi, ustiga chiqadi: varaq o'shancha ko'tariladi.
  const v = window.visualViewport;
  const klav = v ? Math.max(0, Math.round(window.innerHeight - v.height - v.offsetTop)) : 0;
  d.setProperty('--klav', (klav > 80 && v.scale === 1 ? klav : 0) + 'px');
}
function titroq(tur) {
  if (!tg || !tg.HapticFeedback) return;
  qism('titroq', () => (tur === 'tanlov' ? tg.HapticFeedback.selectionChanged()
    : tur === 'ok' ? tg.HapticFeedback.notificationOccurred('success')
      : tur === 'xato' ? tg.HapticFeedback.notificationOccurred('error') : tg.HapticFeedback.impactOccurred(tur || 'light')));
}
function yop() { if (tg) tg.close(); else location.reload(); }

let mbBosildi = null;
/* Narx saqlash — Telegram'ning pastki tugmasi, faqat o'zgarish bor paytda. */
function asosiyTugma() {
  const bor = Object.keys(S.narx).length > 0;
  qism('yopish', () => (bor || [...S.qoralama.values()].some(Boolean) ? tg && tg.enableClosingConfirmation() : tg && tg.disableClosingConfirmation()));
  if (!tg || !tg.MainButton) return;
  qism('mainbutton', () => {
    if (!bor || S.tab !== 'biznesim' || !$('varaq').hidden || S.yopiq) { tg.MainButton.hide(); return; }
    if (!mbBosildi) { mbBosildi = narxSaqla; tg.MainButton.onClick(mbBosildi); }
    tg.MainButton.setText('Narxlarni saqlash'); tg.MainButton.show();
  });
}
function orqaTugma() {
  if (tg && tg.BackButton) qism('orqa', () => ($('varaq').hidden || S.yopiq ? tg.BackButton.hide() : tg.BackButton.show()));
}

let toastSoati, bekorFn = null;
function toast(matn, { xato = false, bekor = null } = {}) {
  $('toast-matn').textContent = matn; bekorFn = bekor; $('toast-bekor').hidden = !bekor;
  $('toast').className = 'toast on' + (xato ? ' xato' : '');
  clearTimeout(toastSoati); toastSoati = setTimeout(toastYop, xato || bekor ? 6000 : 3000);
  titroq(xato ? 'xato' : 'ok');
}
function toastYop() { clearTimeout(toastSoati); $('toast').classList.remove('on'); bekorFn = null; }

function korsat(kim) { for (const id of ['yuklash', 'xato', 'qulf', 'ilova']) $(id).hidden = id !== kim; }
function darvoza(nom, matn, tugma, fn) {
  varaqYop(true); $('xato-nom').textContent = nom; $('xato-matn').textContent = matn;
  $('xato-tugma').textContent = tugma; $('xato-tugma').hidden = !tugma; $('xato-tugma').onclick = fn; korsat('xato');
}

/* ══ YUZ / BARMOQ QULFI ════════════════════════════════════════════
   Ochiq telefon boshqa odam qo'lida bo'lsa server buni bilmaydi — imzo o'sha
   akkauntniki. Panelda qulf birinchi ochilishda so'raladi, bu yerda egasi
   o'zi yoqadi (Biznesim → «Shu telefon»). ⛔️ Yoqilgan qulf biometriya
   o'chirilsa ham OCHILMAYDI: aks holda aylanib o'tish yo'li o'sha bo'lardi. */
const QULF = 'biznes_qulf', QULF_MUDDAT = 60000;
let BM = null, qulfBor = false, chetda = 0;

const bmTayyor = () => new Promise((hal) => {
  const bm = tg && ['ios', 'android'].includes(tg.platform) && versiya('7.2') ? tg.BiometricManager : null;
  if (!bm || typeof bm.init !== 'function') { hal(null); return; }
  const t = setTimeout(() => hal(null), 4000);
  try { bm.init(() => { clearTimeout(t); hal(bm.isInited ? bm : null); }); } catch { clearTimeout(t); hal(null); }
});
/* CloudStorage: satr, `null` — o'qilmadi/yozilmadi. */
const bulut = (qiymat) => new Promise((hal) => {
  if (!versiya('6.9') || !tg.CloudStorage) { hal(null); return; }
  const t = setTimeout(() => hal(null), 4000);
  const tamom = (xato, j) => { clearTimeout(t); hal(xato ? null : qiymat === undefined ? j || '' : 'ok'); };
  try { if (qiymat === undefined) tg.CloudStorage.getItem(QULF, tamom); else tg.CloudStorage.setItem(QULF, qiymat, tamom); } catch { clearTimeout(t); hal(null); }
});
const mahalliy = (k, q) => { try { if (q === undefined) return localStorage.getItem(k) || ''; localStorage.setItem(k, q); } catch { /* yopiq */ } return ''; };
const bioNomi = () => { const ios = tg.platform === 'ios', t = BM && BM.biometricType; return t === 'face' ? (ios ? 'Face ID' : 'Yuz') : t === 'finger' ? (ios ? 'Touch ID' : 'Barmoq izi') : 'Biometriya'; };
const bmSora = () => new Promise((hal) => { try { BM.requestAccess({ reason: 'Biznes ilovasini qulflash' }, (ok) => hal(!!ok)); } catch { hal(false); } });
const bmTasdiqla = () => new Promise((hal) => { try { BM.authenticate({ reason: 'Biznes ilovasini ochish' }, (ok) => hal(!!ok)); } catch { hal(false); } });

function qulfChiz(holat) {
  const n = bioNomi();
  $('qulf-nom').textContent = 'Ilova qulflangan';
  $('qulf-matn').textContent = holat === 'yoq' ? `${n} telefonda o‘chiq. Telefon sozlamalarida Telegram uchun yoqing va qayta tekshiring.`
    : holat === 'ruxsat' ? `Telegram’ga ${n} uchun ruxsat berilmagan. Sozlamalarda yoqing va qayta tekshiring.`
      : holat === 'rad' ? `${n} tasdiqlanmadi. Qayta urinib ko‘ring.` : `${n} bilan tasdiqlang.`;
  $('qulf-och').textContent = holat === 'yoq' || holat === 'ruxsat' ? 'Qayta tekshirish' : `${n} bilan ochish`;
  $('qulf-och').disabled = holat === 'kut'; $('qulf-sozlama').hidden = holat !== 'ruxsat';
  korsat('qulf');
}
let qulfHal = null;
async function qulfUrin() {
  if (!BM || !BM.isBiometricAvailable) { qulfChiz('yoq'); return; }
  // Telegram oynasi javobsiz qolsa ham tugma qayta yonadi — odam qamalib qolmasin.
  qulfChiz('kut');
  const t = setTimeout(() => { $('qulf-och').disabled = false; }, 15000);
  if (!BM.isAccessGranted && (BM.isAccessRequested || !await bmSora())) { clearTimeout(t); qulfChiz('ruxsat'); return; }
  const ok = await bmTasdiqla(); clearTimeout(t);
  if (!ok) { qulfChiz('rad'); return; }
  titroq('ok'); S.yopiq = false;
  if (qulfHal) { const f = qulfHal; qulfHal = null; f(); }
}
const qulfKut = () => new Promise((hal) => { qulfHal = hal; S.yopiq = true; asosiyTugma(); orqaTugma(); qulfUrin().catch(() => qulfChiz('rad')); });
async function qaytdi() {
  const uzoq = chetda && Date.now() - chetda > QULF_MUDDAT; chetda = 0;
  if (S.yopiq || $('ilova').hidden) return;
  if (qulfBor && uzoq) {
    const varaqli = !$('varaq').hidden;
    $('varaq').hidden = $('parda').hidden = true;             // yozishma qulf ortida ko'rinmasin
    await qulfKut();
    korsat('ilova'); $('varaq').hidden = $('parda').hidden = !varaqli; asosiyTugma(); orqaTugma();
  }
  // Telegram'dan qaytganda eski raqam turmasin. Yozilayotgan narsa bo'lsa — tegilmaydi.
  yangila();
}
async function qulfAlmash(t) {
  const n = bioNomi(), yoq = !qulfBor;
  if (!BM.isBiometricAvailable) throw new Xato(`${n} telefonda yoqilmagan.`);
  if (!BM.isAccessGranted && (BM.isAccessRequested || !await bmSora())) { qism('sozlama', () => BM.openSettings()); throw new Xato(`Avval ${n} uchun ruxsat bering.`); }
  // Ikkala yo'nalishda ham avval tasdiq: o'chirishni faqat egasi qila olsin.
  if (!await bmTasdiqla()) throw new Xato(`${n} tasdiqlanmadi.`);
  if (await bulut(yoq ? '1' : '0') === null) throw new Xato('Telegram sozlamani saqlamadi. Internetni tekshiring.');
  mahalliy(QULF, yoq ? '1' : '0'); qulfBor = yoq;
  t.setAttribute('aria-pressed', String(yoq)); toast(yoq ? `${n} qulfi yoqildi` : `${n} qulfi o‘chirildi`);
}

/* ══ BO'LIMLAR ═════════════════════════════════════════════════════ */
const NOMLAR = { bugun: 'Bugun', mijozlar: 'Mijozlar', biznesim: 'Biznesim' };
/* Kutayotganlar — ikki javobdan YANGISIDAN: biri eskirgan bo'lsa belgi yolg'on ko'rsatardi. */
function kutganlar() {
  const b = S.d.bugun, m = S.d.mijozlar;
  return m && (!b || (S.vaqt.mijozlar || 0) > (S.vaqt.bugun || 0)) ? m.mijozlar.filter((o) => o.kut) : b ? b.kutayotgan : [];
}

/* Bir marta chiziladi, keyin faqat belgilanadi: aks holda tanlov sirg'alib o'tmasdi. */
function navChiz() {
  const nav = $('nav'), n = kutganlar().length;
  if (!nav.children.length) qoy(nav, h`${Object.entries(NOMLAR).map(([k, nom]) => h`<button type="button" data-tab="${k}">${ikon(I[k])}<span>${nom}</span></button>`)}<b class="soni" id="soni" hidden></b>`);
  nav.querySelectorAll('button').forEach((e) => { if (e.dataset.tab === S.tab) e.setAttribute('aria-current', 'page'); else e.removeAttribute('aria-current'); });
  nav.style.setProperty('--n', Object.keys(NOMLAR).indexOf(S.tab));
  $('soni').hidden = !n; $('soni').textContent = n; $('soni').setAttribute('aria-label', `${n} kishi javob kutyapti`);
}
/* Brauzer bekor qilgan o'tish va'dalarini rad etadi — ushlanmasa konsolda istisno qoladi. */
function otish(fn) {
  if (!document.startViewTransition || matchMedia('(prefers-reduced-motion: reduce)').matches) { fn(); return; }
  try { const v = document.startViewTransition(fn); for (const k of ['ready', 'finished', 'updateCallbackDone']) if (v[k]) v[k].catch(() => {}); } catch { fn(); }
}
function och(tab, sozla) {
  if (tab === S.tab && !$('s-' + tab).hidden && !sozla) { scrollTo({ top: 0, behavior: 'smooth' }); return; }
  oynaToxta(); S.joy[S.tab] = scrollY; S.tab = tab;
  if (sozla) sozla();
  otish(() => {
    for (const k of Object.keys(NOMLAR)) $('s-' + k).hidden = k !== tab;
    navChiz(); scrollTo(0, sozla ? 0 : S.joy[tab] || 0); tepaHolati();
  });
  asosiyTugma();
  if (S.d[tab] && sozla) CHIZ[tab](S.d[tab]);
  if (!S.d[tab] || eskimi(tab)) yukla(tab);
}
/* ⛔️ Saqlanmagan narx turganda «Biznesim» o'zi qayta yuklanmaydi: yozilgani o'chib ketardi. */
const eskimi = (tab) => Date.now() - (S.vaqt[tab] || 0) > 60000 && !(tab === 'biznesim' && Object.keys(S.narx).length);

async function yukla(tab, jonli = false) {
  const n = navbatOl(tab), e = $('s-' + tab);
  if (!S.d[tab]) qoy(e, tab === 'bugun' ? h`<div class="osmon" data-payt="tun"><div class="b-katta"><div><h1>Bugun</h1><p>Yuklanmoqda</p></div></div><div class="halqa-bosh"></div></div>` : h`<div class="b-katta"><div><h1>${NOMLAR[tab]}</h1></div></div><div class="card"><div class="skelet"><i></i><i></i><i></i></div></div><div class="card"><div class="skelet"><i></i><i></i><i></i></div></div>`);
  try {
    const d = await ol(tab), xom = JSON.stringify(d), eski = kutganlar().map((k) => k.chat_id);
    if (n !== S.navbat[tab] || (tab === 'biznesim' && Object.keys(S.narx).length) || (jonli && bandmi())) return;
    S.vaqt[tab] = Date.now();
    if (S.d[tab] && S.xom[tab] === xom) return;             // hech narsa o'zgarmagan — ekran miltillamasin
    S.d[tab] = d; S.xom[tab] = xom; CHIZ[tab](d); navChiz(); tepaHolati();
    const yangi = jonli && kutganlar().find((k) => !eski.includes(k.chat_id));
    if (yangi) toast(`${yangi.ism} javobingizni kutyapti`);
  } catch (x_) {
    if (n !== S.navbat[tab] || x_.jim || (jonli && S.d[tab])) return;
    // Ma'lumot ekranda turibdi — uni xato bilan almashtirmaymiz, faqat aytamiz.
    if (S.d[tab]) { xatoAyt(x_); return; }
    if (!(x_ instanceof Xato)) console.error('[ilova]', x_);
    qoy(e, h`<div class="b-katta"><div><h1>${NOMLAR[tab]}</h1></div></div><div class="card holat-bosh"><b>Yuklanmadi</b><span>${x_ instanceof Xato ? x_.message : 'Kutilmagan xato.'}</span><button type="button" class="btn" data-qayta="${tab}">Qayta urinish</button></div>`);
  }
}
/* Ilova ochiq turganda yangi savol o'zi paydo bo'ladi. Odam nimadir qilayotgan bo'lsa — tegilmaydi. */
const bandmi = () => !$('varaq').hidden || !!oynaSoati || surish || yozyapti() || !!document.querySelector('.halqa.tanlov');
function jonliYangila() {
  if (document.hidden || S.namuna || S.yopiq || $('ilova').hidden) return;
  const k = S.karta;
  if (k) { if (k.ism && !k.matn && k.bosqich !== 'sora' && !yozyapti() && !$('varaq').querySelector('button:disabled')) kartaYukla(k, true, true); return; }
  if (S.tab !== 'biznesim' && S.d[S.tab] && !bandmi()) yukla(S.tab, true);
}
/* Biznesim qatnashmaydi: u yerda odam yozayotgan bo'lishi mumkin. */
function yangila() {
  if (S.yopiq || $('ilova').hidden) return;
  if (S.tab !== 'biznesim' && eskimi(S.tab)) yukla(S.tab);
  const k = S.karta;
  if (k && k.ism && !k.matn && k.bosqich !== 'sora' && Date.now() - k.vaqti > 60000) kartaYukla(k);
}
/* Tepa «Bugun»da osmonning davomi (Telegram sarlavhasi ham), osmon o'tib ketgach — oddiy. */
let sarlavha = '';
function tepaHolati() {
  const s = $('s-' + S.tab).querySelector('h1'), t = $('tepa'), o = S.tab === 'bugun' && $('s-bugun').querySelector('.osmon');
  // Balandligi 0 (yashirin) sarlavha «ko'rinmay qoldi» deb hisoblanmasin.
  const b = s && s.getBoundingClientRect(), ixcham = !!b && b.height > 0 && b.bottom < t.offsetHeight;
  t.classList.toggle('ixcham', ixcham); $('tepa-nom').textContent = s ? s.textContent : '';
  const p = o && o.getBoundingClientRect().bottom > t.offsetHeight ? o.dataset.payt : '';
  if (p) t.dataset.payt = p; else delete t.dataset.payt;
  if (sarlavha === p) return;
  sarlavha = p;
  if (tg) qism('rang', () => tg.setHeaderColor(getComputedStyle(document.documentElement).getPropertyValue(p ? `--osmon-${p}` : '--deep').trim()));
}

/* ══ BUGUN ═════════════════════════════════════════════════════════ */
const HOLAT = { huquq_yoq: 'Ruxsat yetishmayapti', avtomat_yopiq: 'Avtojavob vaqtincha yopiq' };
const REJIM = { avtomat: 'Bot javob beryapti', yordamchi: 'Javobni siz tasdiqlaysiz', buyruq: 'Faqat buyruq bilan', kuzatuv: 'Bot faqat eslab qoladi' };
function holatChiz() {
  if (S.namuna) { qoy($('holat'), h`<span class="holat">Bu namuna</span><button type="button" class="btn primary sm" data-amal="${S.men.pro ? 'ulash' : 'pro'}">${S.men.pro ? 'Ulash' : 'Pro olish'}</button>`); return; }
  const ogoh = HOLAT[S.men.holat], matn = ogoh || REJIM[S.men.rejim] || '';
  qoy($('holat'), !matn ? h`` : ogoh ? h`<button type="button" class="holat ogoh" data-amal="huquq"><i></i>${matn}</button>` : h`<span class="holat"><i></i>${matn}</span>`);
}

/* ── Osmon: kun — aylana, tushlik tepada, yarim tun pastda. Quyosh (kechasi oy)
   o'sha soatda turadi; surilsa osmon rangi ham o'sha paytnikiga aylanadi. ── */
const payt = (s) => (s < 5 || s >= 21 ? 'tun' : s < 8 ? 'tong' : s < 17 ? 'kun' : 'shom');
const RAD = (soat) => soat / 12 * Math.PI + Math.PI / 2;
const nuqta = (soat, r) => [160 + r * Math.cos(RAD(soat)), 160 + r * Math.sin(RAD(soat))].map((n) => n.toFixed(1));
/* `f` — kasr soat. 0…24 → -180°…180°: yarim tundan sakrab o'tmaydi. */
function milQoy(f) {
  $('mil').style.transform = `rotate(${(f - 12) * 15}deg)`; $('quyosh').style.transform = `rotate(${(12 - f) * 15}deg)`;
  $('s-bugun').querySelector('.osmon').dataset.payt = payt(Math.floor(f)); tepaHolati();
}
/* Ustun — o'sha soatdagi savollar soni, yashil yoy — do'kon ochiq payti. */
function halqa(d) {
  const eng = Math.max(6, ...d.soatlar.map((s) => s.soni));
  return h`<div class="halqa${S.kirdi ? '' : ' kir'}" id="halqa"><svg viewBox="0 0 320 320" aria-hidden="true">
${d.soatlar.map((_, i) => { const [a, b] = nuqta(i + 0.06, 98), [c, e] = nuqta(i + 0.94, 98); return h`<path class="ish${d.ochiq && d.ochiq[i] ? ' ochiq' : ''}" d="M${a} ${b}A98 98 0 0 1 ${c} ${e}"/>`; })}
${d.soatlar.map((s, i) => {
    const kel = i > d.hozir, r = 116 + (s.soni && !kel ? 7 + s.soni / eng * 29 : 0.01), [a, b] = nuqta(i + 0.5, 116), [c, e] = nuqta(i + 0.5, r);
    return h`<line class="ust${kel ? ' kel' : !s.soni ? ' jim' : s.uzat ? ' uzat' : ''}" data-soat="${i}" pathLength="1" style="--i:${i}" x1="${a}" y1="${b}" x2="${c}" y2="${e}"/>`;
  })}
${[0, 6, 12, 18].map((s) => { const [a, b] = nuqta(s, 77); return h`<text x="${a}" y="${Number(b) + 4}">${String(s).padStart(2, '0')}</text>`; })}
<circle cx="160" cy="160" r="122" fill="none" stroke="transparent" stroke-width="76" pointer-events="stroke"/></svg>
<input type="range" id="vaqt" min="0" max="${d.hozir}" step="1" value="${d.hozir}" aria-label="Kun soati">
<div class="mil" id="mil"><div class="quyosh" id="quyosh"></div></div>
<button type="button" class="markaz" data-amal="markaz"><b id="m-son"></b><span id="m-izoh"></span></button></div>`;
}
function markazJami() {
  const d = S.d.bugun, n = d.avto + d.tasdiq;
  $('m-son').textContent = son(n); $('m-son').className = n > 999 ? 'uzun' : ''; $('m-izoh').textContent = 'javob bugun';
  $('halqa').classList.remove('tanlov');
  if (!surish) milQoy(d.hozir + 0.5);
}
function soatQoy(soat, markazda = true) {
  const d = S.d.bugun, v = d.voqealar[soat], s = d.soatlar[soat], vaqt = String(soat).padStart(2, '0') + ':00';
  const ochiq = v ? v.ochiq : d.ochiq && d.ochiq[soat];
  S.soat = soat;
  document.querySelectorAll('#halqa .ust').forEach((e) => e.classList.toggle('shu', Number(e.dataset.soat) === soat));
  if (markazda) {
    $('halqa').classList.add('tanlov');
    $('m-son').textContent = vaqt; $('m-son').className = 'uzun'; $('m-izoh').textContent = s.soni ? `${s.soni} ta savol` : 'jimlik';
    if (!surish) milQoy(soat + 0.5);
  } else markazJami();
  const holat = d.soatlar.every((q) => !q.soni) ? 'Bugun hali savol kelmadi' : !s.soni ? 'Bu soatda savol bo‘lmagan' : v && v.uzat ? 'Bot bilmadi, sizga uzatdi'
    : ochiq === false ? 'Do‘kon yopiq edi, bot javob berdi' : 'Bot o‘zi javob berdi';
  $('lahza-matn').textContent = holat; $('lahza-vaqt').textContent = v ? v.vaqt : vaqt;
  qoy($('lahza-gap'), v ? h`<div class="gap"><small>${v.ism}</small>${v.savol}</div><div class="gap bot${v.uzat ? ' uzat' : ''}">${v.javob}</div>`
    : s.soni ? h`<p class="izoh">Bu soatdagi yozishma saqlanmagan.</p>` : h``);
  const r = $('vaqt'); r.value = soat; r.setAttribute('aria-valuetext', `${$('lahza-vaqt').textContent}, ${holat}`);
}
let oynaSoati = null, surish = false;
function oynaBelgi(ketyapti) {
  const t = $('oyna'); if (!t) return;
  qoy(t, ikon(ketyapti ? I.toxta : I.oyna)); t.setAttribute('aria-label', ketyapti ? 'To‘xtatish' : 'Kunni ko‘rish');
}
function oynaToxta() {
  clearInterval(oynaSoati); oynaSoati = null;
  oynaBelgi(false);
}

/* Harf — har qanday yozuvdan; emoji yoki raqamli ismda savol belgisi. */
const harf = (ism) => ((String(ism).match(/\p{L}/u) || ['?'])[0]).toUpperCase();
/* Har mijozning o'z rangi bor va u o'zgarmaydi: ro'yxatda ko'z ism o'qimasdan ham topadi. */
const avatar = (m, kut) => h`<span class="av r${[...String(m.chat_id)].reduce((a, c) => a + c.charCodeAt(0), 0) % 5}${kut ? ' kut' : ''}">${harf(m.ism)}</span>`;

/* Ilovadagi yagona shoshilinch ish — birinchi ekranda, bitta bosishda. */
function kutganTugma(k) {
  if (!k.length) return '';
  return h`<button type="button" class="kutgan" data-mijoz="${k[0].chat_id}"><span class="avlar">${k.slice(0, 3).map((m) => avatar(m))}</span><span class="t"><b>${
    k.length > 1 ? `${k.length} kishi javobingizni kutyapti` : `${k[0].ism} javobingizni kutyapti`}</b><span>${k[0].savol}</span></span>${ikon(I.ong)}</button>`;
}
function bugunChiz(d) {
  const jami = d.avto + d.tasdiq, kunlar = d.kunlar || [], eng = Math.max(1, ...kunlar.map((k) => k.soni));
  const nom = S.namuna ? S.nom.trim() || 'Do‘koningiz' : d.nomi || 'Bugun', bor = d.soatlar.some((s) => s.soni);
  oynaToxta();
  qoy($('s-bugun'), h`<div class="osmon" data-payt="${S.kirdi ? payt(d.hozir) : 'tun'}"><div class="b-katta"><div><h1 id="dokon">${nom}</h1><p>${S.namuna ? 'Do‘kon va raqamlar o‘ylab topilgan' : katta(d.sana)}</p></div>${bor ? h`<button type="button" class="btn oyna" id="oyna" data-amal="oyna"></button>` : ''}</div>
${kutganTugma(d.kutayotgan)}
${halqa(d)}<div class="kalitcha">${d.ochiq ? h`<span><i></i>do‘kon ochiq payt</span>` : ''}${d.soatlar.some((s) => s.uzat) ? h`<span><i class="uz"></i>sizga uzatilgan</span>` : ''}</div>
<div class="lahza"><div class="lahza-bosh"><p><b id="lahza-vaqt"></b> <span id="lahza-matn" aria-live="polite"></span></p></div><div class="gaplar${bor ? '' : ' bosh'}" id="lahza-gap"></div></div></div>
${S.namuna ? pitch() : ''}
${!d.bilim_bor ? h`<div class="card"><h2>Bot hali biznesingizni bilmaydi</h2><p class="izoh">Mahsulot va narxlarni yozing, bot faqat shularga tayanib javob beradi.</p><button type="button" class="btn primary keng" style="margin-top:14px" data-tab="biznesim">Narxlarni yozish</button></div>` : ''}
${d.oy_mijoz || jami ? h`<div class="b-son"><div class="card">${d.ochiq ? h`<b class="num">${son(d.yopiqda)}</b><p>ta savolga bugun yopiq paytda javob berildi</p>` : h`<b class="num">${son(jami)}</b><p>ta savolga bugun javob berildi</p>`}</div>
<div class="card"><b class="num">${son(d.oy_mijoz)}</b><p>ta mijoz ${d.oy}da yozdi</p></div></div>` : ''}
${d.oy_javob || jami ? h`<div class="card"><h2>${katta(d.oy)}da ${son(d.oy_javob)} ta javob</h2><p class="izoh" id="kun-nom" aria-live="polite">Oxirgi 14 kun</p><div class="kunlar">${
    kunlar.map((k, i) => h`<button type="button" data-kun="${i}" aria-label="${k.kun}: ${k.soni} ta javob"><i class="${i === kunlar.length - 1 ? 'bugun' : k.soni ? '' : 'jim'}" style="height:${k.soni ? 10 + Math.round(k.soni / eng * 90) : 6}%"></i></button>`)}</div><div class="kun-izoh"><span>${kunlar.length ? kunlar[0].kun : ''}</span><span>bugun</span></div></div>`
    : h`<div class="card"><h2>Birinchi mijozni kutyapmiz</h2><p class="izoh">Kimdir yozishi bilan savol va botning javobi osmonda ko‘rinadi.</p></div>`}`);
  // Ilova ochilganda quyosh yarim tundan hozirgacha yuradi — bir marta, har yangilanishda emas.
  $('mil').style.transform = `rotate(${S.kirdi ? (d.hozir - 11.5) * 15 : -180}deg)`; void $('mil').offsetWidth; S.kirdi = true;
  // Eng ta'sirlisi — do'kon yopiq paytdagi oxirgi javob; bo'lmasa oxirgisi.
  const soatlar = Object.keys(d.voqealar).map(Number), tunda = soatlar.filter((s) => d.voqealar[s].ochiq === false && !d.voqealar[s].uzat);
  soatQoy(S.namuna ? 2 : (tunda.length ? tunda : soatlar).at(-1) ?? d.hozir, false); oynaToxta();
}
function pitch() {
  return h`<div class="card misol"><h2>Siz uxlaysiz, bot mijozga javob beradi</h2><p class="izoh">Telegram’ingizni ulaysiz va narxlarni yozasiz, xolos.</p>
${S.men.pro ? '' : h`<input class="kiritish" id="dokon-nomi" maxlength="30" autocomplete="off" style="margin-top:12px" aria-label="Do‘koningiz nomi" placeholder="Do‘koningiz nomini yozib ko‘ring" value="${S.nom}">`}
<button type="button" class="btn primary keng" style="margin-top:10px" data-amal="${S.men.pro ? 'ulash' : 'pro'}">${S.men.pro ? 'Telegram’ni ulash' : 'Pro’ga o‘tish'}</button></div>`;
}

/* ══ MIJOZLAR ══════════════════════════════════════════════════════ */
function mijozlarChiz(d) {
  const f = S.filtr;
  if (f.tur && !d.pufaklar.some((p) => p.nom === f.tur)) f.tur = '';
  const eng = Math.max(1, ...d.pufaklar.map((p) => p.soni)), chap = $('s-mijozlar').querySelector('.talab')?.scrollLeft || 0;
  qoy($('s-mijozlar'), h`<div class="b-katta"><div><h1>Mijozlar</h1><p>${d.mijozlar.length ? `${son(d.mijozlar.length)} kishi sizga yozgan` : 'Sizga yozgan hamma odam shu yerda'}</p></div>${
    d.mijozlar.length ? h`<button type="button" class="btn" data-amal="excel">${ikon(I.fayl)}Excel</button>` : ''}</div>
${d.mijozlar.length ? h`<label class="field b-qidir">${ikon(I.qidir)}<input type="search" id="soz" autocomplete="off" aria-label="Mijozlardan qidirish" placeholder="Ism, telefon yoki mahsulot" value="${f.soz}"></label>` : ''}
${d.pufaklar.length ? h`<div><h2 class="kichik">Oxirgi 30 kunda nima so‘rashdi</h2><div class="talab">${d.pufaklar.map((p) =>
    h`<button type="button" data-tur="${p.nom}" aria-pressed="${String(f.tur === p.nom)}"><i style="height:${Math.max(8, Math.round(p.soni / eng * 100))}%"></i><b>${son(p.soni)}</b><span>${p.nom}</span></button>`)}</div></div>` : ''}
<div class="card" id="royxat"></div>`);
  if (chap) $('s-mijozlar').querySelector('.talab').scrollLeft = chap;
  royxatChiz();
}
const oddiy = (s) => String(s).toLowerCase().replace(/[ʻʼ’‘`']/g, '');
const guruh = (m) => (m.kut ? 'Javob kutyapti' : m.vaqt.includes(':') ? 'Bugun' : m.vaqt === 'kecha' ? 'Kecha' : 'Oldinroq');
function royxatChiz() {
  const d = S.d.mijozlar, f = S.filtr, s = oddiy(f.soz.trim()), raqam = s.replace(/\D/g, '');
  const mos = d.mijozlar.filter((m) => (!f.tur || m.tur === f.tur) && (!s || oddiy(m.ism + ' ' + m.qiziqish).includes(s)
    || (raqam.length > 2 && m.tel.replace(/\D/g, '').includes(raqam))));
  let oldingi = '';
  qoy($('royxat'), mos.length ? h`<div class="rows">${mos.slice(0, f.kop).map((m) => {
    const g = guruh(m), bosh = g !== oldingi ? h`<div class="kun-bosh">${g}</div>` : ''; oldingi = g;
    return h`${bosh}<button type="button" class="row" data-mijoz="${m.chat_id}"><span class="person${m.savol ? ' ikki' : ''}">${avatar(m, m.kut)}<span class="t"><b>${m.ism}</b><span>${m.savol || m.qiziqish || m.tel}</span></span></span><small>${m.vaqt}</small></button>`;
  })}</div>${mos.length > f.kop ? h`<button type="button" class="havola" data-amal="kop">Yana ko‘rsatish (${mos.length - f.kop})</button>` : ''}`
    : h`<div class="holat-bosh">${d.mijozlar.length ? 'Bunday mijoz topilmadi. Ismning bir qismini yoki telefonning oxirgi raqamlarini yozib ko‘ring.'
      : 'Hali hech kim yozmagan. Kimdir Telegram’da sizga yozsa, shu yerda paydo bo‘ladi.'}</div>`);
}

/* ── Bitta mijoz (varaqda: ro'yxat orqada, o'z joyida qoladi) ── */
function kartaOch(chat_id) {
  const m = ((S.d.mijozlar && S.d.mijozlar.mijozlar) || []).find((o) => o.chat_id === chat_id);
  const k = S.karta = { chat_id, matn: S.qoralama.get(chat_id) || '', bosqich: 'erkin' };
  varaqOch(h`<div class="v-bosh"><h2 id="varaq-nom">${m ? m.ism : 'Mijoz'}</h2></div><div class="v-ich"><div class="skelet"><i></i><i></i><i></i></div></div>`, true);
  kartaYukla(k);
}
/* Jonli yangilash yozayotgan odamning klaviaturasini yopmasin. */
const yozyapti = () => !!document.activeElement && /^(INPUT|TEXTAREA)$/.test(document.activeElement.tagName) && document.activeElement.type !== 'range';
async function kartaYukla(k, jim = false, jonli = false) {
  const n = navbatOl('karta');
  try {
    const m = await ol('mijoz/' + k.chat_id), xom = JSON.stringify(m);
    if (S.karta !== k || n !== S.navbat.karta || (jonli && (xom === k.xom || k.matn || yozyapti()))) return;
    k.xom = xom;
    Object.assign(k, m, { vaqti: Date.now(), bosqich: m.savol ? 'kut' : 'erkin' }); kartaChiz();
  } catch (e) {
    if (S.karta !== k || n !== S.navbat.karta || e.jim) return;
    if (k.ism) { if (!jim) xatoAyt(e); return; }
    qoy($('varaq').querySelector('.v-ich'), h`<div class="holat-bosh"><b>Yuklanmadi</b><span>${e instanceof Xato ? e.message : 'Kutilmagan xato.'}</span><button type="button" class="btn" data-mijoz="${k.chat_id}">Qayta urinish</button></div>`);
  }
}
function kartaChiz() {
  const k = S.karta, kut = k.bosqich === 'kut';
  let kun = '';
  const tayyor = !kut ? [] : k.savol.tayyor.length ? k.savol.tayyor : /bormi|bor mi/i.test(k.savol.matn) ? ['Ha, bor.', 'Hozircha yo‘q.'] : [];
  // Navbat bilan javob berish: varaqni yopib, ro'yxatdan keyingisini qidirish shart emas.
  const keyingi = k.javoblandi && kutganlar().find((o) => o.chat_id !== k.chat_id);
  const past = k.bosqich === 'sora' ? h`<div class="v-savol"><b>Bot buni eslab qolsinmi?</b>Keyingi safar shu savolga o‘zi javob beradi.</div><div class="actions"><button type="button" class="btn primary" data-eslab="1">Eslab qolsin</button><button type="button" class="btn" data-eslab="0">Kerak emas</button></div>`
    : !k.yozsa_boladi && !kut ? h`<p class="izoh">${k.kanal} faqat oxirgi 24 soatda yozgan odamga javob yozishga ruxsat beradi. ${k.ism} yana yozsa, shu yerdan javob berasiz.</p>`
      : h`${keyingi ? h`<button type="button" class="keyingi" data-mijoz="${keyingi.chat_id}">${avatar(keyingi)}<span class="t"><small>Keyingi savol, ${keyingi.ism}</small><b>${keyingi.savol}</b></span>${ikon(I.ong)}</button>`
        : k.javoblandi ? h`<p class="hammasi">${ikon(I.bor)}Hammaga javob berdingiz</p>` : ''}${kut ? h`<div class="v-savol">${k.savol.qoralama ? 'Bot javob taklif qildi, tekshirib yuboring' : 'Bot javobini bilmadi'}, ${k.savol.vaqt}<b>${k.savol.matn}</b></div>` : ''}
${tayyor.length ? h`<div class="v-tayyor">${tayyor.map((t) => h`<button type="button" data-tayyor="${t}">${t}</button>`)}</div>` : ''}
<div class="v-yoz"><textarea class="kiritish" id="javob" rows="1" maxlength="2000" aria-label="${k.ism} uchun javob" placeholder="Javob yozing">${k.matn}</textarea><button type="button" data-amal="yubor" aria-label="Yuborish">${ikon(I.yubor)}</button></div>`;
  // Faqat raqamlar: `tel:` ichiga boshqa narsa tushmasin; havola — faqat https.
  const tel = k.tel.replace(/[^\d+]/g, ''), havola = /^https:\/\//.test(k.havola);
  varaqAlmash(h`<div class="v-bosh"><div class="v-odam"><span class="person ikki">${avatar(k)}<span class="t"><b id="varaq-nom">${k.ism}</b><span>${[k.tel, k.qiziqish].filter(Boolean).join(', ') || k.kanal}</span></span></span>
${tel ? h`<a class="btn" href="tel:${tel}" aria-label="Qo‘ng‘iroq qilish">${ikon(I.tel)}</a>` : ''}${havola ? h`<button type="button" class="btn" data-amal="chat" aria-label="Chatni ochish">${ikon(I.chat)}</button>` : ''}</div>
${typeof k.bot_yoniq === 'boolean' ? h`<div class="v-kalit"><span id="kalit-nom">${kalitMatni(k.bot_yoniq)}</span><button type="button" class="switch" aria-pressed="${String(k.bot_yoniq)}" aria-label="Bu suhbatda bot javob bersin" data-amal="kalit"></button></div>` : ''}</div>
<div class="v-ich v-suhbat"><div class="gaplar">${k.suhbat.length ? k.suhbat.map((s) => {
    const y = s.kun !== kun ? h`<div class="v-kun">${s.kun}</div>` : ''; kun = s.kun;
    return h`${y}<div class="gap${s.mijoz ? '' : ' bot'}${s.yangi ? ' yangi' : ''}">${s.matn}${s.soat ? h`<time>${s.soat}</time>` : ''}</div>`;
  }) : h`<p class="izoh">Saqlangan yozishma yo‘q. Suhbatlar 90 kun saqlanadi.</p>`}</div></div><div class="v-past">${past}</div>`);
  const j = $('javob'); if (j) boyi(j);
  const ich = $('varaq').querySelector('.v-ich'); ich.scrollTop = ich.scrollHeight;
}
const kalitMatni = (yoniq) => (yoniq ? 'Bu suhbatda bot javob beradi' : 'Bu suhbatda faqat siz yozasiz');

async function javobYubor() {
  const k = S.karta, matn = $('javob').value.trim();
  if (!matn) { $('javob').focus(); return; }
  let r;
  navbatOl('karta');                        // yo'ldagi jonli o'qish yuborilayotgan matn ustiga chizmasin
  try { r = await ol(`mijoz/${k.chat_id}/javob`, { matn, id: k.savol ? k.savol.id : null }); } catch (e) {
    // ⚠️ Aloqa uzilgan bo'lsa xabar KETGAN bo'lishi mumkin: suhbatni qayta o'qiymiz, matn joyida qoladi.
    if (!e.noaniq) throw e;
    if (S.karta === k) kartaYukla(k, true);
    throw new Xato('Aloqa uzildi, xabar ketgan bo‘lishi mumkin. Qayta yuborishdan oldin suhbatga qarang.');
  }
  S.qoralama.delete(k.chat_id); S.ozgardi = true; asosiyTugma();
  delete S.xom.bugun; delete S.xom.mijozlar;
  if (S.d.bugun) S.d.bugun.kutayotgan = S.d.bugun.kutayotgan.filter((o) => o.chat_id !== k.chat_id);
  if (S.d.mijozlar) S.d.mijozlar.mijozlar.forEach((o) => { if (o.chat_id === k.chat_id) { o.kut = false; o.savol = ''; } });
  navChiz();
  if (S.karta !== k) { toast('Yuborildi'); return; }
  k.suhbat.push({ mijoz: false, matn, kun: 'Bugun', yangi: true });
  k.yuborildi = k.savol; k.savol = null; k.matn = ''; k.yozsa_boladi = true; k.javoblandi = !!k.yuborildi;
  k.bosqich = k.yuborildi && r.eslab ? 'sora' : 'erkin';
  if (k.bosqich === 'erkin') toast('Yuborildi'); else titroq('ok');
  kartaChiz();
}

/* ══ BIZNESIM ══════════════════════════════════════════════════════ */
/* Mijoz ko'p so'raydigan savollar: egasi botning nimani BILMASLIGINI bir qarashda ko'radi. */
const QOSHILADI = [['nomi', 'Nomingiz nima?', 'Nomi: ', 'Masalan, Nafosat kiyim'], ['yetkazish', 'Yetkazib berasizlarmi?', 'Yetkazib berish: ', 'Masalan, shahar bo‘ylab 25 000 so‘m'],
  ['manzil', 'Qayerda joylashgansiz?', 'Manzil: ', 'Masalan, Chilonzor, 9-mavze'], ['vaqt', 'Qachon ochiqsiz?', 'Ish vaqti: ', 'Masalan, har kuni 09:00-20:00'],
  ['tolov', 'Qanday to‘lasa bo‘ladi?', 'To‘lov: ', 'Masalan, naqd yoki karta orqali']];

function biznesimChiz(d) {
  const tur = (t) => d.qatorlar.filter((q) => q.tur === t), mahsulot = tur('mahsulot'), fakt = tur('fakt'), malumot = tur('malumot');
  const qator = (ichi, amal, belgi = '') => h`<button type="button" class="row" ${amal}>${belgi}${ichi}${ikon(I.ong)}</button>`;
  const mat = (m, savol) => h`<span class="q-mat">${savol ? h`<small>${savol}</small>` : ''}${m}</span>`, foiz = Math.min(100, Math.round(d.belgi / d.chegara * 100));
  const yoq = QOSHILADI.filter(([k]) => !malumot.some((q) => q.kalit === k)).length;
  qoy($('s-biznesim'), h`<div class="b-katta"><div><h1>Biznesim</h1><p>Bot mijozga faqat shu yerdagini aytadi</p></div></div>
<div class="card"><header><h2>Mahsulot va narxlar</h2></header>${mahsulot.length ? mahsulot.map((m) => h`<div class="narx-q${m.i in S.narx ? ' ozgardi' : ''}"><button type="button" data-qator="${m.i}" aria-label="${m.nom}: o‘zgartirish"><b>${m.nom}</b><span>${m.izoh}</span></button><label><input inputmode="numeric" autocomplete="off" aria-label="${m.nom} narxi" data-narx="${m.i}" value="${S.narx[m.i] ?? son(m.narx)}">${birlik(m)}</label><p class="narx-bot" aria-live="polite">${narxGapi(m)}</p></div>`)
    : h`<p class="izoh">Hali mahsulot yo‘q. Birinchisini qo‘shing, bot darhol shu narxni aytadi.</p>`}
<button type="button" class="btn keng" style="margin-top:10px" data-amal="mahsulot">${ikon(I.plus)}Mahsulot qo‘shish</button></div>
<div class="card"><h2>Mijozlar ko‘p so‘raydi</h2><p class="izoh">${yoq === QOSHILADI.length ? 'Bot bu savollarning javobini hali bilmaydi' : yoq ? `Bot ${QOSHILADI.length} savoldan ${QOSHILADI.length - yoq} tasiga javob biladi` : 'Bot bu savollarning hammasiga javob biladi'}</p>
<div class="bilim" aria-hidden="true">${QOSHILADI.map((_, i) => h`<i class="${i < QOSHILADI.length - yoq ? 'bor' : ''}"></i>`)}</div><div class="rows">${QOSHILADI.map(([k, savol]) => {
    const bor = malumot.filter((q) => q.kalit === k);
    return bor.length ? bor.map((q) => qator(mat(q.qiymat, savol), h`data-qator="${q.i}"`, h`<span class="q-bel bor">${ikon(I.bor)}</span>`))
      : qator(h`<span class="q-mat yoz"><small>${savol}</small>Javobini yozing</span>`, h`data-qosh="${k}"`, h`<span class="q-bel">${ikon(I.plus)}</span>`);
  })}</div></div>
<div class="card"><header><h2>Boshqa ma’lumotlar</h2></header><div class="rows">${tur('boshqa').map((q) => qator(mat(q.matn), h`data-qator="${q.i}"`))}${qator(h`<span class="q-mat yoz">Yana qo‘shish</span>`, h`data-qosh=""`)}</div></div>
${fakt.length ? h`<div class="card"><header><h2>Bot eslab qolgan javoblar</h2></header><div class="rows">${fakt.map((q) => qator(mat(q.javob, q.savol), h`data-qator="${q.i}"`))}</div></div>` : ''}
${foiz > 85 ? h`<div class="card"><h2>Joy kam qoldi</h2><p class="izoh">${son(d.belgi)} / ${son(d.chegara)} belgi yozilgan. Eskirgan qatorlarni o‘chiring.</p><div class="progress"><i class="warn" style="width:${foiz}%"></i></div></div>` : ''}
${BM && !S.namuna && (BM.isBiometricAvailable || qulfBor) ? h`<div class="card"><h2>Shu telefon</h2><div class="v-kalit"><span>${bioNomi()} qulfi. Telefoningiz boshqa odamda bo‘lsa ham mijozlar ro‘yxati ochilmaydi.</span><button type="button" class="switch" data-amal="qulf" aria-pressed="${String(qulfBor)}" aria-label="${bioNomi()} qulfi"></button></div></div>` : ''}`);
  asosiyTugma();
}
/* O'zgargan narx yonida — bot mijozga aynan nima deyishi. Faqat O'ZGARGANDA chiqadi:
   fokusda chiqsa, boshqa qatorga bosganda ro'yxat sirpanib, barmoq adashardi. */
const narxGapi = (m) => h`Bot endi shunday deydi: <b>${m.nom} ${S.narx[m.i] || '…'} ${birlik(m)}</b>. Eski narx ${son(m.narx)}.`;
/* Saqlanmagan narxlar ham shu so'rovda ketadi: javob butun ro'yxatni
   yangilaydi, alohida yuborilsa ekrandagi yozilgan narx yo'qolardi. */
async function biznesSaqla(amallar, matn, bekor = null) {
  const narxlar = Object.entries(S.narx).filter(([i]) => !amallar.some((a) => a.i === Number(i))).map(([i, narx]) => ({ i: Number(i), narx: oddiyJoy(narx) }));
  if (narxlar.some((a) => !a.narx)) throw new Xato('Narx bo‘sh qoldi. Raqam yozing yoki mahsulotni o‘chiring.');
  let d;
  try { d = await ol('biznesim', { versiya: S.d.biznesim.versiya, amallar: [...narxlar, ...amallar] }); } catch (e) {
    if (e.tana && e.tana.yangi) { d = e.tana.yangi; S.narx = {}; yangiBiznes(d); }
    throw e;
  }
  S.narx = {}; yangiBiznes(d); toast(matn, { bekor });
}
function yangiBiznes(d) {
  navbatOl('biznesim');                     // yo'ldagi eski o'qish endi yozilmasin
  S.d.biznesim = d; S.xom.biznesim = JSON.stringify(d); S.vaqt.biznesim = Date.now(); S.vaqt.bugun = 0; varaqYop(true); biznesimChiz(d);
}
let narxBand = false;
async function narxSaqla() {
  if (narxBand || !Object.keys(S.narx).length) return;
  narxBand = true;
  const eski = Object.keys(S.narx).map((i) => ({ i: Number(i), narx: S.d.biznesim.qatorlar.find((q) => q.i === Number(i)).narx }));
  qism('mb', () => tg.MainButton.showProgress(false));
  try { await biznesSaqla([], 'Bot endi yangi narxni aytadi', () => biznesSaqla(eski, 'Eski narx qaytarildi').catch(xatoAyt)); } catch (e) { xatoAyt(e); } finally { narxBand = false; qism('mb', () => tg.MainButton.hideProgress()); }
}

/* ══ VARAQ ═════════════════════════════════════════════════════════ */
let qaytFokus = null, yopishSoraldi = 0;
const tutqich = h`<div class="tutqich"></div>`;
function varaqAlmash(html) { qoy($('varaq'), h`${tutqich}${html}`); }
function varaqOch(html, toliq = false) {
  if ($('varaq').hidden) qaytFokus = document.activeElement;
  const v = $('varaq'); varaqAlmash(html);
  v.classList.toggle('toliq', toliq); v.style.transform = v.style.transition = ''; v.hidden = $('parda').hidden = false; $('parda').style.opacity = '';
  $('ilova').inert = true; document.documentElement.classList.add('varaqli'); yopishSoraldi = 0;
  const f = v.querySelector('input,textarea'); if (f && !toliq) f.focus({ preventScroll: true });
  orqaTugma(); asosiyTugma();
}
/* Yozilgan, saqlanmagan matn bitta adashgan surish bilan yo'qolmasin. */
function varaqYozilgan() { return !S.karta && [...$('varaq').querySelectorAll('input,textarea')].some((e) => e.value !== e.defaultValue); }
function varaqYop(majburiy = false) {
  const v = $('varaq');
  if (v.hidden) return true;
  if (!majburiy && varaqYozilgan() && Date.now() - yopishSoraldi > 6000) {
    yopishSoraldi = Date.now(); v.style.transform = ''; $('parda').style.opacity = ''; toast('Yozganingiz saqlanmadi. Baribir yopish uchun yana bir marta yoping.', { xato: true }); return false;
  }
  v.hidden = $('parda').hidden = true; v.style.transform = v.style.transition = ''; $('ilova').inert = false;
  document.documentElement.classList.remove('varaqli'); S.karta = null;
  if (qaytFokus && qaytFokus.isConnected) qaytFokus.focus({ preventScroll: true });
  orqaTugma(); asosiyTugma();
  if (S.ozgardi) { S.ozgardi = false; S.vaqt = { biznesim: S.vaqt.biznesim }; yukla(S.tab); if (S.tab !== 'bugun') yukla('bugun'); }
  return true;
}
/* Pastga tortib yopish: tutqich va sarlavhadan yoki ichi TEPADA turganda. */
function varaqSurish() {
  const v = $('varaq'), p = $('parda');
  let y0 = null, dy = 0, t0 = 0, sur = false;
  v.addEventListener('touchstart', (e) => {
    y0 = null; const ich = e.target.closest('.v-ich');
    if (e.touches.length !== 1 || e.target.closest('input,textarea,.v-tayyor') || (ich && ich.scrollTop > 0)) return;
    y0 = e.touches[0].clientY; t0 = Date.now(); dy = 0; sur = false;
  }, { passive: true });
  v.addEventListener('touchmove', (e) => {
    if (y0 === null) return;
    dy = e.touches[0].clientY - y0;
    if (!sur) { if (dy < -4) { y0 = null; return; } if (dy < 8) return; sur = true; v.style.transition = 'none'; }
    e.preventDefault();
    v.style.transform = `translateY(${Math.max(0, dy - 8)}px)`; p.style.opacity = String(Math.max(0, 1 - dy / (v.offsetHeight || 600)));
  }, { passive: false });
  const tugat = () => {
    if (y0 === null || !sur) { y0 = null; return; }
    y0 = null; sur = false; v.style.transition = 'transform .25s cubic-bezier(.32,.72,0,1)';
    if ((dy > 130 || (dy > 40 && dy / Math.max(1, Date.now() - t0) > 0.5)) && varaqYop()) { titroq(); return; }
    v.style.transform = ''; p.style.opacity = '';
  };
  v.addEventListener('touchend', tugat); v.addEventListener('touchcancel', tugat);
}

const forma = (nom, ichi, tugma, qosh = '') => h`<div class="v-bosh"><h2 id="varaq-nom">${nom}</h2></div><div class="v-ich">${ichi}<button type="button" class="btn primary keng" id="v-saqla">${tugma}</button>${qosh}</div>`;
function mahsulotVaraqasi() {
  varaqOch(forma('Yangi mahsulot', h`<label>Nomi<input class="kiritish" id="v-nom" maxlength="40" autocomplete="off" placeholder="Masalan, Qishki palto"></label>
<label>Narxi, so‘m<input class="kiritish" id="v-narx" inputmode="numeric" autocomplete="off" placeholder="890 000"></label>
<label>Razmer, rang yoki boshqa izoh (shart emas)<input class="kiritish" id="v-izoh" maxlength="60" autocomplete="off" placeholder="46, 48 razmer"></label>`, 'Qo‘shish'));
  $('v-narx').oninput = (e) => { e.target.value = son(e.target.value); };
  $('v-saqla').onclick = (e) => band(e.currentTarget, () => {
    const nom = $('v-nom').value.trim(), narx = oddiyJoy($('v-narx').value);
    if (!nom || !narx) throw new Xato('Mahsulot nomi va narxini yozing.');
    return biznesSaqla([{ yangi: { nom, narx, izoh: $('v-izoh').value.trim() } }], 'Mahsulot qo‘shildi');
  });
}
function qoshVaraqasi(kalit) {
  const [, nom, prefiks, misol] = QOSHILADI.find((q) => q[0] === kalit) || ['', 'Boshqa ma’lumot', '', 'Masalan, karta orqali to‘lov bor'];
  varaqOch(forma(nom, h`<input class="kiritish" id="v-matn" maxlength="450" autocomplete="off" aria-labelledby="varaq-nom" placeholder="${misol}">`, 'Saqlash'));
  $('v-saqla').onclick = (e) => band(e.currentTarget, () => {
    const matn = $('v-matn').value.trim();
    if (!matn) throw new Xato('Avval matnni yozing.');
    return biznesSaqla([{ qosh: prefiks + matn }], 'Saqlandi');
  });
}
function qatorVaraqasi(i) {
  const q = S.d.biznesim.qatorlar.find((o) => o.i === i); if (!q) return;
  const fakt = q.tur === 'fakt', mal = q.tur === 'malumot';
  varaqOch(forma(fakt ? q.savol : q.nom || 'Ma’lumot', h`${q.tur === 'mahsulot' ? h`<p class="izoh">Bot shu qatorni aynan shunday o‘qiydi.</p>` : ''}<textarea class="kiritish" id="v-matn" maxlength="450" aria-labelledby="varaq-nom">${fakt ? q.javob : mal ? q.qiymat : q.matn}</textarea>`,
    'Saqlash', h`<button type="button" class="btn danger keng" id="v-ochir">O‘chirish</button>`));
  $('v-saqla').onclick = (e) => band(e.currentTarget, () => {
    const matn = $('v-matn').value.trim();
    if (!matn) throw new Xato('Matn bo‘sh. O‘chirish uchun «O‘chirish»ni bosing.');
    return biznesSaqla([{ i, matn: fakt ? `- «${q.savol}» → ${matn}` : mal ? q.prefiks + matn : matn }], 'Saqlandi');
  });
  // Ikki bosqichli: bitta adashgan bosish narxni o'chirib yubormasin.
  $('v-ochir').onclick = (e) => {
    const t = e.currentTarget;
    if (!t.dataset.aniq) { t.dataset.aniq = '1'; t.textContent = `«${(q.nom || q.savol || q.matn).slice(0, 24)}» o‘chirilsinmi? Yana bosing`; titroq(); return; }
    band(t, () => biznesSaqla([{ i, ochir: true }], 'O‘chirildi'));
  };
}
function ulashVaraqasi(faqatHuquq) {
  const [a, b] = S.men.huquqlar;
  varaqOch(forma(faqatHuquq ? 'Botga ruxsat bering' : 'Telegram’ni ulash', h`<ol><li>Telegram’da <b>${S.men.yol}</b> bo‘limiga kiring.</li><li>${faqatHuquq ? '' : 'Qidiruvga '}<b>@${S.men.bot}</b> ${faqatHuquq ? 'ni tanlang.' : 'deb yozing va tanlang.'}</li><li>«${a}» va «${b}» ruxsatlarini yoqing.</li></ol>`, 'Bajardim, tekshirish'));
  $('v-saqla').onclick = () => { varaqYop(true); boshla(); };
}

/* ══ BOSISHLAR ═════════════════════════════════════════════════════
   Bitta tinglovchi: ro'yxat qayta chizilsa ham ikkinchi marta ulanmaydi. */
function havolaOch(u) { qism('havola', () => (u.startsWith('https://t.me/') ? tg.openTelegramLink(u) : tg.openLink(u))); }
const AMAL = {
  pro: () => havolaOch(`https://t.me/${S.men.bot || 'vexonai'}?start=pro`),
  ulash: () => ulashVaraqasi(false),
  huquq: () => (S.men.holat === 'huquq_yoq' ? ulashVaraqasi(true) : toast('Avtojavob vaqtincha yopilgan. Ochilishi bilan o‘zi ishlaydi.')),
  mahsulot: mahsulotVaraqasi,
  yubor: (t) => band(t, javobYubor),
  excel: (t) => band(t, async () => { await ol('excel', {}); toast(S.namuna ? 'Pro’da fayl botdagi chatingizga keladi' : 'Fayl botdagi chatingizga yuborildi'); }),
  kalit: (t) => band(t, async () => {
    navbatOl('karta');
    const k = S.karta, y = (await ol(`mijoz/${k.chat_id}/bot`, { yoniq: !k.bot_yoniq })).yoniq;
    k.bot_yoniq = y; if (S.karta !== k) return;
    t.setAttribute('aria-pressed', String(y)); $('kalit-nom').textContent = kalitMatni(y); titroq('tanlov');
  }),
  qulf: (t) => band(t, () => qulfAlmash(t)),
  chat: () => havolaOch(S.karta.havola),
  kop() { S.filtr.kop += 100; royxatChiz(); },
  markaz() { oynaToxta(); if ($('halqa').classList.contains('tanlov')) markazJami(); else soatQoy(S.soat); titroq('tanlov'); },
  oyna() {
    if (oynaSoati) { oynaToxta(); return; }
    // Bo'sh soatlar o'tkazib yuboriladi: kun hikoyasi savollardan iborat.
    const d = S.d.bugun, soatlar = d.soatlar.map((s, i) => (s.soni && i <= d.hozir ? i : -1)).filter((i) => i >= 0);
    let n = 0; soatQoy(soatlar[0]); oynaBelgi(true);
    oynaSoati = setInterval(() => { n += 1; if (n >= soatlar.length) { oynaToxta(); markazJami(); } else soatQoy(soatlar[n]); }, 1700);
  },
};
document.addEventListener('click', (e) => {
  const t = e.target.closest('button,a'); if (!t || t.disabled) return;
  const m = t.dataset;
  if (m.tab) { titroq('tanlov'); och(m.tab); }
  else if (m.qayta) { S.vaqt[m.qayta] = 0; yukla(m.qayta); }
  else if (m.mijoz) { titroq(); kartaOch(m.mijoz); }
  else if ('tur' in m) { S.filtr.tur = S.filtr.tur === m.tur ? '' : m.tur; S.filtr.kop = 100; titroq('tanlov'); mijozlarChiz(S.d.mijozlar); }
  else if (m.kun) {
    const k = S.d.bugun.kunlar[m.kun]; titroq('tanlov'); $('kun-nom').textContent = `${katta(k.kun)}: ${k.soni} ta javob`;
    document.querySelectorAll('.kunlar button').forEach((e) => e.classList.toggle('shu', e === t));
  }
  else if (m.tayyor) { const j = $('javob'); j.value = m.tayyor; j.dispatchEvent(new Event('input', { bubbles: true })); j.focus({ preventScroll: true }); }
  else if (m.eslab) band(t, async () => {
    const k = S.karta, ha = m.eslab === '1';
    await ol('eslab', { id: k.yuborildi.id, ha }); S.d.biznesim = null;
    if (S.karta === k) { k.bosqich = 'erkin'; kartaChiz(); }
    toast(ha ? 'Bot eslab qoldi' : 'Bot buni eslab qolmaydi');
  });
  else if (m.qator) qatorVaraqasi(Number(m.qator));
  else if ('qosh' in m) qoshVaraqasi(m.qosh);
  else if (Object.hasOwn(AMAL, m.amal || '')) AMAL[m.amal](t);
});
function boyi(t) { t.style.height = '46px'; t.style.height = Math.min(t.scrollHeight + 2, 132) + 'px'; }
document.addEventListener('input', (e) => {
  const t = e.target;
  if (t.id === 'vaqt') { oynaToxta(); titroq('tanlov'); soatQoy(Number(t.value)); }
  else if (t.id === 'soz') { S.filtr.soz = t.value; S.filtr.kop = 100; royxatChiz(); }
  else if (t.id === 'javob') { S.karta.matn = t.value; if (t.value.trim()) S.qoralama.set(S.karta.chat_id, t.value); else S.qoralama.delete(S.karta.chat_id); boyi(t); asosiyTugma(); }
  else if (t.id === 'dokon-nomi') { S.nom = t.value; $('dokon').textContent = S.nom.trim() || 'Do‘koningiz'; mahalliy('dokon', S.nom); }
  else if (t.dataset.narx) {
    const i = Number(t.dataset.narx), m = S.d.biznesim.qatorlar.find((q) => q.i === i);
    t.value = son(t.value);
    if (t.value === son(m.narx)) delete S.narx[i]; else S.narx[i] = t.value;
    const q = t.closest('.narx-q'); q.classList.toggle('ozgardi', i in S.narx); qoy(q.querySelector('.narx-bot'), narxGapi(m)); asosiyTugma();
  }
});
/* Quyoshni ushlab surish yoki halqaning istalgan joyiga bosish. Halqaning o'zi tik
   surishni sahifaga beradi (`pan-y`), quyosh esa yo'q (`touch-action:none`). */
function halqaBarmoq() {
  let f = 0;
  const soat = (e) => {
    const b = $('halqa').getBoundingClientRect(), a = Math.atan2(e.clientY - b.top - b.height / 2, e.clientX - b.left - b.width / 2);
    return ((a - Math.PI / 2) / Math.PI * 12 + 24) % 24;
  };
  const bugun = $('s-bugun');
  bugun.addEventListener('click', (e) => {
    if (!e.target.closest('.halqa svg')) return;
    const s = Math.floor(soat(e)); if (s > S.d.bugun.hozir) return;
    oynaToxta(); titroq('tanlov'); soatQoy(s);
  });
  bugun.addEventListener('pointerdown', (e) => {
    const q = e.target.closest('.quyosh'); if (!q) return;
    oynaToxta(); surish = true; f = $('halqa').classList.contains('tanlov') ? S.soat + 0.5 : S.d.bugun.hozir + 0.5;
    qism('ushlash', () => q.setPointerCapture(e.pointerId)); $('halqa').classList.add('surish'); titroq();
  });
  bugun.addEventListener('pointermove', (e) => {
    if (!surish) return;
    const y = soat(e);
    if (Math.abs(y - f) > 12) return;                       // yarim tundan sakrab, kunning oxiriga o'tib ketmasin
    f = Math.min(y, S.d.bugun.hozir + 0.99); milQoy(f);
    const s = Math.floor(f);
    if (s !== S.soat || !$('halqa').classList.contains('tanlov')) { titroq('tanlov'); soatQoy(s); }
  });
  for (const n of ['pointerup', 'pointercancel']) addEventListener(n, () => {
    if (!surish) return;
    surish = false; const g = $('halqa'); if (!g) return;
    g.classList.remove('surish'); if (g.classList.contains('tanlov')) milQoy(S.soat + 0.5);
  });
}
/* Pastga tortib yangilash — «Biznesim» da YO'Q (yozilgan narx o'chardi). */
function tortish() {
  const w = $('wrap'), p = $('ptr'), CH = 64;
  let y0 = null, d = 0, faol = false, oshdi = false, ish = false;
  const joyiga = () => { w.style.transition = p.style.transition = 'transform .3s, opacity .3s'; w.style.transform = p.style.transform = ''; p.style.opacity = '0'; p.classList.remove('aylanadi'); setTimeout(() => { w.style.transition = p.style.transition = ''; }, 320); };
  w.addEventListener('touchstart', (e) => {
    y0 = null;
    if (ish || S.tab === 'biznesim' || e.touches.length !== 1 || scrollY > 0 || e.target.closest('input,.quyosh')) return;
    y0 = e.touches[0].clientY; d = 0; faol = oshdi = false;
  }, { passive: true });
  w.addEventListener('touchmove', (e) => {
    if (y0 === null) return;
    const dy = e.touches[0].clientY - y0;
    if (!faol) { if (dy < -4 || scrollY > 0) { y0 = null; return; } if (dy < 10) return; faol = true; }
    if (e.cancelable) e.preventDefault();
    d = Math.min(120, (dy - 10) / 2); w.style.transform = `translateY(${d}px)`; p.style.opacity = String(Math.min(1, d / CH)); p.style.transform = `translateY(${d - 44}px) rotate(${Math.round(d * 5)}deg)`;
    if (d >= CH !== oshdi) { oshdi = !oshdi; if (oshdi) titroq(); }
  }, { passive: false });
  const tugat = async () => {
    if (y0 === null || !faol) { y0 = null; return; }
    y0 = null; faol = false;
    if (!oshdi) { joyiga(); return; }
    ish = true; p.classList.add('aylanadi'); w.style.transform = `translateY(${CH - 8}px)`; p.style.transform = `translateY(${CH - 52}px)`;
    await Promise.all([yukla(S.tab), new Promise((r) => { setTimeout(r, 500); })]);
    ish = false; joyiga();
  };
  w.addEventListener('touchend', tugat); w.addEventListener('touchcancel', tugat);
}

/* ══ BOSHLASH ══════════════════════════════════════════════════════ */
const CHIZ = { bugun: bugunChiz, mijozlar: mijozlarChiz, biznesim: biznesimChiz };
async function boshla() {
  // Pro tugab qolsa ochiq suhbat namuna ustida osilib turmasin.
  S.ozgardi = false; varaqYop(true); korsat('yuklash');
  S.namuna = S.kirdi = false; Object.assign(S, { d: {}, xom: {}, vaqt: {}, joy: {}, narx: {}, karta: null }); S.qoralama.clear();
  for (const k of Object.keys(NOMLAR)) { navbatOl(k); qoy($('s-' + k), h``); $('s-' + k).hidden = k !== 'bugun'; }
  try { S.men = await ol('men'); } catch (e) { if (!e.jim) darvoza('Ochilmadi', e.message, 'Qayta urinish', boshla); return; }
  S.namuna = !S.men.pro || !S.men.ulangan; S.tab = 'bugun';
  korsat('ilova'); holatChiz(); navChiz(); asosiyTugma(); orqaTugma(); scrollTo(0, 0);
  yukla('bugun');
}
async function kirish() {
  if (!tg) { darvoza('Telegram ichida ochiladi', 'Botga /biznes deb yozing va «Biznes ilovasi» tugmasini bosing.', ''); return; }
  // Bulut o'qilmasa — telefondagi nusxa: internetni uzish qulfni ochib bermasin.
  const mobil = ['ios', 'android'].includes(tg.platform) && versiya('7.2'), kutish = mobil ? [bmTayyor(), bulut()] : [null, '0'], b = await kutish[1];
  BM = await kutish[0];
  qulfBor = b === '1' || (b === null && mahalliy(QULF) === '1');
  if (qulfBor) await qulfKut();
  boshla();
}
qism('tema', tema); qism('olcham', olcham);
S.nom = mahalliy('dokon').slice(0, 30);
if (tg) {
  qism('tayyor', () => { tg.ready(); tg.expand(); });
  // Ro'yxatni pastga tortish butun oynani yopib yubormasin.
  qism('surish', () => tg.disableVerticalSwipes && tg.disableVerticalSwipes());
  qism('hodisa', () => {
    tg.onEvent('themeChanged', tema);
    for (const n of ['viewportChanged', 'safeAreaChanged', 'contentSafeAreaChanged']) tg.onEvent(n, olcham);
    tg.onEvent('deactivated', () => { chetda = chetda || Date.now(); }); tg.onEvent('activated', qaytdi);
    tg.BackButton.onClick(() => varaqYop());
  });
}
if (window.visualViewport) for (const n of ['resize', 'scroll']) visualViewport.addEventListener(n, olcham);
document.addEventListener('visibilitychange', () => { if (document.hidden) { oynaToxta(); chetda = chetda || Date.now(); } else qaytdi(); });
document.addEventListener('keydown', (e) => { if (e.key === 'Escape') varaqYop(); });
setInterval(jonliYangila, 20000);
addEventListener('scroll', () => requestAnimationFrame(tepaHolati), { passive: true });
$('parda').addEventListener('click', () => varaqYop());
$('toast-bekor').addEventListener('click', () => { const f = bekorFn; toastYop(); if (f) f(); });
$('qulf-och').addEventListener('click', () => qulfUrin().catch(() => qulfChiz('rad')));
$('qulf-sozlama').addEventListener('click', () => qism('sozlama', () => BM.openSettings()));
qism('varaq', varaqSurish); qism('tortish', tortish); qism('halqa', halqaBarmoq);
kirish();
})();
