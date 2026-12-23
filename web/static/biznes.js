/* Biznes ilovasi — Pro egasining o'z do'koni; bepul odamga xuddi shu ekranlar
   NAMUNA ma'lumot bilan. Namunada serverga hech narsa ketmaydi: `ol()` javobni
   shu fayldagi `NAMUNA` dan oladi, ya'ni ko'rsatish kodi bitta. */
'use strict';
(() => {
const tg = window.Telegram && window.Telegram.WebApp;
const $ = (id) => document.getElementById(id);
// ⛔️ innerHTML'ga ketadigan HAR bir matn shundan o'tadi: mijozning ismi va
// xabari — begona odam yozgan matn.
const x = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const pul = (s) => String(s).replace(/\D/g, '').slice(0, 10).replace(/\B(?=(\d{3})+$)/g, ' ');
const SOM = 'so‘m';

const S = { men: {}, namuna: false, tab: 'bugun', nom: '', narx: {}, chaqiriq: 0 };

const ikon = (d, o = 20, toliq = false) => `<svg class="ikon" width="${o}" height="${o}" viewBox="0 0 24 24" aria-hidden="true" ${
  toliq ? 'fill="currentColor"' : 'fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"'}>${d}</svg>`;
const I = {
  bugun: '<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6 7 7M17 17l1.4 1.4M5.6 18.4 7 17M17 7l1.4-1.4"/>',
  mijoz: '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.6-3.6 3.1-5.5 6.5-5.5s5.9 1.9 6.5 5.5M16 4.8a3.5 3.5 0 0 1 0 6.4M18.5 15c1.7.8 2.7 2.5 3 5"/>',
  biznes: '<path d="M3.5 11.5V4.5a1 1 0 0 1 1-1h7l9 9-8 8z"/><path d="M8 8h.01"/>',
  orqa: '<path d="M15 5l-7 7 7 7"/>', ong: '<path d="M9 5l7 7-7 7"/>',
  qidir: '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/>',
  fayl: '<path d="M12 4v11M7.5 11l4.5 4.5 4.5-4.5M5 20h14"/>', plus: '<path d="M12 5v14M5 12h14"/>',
  tel: '<path d="M6 3.5h3l1.5 4.5-2 1.5a12 12 0 0 0 6 6l1.5-2 4.5 1.5v3a2 2 0 0 1-2 2A16.5 16.5 0 0 1 4 5.5a2 2 0 0 1 2-2z"/>',
  chat: '<path d="M4 5h16v11H10l-5 4v-4H4z"/>', yubor: '<path d="M12 19V5M6 11l6-6 6 6"/>',
  oyna: '<path d="M8 4.5v15l12-7.5z"/>', toxta: '<path d="M7 5h4v14H7zM13 5h4v14h-4z"/>',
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
  const kutayotgan = [
    { id: 1, chat_id: '1', ism: 'Dilnoza', savol: '44 razmeri ham bormi?', vaqt: '14:20' },
    { id: 2, chat_id: '2', ism: 'Sardor', savol: 'ulgurji olsam qancha tushadi?', vaqt: '11:05' }];
  let qatorlar = [
    { i: 0, tur: 'mahsulot', nom: 'Qishki palto', narx: '890 000', birlik: 'so\'m', izoh: '46, 48 razmer', matn: 'Qishki palto — 890 000 so‘m (46, 48 razmer)' },
    { i: 1, tur: 'mahsulot', nom: 'Oq ko‘ylak', narx: '189 000', birlik: 'so\'m', izoh: '40, 42, 46 razmer', matn: 'Oq ko‘ylak — 189 000 so‘m (40, 42, 46 razmer)' },
    { i: 2, tur: 'mahsulot', nom: 'Jun sviter', narx: '320 000', birlik: 'so\'m', izoh: 'kulrang, qora', matn: 'Jun sviter — 320 000 so‘m (kulrang, qora)' },
    { i: 3, tur: 'malumot', kalit: 'yetkazish', nom: 'Yetkazish', prefiks: 'Yetkazib berish: ', qiymat: 'Toshkent bo‘ylab 25 000 so‘m' },
    { i: 4, tur: 'malumot', kalit: 'manzil', nom: 'Manzil', prefiks: 'Manzil: ', qiymat: 'Chilonzor, 9-mavze' },
    { i: 5, tur: 'malumot', kalit: 'vaqt', nom: 'Ish vaqti', prefiks: 'Ish vaqti: ', qiymat: 'Har kuni 09:00–20:00' }];
  const suhbat = (id) => {
    const m = mijozlar.find((o) => o.chat_id === id) || mijozlar[0];
    const v = V.find((q) => q[2] === m.ism);
    return [{ mijoz: true, matn: 'Assalomu alaykum!', kun: 'Bugun' }, { mijoz: false, matn: 'Va alaykum assalom! Qanday yordam beray?', kun: 'Bugun' },
      { mijoz: true, matn: v[3], kun: 'Bugun' }, { mijoz: false, matn: v[4], kun: 'Bugun' }];
  };
  return (yol, tana) => {
    if (yol === 'bugun') {
      return { hozir: 15, ochiq, voqealar, avto: 48, tasdiq: 0, yopiqda: 17, oy: 'dekabr', oy_javob: 1184, oy_mijoz: 212,
        nomi: S.nom, vitrina: 'kiyim', bilim_bor: true, kutayotgan,
        soatlar: Array.from({ length: 24 }, (_, h) => ({ soni: soni[h] || 0, uzat: h === 11 || h === 14 })) };
    }
    if (yol === 'mijozlar') {
      return { mijozlar, pufaklar: [{ nom: 'Qishki palto', soni: 64 }, { nom: 'Oq ko‘ylak', soni: 48 },
        { nom: 'Jun sviter', soni: 31 }, { nom: 'Yetkazish', soni: 22 }] };
    }
    if (yol === 'biznesim') {
      if (tana) {
        for (const a of tana.amallar) {
          if ('yangi' in a) qatorlar.push({ i: Math.max(...qatorlar.map((q) => q.i)) + 1, tur: 'mahsulot', nom: a.yangi.nom, narx: a.yangi.narx, birlik: 'so\'m', izoh: a.yangi.izoh, matn: `${a.yangi.nom} — ${a.yangi.narx} so‘m` });
          else if ('qosh' in a) qatorlar.push({ i: Math.max(...qatorlar.map((q) => q.i)) + 1, tur: 'boshqa', matn: a.qosh });
          else if (a.ochir) qatorlar = qatorlar.filter((q) => q.i !== a.i);
          else qatorlar = qatorlar.map((q) => (q.i !== a.i ? q : 'narx' in a ? { ...q, narx: a.narx } : { ...q, matn: a.matn, qiymat: q.prefiks ? a.matn.replace(q.prefiks, '') : a.matn }));
        }
      }
      return { versiya: '', belgi: 300, chegara: 4000, qatorlar };
    }
    const [, id, amal] = yol.split('/');
    if (amal === 'javob') return { ok: true, eslab: true };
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
class Xato extends Error { constructor(matn, tana) { super(matn); this.tana = tana || {}; } }

async function ol(yol, tana) {
  if (S.namuna) return structuredClone(NAMUNA(yol, tana));
  const bekor = new AbortController(), soat = setTimeout(() => bekor.abort(), 30000);
  let r;
  try {
    r = await fetch('/api/ega/' + yol, {
      method: tana ? 'POST' : 'GET', body: tana ? JSON.stringify(tana) : undefined, signal: bekor.signal, credentials: 'omit',
      headers: { 'X-Telegram-Init-Data': (tg && tg.initData) || '', ...(tana ? { 'Content-Type': 'application/json' } : {}) },
    });
  } catch {
    throw new Xato('Internet uzildi. Ulanishni tekshirib, qayta urinib ko‘ring.');
  } finally { clearTimeout(soat); }
  const j = await r.json().catch(() => ({}));
  if (r.ok) return j;
  if (r.status === 401) throw new Xato('Sahifa eskirdi. Ilovani yopib, botdan qayta oching.');
  if (r.status === 402) { boshla(); throw new Xato('Pro muddati tugagan. Endi namuna ko‘rsatilyapti.'); }
  if (r.status === 403) throw new Xato('Bu akkaunt uchun ilova yopilgan. Botdagi adminga yozing.');
  throw new Xato(r.status >= 500 && r.status !== 502 ? 'Serverda xato chiqdi. Birozdan keyin qayta urinib ko‘ring.' : j.error || 'Bajarilmadi. Qayta urinib ko‘ring.', j);
}

let xabarSoati;
function xabar(matn, xato = false) {
  const e = $('xabar');
  e.textContent = matn; e.className = xato ? 'xato' : ''; e.hidden = false;
  clearTimeout(xabarSoati); xabarSoati = setTimeout(() => { e.hidden = true; }, xato ? 6000 : 3000);
  tebrat(xato ? 'error' : 'success');
}
function tebrat(tur) {
  try {
    if (tur === 'tanlov') tg.HapticFeedback.selectionChanged(); else tg.HapticFeedback.notificationOccurred(tur);
  } catch { /* brauzerda yoki eski Telegram'da yo'q */ }
}
/* Tugma ishlayotganda o'chiq turadi — ikki marta bosish ikki xabar bo'lmasin
   (server ham tekshiradi: `@bir_marta` va savolni atomik egallash). */
async function band(tugma, ish) {
  if (tugma.disabled) return;
  tugma.disabled = true;
  try { await ish(); } catch (e) { xabar(e.message, true); } finally { tugma.disabled = false; }
}

/* ══ SAHNA ═════════════════════════════════════════════════════════ */
const YULDUZ = [[150, 34, 1.4], [92, 24, 1], [206, 22, 1], [214, 66, 1.3], [266, 58, 1], [366, 96, 1.2], [240, 100, 1.1], [300, 66, 1], [372, 176, 1.5], [30, 232, 1.2], [110, 236, 1], [346, 140, 1]]
  .map(([a, b, r]) => `<circle cx="${a}" cy="${b}" r="${r}"/>`).join('');
const C = '#0E1240';
function bino(devor, tom, past, kok, oq) {
  let ayvon = '';
  for (let i = 0; i < 11; i++) ayvon += `<path d="M${52 + i * 26} 62h26v24a13 11 0 0 1-26 0z" fill="${i % 2 ? oq : kok}"/>`;
  return `<rect x="46" y="10" width="298" height="186" fill="${devor}"/><rect x="38" y="4" width="314" height="12" rx="3" fill="${tom}"/><rect x="46" y="172" width="298" height="24" fill="${past}"/>${ayvon}`;
}
/* Vitrina ichi — biznes turiga qarab (server: `ega.vitrina`). 166×74. */
const VITRINA = {
  kiyim: `<path d="M10 12h146" stroke="${C}" stroke-width="2.5" stroke-linecap="round"/><path d="M32 12v5M81 12v5M130 12v5" stroke="${C}" stroke-width="2"/>
<path d="M22 19l7-3c1.500 3 4.500 3 6 0l7 3 9 13-7 4-3-4v28H23V32l-3 4-7-4z" fill="#fff"/><path d="M72 19l6-3c1.500 3 4.500 3 6 0l6 3-1 13 13 32H60l13-32z" fill="#2340FF"/>
<path d="M118 19l8-3 4 6 4-6 8 3 9 24-7 3-4-9v30h-20V37l-4 9-7-3z" fill="#8A4B2F"/><path d="M130 22v45" stroke="#5E2F1B" stroke-width="1.500"/>`,
  taom: `<path d="M8 66h150" stroke="${C}" stroke-width="3" stroke-linecap="round"/><path d="M20 58h42l-4 6H24z" fill="#fff"/><path d="M24 58c0-16 34-16 34 0z" fill="#D9683C"/><path d="M41 45v-4" stroke="${C}" stroke-width="2.500" stroke-linecap="round"/><path d="M32 34c-4-5 4-7 0-12M44 34c-4-5 4-7 0-12" fill="none" stroke="#fff" stroke-width="2.500" stroke-linecap="round"/>
<path d="M76 40h30v24H76z" fill="#fff"/><path d="M76 40h30v8c-3 5-7 5-10 0-3 5-7 5-10 0-3 5-7 5-10 0z" fill="#2340FF"/><path d="M91 40v-9" stroke="${C}" stroke-width="2"/><circle cx="91" cy="28" r="4" fill="#D9683C"/>
<path d="M120 44h22v14a7 7 0 0 1-7 7h-8a7 7 0 0 1-7-7z" fill="#1F9E78"/><path d="M142 48h4a5 5 0 0 1 0 10h-4" fill="none" stroke="#1F9E78" stroke-width="3"/><path d="M131 38c-4-5 4-7 0-12" fill="none" stroke="#fff" stroke-width="2.500" stroke-linecap="round"/>`,
  xizmat: `<rect x="16" y="10" width="38" height="48" rx="19" fill="#fff"/><rect x="21" y="15" width="28" height="38" rx="14" fill="#7FD6FF"/><path d="M27 34 39 21" stroke="#fff" stroke-width="3" stroke-linecap="round"/><path d="M10 66h52" stroke="${C}" stroke-width="3" stroke-linecap="round"/>
<path d="M74 30c0-8 24-8 24 0v18h6a4 4 0 0 1 0 8H68a4 4 0 0 1 0-8h6z" fill="#2340FF"/><path d="M86 56v8M76 66h20" stroke="${C}" stroke-width="3" stroke-linecap="round"/>
<path d="M124 66V48h18v18z" fill="#D9683C"/><path d="M133 48c-13-5-15-20-9-30 3 8 6 10 9 18 2-12 5-16 11-20 3 14 0 26-11 32z" fill="#1F9E78"/>`,
  umumiy: `<path d="M8 38h150M8 66h150" stroke="${C}" stroke-width="3" stroke-linecap="round"/><path d="M18 14h30v22H18z" fill="#D9683C"/><path d="M33 14v22" stroke="#fff" stroke-width="3"/><path d="M60 20h22v16H60z" fill="#fff"/><path d="M96 12h24v24H96z" fill="#2340FF"/><path d="M108 12v24M96 24h24" stroke="#FFC247" stroke-width="3"/><path d="M132 22h18v14h-18z" fill="#BBAAFF"/>
<path d="M22 46h20l3 18H19z" fill="#1F9E78"/><path d="M27 46c0-6 10-6 10 0" fill="none" stroke="${C}" stroke-width="2"/><path d="M58 48h30v16H58z" fill="#BBAAFF"/><path d="M102 50h18v14h-18z" fill="#fff"/><path d="M130 44h22v20h-22z" fill="#D9683C"/><path d="M130 52h22" stroke="#fff" stroke-width="3"/>`,
};
const HOLAT = { huquq_yoq: 'Ruxsat yetishmayapti', avtomat_yopiq: 'Avtojavob vaqtincha yopiq' };
const REJIM = { avtomat: 'Bot javob beryapti', yordamchi: 'Javobni siz tasdiqlaysiz', buyruq: 'Faqat buyruq bilan', kuzatuv: 'Bot faqat eslab qoladi' };

function sahna(d) {
  const ogoh = !S.namuna && HOLAT[S.men.holat];
  const pilla = ogoh || (S.namuna ? 'Bot ishlayapti' : REJIM[S.men.rejim] || '');
  return `<section class="sahna" aria-label="Kun davomida">
<div class="qatlam kun"></div><div class="qatlam tong" id="q-tong"></div><div class="qatlam tun" id="q-tun"></div>
<svg id="q-yulduz" class="keng yulduz" viewBox="0 0 390 260" fill="#fff" aria-hidden="true">${YULDUZ}</svg>
<div class="yoritqich" id="yoritqich"></div>
<svg class="keng shahar" viewBox="0 0 390 150" fill="#1C2A8C" aria-hidden="true"><path d="M0 150V92h30V70h34v34h22V84h12l0-10h20v10h10v66zM262 150V96h18V60h40v24h26v-12h44v78z" opacity=".55"/><path d="M150 150v-34h10c0-22 12-34 28-40l2-14 2 14c16 6 28 18 28 40h10v34z"/></svg>
<svg class="keng dokon" viewBox="0 0 390 200" aria-hidden="true">${bino('#FFE3C7', '#FFF3E4', '#E9B88F', '#2340FF', '#fff')}
<g class="q" id="q-soya">${bino('#4146AE', '#6A70D8', '#2B2F86', '#2036D6', '#98A0F0')}</g>
<rect x="66" y="21" width="258" height="37" rx="8" fill="${C}"/><text id="lavha-nom" x="195" text-anchor="middle" fill="#fff" class="sarlavha"></text>
<g transform="translate(66 104)"><rect width="166" height="74" rx="4" fill="#CBEBFF"/><rect class="q chiroq" width="166" height="74" rx="4" fill="#FFD56E"/>${VITRINA[d.vitrina] || VITRINA.umumiy}<path d="M36 74 62 0h16L52 74z" fill="#fff" opacity=".22"/><rect width="166" height="74" rx="4" fill="none" stroke="${C}" stroke-width="3"/></g>
<g transform="translate(250 102)"><rect width="70" height="94" rx="4" fill="${C}"/><rect x="8" y="8" width="54" height="78" rx="3" fill="#8FC9F5"/><rect class="q chiroq" x="8" y="8" width="54" height="78" rx="3" fill="#E8B65A"/>
<g id="lavha"><path d="M35 14 14 30h42z" fill="none" stroke="${C}" stroke-width="1.500"/><rect id="lavha-fon" x="6" y="29" width="58" height="22" rx="5"/><text id="lavha-matn" x="35" y="44.500" text-anchor="middle" fill="${C}" font-weight="700" font-size="13"></text></g><circle cx="57" cy="66" r="3" fill="${C}"/></g>
<path d="M352 196v-18h22v18z" fill="#D9683C"/><path d="M363 180c-14-6-16-22-10-34 3 8 7 10 10 20 2-14 6-18 13-24 3 16 0 32-13 38z" fill="#1F9E78"/>
<path d="M22 196V96" stroke="${C}" stroke-width="4"/><circle id="q-nur" class="q" cx="22" cy="92" r="26" fill="#FFE7A3"/><circle cx="22" cy="92" r="9" fill="#FFF1C4"/></svg>
<div class="yer"></div>
<div class="sahna-bosh"><img src="/static/vexon_v.png" alt="Vexon">${pilla ? `<${ogoh ? 'button type="button" data-amal="huquq"' : 'span'} class="pilla${ogoh ? ' ogoh' : ''}"><i aria-hidden="true"></i>${x(pilla)}</${ogoh ? 'button' : 'span'}>` : ''}</div>
<div class="soat"><b id="soat"></b><span id="holat" aria-live="polite"></span></div>
<div class="gap" id="gap"></div>
<div class="boshqaruv"><button type="button" class="oyna" id="oyna" data-amal="oyna"></button>
<div class="lenta"><div class="ustunlar" id="ustunlar" aria-hidden="true">${'<i></i>'.repeat(24)}</div><div class="soatlar" aria-hidden="true"><span>00:00</span><span>06:00</span><span>12:00</span><span>18:00</span></div>
<input class="vaqt" id="vaqt" type="range" min="0" max="23" step="1" aria-label="Kun soati"></div></div></section>`;
}

let oynaSoati = null;
function oynaToxta() {
  clearInterval(oynaSoati); oynaSoati = null;
  const t = $('oyna');
  if (t) { t.innerHTML = ikon(I.oyna, 20, true); t.setAttribute('aria-label', 'Kunni boshidan ko‘rish'); }
}

function lavhaNomi(d) {
  const nom = (S.namuna ? S.nom.trim() : d.nomi || (tg && tg.initDataUnsafe.user && tg.initDataUnsafe.user.first_name)) || 'Do‘koningiz';
  const t = $('lavha-nom'), q = nom.length > 22 ? nom.slice(0, 21) + '…' : nom;
  const o = q.length <= 13 ? 19 : q.length <= 17 ? 15 : 12;
  t.textContent = q; t.setAttribute('font-size', o); t.setAttribute('y', 39.5 + o * 0.36);
}

function sahnaQoy(d, h) {
  S.soat = h;
  const v = d.voqealar[h], soat = d.soatlar[h], ochiq = v ? v.ochiq : d.ochiq && d.ochiq[h];
  const oy = h <= 6 || h >= 19;
  const shaffof = (id, q) => { $(id).style.opacity = q; };
  const tun = h <= 5 || h >= 20 ? 1 : h === 6 ? 0.3 : h === 19 ? 0.6 : 0;
  shaffof('q-tun', tun); shaffof('q-yulduz', tun);
  shaffof('q-tong', h <= 7 || h >= 18 ? 1 : h === 8 ? 0.45 : h === 17 ? 0.4 : 0);
  shaffof('q-soya', h <= 5 || h >= 20 ? 1 : h === 6 || h === 19 ? 0.6 : h === 7 || h === 18 ? 0.25 : 0);
  shaffof('q-nur', h <= 6 || h >= 18 ? 0.35 : 0);
  document.querySelectorAll('.chiroq').forEach((e) => { e.style.opacity = h <= 7 || h >= 17 ? 1 : 0; });
  const y = $('yoritqich');
  y.style.background = oy ? '#FFF3CF' : h < 9 || h > 16 ? '#FFD27A' : '#FFE45C';
  y.style.boxShadow = oy ? 'inset -13px -5px 0 #E8D59B' : '0 0 0 10px rgba(255,240,170,.28)';
  // Oy va quyosh chapdagi soat raqamlariga chiqmaydi (o'ng yarmida yuradi).
  const eni = y.parentElement.clientWidth, k = oy ? ((h + 5) % 24) / 11 : (h - 7) / 11;
  y.style.transform = oy ? `translate(${eni - 86 - k * 18}px, ${62 + Math.abs(k - 0.5) * 22}px)`
    : `translate(${eni * 0.55 + k * (eni * 0.45 - 78)}px, ${216 - Math.sin(Math.max(k, 0) * Math.PI) * 148}px)`;
  $('soat').textContent = v ? v.vaqt : String(h).padStart(2, '0') + ':00';
  $('holat').textContent = !soat.soni ? 'Bu soatda bot javob yozmagan'
    : v && v.uzat ? 'Bot bilmadi, sizga uzatdi'
      : ochiq === false ? 'Yopiq, bot javob beryapti' : ochiq ? 'Ochiq, bot javob beryapti' : `Bot ${soat.soni} ta javob yozdi`;
  $('gap').innerHTML = v ? `<div class="p m"><span><b>${x(v.ism)}:</b> ${x(v.savol)}</span></div><div class="p b${v.uzat ? ' uzat' : ''}"><span>${x(v.javob)}</span></div>` : '';
  $('lavha').style.display = ochiq === true || ochiq === false ? '' : 'none';
  $('lavha-matn').textContent = ochiq ? 'Ochiq' : 'Yopiq';
  $('lavha-fon').setAttribute('fill', ochiq ? '#fff' : '#FFC247');
  const eng = Math.max(7, ...d.soatlar.map((s) => s.soni));
  [...$('ustunlar').children].forEach((e, i) => {
    const s = i > d.hozir ? { soni: 0 } : d.soatlar[i];
    e.style.height = (s.soni ? 5 + s.soni / eng * 35 : 3) + 'px';
    e.className = i === h ? 'hozir' : !s.soni ? 'jim' : s.uzat ? 'uzat' : '';
  });
  const r = $('vaqt'); r.value = h; r.setAttribute('aria-valuetext', $('soat').textContent + ', ' + $('holat').textContent);
  bosh(tun === 1 ? '#070A2C' : h <= 7 || h >= 18 ? '#3A3CB4' : '#2E74FF');
}

/* ══ EKRANLAR ══════════════════════════════════════════════════════ */
function bosh(rang) { try { tg.setHeaderColor(rang); } catch { /* eski Telegram */ } }
function chiz(html) {
  oynaToxta();
  const e = $('ekran'); e.innerHTML = html; e.removeAttribute('aria-busy');
}

function navChiz() {
  $('nav').innerHTML = '<div>' + [['bugun', 'Bugun'], ['mijozlar', 'Mijozlar'], ['biznesim', 'Biznesim']].map(([k, n]) =>
    `<button type="button" data-tab="${k}"${S.tab === k ? ' aria-current="page"' : ''}>${ikon(I[k === 'mijozlar' ? 'mijoz' : k === 'biznesim' ? 'biznes' : k])}${n}</button>`).join('') + '</div>';
}

/* `chaqiriq` — tez-tez bosilganda kech kelgan eski javob yangi ekranni bosmasin. */
async function och(tab, qoshimcha) {
  const n = ++S.chaqiriq;
  S.tab = tab; S.karta = null;
  $('nav').hidden = false; navChiz();
  try { tg.BackButton.hide(); } catch { /* brauzer */ }
  $('ekran').setAttribute('aria-busy', 'true');
  try {
    const d = await ol(tab);
    if (n !== S.chaqiriq) return;
    S.d = d; S.narx = {}; yopilishSorasinmi();
    ({ bugun: bugunChiz, mijozlar: mijozlarChiz, biznesim: biznesimChiz })[tab](d);
    window.scrollTo(0, qoshimcha || 0);
  } catch (e) { if (n === S.chaqiriq) xatoChiz(e, () => och(tab)); }
}

function xatoChiz(e, qayta) {
  chiz(`<div class="kutish"><p>${x(e.message)}</p><button type="button" class="katta" id="qayta">Qayta urinish</button></div>`);
  $('qayta').onclick = qayta;
}

function bugunSarlavhasi(d) {
  if (S.namuna) return ['Siz uxlaysiz, bot mijozga javob beradi', 'Telegram’ingizni ulaysiz va narxlarni yozasiz, xolos.'];
  const jami = d.oy_javob ? `${d.oy[0].toUpperCase() + d.oy.slice(1)}da jami ${pul(d.oy_javob)} ta javob, ${pul(d.oy_mijoz)} ta mijoz.` : '';
  if (d.yopiqda) return [`Yopiq paytda bot ${d.yopiqda} ta savolga javob berdi`, jami];
  if (d.avto) return [`Bugun bot ${d.avto} ta savolga javob berdi`, jami];
  if (d.tasdiq) return [`Bugun bot yozgan ${d.tasdiq} ta javob mijozga ketdi`, jami];
  if (d.oy_javob) return ['Bugun hali javob yozilmadi', jami];
  return ['Bot tayyor, birinchi mijozni kutyapti', 'Mijoz yozishi bilan suhbat shu yerda ko‘rinadi.'];
}

function bugunChiz(d) {
  const [sarlavha, izoh] = bugunSarlavhasi(d);
  const kut = d.kutayotgan.slice(0, 3);
  chiz(sahna(d) + `<div class="varaq"><h1 class="sarlavha">${x(sarlavha)}</h1><p class="izoh">${x(izoh)}</p>
${S.namuna ? (S.men.pro ? '' : `<label class="yorliq" for="dokon-nomi">O‘z do‘koningizda ko‘ring, nomini yozing</label><input class="maydon" id="dokon-nomi" maxlength="20" autocomplete="off" placeholder="Masalan, Nafosat kiyim" value="${x(S.nom)}">`)
    + `<button type="button" class="katta" data-amal="${S.men.pro ? 'ulash' : 'pro'}">${S.men.pro ? 'Telegram’ni ulash' : 'Pro’ga o‘tish'}</button>` : ''}
${!d.bilim_bor ? '<h2>Bot hali do‘koningizni bilmaydi</h2><p class="izoh">Mahsulot va narxlarni yozing, bot faqat shularga tayanib javob beradi.</p><button type="button" class="katta" data-tab="biznesim">Narxlarni yozish</button>' : ''}
${kut.length ? `<h2>Sizdan javob kutyapti</h2><div class="kutlar">${kut.map((k) => `<button type="button" data-mijoz="${x(k.chat_id)}"><span><b>${x(k.ism)}:</b> ${x(k.savol)}</span><small>${x(k.vaqt)}</small>${ikon(I.ong, 18)}</button>`).join('')}</div>${
    d.kutayotgan.length > 3 ? `<button type="button" class="havola" data-tab="mijozlar">Yana ${d.kutayotgan.length - 3} ta</button>` : ''}` : ''}</div>`);
  lavhaNomi(d);
  // Eng ta'sirlisi — do'kon yopiq paytdagi oxirgi javob; bo'lmasa oxirgisi.
  const soatlar = Object.keys(d.voqealar).map(Number);
  const tunda = soatlar.filter((h) => d.voqealar[h].ochiq === false && !d.voqealar[h].uzat);
  sahnaQoy(d, S.namuna ? 2 : (tunda.length ? tunda : soatlar).at(-1) ?? d.hozir);
  oynaToxta();
}

function mijozlarChiz(d) {
  S.soz = ''; S.tur = ''; S.kop = 100;
  chiz(`<header class="bosh kok"><div class="bosh-qator"><div><h1 class="sarlavha">Mijozlar</h1><p>${d.pufaklar.length ? 'Oxirgi 30 kunda nimani so‘rashdi' : 'Sizga yozgan hamma odam shu yerda'}</p></div>
${d.mijozlar.length ? `<button type="button" class="tugma" data-amal="excel">${ikon(I.fayl, 18)}Excel</button>` : ''}</div>
${d.pufaklar.length ? `<div class="pufaklar">${d.pufaklar.map((p) => `<button type="button" data-tur="${x(p.nom)}" aria-pressed="false"><span class="son">${p.soni}</span><span class="nom">${x(p.nom)}</span></button>`).join('')}</div>` : ''}</header>
<div class="varaq">${d.mijozlar.length ? `<label class="qidir">${ikon(I.qidir)}<input type="search" id="soz" aria-label="Mijozlardan qidirish" placeholder="Ism, telefon yoki mahsulot"></label>` : ''}<div id="royxat"></div></div>`);
  bosh('#2340FF');
  royxatChiz();
}

const oddiy = (s) => s.toLowerCase().replace(/[ʻʼ’‘`']/g, '');
function royxatChiz() {
  const d = S.d, s = oddiy(S.soz.trim()), raqam = s.replace(/\D/g, '');
  const mos = d.mijozlar.filter((m) => (!S.tur || m.tur === S.tur) && (!s || oddiy(m.ism + ' ' + m.qiziqish).includes(s)
    || (raqam.length > 2 && m.tel.replace(/\D/g, '').includes(raqam))));
  const tartib = d.pufaklar.map((p) => p.nom);
  $('royxat').innerHTML = (S.tur ? `<div class="filtr"><b>${x(S.tur)} so‘raganlar</b><button type="button" class="havola" data-tur="">Hammasi</button></div>` : '')
    + '<div class="royxat">' + mos.slice(0, S.kop).map((m) => `<button type="button" class="odam t${tartib.indexOf(m.tur) + 1}" data-mijoz="${x(m.chat_id)}"><span class="harf" aria-hidden="true">${x([...m.ism.replace(/^@/, '')][0] || '?').toUpperCase()}</span>
<span class="odam-matn"><b>${x(m.ism)}</b><span>${x(m.qiziqish || m.tel)}</span></span>${m.kut ? '<small class="kutyapti">Kutyapti</small>' : `<small>${x(m.vaqt)}</small>`}</button>`).join('') + '</div>'
    + (mos.length > S.kop ? `<button type="button" class="havola" data-amal="kop">Yana ko‘rsatish (${mos.length - S.kop})</button>` : '')
    + (mos.length ? '' : `<p class="yoq">${d.mijozlar.length ? 'Bunday mijoz topilmadi. Ismning bir qismini yoki telefonning oxirgi raqamlarini yozib ko‘ring.'
      : 'Hali hech kim yozmagan. Kimdir Telegram’da sizga yozsa, shu yerda paydo bo‘ladi.'}</p>`);
  const p = document.querySelector('.pufaklar');
  if (p) {
    p.classList.toggle('tanlangan', !!S.tur);
    p.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.tur === S.tur)));
  }
}

async function kartaOch(chat_id) {
  const n = ++S.chaqiriq, joy = window.scrollY;
  S.karta = { chat_id, qayt: S.karta ? S.karta.qayt : { tab: S.tab, joy } };
  $('nav').hidden = true; $('ekran').setAttribute('aria-busy', 'true');
  try { tg.BackButton.show(); } catch { /* brauzer */ }
  try {
    const m = await ol('mijoz/' + chat_id);
    if (n !== S.chaqiriq) return;
    S.karta = { ...S.karta, ...m, bosqich: m.savol ? 'kut' : 'erkin', matn: '' };
    kartaChiz(); window.scrollTo(0, m.savol ? 0 : document.body.scrollHeight);
  } catch (e) { if (n === S.chaqiriq) xatoChiz(e, () => kartaOch(chat_id)); }
}

function kartaChiz() {
  const k = S.karta, kut = k.bosqich === 'kut';
  const sarlavha = kut ? k.savol.matn : k.bosqich === 'erkin' ? k.ism : 'Javobingiz yuborildi';
  const izoh = kut ? (k.savol.qoralama ? `${k.ism} ${k.savol.vaqt} da yozdi. Bot javob taklif qildi, tekshirib yuboring.` : `${k.ism} ${k.savol.vaqt} da so‘radi, bot javobini bilmadi.`)
    : k.bosqich === 'erkin' ? k.qiziqish : `${k.ism} uni ${k.kanal}’da ko‘radi.`;
  let kun = '';
  const suhbat = k.suhbat.map((s) => {
    const yangiKun = s.kun !== kun ? `<div class="kunn">${x(s.kun)}</div>` : ''; kun = s.kun;
    return `${yangiKun}<div class="p ${s.mijoz ? 'm' : 'b'}${s.yangi ? ' yangi' : ''}">${x(s.matn)}</div>`;
  }).join('');
  const tayyor = !kut ? [] : k.savol.tayyor.length ? k.savol.tayyor : /bormi|bor mi/i.test(k.savol.matn) ? ['Ha, bor.', 'Hozircha yo‘q.'] : [];
  const yozish = `${tayyor.length ? `<div class="tayyor">${tayyor.map((t) => `<button type="button" class="tugma och" data-tayyor="${x(t)}">${x(t)}</button>`).join('')}</div>` : ''}
<div class="yozish"><textarea id="javob" rows="1" maxlength="2000" aria-label="${x(k.ism)} uchun javob" placeholder="Javob yozing">${x(k.matn)}</textarea><button type="button" class="yubor" data-amal="yubor" aria-label="Yuborish">${ikon(I.yubor, 22)}</button></div>`;
  const pastki = k.bosqich === 'sora' ? `<div class="sora"><b>Bot buni eslab qolsinmi?</b><br>Keyingi safar shu savolga o‘zi javob beradi.<div><button type="button" class="tugma" data-eslab="1">Eslab qolsin</button><button type="button" class="tugma oq" data-eslab="0">Kerak emas</button></div></div>`
    : k.bosqich === 'tugadi' ? `${k.yakun ? `<b>${x(k.yakun)}</b>` : ''}<button type="button" class="katta siyoh" data-amal="orqa">Orqaga qaytish</button>`
      : k.yozsa_boladi ? yozish : `<p class="izoh">${x(k.kanal)} faqat oxirgi 24 soatda yozgan odamga javob yozishga ruxsat beradi. ${x(k.ism)} yana yozsa, shu yerdan javob berasiz.</p>`;
  chiz(`<header class="karta-bosh${kut ? ' kutadi' : ''}"><div class="bosh-qator"><button type="button" class="orqa" data-amal="orqa">${ikon(I.orqa)}Orqaga</button>
${k.tel ? `<a class="tugma" href="tel:${x(k.tel.replace(/[^\d+]/g, ''))}">${ikon(I.tel, 18)}Qo‘ng‘iroq</a>` : k.havola ? `<button type="button" class="tugma" data-amal="chat">${ikon(I.chat, 18)}Chatni ochish</button>` : ''}</div>
<h1 class="sarlavha${sarlavha.length > 60 ? ' uzun' : ''}">${x(sarlavha)}</h1><p>${x(izoh)}</p></header>
<div class="varaq"><div class="kim"><div><strong>${x(k.ism)}</strong>${k.tel ? `<div>${x(k.tel)}</div>` : ''}</div>
${typeof k.bot_yoniq === 'boolean' ? `<b id="kalit-nom">${k.bot_yoniq ? 'Bot yozadi' : 'Faqat siz'}</b><button type="button" class="kalit" role="switch" aria-checked="${k.bot_yoniq}" aria-label="Bu suhbatda bot javob bersin" data-amal="kalit"><span></span></button>` : ''}</div>
<div class="suhbat">${suhbat || '<p class="yoq">Saqlangan yozishma yo‘q. Suhbatlar 90 kun saqlanadi.</p>'}</div></div><footer class="javob">${pastki}</footer>`);
  bosh(kut ? '#FFC247' : '#2340FF');
}

async function javobYubor() {
  const k = S.karta, matn = $('javob').value.trim();
  if (!matn) { $('javob').focus(); return; }
  const r = await ol(`mijoz/${k.chat_id}/javob`, { matn, id: k.savol ? k.savol.id : null });
  if (S.karta !== k) return;
  k.suhbat.push({ mijoz: false, matn, kun: 'Bugun', yangi: true });
  k.yuborildi = k.savol; k.savol = null; k.matn = '';
  if (k.bosqich === 'erkin') xabar('Yuborildi'); else { k.bosqich = r.eslab ? 'sora' : 'tugadi'; tebrat('success'); }
  kartaChiz(); window.scrollTo(0, document.body.scrollHeight);
}

/* ── Biznesim ── */
const QOSHILADI = [['nomi', 'Nomi', 'Nomi: ', 'Masalan, Nafosat kiyim'], ['yetkazish', 'Yetkazish', 'Yetkazib berish: ', 'Masalan, shahar bo‘ylab 25 000 so‘m'],
  ['manzil', 'Manzil', 'Manzil: ', 'Masalan, Chilonzor, 9-mavze'], ['vaqt', 'Ish vaqti', 'Ish vaqti: ', 'Masalan, har kuni 09:00-20:00']];
const birlik = (m) => (m.birlik === '$' ? '$' : SOM);

function biznesimChiz(d) {
  const mahsulot = d.qatorlar.filter((q) => q.tur === 'mahsulot'), fakt = d.qatorlar.filter((q) => q.tur === 'fakt');
  const boshqa = d.qatorlar.filter((q) => q.tur === 'boshqa'), malumot = d.qatorlar.filter((q) => q.tur === 'malumot');
  if (!mahsulot.some((m) => m.i === S.tanlangan)) S.tanlangan = mahsulot.length ? mahsulot[0].i : null;
  const qator = (nom, ichi, amal) => `<button type="button" ${amal}>${nom ? `<span class="n">${x(nom)}</span>` : ''}<span class="q">${ichi}</span>${ikon(I.ong, 18)}</button>`;
  chiz(`<header class="bosh havo"><h1 class="sarlavha">Biznesim</h1><p>${mahsulot.length ? 'Narxni o‘zgartiring, bot javobi ham o‘zgaradi.' : 'Mahsulot va narxlarni yozing, bot shularga tayanib javob beradi.'}</p>${mahsulot.length ? '<div class="misol" id="misol" aria-live="polite"></div>' : ''}</header>
<div class="varaq"><div class="yorliqlar">${mahsulot.map((m) => `<div class="narx" data-narx-i="${m.i}"><button type="button" data-qator="${m.i}" aria-label="${x(m.nom)}: o‘zgartirish"><b>${x(m.nom)}</b>${x(m.izoh)}</button><label><input inputmode="numeric" autocomplete="off" aria-label="${x(m.nom)} narxi" data-narx="${m.i}" value="${x(m.narx)}"><span>${birlik(m)}</span></label></div>`).join('')}
<button type="button" class="qosh" data-amal="mahsulot">${ikon(I.plus, 26)}Mahsulot qo‘shish</button></div>
<h2>Do‘kon haqida</h2><div class="qatorlar">${QOSHILADI.map(([k, nom]) => {
    const bor = malumot.filter((q) => q.kalit === k);
    return bor.length ? bor.map((q) => qator(nom, x(q.qiymat), `data-qator="${q.i}"`)).join('') : qator(nom, '<span class="yozilmagan">Yozish</span>', `data-qosh="${k}"`);
  }).join('')}</div>
<h2>Boshqa ma’lumotlar</h2><div class="qatorlar">${boshqa.map((q) => qator('', x(q.matn), `data-qator="${q.i}"`)).join('')}${qator('', '<span class="yozilmagan">Yana qo‘shish</span>', 'data-qosh=""')}</div>
${fakt.length ? `<h2>Bot eslab qolgan javoblar</h2><div class="qatorlar">${fakt.map((q) => qator('', `<small>${x(q.savol)}</small>${x(q.javob)}`, `data-qator="${q.i}"`)).join('')}</div>` : ''}
${d.belgi > d.chegara * 0.85 ? `<p class="izoh">Joy kam qoldi: ${pul(d.belgi)} / ${pul(d.chegara)} belgi. Eskirgan qatorlarni o‘chiring.</p>` : ''}
<button type="button" class="katta saqla" id="saqla" data-amal="saqla" hidden>Narxlarni saqlash</button></div>`);
  bosh('#7FD6FF'); misolChiz();
}

function misolChiz() {
  const m = S.d.qatorlar.find((q) => q.i === S.tanlangan), e = $('misol');
  if (!m || !e) return;
  const narx = S.narx[m.i] ?? m.narx;
  e.innerHTML = `<div class="p m">${x(m.nom)} qancha turadi?</div><div class="p b">${x(m.nom)} <b>${x(narx || '0')} ${birlik(m)}</b>.${m.izoh ? `<br>${x(m.izoh[0].toUpperCase() + m.izoh.slice(1))}.` : ''}</div>`;
  document.querySelectorAll('.narx').forEach((n) => n.classList.toggle('tanlangan', Number(n.dataset.narxI) === m.i));
}

function yopilishSorasinmi() {
  const bor = Object.keys(S.narx).length > 0;
  if ($('saqla')) $('saqla').hidden = !bor;
  try { if (bor) tg.enableClosingConfirmation(); else tg.disableClosingConfirmation(); } catch { /* eski Telegram */ }
}

/* Saqlanmagan narxlar ham shu so'rovda ketadi: javob butun ro'yxatni
   yangilaydi, alohida yuborilsa ekrandagi yozilgan narx yo'qolardi. */
async function biznesSaqla(amallar, matn) {
  const joy = window.scrollY, tab = S.chaqiriq;
  const narxlar = Object.entries(S.narx).filter(([i]) => !amallar.some((a) => a.i === Number(i))).map(([i, narx]) => ({ i: Number(i), narx }));
  try {
    const d = await ol('biznesim', { versiya: S.d.versiya, amallar: [...narxlar, ...amallar] });
    if (tab !== S.chaqiriq) return;
    S.d = d;
  } catch (e) {
    if (!e.tana.yangi) throw e;
    S.d = e.tana.yangi; S.narx = {}; varaqaYop(); biznesimChiz(S.d); yopilishSorasinmi();
    throw e;
  }
  S.narx = {}; varaqaYop(); biznesimChiz(S.d); yopilishSorasinmi(); window.scrollTo(0, joy); xabar(matn);
}

/* ══ VARAQA (pastdan chiqadigan oyna) ══════════════════════════════ */
let qaytFokus = null;
function varaqaOch(html) {
  qaytFokus = document.activeElement;
  $('varaqa').innerHTML = html; $('varaqa').hidden = $('parda').hidden = false; $('ilova').inert = true;
  document.body.style.overflow = 'hidden';
  const birinchi = $('varaqa').querySelector('input,textarea,button'); if (birinchi) birinchi.focus();
  try { tg.BackButton.show(); } catch { /* brauzer */ }
}
function varaqaYop() {
  if ($('varaqa').hidden) return false;
  $('varaqa').hidden = $('parda').hidden = true; $('ilova').inert = false; document.body.style.overflow = '';
  if (qaytFokus && qaytFokus.isConnected) qaytFokus.focus();
  if (!S.karta) { try { tg.BackButton.hide(); } catch { /* brauzer */ } }
  return true;
}
const saqlaTugma = (matn = 'Saqlash') => `<button type="button" class="katta" id="v-saqla">${matn}</button>`;

function mahsulotVaraqasi() {
  varaqaOch(`<h2 id="varaqa-nom">Yangi mahsulot</h2><label class="yorliq" for="v-nom">Nomi</label><input class="maydon" id="v-nom" maxlength="40" placeholder="Masalan, Qishki palto">
<label class="yorliq" for="v-narx">Narxi, so‘m</label><input class="maydon" id="v-narx" inputmode="numeric" autocomplete="off" placeholder="890 000">
<label class="yorliq" for="v-izoh">Razmer, rang yoki boshqa izoh (shart emas)</label><input class="maydon" id="v-izoh" maxlength="60" placeholder="46, 48 razmer">${saqlaTugma('Qo‘shish')}`);
  $('v-narx').oninput = (e) => { e.target.value = pul(e.target.value); };
  $('v-saqla').onclick = (e) => band(e.currentTarget, () => {
    const nom = $('v-nom').value.trim(), narx = $('v-narx').value;
    if (!nom || !narx) throw new Xato('Mahsulot nomi va narxini yozing.');
    return biznesSaqla([{ yangi: { nom, narx, izoh: $('v-izoh').value.trim() } }], 'Qo‘shildi');
  });
}

function qoshVaraqasi(kalit) {
  const [, nom, prefiks, misol] = QOSHILADI.find((q) => q[0] === kalit) || ['', 'Boshqa ma’lumot', '', 'Masalan, karta orqali to‘lov bor'];
  varaqaOch(`<h2 id="varaqa-nom">${x(nom)}</h2><input class="maydon" style="margin-top:14px" id="v-matn" maxlength="450" aria-labelledby="varaqa-nom" placeholder="${x(misol)}">${saqlaTugma()}`);
  $('v-saqla').onclick = (e) => band(e.currentTarget, () => {
    const matn = $('v-matn').value.trim();
    if (!matn) throw new Xato('Avval matnni yozing.');
    return biznesSaqla([{ qosh: prefiks + matn }], 'Saqlandi');
  });
}

function qatorVaraqasi(i) {
  const q = S.d.qatorlar.find((o) => o.i === i), fakt = q.tur === 'fakt', mal = q.tur === 'malumot';
  varaqaOch(`<h2 id="varaqa-nom">${x(fakt ? q.savol : q.nom || 'Ma’lumot')}</h2>${q.tur === 'mahsulot' ? '<p class="izoh">Bot shu qatorni aynan shunday o‘qiydi.</p>' : ''}<textarea class="maydon" style="margin-top:14px" id="v-matn" maxlength="450" aria-labelledby="varaqa-nom">${x(fakt ? q.javob : mal ? q.qiymat : q.matn)}</textarea>${saqlaTugma()}<button type="button" class="ochir" id="v-ochir">O‘chirish</button>`);
  $('v-saqla').onclick = (e) => band(e.currentTarget, () => {
    const matn = $('v-matn').value.trim();
    if (!matn) throw new Xato('Matn bo‘sh. O‘chirish uchun «O‘chirish»ni bosing.');
    return biznesSaqla([{ i, matn: fakt ? `- «${q.savol}» → ${matn}` : mal ? q.prefiks + matn : matn }], 'Saqlandi');
  });
  // Ikki bosqichli: bitta adashgan bosish narxni o'chirib yubormasin.
  $('v-ochir').onclick = (e) => {
    const t = e.currentTarget;
    if (!t.dataset.aniq) { t.dataset.aniq = '1'; t.textContent = 'O‘chirishni tasdiqlang'; return; }
    band(t, () => biznesSaqla([{ i, ochir: true }], 'O‘chirildi'));
  };
}

function ulashVaraqasi(faqatHuquq) {
  const [a, b] = S.men.huquqlar;
  varaqaOch(`<h2 id="varaqa-nom">${faqatHuquq ? 'Botga ruxsat bering' : 'Telegram’ni ulash'}</h2><ol><li>Telegram’da <b>${x(S.men.yol)}</b> bo‘limiga kiring.</li>${faqatHuquq ? `<li><b>@${x(S.men.bot)}</b> ni tanlang.</li>` : `<li>Qidiruvga <b>@${x(S.men.bot)}</b> deb yozing va tanlang.</li>`}<li>«${x(a)}» va «${x(b)}» ruxsatlarini yoqing.</li></ol><button type="button" class="katta" id="v-saqla">Bajardim, tekshirish</button>`);
  $('v-saqla').onclick = () => { varaqaYop(); boshla(); };
}

/* ══ BOSISHLAR ═════════════════════════════════════════════════════ */
function orqaga() {
  if (varaqaYop()) return;
  if (S.karta) { const q = S.karta.qayt; och(q.tab, q.joy); }
}
const AMAL = {
  orqa: orqaga,
  pro() { const h = `https://t.me/${S.men.bot || 'vexonai'}?start=pro`; try { tg.openTelegramLink(h); } catch { location.href = h; } },
  ulash: () => ulashVaraqasi(false), huquq: () => (S.men.holat === 'huquq_yoq' ? ulashVaraqasi(true) : xabar('Avtojavob bot bo‘ylab vaqtincha yopilgan. Ochilishi bilan o‘zi ishlaydi.')),
  mahsulot: mahsulotVaraqasi,
  saqla: (t) => band(t, () => biznesSaqla([], 'Saqlandi, bot endi shu narxni aytadi')),
  yubor: (t) => band(t, javobYubor),
  excel: (t) => band(t, async () => { await ol('excel', {}); xabar(S.namuna ? 'Pro’da fayl botdagi chatingizga keladi.' : 'Fayl botdagi chatingizga yuborildi'); }),
  kalit: (t) => band(t, async () => { const k = S.karta; k.bot_yoniq = (await ol(`mijoz/${k.chat_id}/bot`, { yoniq: !k.bot_yoniq })).yoniq; t.setAttribute('aria-checked', k.bot_yoniq); $('kalit-nom').textContent = k.bot_yoniq ? 'Bot yozadi' : 'Faqat siz'; tebrat('tanlov'); }),
  chat() { const h = S.karta.havola; try { if (h.startsWith('https://t.me/')) tg.openTelegramLink(h); else tg.openLink(h); } catch { window.open(h, '_blank', 'noopener'); } },
  kop() { S.kop += 100; royxatChiz(); },
  oyna() {
    if (oynaSoati) { oynaToxta(); return; }
    const d = S.d; sahnaQoy(d, 0);
    oynaSoati = setInterval(() => { if (S.soat >= d.hozir) oynaToxta(); else sahnaQoy(d, S.soat + 1); }, 1500);
    $('oyna').innerHTML = ikon(I.toxta, 20, true); $('oyna').setAttribute('aria-label', 'To‘xtatish');
  },
};
document.addEventListener('click', (e) => {
  const t = e.target.closest('button,a'); if (!t || t.disabled) return;
  const m = t.dataset;
  if (m.tab) {
    if (Object.keys(S.narx).length) { xabar('Avval yangi narxlarni saqlang.', true); return; }
    tebrat('tanlov'); och(m.tab);
  } else if (m.mijoz) kartaOch(m.mijoz);
  else if ('tur' in m) { S.tur = S.tur === m.tur ? '' : m.tur; S.kop = 100; tebrat('tanlov'); royxatChiz(); }
  else if (m.tayyor) { const j = $('javob'); j.value = m.tayyor; boyi(j); j.focus(); }
  else if (m.eslab) band(t, async () => {
    const k = S.karta, ha = m.eslab === '1';
    await ol('eslab', { id: k.yuborildi.id, ha });
    k.bosqich = 'tugadi'; k.yakun = ha ? 'Bot eslab qoldi.' : 'Bot buni eslab qolmadi.'; kartaChiz();
  });
  else if (m.qator) qatorVaraqasi(Number(m.qator));
  else if ('qosh' in m) qoshVaraqasi(m.qosh);
  else if (m.amal && AMAL[m.amal]) AMAL[m.amal](t);
});
function boyi(t) { t.style.height = '48px'; t.style.height = Math.min(t.scrollHeight, 140) + 'px'; }
document.addEventListener('input', (e) => {
  const t = e.target;
  if (t.id === 'vaqt') {
    oynaToxta(); const h = Math.min(S.d.hozir, Number(t.value));
    if (h !== S.soat) { tebrat('tanlov'); sahnaQoy(S.d, h); } else t.value = h;
  } else if (t.id === 'soz') { S.soz = t.value; S.kop = 100; royxatChiz(); }
  else if (t.id === 'javob') { S.karta.matn = t.value; boyi(t); }
  else if (t.id === 'dokon-nomi') { S.nom = t.value; lavhaNomi(S.d); try { localStorage.setItem('dokon', S.nom); } catch { /* yopiq */ } }
  else if (t.dataset.narx) {
    const i = Number(t.dataset.narx), asl = S.d.qatorlar.find((q) => q.i === i).narx;
    t.value = pul(t.value); S.tanlangan = i;
    if (t.value === asl) delete S.narx[i]; else S.narx[i] = t.value;
    misolChiz(); yopilishSorasinmi();
  }
});
document.addEventListener('focusin', (e) => { if (e.target.dataset && e.target.dataset.narx) { S.tanlangan = Number(e.target.dataset.narx); misolChiz(); } });
document.addEventListener('keydown', (e) => { if (e.key === 'Escape') orqaga(); });
$('parda').addEventListener('click', varaqaYop);

/* ══ BOSHLASH ══════════════════════════════════════════════════════ */
async function boshla() {
  S.namuna = false; S.narx = {};
  try { S.men = await ol('men'); } catch (e) { $('nav').hidden = true; xatoChiz(e, boshla); return; }
  S.namuna = !S.men.pro || !S.men.ulangan;
  $('belgi').hidden = !S.namuna;
  $('belgi').innerHTML = `<span>Bu namuna. Do‘kon va raqamlar o‘ylab topilgan.</span><button type="button" data-amal="${S.men.pro ? 'ulash' : 'pro'}">${S.men.pro ? 'Ulash' : 'Pro olish'}</button>`;
  och('bugun');
}
function tema() { document.documentElement.dataset.tema = (tg && tg.colorScheme) || (matchMedia('(prefers-color-scheme:dark)').matches ? 'dark' : 'light'); }
tema();
try { S.nom = localStorage.getItem('dokon') || ''; } catch { /* yopiq */ }
if (tg && tg.initData) {
  tg.ready(); tg.expand(); tg.onEvent('themeChanged', tema);
  try { tg.BackButton.onClick(orqaga); tg.disableVerticalSwipes(); } catch { /* eski Telegram */ }
  boshla();
} else {
  chiz('<div class="kutish"><p>Bu ilova Telegram ichida ochiladi: botga /biznes deb yozing va «Biznes ilovasi» tugmasini bosing.</p></div>');
}
})();
