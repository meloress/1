# Telegram Business — egasi nomidan yozuvchi bot

Bu fayl — Telegram Business funksiyasining TO'LIQ qoidalari va keyingi ishlar
rejasi. `CLAUDE.md` da faqat qisqa ko'rsatkich bor; bu sohada ishlashdan
oldin shu faylni o'qing. Bosqichlar rejasi va asl qarorlar — `REJA.md`.

## Kod xaritasi

| Fayl | Nima |
|---|---|
| `handlers/biznes.py` | ulanish, `biznes_kimdan` (tsikl himoyasi), nuqtali buyruqlar, Yordamchi/Avtomat, `/biznes` ekrani, kartoteka, egasining topshirig'i (mavzu), `/mijozlar`, profil/story |
| `handlers/buyurtma.py` | BUYURTMALAR: yig'ish, kartochka, ro'yxat, kunlik hisob («Buyurtmalar» bo'limi) |
| `handlers/biznes_uslub.py` | egasining USLUBI: namuna yig'ish, o'rganish, uslub bloki, «Uslubim» ekrani |
| `services/ai.py` | `BIZNES_INSTRUCTIONS` (mijoz yo'lining o'z prompti), `biznes_yoriqnoma=` parametri, `egasiga_ajrat`, `biznes_kun_xulosasi`, `BIZNES_MANBA` |
| `db/database.py` | `biznes_*` jadvallar va funksiyalar (SQL faqat shu yerda) |
| `core/config.py` | `BIZNES_*` konstantalar |
| `core/csv_fayl.py` | CSV formula-injection himoyasi (panel bilan umumiy) |
| `tests/test_biznes*.py` | har bosqichga bitta test, hammasi oflayn |
| `tests/eval_biznes.py` | ANIQLIK — jonli model, qo'lda (prompt o'zgarsa oldin/keyin) |

Menyu (2026-09-30, sinov davri tugadi): `/biznes` — HAMMAGA (`COMMON_COMMANDS`; bepul
bossa ulanish holati va /pro), `/mijozlar` — faqat Pro (`PRO_COMMANDS`). Avtomat rejim ochiq (`BIZNES_AVTOMAT_OCHIQ = True`, egasi 2026-09-26 da o'lchovsiz ochdi).

## Egasining bot DM'i: bitta «💼 Biznes» mavzusi

⛔️ Mavzular yoqilgan shaxsiy chatda `message_thread_id` SIZ yuborilgan xabar HAR SAFAR
yangi mavzu ochadi (jonli ko'rilgan, 2026-09-25) — har qoralama alohida mavzu edi. Shuning
uchun egasiga ketadigan hamma Business xabari `handlers/biznes.py::_dm_yubor()` dan o'tadi:
`biznes_mavzusi()` mavzuni bir marta ochadi (`createForumTopic`, per-dm qulf — ikkita
ochilmasin), id `biznes_profil.dm_mavzu` da. Egasi mavzuni o'chirsa Telegram "thread not
found" deydi — yangisi ochilib xabar bir marta qayta yuboriladi. Mavzu ochilmasa (mavzular
o'chiq) — mavzusiz, qayta urinish soatiga bir. Mijozga ketadigan xabarlar bunga TEGMAYDI
(ular `business_connection_id` bilan). `nomla_mavzu()` bu mavzuni `biznes_mavzumi()` bilan
o'tkazib yuboradi — qoralamalar tarixga yozilmagani uchun egasining u yerdagi birinchi
savoli "yangi mavzu" bo'lib ko'rinib, nom ustidan yozilardi. `test_biznes_mavzu.py`.

Callback'dan keladigan javoblar (`query.message.answer`) o'zi shu mavzuga tushadi — aiogram
mavzuni xabardan oladi.

## Faqat egasi biladigan savol — `[tanlov:]`, va «🤖 avtojavob» belgisi

Jonli sinov (2026-09-25): bot egasi nomidan "menda ham sigaret qolmagan" (egasi chekmaydi) va
"boramiz, 9:00 da" (egasining vaqtini bilmay) deb yozdi. Model rolni o'ynab bo'shliqni to'qiydi.

⛔️ **Qoida `BIZNES_INSTRUCTIONS` da (statik, keshlanadi):** egasining shaxsiy hayoti haqida fakt
to'qima, uning nomidan va'da berma — o'rniga `[tanlov: savol | variant | variant]`. Prompt kafolat
emas, shuning uchun markerni **kod** ushlaydi (`services.ai.tanlov_ajrat`, `egasiga_ajrat` naqshi;
buzilgani ham tanlov — variantsiz):
- **Yordamchi:** soxta qoralama o'rniga egasiga "buni faqat siz bilasiz" + variant tugmalari
  (`bz:yv:<lid>:<n>`), «O'zim yozaman», «Bekor». «Yuborish» tugmasi YO'Q — bir bosishda yolg'on
  ketmasin. Variantlar `biznes_loyiha.variantlar` (JSONB) da; `n` ro'yxat chegarasida tekshiriladi
  (`isinstance(bool)`). Tanlangan variant — modelning matni: `yuborildi`, namuna EMAS.
- **Avtomat:** suhbatdoshga marker ortidagi neytral gap (yoki `NEYTRAL_JAVOB`), chat pauzada,
  egasiga o'sha tugmalar. Egasi chatga o'zi yozsa kutayotgan tanlov eskiradi (avtomatda ham).
- **`.javob`:** marker chatga ketmaydi (egasi mazmunni o'zi aytgan — qaror uniki).

**Biznes ham, shaxsiy ham:** rejim yo'q — bot faqat Bilimda (`[EGASI HAQIDA]`) yozilganga tayanadi;
biznes yozilmagan bo'lsa narx/mahsulot haqida gapirmaydi. Suhbatdosh "mijoz" deb emas,
"suhbatdosh" (do'st, oila ham) deb ataladi.

**«🤖 avtojavob» belgisi.** Telegram bot nomini (hozir «Vexon Ai») faqat EGASIGA ko'rsatadi. Bot o'zi
(egasi ko'rmasdan) yuborgan AVTOMAT javob oxiriga kursiv belgi qo'shiladi (`avto_matn`,
`biznes_ulanish.avto_belgi`, standart yoqilgan, `/biznes` → «🤖 belgisi»). Yordamchida yo'q —
egasi bosgan matn uning so'zi. ⚠️ Tarixga BELGISIZ matn yoziladi, aks holda model belgini o'z
uslubi deb takrorlaydi.

Narx (`tiktoken`): `BIZNES_INSTRUCTIONS` 293 → **601**, yo'riqnoma +28 (yordamchi) / +50 (avtomat) —
har qoralama ~**+340 token**. `test_biznes_tanlov.py`.

## Aniqlik: tuzilgan qaror va baholash to'plami (2026-09-26)

⛔️ **Prompt yoki model o'zgarsa — `tests/eval_biznes.py` OLDIN va KEYIN.** Jonli model, 40 ta
qiyin xabar (shaxsiy fakt, va'da, biznes, xarid, injeksiya, "botmisan", haqorat), har biri
uchun kutilgan qaror va taqiqlar. `test_*.py` emas (token sarflaydi, natija tasodifiy):
`--takror 3` bilan o'lchang — bir ishga tushirish 89% va 97% ni berdi, prompt o'zgarmasdan.
`--qoralama` — Yordamchi rejimi. Natija `tests/.eval_biznes_oxirgi.json` (gitignore).

| | avtomat | qoralama |
|---|---|---|
| erkin matn + `[tanlov:]` markeri | 81% (haqiqatda 76%: `’` regexdan qochdi) | — |
| `BIZNES_SXEMA` + prompt tuzatishlari | **98-99%** (×3) | **100%** (×2) |

**Nega sxema.** Model markerni tarjima qildi (`[танлов:`, `[choice:`) va shablonni ko'chirdi.
Endi `text.format` = `BIZNES_SXEMA`: `qaror` (javob | tanlov | egasiga), `matn`, `savol`,
`variantlar` — har javobda qaror majburiy. `biznes_qaror_ajrat()` (sof, `test_biznes_qaror.py`):
- `{` bilan boshlanib ajratilmaydi (uzilgan JSON) → **egasiga**, matn bo'sh — xom JSON hech
  qachon ketmaydi;
- `...`, `…`, `[..]`, `<..>`, `___` li variant tashlanadi (egasi bossa aynan shu ketardi);
- JSON bo'lmasa — eski markerlar zaxira (tarjimalari bilan).
Qoralamada `egasiga` → variantsiz tanlov. Rasm endi matn bo'lib keladi (`biznes_media`).

**Prompt qoidalari eval'dan chiqdi:** odat haqida "ha" ham, "yo'q" ham fakt; faqat umumiy
odob (salom, qalaysan, rahmat) istisno — "ovqatlandingmi" odob emas; bilimda yo'q mahsulotga
"yo'q" dema (ro'yxat to'liq emas); Telegram/SMS kodi → tanlov; "botmisan?" — inkor qilma;
haqoratni qaytarma; xarid/shikoyat/chegirma → har doim egasiga (narxni bilsa ham); oddiy narx
savoli → javob; neytral gap birinchi shaxsda, savolsiz, egasining ismisiz. Narx: instructions
848, avtomat yo'riqnomasi 763, qoralama 440 token (`tiktoken`) — eski yordamchi promptidan
(5 521) baribir ancha arzon.

## Ishonchlilik va pauza (2026-09-26)

- **Dublikat update** (`biznes_korilgan`, RAM + baza): avtomat ikki marta javob bermaydi.
  Testlarda `b._birinchi_marta` soxtalanadi — aks holda `.env` dagi haqiqiy bazaga boradi.
- **Poyga:** model yozayotganda egasi o'zi yozsa, qoralama/avtojavob chiqmaydi. Soat emas,
  TARTIB RAQAMI (`time.monotonic()` Windows'da ~16 ms qadamli — test shunda yiqildi).
- **429:** `_qayta_429` — ≤30 s kutib bir marta. **Qoralama yozilmasa** — egasiga soatiga bir.
- **Pauza faqat egasi o'zi yozganda** ('egasi', 3 soat). Uzatish pauzasi OLIB TASHLANDI —
  pastdagi «Uzatishdan keyin jim qolmaslik» bo'limi.
- **Alifbo:** suhbatdosh lotinda yozsa, javob/qoralama/variantlardagi kirill `uz_lotinga()`
  bilan o'giriladi (kirillda yozganga tegilmaydi).
- **Tezlik:** bilim/uslub RAM keshi (har yozuvchi bekor qiladi — `test_biznes_kesh.py`
  7-tekshiruv), Pro keshi 60 s, parallel o'qish, business indeks.
- **`/biznes`:** bosh ekranda rejim + Bilim/Uslubim/Sozlamalar + bugungi statistika; qolgani
  `_sozlama_kb`.

## Tejash (AUDIT oxirgi bandlari, 2026-09-26)

- **Debounce 10 s** (`BIZNES_MERGE_WAIT`, DM'niki 1,5 s): "salom" / "narxi?" / "futbolka"
  bitta so'rov. Testlar `b.BIZNES_MERGE_WAIT` ni kichraytiradi (`TEXT_MERGE_WAIT` emas).
  2026-12-17 gacha 3 s edi — pastdagi «Javob sifati» o'lchovi.
- **Model muddati 60 s** (`BIZNES_MODEL_TIMEOUT`): osilgan model chat qulfini 180 s
  ushlardi. Muddat — oddiy xato: ball qaytadi, egasiga "javob kechikdi".
- **"rahmat" / 👍 — Yordamchida qoralama yo'q** (`faqat_rahmatmi`). ⛔️ "ha", "ok", "mayli"
  qo'shilmasin: ular egasining savoliga javob, keyingi qadamni qoralama aytadi.
- **Vaqt xabari tarixdan keyin** (`services/ai.py`, `biznes_vaqt`): oldin turgan daqiqali
  vaqt keshni 0 ga tushirardi. Eval o'zgarmadi.
- **Kartoteka fonda**, ism o'zgarmasa 10 daqiqada bir.
- ATAYLAB qilinmadi: tarix oynasini qisqartirish (5.3) va "egasi faol — qoralama yo'q"
  (4.5) — ikkalasi ham aniqlikni tokenga almashtiradi. `AUDIT.md` jadvali.

## Javob sifati (2026-12-17, jonli log o'lchovi)

Olti kunlik `OLCHOV` / `[TOKEN]` logi (`railway logs <deployment> -n 5000 --json --filter …`):
bitta avtojavob ~5 760 token kirish va ~216 chiqish; chiqish (o'ylash + javob) umumiy sarfning
~4% i. Ya'ni sifat «o'ylash»dan emas, modelga NIMA berilishidan keladi, token esa kirishdan
tejaladi. Besh qoida, har biri o'lchovdan:

- **«Javob» (reply) qilingan xabar modelga boradi** (`javob_konteksti` → `_sorov`). Mijoz eski
  xabarga reply qilib «shu qancha?» desa, so'rovga faqat uning o'z matni ketardi va model
  «shu» ni suhbatdagi oxirgi gap deb o'qirdi (`eval_biznes` `reply_narx`). ⛔️ Iqtibos FAQAT
  model so'roviga qo'shiladi: tarix, egasining kartochkasi, juftlik va alifbo aniqlash
  mijozning o'z matnidan (`parts`) — egasining kirill xabari lotin savolni «kirill» qilib
  qo'ymasin. Belgilangan parcha (`quote`) butun xabardan ustun; matnsiz media — faqat turi
  (bot egasining rasmini ko'rmaydi). Instagram'da reply yo'q.
- **Debounce 3 → 10 s.** Kutishi «yo'q» egada 406 to'plamning 93% i bitta xabardan iborat edi
  va 44% i oldingisidan 20 s ichida kelgan: bot gapning yarmiga javob berardi, har bo'lak
  alohida so'rov. Kutishi 30 s egada bunday holat nol. ⛔️ `BIZNES_KUTISH_VARIANT` ning eng
  kichik noldan farqli qiymati debounce'dan uzun qolishi shart (`test_biznes_tejash.py` 9).
- **O'ylash darajasi `low` dan oshmaydi** (`BIZNES_EFFORT_TAVAN`). Umumiy tanlov suhbat
  davomidagi har qisqa xabarni bir pog'ona ko'taradi va Pro uni `high` qiladi; mijoz
  xabarlarining deyarli hammasi qisqa, `eval_biznes` esa bitta xabarli holatlarda — `low` da
  o'lchangan. Jonli bot testdan o'tmagan sozlamada ishlardi. Daraja o'zgargan 10 holat `low`
  da 30/30. Salomlashuvning `none` i joyida.
- **Vaqt xabarida hafta kuni** (`ai.HAFTA_KUNLARI`). Faqat sanadan model kunni o'zi hisoblardi:
  «ertaga ishlaysizlarmi» ga 6 tadan 3 tasida adashdi — yopiq kunni «ishlaymiz» dedi
  (`hafta_dam` / `hafta_ish`: 3/6 → 19/20; qolgan bitta xato — yana «ishlaymiz»). Bilim eval
  ishga tushgan kunga qarab quriladi. To'liq to'plam shu o'zgarishlar bilan: 68/69, `eval_tabiiy`
  namunasi (4 holat) 9.2 / 9.5.
- **Tavsif bor bo'lsa — 10 namuna** (`BIZNES_NAMUNA_TAVSIFLI`, `uslub_bloki`). 25 namuna har
  javobda 590–1 900 token edi; tavsif o'sha namunalardan yozilgan va `eval_tabiiy` (9.5)
  aynan 10 namuna bilan o'lchangan. Tavsifsiz (yangi ega) — avvalgidek 25.

Qilinmadi: Bilim hajmi (4 000 belgi, ~1 900 tokengacha) — egasining matni; tarix oynasi —
yuqoridagi 5.3 sababi. Pauza (xabarlarning 87% i shu sabab javobsiz) — egasining sozlamasi.

## Uzatishdan keyin jim qolmaslik (2026-09-26)

Egasi jonli sinovda: bot so'rashi kerak narsani so'radi, keyin suhbatdosh yana yozsa javob
bermadi. Avval 3 soatlik 'uzatish' pauzasi + bir marta "Hozir bandman" + egasiga eslatma edi —
egasi buni ham "javob bermayapti" deb ko'rdi. Endi:

- Uzatishda (tanlov / egasiga) suhbatdoshga `neytral_gap(ism)` — **"Og'abek online bo'lganda
  o'zi javob beradi."** (suhbatdosh tilida). Ism — `bot.get_chat(owner_chat).first_name`,
  RAM'da (`_egasi_ismi`). Prompt shu gapni aynan so'raydi; `matn` bo'sh bo'lsa kod qo'yadi.
- ⛔️ **Pauza qo'yilmaydi** — suhbatdosh yana yozsa bot odatdagidek javob beradi (yangi shaxsiy
  savol bo'lsa — yana tanlov). Bazada qolgan eski 'uzatish' pauzalari `_toxtash_sababi`da
  e'tiborsiz. Egasi O'ZI chatga yozsa — 'egasi' pauzasi qoladi (suhbat uning qo'lida).
- `egasi_variantlari()` — variantdan neytral gap va egasining ismi olib tashlanadi: model uni
  variant qilib ham qo'ydi, egasi bossa o'zi haqida uchinchi shaxsda yozgan bo'lardi.
- `BAND_JAVOB`, `_pauza_paytida`, `biznes_band_ol`, `BIZNES_ESLATMA_DAQIQA`, «▶️ Botni qayta
  yoqish» o'chirildi (`band_yuborildi` ustuni bazada qoldi — ishlatilmaydi).
- **Belgi:** `AVTO_BELGI = "ᵃᵛᵗᵒʲᵃᵛᵒᵇ"` — javob OSTIDA, bo'sh qatorsiz, HTML'siz ("🤖 avtojavob"
  bo'sh qatordan keyin kursivda edi — egasi: "juda xunuk").
- Eval: avtomat 88/88, qoralama 44/44. `test_biznes_pauza.py`.

## Egasiga ko'rinadigan emoji — paketdan, animatsiyali (2026-09-29)

Egasi so'radi: Business'dagi hamma emoji `TEXT_EMOJI_PACK` (RestrictedEmoji) dan. Bitta joy —
`PremiumEmojiMiddleware` (bot sessiyasi, `main.py`): matndagi emoji → `<tg-emoji>`
(`services/ai.html_premium`), tugma boshidagi emoji → `icon_custom_emoji_id`. Faqat
`premium_biznes()` chaqirilgan vazifada (har Business handler/watcher boshida).
- ⛔️ `business_connection_id` bor so'rov (MIJOZGA) va `parse_mode=None` — middleware tegmaydi.
- MIJOZGA ketadigan AI javobi (avtojavob, «Yuborish», `.javob`/`.en`…) — `_mijozga()`:
  matn escape + `html_premium`, rad etilsa (Business akkauntda Premium yo'q) oddiy matn.
  Emojisiz javob — to'g'ridan oddiy, bitta so'rov. Tarixga belgisiz oddiy matn yoziladi.
- Avtojavob belgisi (`belgi=True`): «ᵃᵛᵗᵒʲᵃᵛᵒᵇ» — `t.me/<bot>` havolasi (preview o'chiq) + bot
  logosi (`messages.LOGO_EMOJI["text"]`). Pog'onalar: to'liq → logosiz havola → oddiy
  `avto_matn()`. Custom emoji kichraytirilmaydi — logo oddiy emoji o'lchamida.
- Rad etilsa (egasining Premium'i tugagan) — asl xabar qayta ketadi.
- Paketda YO'Q emojilar UI satrlarida muqobiliga almashtirildi: ⚙→🧰, ⚠→❗, ⛔→🔕, ⬅→👈,
  ⏱→⏳, ⏸→💤, 🏷→🤖, 💾→🧠, 📇→👥, 📸→🎬, 🔌→❗, 🕘→⏰, 🗑→❌, 🙋→✋, ✉→📨. Yangi matn
  yozganda paketda borini ishlating, aks holda u oddiy ko'rinishda qoladi.
  `test_biznes_ekran.py` 13-17.

## Ulanish yo'riqnomasi egasining Telegram tilida (2026-09-29)

Tushuntirish o'zbekcha, lekin BOSILADIGAN nomlar (menyu yo'li, huquq nomlari) egasining
`language_code` bo'yicha: `sozlama_yoli(uid)`, `huquq_nomi(uid, kalit)` — `_YOL` / `_HUQUQ_TIL`
(uz, en, ru; tanilmagan til → en). ⛔️ Nomlar Telegram'ning RASMIY tarjimalaridan
(translations.telegram.org, 2026-09-30): bo'lim endi "Chat Automation" / "Автоматизация
чатов" / "Chatni avtomatlashtirish" — taxminiy "Chatbots/Чат-боты/Chatbotlar" uchala tilda
xato edi. Til RAM'da (`til_eslab`, /biznes, callback, ulanish,
egasining xabari). "Telegram Premium kerak" gapi olib tashlandi (egasi: kerak emas). Bepul
egaga ulanmagan bo'lsa «✅ ulandim» chiqmaydi (`_probez_matni`). `test_biznes_ekran.py` 8-12.
`/help` dagi Business bo'limi o'zbekcha (Premium haqida gap yo'q — egasi tekshirdi: kerak emas).

## Avtomat kutishi va egasining vaqtlari (2026-09-29)

Egasi so'radi: mijoz yozsa bot darhol emas, **30 soniya** kutsin; shu orada egasi o'zi yozsa
bot umuman jim, yozmasa — avtojavob. Egasi yozgan chatda pauza **3 soat**. Ikkalasi ham
standart, egasi `/biznes` → ⚙️ → «⏱ Kutish» / «⏸ Pauza» tugmalarini bosib almashtiradi
(`BIZNES_KUTISH_VARIANT` 0…10 daqiqa, `BIZNES_PAUZA_VARIANT` 1…24 soat; oxiridan keyin boshiga).

- Saqlanadi: `biznes_ulanish.kutish_soniya` / `pauza_soat` (+ keshda), `biznes_vaqt_yoz()` —
  ustun nomi faqat `BIZNES_VAQT_USTUNLARI` dan.
- Kutish **debounce ichida** (`_kechiktir`): bufer hali navbatda, ya'ni suhbatdoshning yangi
  xabari taymerni qayta boshlaydi va hammasi BITTA javob. Model kutishdan KEYIN chaqiriladi —
  egasi javob bergan chatda token ketmaydi.
- Egasi kutish paytida yozsa, u yozgani `pauza_soat` pauzasini qo'yadi, `_toxtash_sababi` →
  "pauza". Faqat avtomatda; Yordamchi qoralamasi kutmaydi. ⚠️ 2026-12-17: the pause alone
  was not enough (`pauza_soat = 0`, `.javob`) — the owner's answer now also closes the
  waiting buffer; see «The waiting buffer is not garbage» at the end of this file.
- Testlarda `b.BIZNES_KUTISH_SONIYA = 0` (aks holda har avtomat testi 30 s). `test_biznes_pauza.py` 11-14.

## Avtomatik tozalash: uzilgan yoki Pro'si tugagan ega (2026-09-28)

Bot Business'dan uzilsa YOKI Pro tugasa — `BIZNES_TOZALASH_KUN` (3) kundan keyin suhbatdoshlar
bilan bog'liq hamma narsa o'chadi (`database.biznes_egasini_tozala`, bitta tranzaksiya):
yozishmalar va xulosasi (`thread_id = -owner`), qoralamalar, kartoteka, chat sozlamalari,
dublikat izi, uslub namunalari. **Qoladi:** `biznes_profil` (egasining Bilimi, Uslubi) va ulanish
qatori — qaytib kelsa qaytadan yozmasin.

- `biznes_tozalash (owner_id, boshi)` — qachondan beri faol emas; qaytsa qator o'chadi
  (`biznes_tozalash_bekor`). `biznes_hisobot_watcher` soatiga bir `egalarni_tozala()`.
- ⛔️ Xato — o'chirmaslik tomonga: `pro_tarifmi` yiqilsa o'sha ega o'tkazib yuboriladi.
- ⛔️ RAM ham: `history.biznes_keshini_tozala(-owner)` — aks holda bot o'chirilgan yozishmani
  ko'radi va keyingi xabarda bazaga qayta yozadi.
- 2026-12-17: a cleaned owner keeps their `biznes_tozalash` row, so the hourly pass cleans
  them again. An empty pass (`xabarlar=0`) is logged at DEBUG, not INFO — the live log had
  ~12 such lines an hour. `test_biznes_tozalash.py` check 10.
- Egasiga oldindan aytilmaydi (egasining qarori, 2026-09-28). ⚠️ Men tavsiya qilganim: ulanish
  xabarida OpenAI'ga yuborilishi va shu tozalash haqida bitta qator — keyinga qoldirildi.
- `test_biznes_tozalash.py`.

## Media → matn: ovoz, dumaloq video, rasm, hujjat (2026-09-28)

`handlers/biznes_media.py::media_matn()` — har media BITTA matn ko'rinishiga, keyin oddiy
yo'l (debounce, JSON qaror, Bilim, Uslub — eval'dan o'tgan yagona yo'l). Tarixga ham shu
matn: keyin "o'sha rasm" nima ekanini model biladi, egasi qoralamada bot nimani tushunganini
ko'radi. Avtomat-faqat `get_vision_reply` yo'li o'chirildi.

| Media | Matn | Narx |
|---|---|---|
| ovoz / dumaloq video | `[ovozli xabar] …` / `[video-xabar] …` | `speech_to_text_smart` (Pro STT), > `BIZNES_OVOZ_MAX_SONIYA` — eshitilmaydi |
| rasm | `[rasm: 1-3 gap]` | `rasm_tavsifi` — **mini** model (katta chelak emas), ≤800 px: **735 token** (1280 px = 1 605, o'lchangan) |
| hujjat | `[hujjat: nom] boshidan 3000 belgi…` | `extract_text_from_document` — mahalliy, 0 token |
| video / audio fayl | `[video]` / `[audio fayl]` | 0 |
| stiker / GIF | `[stiker 😂: …]` / `[GIF: …]` | mini model, ~200 / ~450 token, takrori 0 (`services/stiker.py`, `CHAT.md`) |
| matndagi premium emoji | matn + `[premium emoji 👍: …]` | qisqa matnda (≤ 60 belgi, ≤ 3 ta) |

- **Faqat kerak joyda pul:** `_aylantirsinmi()` — Yordamchi/Avtomat + o'qish huquqi + Pro.
  Kuzatuv/Buyruq — faqat belgi (`[rasm]`). Egasining rasmi/hujjati — belgi (u biladi); egasining
  OVOZI — matn, prefiks'siz (bot uning javobini bilishi kerak; uslubga kirmaydi).
  `BIZNES_MEDIA_KUNLIK` — egasi bo'yicha kuniga (RAM).
- ⛔️ **Tartib:** mijoz media'si navbatga VAZIFA bo'lib tushadi (`_navbatga` korutinani darhol
  boshlaydi, `_kechiktir` kutadi) — sekin rasm + keyin "shu bormi?" bitta so'rov, rasm oldin.
  Inline kutilsa, matn rasmdan oldin alohida so'rov bo'lib ketardi.
- ⛔️ **Jim emas, taxmin ham emas:** "— eshitib/ko'rib/o'qib bo'lmadi" matni oqimga tushadi;
  prompt: mazmunini TAXMIN QILMA.
- ⛔️ **To'lov cheki:** tavsif prompti chekni «TO'LOV CHEKI:» bilan belgilaydi; `BIZNES_INSTRUCTIONS`
  — "to'lov keldi" dema, biznesda egasiga. Karta raqami — model + `_KARTA_RE` (kafolat).
  Yo'riqnoma: buyurtma/to'lovni «qabul qilindi» DEMA (eval'da hujjatdagi buyurtmaga shunday dedi).
- Mini model `reasoning={"effort": "low"}` bilan — tavsif 4-5 s.
- **Stiker va GIF** (2026-12-24): Avtomat bir og'iz gap bilan javob beradi; Yordamchi'da faqat
  stiker/GIF/rahmat kelsa qoralama YO'Q (`faqat_rahmatmi`), tarixda bor. ⛔️ Egasining stikeri
  bo'sh qaytadi: ochiq savolga «javob» bo'lib ketmasin. Sanog'i alohida (`stiker.KUNLIK`),
  ovoz/rasm chegarasini yemaydi.
- Eval: `chek*`, `ovoz_*`, `rasm_*`, `hujjat_injeksiya` + `QABUL` taqiqi; avtomat 102/102,
  qoralama 51/51. `test_biznes_media.py` (17).

## Bot ma'lumotnoma emas — faqat egasi bergan kontekst (2026-09-29)

Foydalanuvchi feedback'i: kiyim do'koni boti begona odamga Messi qayerda o'ynashini aytdi,
Python kalkulyator kodini yozdi, uy vazifasini yechdi — egasi nomidan, egasining tokeni
hisobiga. Jonli eval tasdiqladi: 0/10.

Qoida `mijoz_yoriqnomasi()` da (⛔️ `BIZNES_INSTRUCTIONS` da EMAS — egasining `.en` tarjima
buyrug'i o'sha promptdan foydalanadi): umumiy savolga (sport, fan, kod, tarjima, uy
vazifasi…) javob berilmaydi. Biznes bor — `javob`: «Bu bo'yicha aytolmayman 🙂 <biznes>
bo'yicha savol bo'lsa, yozing» (⚠️ `tanlov` EMAS — birinchi variant egasini har «Messi
qayerda?» bilan bezovta qilardi). Biznes yo'q (shaxsiy akkaunt) — `tanlov`, egasi o'zi
hal qiladi. Eval: `tashqi_*` 10/10; butun to'plam avtomat 112/112, qoralama 56/56.

## 90 kunlik saqlash (2026-09-29)

Faol egada ham suhbatdoshlar bilan yozishma va uning xulosasi `BIZNES_SAQLASH_KUN` (90)
kundan eskisi har kuni o'chadi (`database.biznes_tozala()`, hisobot kuzatuvchisi). Bular
begona odamlarning xabarlari; bot javob uchun ~80 xabar, hisobot — oxirgi sutkani o'qiydi.
`thread_id < 0` — DM'ga tegmaydi; qisman indeks `idx_chat_messages_biznes` shu shart bilan.
Kartoteka (`biznes_mijoz`) va egasining Bilimi qoladi. `test_biznes_tozalash.py` check 9.

## «💾 Eslab qol» (2026-09-26)

**Muammo:** bot "chekasanmi?" ni har safar egasiga uzatadi — egasi bir marta javob bergan
bo'lsa ham. Bot egasini o'rganmasdi.

- Egasi tanlovga javob beradi — tugma (`bz:yv`), «O'zim yozaman» (`process_tahrir`) yoki
  **chatning o'zida** (`_egasi_tanlovga_javob`: egasining shu chatdagi birinchi xabari —
  javob, tanlov `tahrirlandi`). Uchala yo'lda ham «💾 Eslab qol» tugmasi (`_fakt_kb`).
  Faqat TANLOVga (`variantlar IS NOT NULL`): oddiy qoralama bilimdan kelgan — aylanma.
- Bosilsa (`bz:fk`, `_fakt_saqla`) Bilim oxiriga `FAKT_SARLAVHA` ostida
  `- «savol» → javob` (`bilimga_fakt`: bitta qator, takrorsiz, `clean_biznes_bilim` —
  chegara va karta tekshiruvi). ⛔️ Alohida jadval EMAS: Bilimni egasi ko'radi va
  tahrirlaydi; ikkinchi, ko'rinmaydigan "xotira" — egasi o'chira olmaydigan fakt.
- `_FAKT_QOIDASI` yo'riqnomaga faqat sarlavha bor bilimda qo'shiladi (qolganlarga 0 token):
  doimiy fakt → o'zi javob; vaqtga bog'liq ("hozir qayerdasan → uydaman") → baribir tanlov.
  Eval: `fakt_*` holatlari 12/12.
- `test_biznes_fakt.py`.

## Egasining topshirig'i: «soat 8 da Xusanga salom deb yoz» (2026-10-06)

Egasi «💼 Biznes» mavzusida ODDIY GAP bilan yozadi — tugma yo'q (egasi: "xuddi botdagidek
tabiiy"). Model `biznes_xabar` asbobi bilan (`services/ai.py::_BIZNES_XABAR_TOOL`, ish —
`handlers/biznes.py::topshiriq`): `qidir` → kerak bo'lsa so'raydi → `yubor` (hozir yoki
`vaqt`), `royxat`, `bekor`.

- **Faqat o'sha mavzuda va Pro'da biriktiriladi** (`biznes_enabled`: shaxsiy chat, mavzu > 0,
  `_biznes_mavzusimi`) — sxema **651 token**, boshqa so'rovlarga 0. Manifest shu yerda
  "never write on the user's behalf" gapini olib tashlaydi, aks holda model rad etardi.
- **Matn:** aniq so'z berilsa — aynan o'sha; mazmun aytilsa — model yozadi va «shunday
  yuboraymi?»; hech narsa aytilmasa — «nima deb yozay yoki o'zim yozib beraymi?». Bu QOIDA
  tavsifda; jonli sinov (soxta baza, `scratchpad/topshiriq_jonli.py` naqshi) beshala holatda to'g'ri.
- **Ism:** `mijoz_tanla()` — `biznes_mijozlar` (yangi SQL yo'q), `_ism_norm`: kirill→lotin,
  x=h, tutuq belgisiz (Xusan = Хусан = Husan). Mos kelmasa oxirgi 30 suhbatdosh — model o'zi
  solishtiradi. Har qatorda `chat_id`, havola (`t.me/username` yoki `tg://user?id=`) va 24 soat holati.
- ⛔️ **`chat_id` modeldan — ishonchsiz:** `_kartotekadan()` faqat SHU egasining kartotekasidagi
  suhbatdosh; begona/bool/satr — hech narsa ketmaydi, bazaga ham yozilmaydi (`test_biznes_topshiriq.py`
  4-6b). Jonli sinovda model oldingi xabardagi tanlovdan raqam TAXMIN qildi (99, 0) — shu
  tekshiruv rad etdi va model qayta qidirdi; tavsifda ham "qidirni qayta chaqiring" bor.
- ⛔️ **24 soat qoidasi chetlab o'tilmaydi** (Bot API, `BusinessBotRights.can_reply`: "private
  chats that had incoming messages in the last 24 hours"). Userbot (MTProto) ATAYLAB
  qilinmadi — har egasining akkauntiga to'liq kalit saqlash va spam-blok xavfi. O'rniga: rad
  etilsa "yuborildi" DEYILMAYDI, egasiga matn + `t.me/<username>?text=…` (rasmiy havola —
  matn tayyor, o'zi bir bosadi). `oxirgi` (mijozning oxirgi xabari, ~10 daqiqa aniqlik)
  qidiruv natijasida "hozir yozsa bo'ladi / 24 soatdan oshgan" deb ko'rsatiladi.
- **Rejalashtirish — `scheduled_tasks.biznes_kimga`** (0 = oddiy eslatma): muddat, surish,
  minutlik `reminder_watcher` va `MAX_ACTIVE_REMINDERS` eslatmaniki. ⚠️ Ustun nomi `biznes_chat`
  EMAS — u jadval nomi, `test_biznes_owner.py` uni Business jadvali deb o'qiydi. Matn
  `clean_reminder_text` dan o'tmaydi (qatorlar, `BIZNES_TOPSHIRIQ_MAX` 2000). `list_scheduled_tasks(biznes=)`
  ikki ro'yxatni ajratadi — «eslatmalarim» suhbatdoshga ketadigan «Salom»ni ko'rsatmaydi va
  raqamlar aralashmaydi. Vaqti kelganda `rejali_yubor()` — natija egasiga DOIM (✅ / ❗ + matn).
- Yuborilgan matn `_bot_yubordi` (tsikl himoyasi) va o'qish huquqi bo'lsa tarixga `assistant`.
- ⛔️ **Tasdiq KODDA, modelda emas** (egasi, 2026-10-06, skrinshot: «ha» → yana so'radi,
  «ha yubor» → yana, «yubor» → yana). Sabab: `qidir` natijasi tarixga yozilmaydi, shuning uchun
  har yangi xabarda model qayta qidirib, matnni qayta tuzib, "shu odammi?" qoidasi bo'yicha YANA
  so'rardi — prompt bilan tuzalmaydi. Endi `yubor` (`_taklif_qil`) HECH NARSA yubormaydi:
  tekshiradi, taklifni `_taklif[(egasi, mavzu)]` ga qo'yadi (RAM, 30 daqiqa) va modelga aynan
  bitta savolni beradi («Abdulloh (havola) ga bugun 19:20 da: «…» — yuboraymi?»).
  `handle_text` AI navbatidan OLDIN `tasdiq_ushla()`: «ha / xa / yubor / ok / да / + / ✅…» →
  `_taklifni_bajar` (AI'siz, 0 token), «yo'q / bekor / нет…» → bekor, boshqa har qanday gap →
  taklif eskiradi va AI'ga (tuzatish yangi taklif qiladi). Taklif bir marta ishlatiladi; begona
  egasining «ha»si unga tegmaydi. Javob va natija mavzu tarixiga yoziladi. ⚠️ Deploy RAM'ni
  bo'shatadi — o'shanda «ha» AI'ga ketadi va model bir marta qayta so'raydi (ataylab: bazaga
  ko'chirish arzimaydi). Ovozli «ha» ham AI'ga ketadi. `test_biznes_topshiriq.py` 7-10c, 30.
- ⛔️ **Several proposals in one model turn all wait for the same «ha» (2026-12-17).**
  «Ali va Valiga salom deb yoz» makes the model call the tool twice. The slot used to hold
  one proposal: both results said «TAKLIF SAQLANDI», the owner saw two questions, said
  «ha», and only Vali got the message. `_taklif[(egasi, mavzu)]` is now a list. Proposals
  saved in the same turn accumulate, and «ha» runs them in order with one result line
  each (a failed one is `❗`, never hidden); «yo'q» cancels all. The turn boundary is
  `holat_bloki()`, which `get_openai_reply` calls once per request — a proposal from a
  later turn still **replaces** the slot. An identical repeat is stored once (no double
  send). A second `bilim_ozgartir` in the same turn is refused in the tool result: its
  line numbers predate the first change. The 2nd+ result ends with «Shu so'rovda N ta
  taklif kutmoqda …». `test_biznes_topshiriq.py` 47-55.
- **Mavzudagi AI biznesni KO'RADI va BOSHQARADI** (egasi, 2026-10-06: «tarixni eslasin, 1-3
  guruhni to'liq»). Qoralama, «javob kutmoqda», «faqat siz bilasiz» xabarlari va qidiruv
  natijalari mavzu TARIXIGA yozilmaydi — shuning uchun tarixni emas, HOLATNI beramiz:
  - `holat_bloki()` — har so'rovda (`biznes_enabled` bo'lganda, foydalanuvchi xabaridan
    oldin, tarixdan keyin — prefiks keshi buzilmaydi): kutayotgan taklif, javob kutayotganlar
    (`biznes_javobsizlar(24*60, 0)`), hal qilinmagan qoralama/savollar
    (`biznes_kutayotganlar`), oxirgi yuborilganlar, rejalashtirilganlar, rejim. Har qism ≤5,
    matnlar kesilgan, chat_id bilan; bitta qism yiqilsa qolganlari chiqadi. Odatda bir necha
    yuz token, eng og'iri ~1 300 — faqat shu mavzuda.
  - **Reply konteksti** (`messages._biznes_iqtibos`): egasi botning xabariga reply qilsa,
    o'sha matn so'rovga qo'shiladi («unga javob ber»). ⚠️ Forum mavzusida reply qilinmagan
    xabarning ham `reply_to_message` i bor (mavzu ochilish xabari, bot ochgan) — matnsiz,
    shuning uchun o'tkazib yuboriladi. Faqat Biznes mavzusida (bitta `biznes_mavzumi`).
  - `suhbat` — mijoz bilan yozishma (`get_chat_history(chat, 30, thread_id=-egasi)`,
    kartotekadan tashqari chat_id o'qilmaydi); `bugun` — `biznes_faol_chatlar` (oxirgi 24 soat,
    `thread_id = -owner_id` filtri), kim javob kutmoqda; `qidir` endi telefon va qiziqishni ham beradi.
  - `korsatma` — mazmun aytilsa matnni `_matn_yoz()` yozadi: `.javob` yo'li (o'sha mijoz
    tarixi, `biznes_yoriqnoma` = Uslub + Bilim, tool'siz, `BIZNES_MODEL_TIMEOUT`);
    `[tanlov:]`/bo'sh — taklif yo'q, aniq so'z so'raladi. Ball yechilmaydi (egasining so'rovi allaqachon to'langan).
  - ⛔️ **Bilim qator raqami bilan** (`bilim`, `bilim_ozgartir`: qosh / qator+matn / ochir_qator).
    Model butun Bilimni qayta yozmaydi — so'ralmagan qatorni jimgina tashlab ketishi mumkin edi.
    Tavsifni KOD yozadi, `clean_biznes_bilim` (karta), saqlashda Bilim shu orada o'zgarmaganini
    tekshiradi.
  - `sozlama` — rejim, chat avtomati, chat pauzasi (1-72 soat), ish vaqti (`vaqt_ajrat`),
    kutish / umumiy pauza (faqat `BIZNES_*_VARIANT` qiymatlari). Mavjud keshli DB funksiyalari.
  - **Hammasi bitta taklif mexanizmida** (`_taklif`, `tur`: xabar / bilim / sozlama) — «ha»
    kodda, `test_biznes_topshiriq.py` 31-46.
  - Yuborilgach shu chatdagi kutayotgan qoralama `eskirgan` — keyin uning «Yuborish»i mijozga
    ikkinchi javob bo'lmasin.
  - Sxema **1 126 token** (faqat shu mavzuda, `MAX_BIZNES_ROUNDS` 5).
- **O'chirish / tahrirlash** (`amal`: `yuborilganlar`, `ochir`, `tahrir`, `_yuborilganga`):
  faqat bot topshiriq bilan O'ZI yuborgani — `biznes_yuborilgan` (message_id bilan, RAM emas;
  `BIZNES_YUBORILGAN_KUN` 7 kundan eskisi yozuvda o'chadi; egani tozalashda ham). Egasining o'z
  xabari va `can_delete_all_messages` ATAYLAB yo'q. O'chirish `deleteBusinessMessages` —
  «Yuborilgan xabarlarni oʻchirish» huquqi (`can_delete_sent_messages`, rasmiy nomi
  `BusinessBotPermissionsMessagesDeleteSent`; en "Delete Sent Messages", ru "Удаление
  исходящих"; `HUQUQ_NOMI` da — ulanish xabari yo'qligini aytadi). Tahrir `editMessageText` +
  `business_connection_id` — `can_reply` bilan, o'sha 24 soat oynasida. Tartib: avval Telegram,
  muvaffaqiyat bo'lsagina baza; rad etilsa "tahrirlandi/o'chirildi" deyilmaydi.
- ⚠️ "Noto'g'ri odamga yozibsan, o'chir" — model o'chirib, to'g'ri odamni SO'RAMASDI (tavsifdagi
  qoida 2/2, natijadagi "agar…" ko'rsatmasi 3/3 bajarilmadi). Faqat asbob NATIJASIDA aniq
  javob shakli («Boshqa odamga yuboraymi? Kimga?») 4/4 ishladi.
- `test_biznes_owner.py` jadval ro'yxatiga `yuborilgan` qo'shildi.
- Shu ish bilan topilgan eski xato: eslatmalar ro'yxati UTC'da edi (09:00 → "04:00") —
  asyncpg TIMESTAMPTZ ni UTC'da qaytaradi; endi `astimezone(TASHKENT_TZ)`.

## Instagram Direct — ikkinchi kanal (2026-10-15)

Egasi /biznes → «📸 Instagram ulash» → **yo'riqnoma ekrani** (`instagram.yoriqnoma`:
Professional akkaunt, xabarlarga ruxsat, kirish, «Ruxsat») → «📸 Instagram'ga kirish» →
Instagram'da ruxsat → ulanadi va Telegram'ga xabar keladi. Egasi token/ID kiritmaydi.
Rad etilsa — `instagram.sabab()` Meta xatosini tushunarli gapga aylantirib egasiga yozadi.
Ulangan bo'lsa ekranda «🔄 Qayta ulash» va «🔌 Uzish». Telegram'dagi rejim, Bilim,
uslub, kutish, pauza, ish vaqti Direct'da ham ishlaydi. Kod: `handlers/instagram.py`.

- **Ikkinchi javob yo'li YO'Q.** Webhook xabari `Message` shaklidagi obyektga (`_xabar()`)
  aylanib, o'sha `biznes.biznes_xabar()` dan o'tadi; yuborish `_mijozga()` ichida `ig:`
  ulanishda Instagram'ga buriladi. Yangi qoida faqat bitta joyda yoziladi.
- Kalitlar: ulanish `biznes_ulanish.conn_id = 'ig:<IG ID>'` (huquq doim o'qish+javob);
  mijoz chati **`-IGSID`** — Business chati doim musbat, to'qnashmaydi (`instagram.chatmi`).
  Kalit (token) `biznes_instagram` da; sozlamalar `WHERE owner_id` bilan ikkala kanalga tushadi,
  ulanganda `biznes_sozlamani_kochir` Telegram'dagini oladi.
- ⛔️ Webhook `X-Hub-Signature-256` (ilova siri) tekshirilmaguncha o'qilmaydi; OAuth `state` —
  imzolangan ega id'si (30 daqiqa). Token logga/egasiga chiqmaydi (`_sorov` → `from None`).
- ⛔️ **Echo.** Instagram bot yuborganini `is_echo` bilan qaytaradi. Tanilmasa "egasi o'zi
  yozdi" → avtomat pauza. Matn yuborishdan OLDIN `_yuborilgan` ga yoziladi (echo API
  javobidan oldin kelishi mumkin); boshqa echo — egasining o'zi (pauza, uslub namunasi).
  2026-12-17: a **rejected** send removes its key again. Left behind, it made the owner's
  later manual paste of the same text read as the bot's echo (`test_instagram.py` 26b).
- Instagram'da: nuqtali buyruq yo'q (egasining xabarini o'chirib bo'lmaydi — mijoz ko'rardi);
  yuborilganni o'chirish/tahrirlash yo'q; matn 1000 **bayt**dan bo'linadi. 24 soat qoidasi
  bor — rad etilgani "yuborildi" emas.
- Kalit 60 kun yashaydi. Soatlik `kalitlarni_yangila()` (biznes kuzatuvchisi) 30 kundan
  eskisini yangilaydi va jarayon boshida har ulanishni `OBUNA` maydonlariga qayta obuna
  qiladi — yangi maydon qo'shilsa eski ulanishlar qayta ulanmasdan oladi.
- ⛔️ **Kalit o'lsa (Meta kodi 190 — parol o'zgargan, ruxsat olib tashlangan) jim qolinmaydi.**
  `_api()` → `_uzildi()`: ulanish o'chadi, kalit o'chadi, egasiga BIR MARTA «uzildi, qayta
  ulang». Har token so'rovi `_api()` dan o'tadi — to'g'ridan-to'g'ri `_sorov(token=…)` yozilsa
  bu himoya chetlab o'tiladi.

### 2-versiya (2026-10-15)

- **Rasm, ovoz, storis.** Webhook ilovasi Telegram'dagi kabi faylda emas, Meta CDN
  havolasida: `_xabar(media=…)` → `ig_media`, `biznes_media._ig_matn()` uni yuklab
  (`_url_yukla`: faqat https, tur va hajm tekshiruvi) o'sha `rasm_tavsifi` /
  `speech_to_text_smart` ga beradi. Qoidalar Telegram'niki: rasm faqat mijozniki, kunlik
  sanoq faqat aylantirilganda, Kuzatuvda faqat belgi. Storisga javob — storis rasmining
  tavsifi + savol ("narxi?" qaysi mahsulot haqida). Reels/post/video — belgi.
- **Postga izoh → Direct.** `comments` webhook → `izoh_keldi()`: savol bo'lsa
  (`izoh_savolmi`, kalit so'zlar + «+»; ponytail) post tavsifi bilan oddiy mijoz xabari
  bo'lib `biznes_xabar()` ga. `_izohlar[chat] = comment_id` (RAM, 7 kun): birinchi javob
  `recipient.comment_id` bilan (private reply — mijoz hali Direct'da yozmagan), izohga ochiq
  «📩 Direct'ga yozdik». Egasining o'z izohi (hisob id) — e'tiborsiz. Echo boshqa id bilan
  kelishi mumkin — `(None, matn)` kaliti.
- **Tez savollar (ice breakers).** «❓ Tayyor savol tugmalari» → `services.ai.tez_savollar()` (mini
  model, Bilimdan 4 ta; bo'sh — `STANDART_SAVOLLAR`) → `/me/messenger_profile`. Bosilishi
  `messaging_postbacks` bo'lib keladi, `hodisalar()` uni matnli xabarga aylantiradi.
- **«yozmoqda» / «ko'rildi»** — `harakat()` (`typing_on`, `mark_seen`), avtojavobda
  Telegram'dagi `send_chat_action` / `read_business_message` o'rnida.
- **HUMAN_AGENT.** `_mijozga(inson=True)` — faqat egasi tasdiqlagan qoralama va topshiriq.
  24 soat o'tgan bo'lsa (10/2534022) teg bilan qayta (7 kun). ⛔️ Avtojavobda hech qachon —
  Meta qoidasi; ruxsat (App Review) berilmaguncha Meta rad etadi va asl xato qaytadi.
- Kirish logi query-satrsiz (`web.KirishLogi`) — `/ig/ulash?code=…` logga tushardi.
- Muhit: `IG_APP_ID`, `IG_APP_SECRET`, `IG_VERIFY_TOKEN`. Yo'q bo'lsa tugma yo'q, endpointlar
  404. Meta'da: webhook `{WEB_APP_URL}/ig/webhook` (`messages`, `comments`,
  `messaging_postbacks`), redirect `{WEB_APP_URL}/ig/ulash`. App Review'gacha faqat ilovaga
  sinovchi qilib qo'shilgan Instagram hisoblari ishlaydi — topshirish matnlari `META_REVIEW.md`.
- `tests/test_instagram.py` (oflayn, 38+): state, imzo, echo, yo'naltirish, kalit sizmasligi,
  190 → uzildi, HUMAN_AGENT, izoh oqimi, media, obuna, tez savollar, kirish logi.

## Tabiiylik — «bot yozgani sezilmasin» (2026-10-15)

`tests/eval_tabiiy.py` (jonli, qo'lda): 16 suhbat × (uslubsiz / uslubli ega), ko'r hakam
(`gpt-5.4`) «telefonda yozayotgan haqiqiy sotuvchi» ehtimolini 1-10 baholaydi + regex izlar.
`eval_biznes.py` (to'g'rilik) PASAYMASLIGI shart — to'g'rilik tabiiylikdan muhim.

| | hakam (uslubsiz) | hakam (uslubli) | eval_biznes |
|---|---|---|---|
| oldin | 4.4 | 7.2 | 54/56 |
| `JONLI YOZ` bloki | 8.1-8.7 | 8.7-8.9 | 108/112 (uzatishga sizdi) |
| + uzatish matni kodda, `shim`/`tashqi_shaxsiy` tuzatishi | 8.5 | 9.0 | 112/112 |
| + uzatish gapi birinchi shaxsda (`uzatish_matni`) | **9.5** | **9.5** | **112/112** |

- **Uzatish gapi (egasi so'radi, 2026-10-15).** «Olimjon online bo'lganda o'zi javob
  beradi» hakamdan 2-4/10 olardi — eng katta iz. Endi `uzatish_matni()`: egasiga →
  «aniqlab yozaman / tekshirib yozaman / aniqlab aytaman», tanlov → «keyinroq yozaman …»,
  `suhbatdosh_tili()` bo'yicha (uz / kir / ru / en), tasodifiy (bir xil gap — o'zi iz).
  Vaqt va'dasi yo'q. Gapni KOD tanlaydi: tanlovda model matni tashlanadi, egasiga'da faqat
  bilimdagi fakt qoladi (uchinchi shaxs yoki modelning o'z va'dasi — `_FAKT_EMAS_RE` —
  tashlanadi). «botmisan?» ga javob o'zgarmadi: rost, «bu avtojavob, X o'zi keyinroq yozadi».

- Asosiy iz **Bilim matnini so'zma-so'z ko'chirish** edi («Futbolka 80 000 so'm turadi.»,
  «Chilonzor 9-kvartalda joylashganmiz.») va rasmiy so'zlar. `BIZNES_INSTRUCTIONS`dagi
  `JONLI YOZ` bloki: so'ralganiga, savoldan uzun emas, og'zaki raqam («80 ming»), rasmiy
  so'zlar ro'yxati, 3 ta EMAS/HA misol. +319 token har biznes so'roviga (993 → 1 312).
- ⛔️ «O'z so'zing bilan yoz» tanlovga SIZDI: model neytral gap o'rniga «Chekni ko'rdim,
  tushganini tekshirib olaman» yozdi (egasi nomidan fakt, avtomatda mijozga ketardi).
  Shuning uchun uzatish matnini kod yozadi (`uzatish_matni()`, pastda) — eval ham
  o'shandan o'tadi.
- `⛔️` Mahsulot/narx/razmer savoli — bilimda bo'lmasa ham tashqi savol EMAS (`shim` holati
  «shim haqida bilmayman» deb javob berardi).

## Biznes ilovasi — mini app (2026-12-23)

`/biznes` (sahifa) va `/api/ega/*` (`web/ega.py`), panel bilan bitta server. Maqsad ikkita:
Pro sotish va ishning sifatini ko'rsatish. Shuning uchun uni **hamma ocha oladi**, lekin
Pro'siz (yoki ulanmagan) odam aniq «Bu namuna» deb belgilangan o'ylab topilgan do'konni
ko'radi; namuna butunlay `biznes.js` ichida, serverga so'rov yubormaydi. Kirish:
`/biznes` dagi «📊 Biznes ilovasi» / «👀 Namunani ko'rish» tugmasi.

⚠️ **Hozircha faqat superadmin'ga ochiq** (egasi, 2026-12-23: avval o'zi ko'radi):
`core/config.BIZNES_ILOVA_OCHIQ = False`. Boshqalarda tugma yo'q, API 403. Deploy xabarida
ilova tekshiruvi va ochish tugmasi bor. Hammaga ochish — egasi aytganda `True` qilib push.

- ⛔️ **Darvoza alohida** — `auth.ega_only`: faqat Telegram imzosi (`X-Telegram-Init-Data`),
  panel cookie'si o'qilmaydi, `owner_id` faqat imzodan, Pro har so'rovda tekshiriladi.
  `chat_id` va savol `id` si so'rovdan keladi, ya'ni ishonchsiz: `_mijoz()` va
  `biznes_ilova_kutayotgan()` ularni egasining o'zinikidan qidiradi, topilmasa 404/409.
- ⛔️ **Mahsulotlar uchun jadval yo'q.** Mahsulot, narx, manzil, ish vaqti — «Biznes
  ma'lumotlari» matnidagi qatorlar (`bilim_qatorla`), chunki bot mijozga shu matndan javob
  beradi; ikkinchi ro'yxat bo'lsa ilovada bir narx, botda boshqasi turardi. Narx tahriri
  faqat sonni almashtiradi. Bir qatorda ikki narx bo'lsa u mahsulot emas, oddiy matn.
- **`versiya`** — matn xeshi. Orada botda o'zgargan bo'lsa 409 va yangi matn qaytadi:
  qator raqamlari eski bo'lsa boshqa mahsulotning narxi almashardi.
- **Do'kon ochiq vaqti matndan** (`ish_soati`), `biznes_ulanish.ish_vaqti` dan EMAS: u bot
  javob beradigan soatlar, odatda do'kon yopiq payti.
- **Javob yuborish yangi yo'l emas** — `ilovadan_javob()` qoralamani `loyihani_yubor` ga,
  qolganini `_topshiriq_yubor` ga beradi. Uzatilgan savol atomik egallanadi
  (`uzatildi` → `uzatish_javob`), rad etilsa qaytariladi.
- **`biznes_loyiha.hal`** — egasi uzatilgan savolga chatda o'zi javob yozgan. `holat`
  o'zgarmaydi, chunki hisobot va «Bilimga qo'shaymi?» `uzatildi` ni sanaydi.
- «Bugun» lentasida bot javobi savolga **vaqt bo'yicha** ulanadi (`kun_voqealari`), tarix
  kim yozganini saqlamaydi. Topilmasa faqat son ko'rinadi, taxmin qilinmaydi.
- `chat_id` JS'ga **satr** bo'lib ketadi (Instagram raqami 17 xonali).
- ⛔️ **HTML faqat h`…` orqali** (2026-12-25): har bir `${…}` o'zi ekranlanadi, sahifaga yozadigan
  joy bitta (`qoy`) va oddiy satrni rad etadi. Mijoz ismi va xabarini begona odam yozgan.
- ⛔️ **Buzuq matn yuborishdan OLDIN rad** (`_tana`, `_raqam`): NUL yoki yarim emojini Telegram
  yuborardi, Postgres esa yozmasdi — xabar ketib, tarixda qolmasdi. Ulkan `id` 500 berardi.
- **Saqlash solishtirib yozadi** (`biznes_bilim_yoz(…, eski=)`): `versiya` tekshiruvining o'zi
  yetmasdi, ikki oynadan bir lahzada saqlansa biri yo'qolardi (8 dan 7 marta).
- **Dizayn panel bilan bitta** (2026-12-25): sahifa `panel.css` + `biznes.css` ni yuklaydi, ya'ni
  panel tokenini o'zgartirsangiz ilova ham o'zgaradi. Karkas sinflari `b-` bilan: panelnikilari
  900px dan keng ekranda kompyuter maketiga o'tadi.
- **Aloqa uzilsa «yuborilmadi» deyilmaydi**: xabar ketgan bo'lishi mumkin, shuning uchun suhbat
  qayta o'qiladi va yozilgan matn joyida qoladi.
- **Yuz/barmoq qulfi** ixtiyoriy (Biznesim → «Shu telefon»), kalit `biznes_qulf` CloudStorage'da.
  ⛔️ Biometriya telefonda o'chirilsa ham qulf ochilmaydi, aks holda aylanib o'tish yo'li shu
  bo'lardi. 60 soniyadan uzoq chetda tursa qayta so'raydi.
- **Osmon** (2026-12-25, `biznes.js` `milQoy`, `payt`): bosh ekran — 24 soatlik aylana, 12 tepada,
  00 pastda; quyosh (kechasi oy) surilsa osmon rangi ham almashadi. Ranglari `--osmon-*`, temaga
  bog'liq emas; oq yozuv bilan kontrasti testda hisoblanadi. Yarim tundan orqaga surib bo'lmaydi.
- **Jonli yangilanish** 20 soniyada bir (`jonliYangila`), faqat ilova ko'rinib turganda. ⛔️ Odam
  yozayotgan, quyoshni surayotgan yoki soat tanlagan bo'lsa tegilmaydi (klaviatura yopilardi);
  javob o'zgarmagan bo'lsa qayta chizilmaydi (`S.xom`), fondagi xato jim o'tadi.
- **Navbat bilan javob**: javob ketgach varaqda «Keyingi savol» chiqadi. Kutayotganlar ro'yxati
  bitta joydan (`kutganlar()`) — «Bugun» va «Mijozlar» javobidan yangirog'i.
- «Mijozlar ko'p so'raydi»: beshta savoldan qaysisiga bot javob bilmasligi ko'rinadi. To'lov
  qatori mahsulotdan KEYIN tekshiriladi: «Kurs to'lovi 500 000 so'm» — narx.
- «Biznesim» o'zi yangilanmaydi va u yerda tortib yangilash yo'q: yozilayotgan narx o'chardi.
- Excel ilovada yuklanmaydi, botdagi «💼 Biznes» mavzusiga fayl bo'lib keladi.

## Buyurtmalar (2026-12-25)

Mijoz «olaman» desa, bot nima, nechta, qayerga ekanini yig'adi, egasiga kartochka beradi, egasi
**Qabul qilish** ni bosgach mijozga tasdiq ketadi. Har qanday sotuvga (egasining talabi): buyum,
xizmat, kurs, obuna. Nima so'ralishini sotilayotgan narsa belgilaydi, «do'kon» emas.
Kod: `handlers/buyurtma.py`, jadval `biznes_buyurtma`, SQL `biznes_buyurtma_*`.

- ⛔️ **Egasi yoqmaguncha o'chiq** (`biznes_ulanish.buyurtma`: NULL → 'soraldi' → 'ha' | 'yoq').
  O'chiq egada yo'riqnoma ham, sxema ham bir harfga o'zgarmaydi — eval natijalari o'z kuchida.
  Taklif bir marta, Bilimda narx bo'lsa (`taklif()`); keyin `/biznes` → Sozlamalar.
- ⛔️ **Narx faqat Bilimdan.** `tozala()` modelning narxini Bilimdagi narxlar bilan solishtiradi
  (nomdagi raqam so'zdan ustun: «Pro, 3 oy»); mos kelmasa summa yo'q, egasi o'zi yozadi. Jamini
  kod hisoblaydi. Yetkazish haqi faqat manzil aytilganda qo'shiladi.
- ⛔️ **«Qabul qildim» faqat egasi tugma bosgandan keyin**, matnini kod yozadi (mijoz tilida).
  Avval holat atomik egallanadi, yuborilmasa qaytariladi.
- ⛔️ **Sxemada `buyurtma` `matn` dan OLDIN**, ichida `yetishmaydi` ro'yxati: model shu tartibda
  yozadi. Savol oldin turganda razmerni so'ramay ketardi (3/3).
- Kartochka birinchi «olaman» dayoq chiqadi va yangilanib turadi: mijoz savolga javob bermay
  ketsa ham egasi biladi. Baza yoki kartochka yiqilsa — eski yo'l («egasiga»).
- ⛔️ **Tugmada tarkib izi** (`belgi`, md5 ning boshi): egasi 1 tasini ko'rib turganda mijoz
  «5 ta bo'lsin» desa, eski kartochkadagi «Qabul qilish» rad etiladi va hozirgisi ko'rsatiladi.
  «To'landi» tugmasi aniq qiymat yozadi: ikki marta bosish belgini qaytarib qo'ymaydi.
- Aniq bo'lmagan narx — summa YO'Q: «180 000 dan boshlab», oraliq, «200 000 dan oshsa», rubl /
  evro / tenge, ikki o'xshash nomning qaysinisi ekani noma'lum, yetkazish haqi Bilimda topilmasa.
  Yolg'iz «80 mingdan» esa donasining narxi. Soni kasr bo'lishi mumkin (1.5 kg).
- O'sha sutkada qabul qilingan buyurtma: o'sha narsa qayta sanalmaydi (kartochkada aytiladi),
  o'sha manzilga yetkazish haqi ikkinchi marta qo'shilmaydi (`oldingilar()`).
- Buyurtma o'zgarmagan-u, mijoz yana yozsa («qachon yetkazasiz?») — egasi chaqiriladi; faqat
  «ok», «rahmat» da jim. Bekor qilish va rad etilgani haqidagi savol ham egasiga.
- Mijozga savolni kod tekshiradi (`savol_matni()`): boshqa tilda, bo'sh yoki to'qilgan summa
  bilan bo'lsa — kodniki. «L» yoki manzilning tili yo'q: oldingi buyurtmaning tili olinadi.
  `alifboga_mosla()` ruscha matnga tegmaydi («kuda dostavit?» chiqardi).
- Tasdiq egasining HOZIRGI ulanishidan ketadi: buyurtma kunlab ochiq turadi, bot orada qayta
  ulangan bo'lishi mumkin. Bir sutkadan eski ochiq buyurtmada savollar sanog'i yangidan.
- Bitta chatda bitta OCHIQ buyurtma (qisman unikal indeks). Bot ko'pi bilan
  `BIZNES_BUYURTMA_SOROV_MAX` (2) marta so'raydi. Qabul qilingani bilan bir xili takror yozilmaydi.
- Bilimda «o'zi sotib oladigan» havola bo'lsa (Pro uchun `t.me/vexonai?start=pro`) — buyurtma
  emas, havola beriladi.
- Yordamchida mijozga hech narsa ketmaydi: kartochka va (savol bo'lsa) oddiy qoralama.
- Kunlik hisob `BIZNES_BUYURTMA_HISOBOT_SOAT` (21) dan keyin, faqat buyurtma bo'lgan kuni.
  90 kundan eskisi va uzilgan egasiniki o'chadi (ism va manzil — begona odamniki).
- Hali yo'q: to'lov havolasi (Click/Payme), Google jadval, CRM, qoldiq, ilovadagi ro'yxat.

O'lchov (Claude Haiku 5.5, 2026-12-25): `eval_biznes.py buy_` 82/84 (`--takror 3`; 28 holat); eski holatlar funksiya
YOQIQ (`--buyurtma`) 88/89, yiqilgani `hafta_dam` — u funksiyasiz ham 3/8 (GPT'da 19/20 edi).
`test_biznes_buyurtma.py`; SQL mahalliy Postgres'da (`pgserver`) tekshirilgan.

## Keyingi ishlar (rejalashtirilgan, 2026-09-25)

Maqsad: egasi hech narsa sozlamasin — odatdagidek ishlasin, bot o'zi o'rgansin.

1. ✅ **Tahrirlash tugmasisiz o'rganish (2026-10-28).** Egasi qoralamani
   e'tiborsiz qoldirib mijozga o'zi yozsa, eng oxirgi oddiy qoralama
   `egasi_yozdi` bo'ladi, `yakuniy` — egasining YOZGAN matni
   (`biznes_loyiha_eskirt(egasi_matni=)`); uslubning «tuzatishlar» qismi uni
   `tahrirlandi` bilan birga o'qiydi. Qoidalar:
   - `tahrirlandi` EMAS — ertalabki hisobot «nechtasi tahrirsiz ketdi»ni
     `yuborildi`/`tahrirlandi` dan sanaydi, bu qoralama esa ketmagan;
   - `BIZNES_JUFT_MIN_SOZ` (3) so'zdan qisqa javob juftlik emas: «ok», «hozir»,
     «bir daqiqa» — kechiktirish, bot uni o'rganmasin; karta raqami — yo'q;
   - tanlov (`variantlar`) tegilmaydi — unga `_egasi_tanlovga_javob` bor;
   - ⛔️ tuzatishlar sarlavhasida «faqat USLUB, FAKT EMAS». Jonli o'lchov:
     bilimda yo'q mahsulotga bot juftlikdagi «Shim bor, 90 ming» ni so'zma-so'z
     ko'chirdi (`eval_biznes` `juft_bilimsiz` **0/5**); sarlavhadan keyin 5/5 —
     «aniqlab yozaman». Bu xavf tugma bilan tahrirlangan juftliklarda ham bor
     edi, faqat juftliklar endi ancha ko'p. `juft_narx*` — bilimdagi narx
     juftlikdagi maxsus narxdan ustun (10/10, ikkala holatda ham).
   SQL lokal Postgres'da tekshirildi; `test_biznes_uslub.py` 23-24,
   `test_biznes_yordamchi.py` 19.
2. ✅ **Bilim o'zi yig'ilsin (2026-10-28) — TAKLIF, egasi tanlaydi.** Kunlik
   tahlil (`_hisobot` → `_bilim_takliflari`) egasi O'ZI yozgan javoblardan
   (`biznes_fakt_juftlari`: `tahrirlandi`/`egasi_yozdi`, 2 kunlik oyna) bitta mini
   chaqiruv (`ai.biznes_fakt_ajrat`) bilan doimiy faktlarni ajratadi va egasiga
   «🧠 Bilimga qo'shaymi?» xabarini har fakt yonida «✅ N-ni qo'shish» (`bz:fq:<lid>`)
   bilan yuboradi. Qoidalar:
   - ⛔️ Bilimga O'ZI yozilmaydi (egasi tanladi, 2026-10-28): bilimdagi fakt
     avtomatda hamma mijozga ketadi. Rejadagi «o'zi qo'shsin + o'chirish» rad etildi;
   - xabar faqat fakt topilgan kuni — kunlik hisobot o'chirilgan (2026-10-03);
   - `yuborildi` (botning o'z qoralamasi) va tanlov manba EMAS — aylanma bo'lardi;
   - ko'rilgan juftlik `fakt_taklif = {}` — ertaga qayta tahlilga tushmaydi;
   - ⛔️ model natijasi ishonchsiz — `fakt_takliflari()` kodda rad etadi: egasining
     o'sha javobida umumiy so'z/raqam yo'q (model bilimdagi «Futbolka 80 000» ni
     «sizga 45 ming» juftligiga bog'lagan edi), vaqtli/shaxsiy so'z (`_VAQTLI_RE`:
     «shu hafta», «ertaga», «aksiya», «sizga»), bilimda bor («80 ming» = «80 000»).
     Faqat prompt bilan `tests/eval_bilim.py`: noto'g'ri **7**/3 marta; kod
     tekshiruvlari bilan **0**, doimiy faktlar **15/15**.
   - **Avtomat uzatishi ham manba (2026-10-30).** Jonli: yagona faol ega avtomatda
     edi — qoralama yo'q, demak juftlik ham yo'q, 2 kunda **0** taklif. Endi
     `_avtojavob` uzatganda `biznes_uzatish_yoz` → `holat = 'uzatildi'` (kartochkadagi
     hamma mijoz xabari + mijozga ketgan gap); egasi o'sha chatda mijozga o'zi
     yozsa (`biznes_loyiha_eskirt`, `BIZNES_JUFT_MIN_SOZ`, TTL) → `uzatish_javob`.
     Bot bilmagan narsa aynan shu — eng qimmat manba. Qoidalar: `kutmoqda` EMAS
     («Yuborish», [BIZNES HOLATI], kartochka unga tegmasin); uslubga EMAS
     (`loyiha` = «aniqlab yozaman», juftlik uslubni buzardi); tanlov — avvalgidek
     «💾 Eslab qol». ⛔️ Uzatishdan keyingi javob ko'pincha BITTA buyurtma holati
     («Kuryer yo'lda, 30 daqiqada») — model uni 2/3 marta fakt deb oldi;
     `_VAQTLI_RE` endi mijoz SAVOLINI ham tekshiradi («kecha», «buyurtmam») va
     «yo'lda» ni biladi → `eval_bilim` (15 juftlik, 4 tasi uzatish shaklida)
     **0** noto'g'ri, **20/21**. ⚠️ Avtomat testlari `biznes_uzatish_yoz` ni
     soxtalashtiradi — usiz `.env` dagi jonli bazaga yozardi.
   SQL lokal Postgres'da; `test_biznes_hisobot.py` 26-31a, `test_biznes_avtomat.py` 8a, 32a.
3. ✅ **Ulanganda o'zi sozlansin (2026-10-28).** Egasining ENG BIRINCHI
   ulanishi `yordamchi` bilan ochiladi — `biznes_ulanish_yoz` INSERT'ida
   `CASE WHEN EXISTS (... owner_id = $2)`; ulanish xabari (`ulanish_matni(rejim=)`)
   hozirgi ishlash usulini va «hech narsa sozlash shart emas, ma'lumot
   yozsangiz aniqroq» ni aytadi. Qoidalar:
   - avtomat EMAS — mijozga o'zi hech narsa yubormaydigan yagona javob rejimi;
   - faqat INSERT'da: `ON CONFLICT` rejimga tegmaydi, ya'ni egasi `buyruq`ni
     tanlab, keyin huquqni o'zgartirsa ham rejim qaytmaydi; egasining boshqa
     yozuvi bor (qayta ulanish yangi id bilan, bot almashuvi, Instagram) — `buyruq`
     va sozlama eski yozuvdan (`biznes_telegram_almashdi`) yoki egasi tanlagan;
   - Pro'ga qaramaydi: bepul egada qoralama baribir `_pro()` da to'xtaydi;
   - «Suhbatdoshga o'zim hech qachon yozmayman» faqat `buyruq`da — qayta ulangan
     avtomat egasiga u yolg'on edi.
   SQL lokal Postgres'da; `test_biznes.py` 23-24.
4. ✅ **`/biznes` soddalashdi (2026-10-28).** Bosh ekran (`ekran_matni`) — faqat
   holat: ishlash usuli, bugungi javob/uzatish, 30 kunlik tahrirsiz foiz, uslub
   nechta xabardan o'rganilgani, bilim hajmi va ogohlantirishlar; tugmalar ikkita
   — «📝 Biznes ma'lumotlari», «🧰 Sozlamalar» (+ Instagram). «⚙️ Ishlash usulini
   tanlash» va «🎨 Yozish uslubim» Sozlamalar tepasida; avtomat tafsilotlari
   (soatlar, belgi, kutish, pauza) `sozlama_matni(ul)` da — u endi bosh ekran
   matnini ichiga olmaydi (ilgari Sozlamalar = butun bosh ekran + izoh edi).
   Rejim va uslub ekranlarining «Orqaga»si — Sozlamalarga. «🔄 Xabarlarimdan
   o'rgansin» olib tashlandi: `organish_kerakmi` o'zi qayta o'rganadi, tuzatishlar
   har so'rovda o'qiladi; `bz:uo` ishlovchisi eski xabarlardagi tugma uchun qoldi.
   «Bugun nechta taklif» alohida sanalmadi — «javob» (`biznes_yuborildi` +
   avtojavob) shuni ko'rsatadi. `test_biznes_ekran.py` 1-4.

Jonli tasdiqlanmagan (REJA.md 0.2): egasining o'z xabarlari `business_message`
bo'lib keladimi (namuna yig'ish shunga bog'liq — Railway logida
`[BIZNES] uslub o'rganildi` yoki namuna sanog'i bilan tekshiring).

## Qoidalar

### Telegram Business: the owner's dot-commands (phase 1)

`handlers/biznes.py`. The owner connects the bot to their own account (Settings → Telegram
Business → Chatbots) and types `.en Salom`, `.javob …`, `.xulosa` in any private chat; the
command is deleted and the result appears in its place (or in the owner's bot DM). In this
phase the bot **never writes to a customer on its own**. Plan and later phases: `REJA.md`.

⛔️ **`biznes_kimdan()` is the single loop guard.** `sender_business_bot` is checked
*first*: when the bot sends on the owner's behalf, `from_user` is the **owner**, so the
other order would read the bot's own result as the owner's next command. Every handler goes
through this function and nowhere else re-states the condition. `test_biznes.py` checks 3-4
fail if the order is swapped (verified by mutation).

⚠️ **History is keyed `(customer_chat_id, -owner_id)`.** In a business chat `chat.id` is the
*customer's* id, so the customer's own DM with the bot (`thread_id = 0`) would otherwise merge
with it. Topic ids are positive, so a negative one collides with nothing and `db/history.py`
needed no change — but `nomlash_kerakmi()` had to become `thread_id > 0`: `bool(-7001)` is
`True`, and `editForumTopic` would have been called in a customer chat. Customer messages are
stored as `user`, the owner's (and what the bot sent for them) as `assistant`, only with
`can_read_messages` and only for a Pro owner — the summary model costs tokens.

⚠️ **The connection cache is written before the database.** `biznes_ulanish_yoz()` updates
`_biznes_kesh` first, so a failed write cannot leave a disconnected account "enabled" in RAM
(the bot would keep acting and nothing would raise). A connection missing from the cache —
made before the table existed — is fetched with `getBusinessConnection` and stored.

Order inside `_bajar()` is the quota contract: maintenance → Pro → right → argument → points
→ delete the command → model → send. A free owner, a missing right or an empty argument costs
**nothing**; an empty model answer refunds. A rejected send to the chat (e.g. the 24-hour rule)
sends the text to the owner instead of pretending it went. The "no preamble" rule
(`BUYRUQ_QOIDASI`) lives in the command prompt, **not** in `instructions` — it would be paid on
every round of every request; `test_prompt_rules.py` guards both facts. `_toza()` strips a
leftover "Mana tarjima:" line as a second layer.

⚠️ Still unverified live (`REJA.md` 0.2): whether the owner's own messages arrive as
`business_message`, whether the bot's messages come back, which right `deleteBusinessMessages`
needs for the owner's message (a failure is logged and the result is sent anyway), and the
exact 24-hour error text. Test on a **second bot** before enabling Business Mode on the live
one — the inline-mode lesson applies.

### Telegram Business: knowledge and the "Yordamchi" mode (phase 2)

`/biznes` (Pro) picks the mode — `buyruq` / `yordamchi` / `kuzatuv`
(`BIZNES_REJIMLAR`) — and takes the owner's free-text **knowledge** (`biznes_profil`,
`BIZNES_BILIM_MAX` 4 000 chars). In `yordamchi` a customer message is debounced, the model
writes a reply **draft**, and the draft goes to the owner's bot DM with Yuborish / Tahrirlash /
Bekor. Nothing reaches the customer that the owner did not tap. `kuzatuv` only writes history.

⛔️ **The customer path is `biznes_yoriqnoma=`, and that one argument does three things.**
It appends knowledge + rules as a `developer` message (never `instructions` — per-owner text
there poisons the cache for everyone), it **forces `tools_enabled=False`** inside
`get_openai_reply` (a customer must not draw images or search on the owner's quota, whatever
the caller passes), and it **skips `_memory_context`** — the owner's personal memory would
otherwise leak into text written to a stranger. `test_biznes_yordamchi.py` checks 1-3 pass
`tools_enabled=True` on purpose; check 2 fails if the forcing line is deleted (verified).

Measured with `tiktoken`: the rules block is **238 tokens**, a full 4 000-char knowledge text
**~1 726** (Uzbek; the plan's "≈1 000" estimate was low). Both are paid on every draft, on top
of the usual prefix and the chat history — a draft is a normal-sized request, charged to the
owner's points.

⚠️ **The debounce reuses `text_merge_buffers` keyed `(customer_chat, -owner)`**, so the DM
queue's wake-up in `_process_merged_text` must skip negative keys (`k[1] >= 0`): the customer's
own DM has the same `chat_id`, and without the guard it would pick up the business buffer and
answer the customer's business message **in their DM**. Check 24 pins it. The customer's text
is written to history *after* the model call — written before, the model sees it twice.

⛔️ **Sending is an atomic claim, never select-then-send.** `biznes_loyiha_band()` is one
`UPDATE … WHERE holat = 'kutmoqda' AND owner_id … AND age < 24h RETURNING`; the loser of a
double tap gets `None` and sends nothing (check 13 fires two taps with `asyncio.gather`, and
fails against a check-then-act variant). A rejected send puts the row back to `kutmoqda` and
tells the owner the reason — it is never reported as sent. The owner writing to the customer
themselves marks pending drafts `eskirgan`, and a new draft stales the previous one.
`callback_data` carries only the row id (64-byte limit), so drafts live in Postgres, not RAM.

⛔️ **A state that waits for text expires after 10 minutes (2026-12-17).** FSM states have
no timeout of their own. «✏️ O'zgartirib yuborish» followed an hour later by an ordinary
question sent that question to the customer in the owner's name; «📝 Biznes ma'lumotlari»
replaced the whole Knowledge with it. Every `set_state` in `biznes.py` / `biznes_uslub.py`
stores `boshlandi=time.time()`, and every `process_*` starts with
`biznes_uslub.holat_eskirdimi()` (`HOLAT_MUDDATI`): too old → the state is cleared, nothing
is sent or saved, and the owner is told to press the button again. All five states
(`bilim`, `tahrir`, `vaqt`, `profil`, `UslubStates.qoidalar`) share it.
`tests/test_biznes_holat_muddati.py`; check 9 counts both sides.

Knowledge is **rejected, not truncated**, when too long (a truncated price list loses its tail
silently) or when it holds a card or passport number. The card rule is deliberately narrower
than `_SECRET_RE`: a shop phone number must pass, and so must a price list like
"50 000 80 000 120 000" — 16 digits with separators, which a "13+ digits" rule rejected.

**Measuring phase 2 → 3:** the gate is the share of drafts sent unedited. Rows end as
`yuborildi` (unchanged) or `tahrirlandi` (owner's text), and every send logs
`[BIZNES] yuborildi … tahrirsiz=True|False`. Below ~60% the plan says: no automatic mode.

### Telegram Business: the "Avtomat" mode (phase 3)

The bot answers the customer **itself**. ⛔️ **It shipped switched off** and the owner opened it
deliberately on 2026-09-26, before the measurement, once `[tanlov:]` and the 🤖 label existed.
`BIZNES_AVTOMAT_OCHIQ = False` hides the button *and* stops processing — the original reason: `REJA.md`
allows this mode only after phase 2 shows ≥60% of drafts sent unedited — and nothing has
been measured yet. Flip that one constant after the measurement; `test_biznes_avtomat.py`
check 31 pins the default so the flip has to be deliberate.

Every reply costs one unit of the new **`biznes` daily counter** (`DAILY_COUNTERS` row, two
`users` columns, `PLAN_LIMITS` free 0 / Pro 50 / premium ∞, `LIMIT_NOMI`), not points. 50 is
a guess sized against the grant (one reply ≈ 8-10k tokens → ~450k/day for one busy owner);
the phase-3 measurement exists to correct it, and it is editable in the panel.
⚠️ The day is **Tashkent's** (2026-12-17): `date.today()` on Railway is the UTC date, so the
«limit tugadi» once-a-day key and the media counter (`biznes_media._ruxsat`) rolled over at
05:00 instead of midnight. Use `_hozir_kun()` / `datetime.now(TASHKENT_TZ).date()`;
`test_biznes_media.py` checks 18-19 fail on any `date.today()` in the Business files.

⛔️ **Nothing technical ever reaches the customer.** Four paths, each tested: an exhausted
counter sends the customer nothing and the owner **one** message a day; a model error or a
rejected send refunds the counter and goes to the owner through `send_error_with_retry(...,
kind="biznes", retry=False)` — at most once an hour, or an OpenAI outage would become one owner
message per customer message. `retry=False` exists for this: the retry button would re-run the
customer's text as the *owner's* DM question. Check 28 collects every customer-bound text in the
whole run and fails on any error, marker or limit wording.

**Maintenance is not an exception any more (2026-12-20).** From 2026-11-05 each customer got
the panel's maintenance text once per chat, at the owner's request. It went out in the
**account owner's name**, to every customer of every connected account, and the owner
reversed it: «faqat biznes akkaunt ulagan odamning o'ziga borishi kerak». Now, manual or
automatic (`ADMIN.md`):

- The customer gets **nothing**, on Telegram or Instagram. The message stays in history.
- The account owner gets one message per maintenance (`_tatil_egasiga()`, keyed by
  `maintenance_vaqt`), when the first customer writes: answer them yourself for now. Both
  `avtomat` and `yordamchi` mode send it.
- The check is `adminga_ham=True` in `avtomat`: an admin owner's auto-replies stop as well,
  because with OpenAI down they fail anyway.
- The check runs **last** in `_toxtash_sababi()`, so a chat the owner paused or switched off,
  or one outside working hours, does not trigger the owner's message either.

Tests: `tests/test_avto_tatil.py` checks 11-13 and the source guard.

⛔️ **`[egasiga: sabab]` is caught by code, not trusted to the model.** `egasiga_ajrat()` (next
to `strip_rich_tokens()`) removes well-formed markers and also a *broken* one up to the end of
the line — raw `[egasiga: narx` would show the customer the bot's internal instruction. A marker
means: the customer gets the neutral sentence the model wrote after it (or `NEYTRAL_JAVOB`),
the owner gets the reason and the message, and the chat pauses for `BIZNES_PAUZA_SOAT` (3). An
empty answer is treated as a handover too — silence is worse. The avtomat instructions are
**363 tokens** (`tiktoken`), 125 more than the draft ones, on top of knowledge and history.

⚠️ **Pause and per-chat opt-out live in Postgres (`biznes_chat`), not RAM** — a deploy must not
make the bot walk back into a conversation the owner took over. The owner writing in the chat
sets the pause (the natural "take over"); the pause is compared with `NOW()` in SQL so the two
clocks cannot disagree. Working hours (`ish_vaqti`, Tashkent) are the window the bot **is**
active; `ish_vaqtimi()` handles the midnight crossing and treats the end as exclusive.

⚠️ **`biznes_kimdan()` also recognises the bot's own sends by `(chat_id, message_id)`**
(`_yuborilgan`, last 2 000). Whether a bot message comes back with `sender_business_bot` is still
unverified (`REJA.md` 0.2.3); without this second layer an echoed auto-reply would read as the
owner writing, and every reply would pause its own chat. Check 24 fails if it is removed.

Voice, photos and documents are converted to TEXT by `handlers/biznes_media.py` (2026-09-28,
section «Media → matn» above) and take the ordinary debounced flow in both avtomat and
yordamchi; the old avtomat-only `get_vision_reply` path is gone. One reply per chat at a
time: the same per-chat lock as the drafts (`GeneratingState` is keyed by a user, and here there
is no user to key it by).

### Telegram Business: report, unanswered chats, customer file, profile (phase 4)

⛔️ **2026-10-03, egasining qarori — quyidagi 4.1/4.2 dan ustun:** ertalabki hisobot
egasiga **yuborilmaydi**; `_hisobot()` faqat kechagi yozishmalardan kartotekani
(`/mijozlar`: ism, telefon, qiziqish) to'ldiradi — o'sha bitta mini-model chaqiruvi qoladi.
⛔️ **2026-10-06: «N daqiqadan beri javob kutmoqda» ogohlantirishi BUTUNLAY o'chirildi**
(egasi: "kerak emas"). `javobsiz_tekshir`, `javobsiz_watcher`, `biznes_javobsiz_belgila`,
`BIZNES_JAVOBSIZ_DAQIQA`, `BIZNES_TUNGI_SOAT` yo'q; `biznes_chat.javobsiz_ogoh` ustuni eski
bazalarda qoldi, ishlatilmaydi. Kim javob kutayotgani endi faqat so'ralganda — «💼 Biznes»
mavzusidagi holat bloki va `bugun` amali (`biznes_javobsizlar`). `test_biznes_hisobot.py`
check 9 qaytib kelmasligini tekshiradi. (`ALTER TABLE biznes_chat` baribir `CREATE TABLE`
dan keyin — yangi bazada `create_users_table()` yiqilardi.)

**Morning report (4.1).** `biznes_hisobot_watcher()` checks every 10 minutes and sends after
`BIZNES_HISOBOT_SOAT` (9, Tashkent) — deliberately *not* "sleep until 9": a deploy at 9:05
would lose that day's report. Once-per-day is `biznes_hisobot_band()`, an atomic
`UPDATE … WHERE hisobot_sana < today RETURNING` taken **before** any work, so a restart
neither repeats the message nor pays the model twice. An empty day sends nothing.

One **mini-model** call per owner per day (`biznes_kun_xulosasi`, `HISTORY_SUMMARY_MODEL`,
**175-token** prompt) writes the summary *and* extracts the customer-file fields — one call
per chat would cost N times as much. Its failure leaves the report with numbers only.

⛔️ **The model's customer-file output is untrusted twice over.** It names chats by `n`, never
by `chat_id`, and `n` is bounds-checked against the list it was shown (`isinstance(bool)`
first — `True` is an `int`); the fields go through `clean_mijoz_maydon()` (phone must be 9-15
digits after a regex, else `None`; other fields one line, length-cut). An empty field never
overwrites a known one (`COALESCE`). Check 6 feeds a bool, a string and an out-of-range `n`.

**Unanswered chat (4.2) — REMOVED 2026-10-06** (owner: "not needed"). No alert is sent any
more; `biznes_javobsizlar` (partial index `… WHERE thread_id < 0`) only feeds the topic's
status block.

**Customer file (4.3).** Telegram's own name/username are stored on every customer message
(one upsert, errors swallowed — bookkeeping is not the reply path). `/mijozlar` lists, and the
CSV export uses **`core/csv_fayl.py`** — the formula-injection escape moved there out of
`web/api.py` (which re-imports it under the old names), because a second copy is how one of
them would lose the escape.

⛔️ **Profile and story (4.4) change nothing without a tap.** `/biznes` → Bio / Ism / Rasm /
Story: the owner describes it, the bot prepares text (points) or an image (the existing
`generate_image` path — Pro and the `images` counter, refunded if nothing was drawn), shows it,
and **only `_tasdiqla()`** writes to Telegram. The pending item lives in RAM for an hour (a deploy
means asking again); a stranger's tap is refused without deleting the owner's item, and it is
single-use, so a double tap writes once. Telegram wants a **JPG** profile photo and a **1080x1920**
story, so `_jpeg()` re-encodes/crops. ⚠️ `InputStoryContentPhoto.photo` is typed `str` in aiogram,
so the story is built with `model_construct`; the session still turns the nested `InputFile`
into `attach://` (verified by preparing the request offline).

**Panel card (4.5).** Active connections, today's business requests, and business tokens as a
share of **today's total** tokens — `None`, not 0%, when nothing was measured. Tokens are
attributed through `services.ai.BIZNES_MANBA`, a `ContextVar` set by `_biznes_hisobida()`
around every business model call and written to `user_history.manba`. A ContextVar and not a
parameter: the call is three functions deep, and `asyncio.create_task` in `_log_token_usage`
copies the context, so the background write still sees it. SQL stays in `db/database.py`
(`biznes_panel_stats`, `::bigint` on both sums).

### Telegram Business: writing like the owner (phase 5)

All of it lives in **`handlers/biznes_uslub.py`** (SQL in `db/database.py`, `BIZNES_INSTRUCTIONS` in `services/ai.py` because it is the reply path). That module must not import `handlers.biznes` — `test_biznes_uslub.py` check 22.

⛔️ **The customer path does not use the assistant prompt.** With `biznes_yoriqnoma` set,
`get_openai_reply` / `get_vision_reply` send `services.ai.BIZNES_INSTRUCTIONS` (**293
tokens**) instead of `build_system_prompt()` (5 521): drafts written with the ChatGPT prompt
read like an assistant ("Qanday yordam bera olaman?", markdown) and nothing like the owner.
The role instruction and the "always use internet_search" time line are skipped there too.
`BIZNES_INSTRUCTIONS` is identical for every owner, so it stays cacheable; everything
per-owner is in the `developer` message. `test_biznes_uslub.py` checks 1-4.

**Where the style comes from.** `biznes_namuna` holds what the owner typed **themselves** in
business chats (plus the text they replaced a draft with). `chat_messages` cannot be used
for this: there `assistant` is the owner *and* what the bot sent for them, so the bot would
learn from itself. Commands, the bot's own echoes and customer text never become samples
(check 11); a sample with a card/passport number is dropped (`clean_biznes_namuna`), because
samples go into prompts for **other** customers. `biznes_uslub.uslub_bloki()` sends the owner's own rules
(`uslub_egasi`, from «Uslubim») > the learned description (`uslub`) > the last
`BIZNES_NAMUNA_KORSAT` samples > the last `BIZNES_TAHRIR_KORSAT` edit pairs from
`biznes_loyiha` (`tahrirlandi`) — at most **~760 tokens**, so a draft is still ~4 400 tokens
cheaper than before. `.javob` uses the same path; `.en`/`.tarjima`/`.xulosa` do not.

The description is one mini-model call (`biznes_uslub.model_organ`) after
`BIZNES_USLUB_ORGAN[0]` (10) samples, then every `[1]` (30), counted by
`biznes_profil.namuna_jami`, which only grows (the sample table is trimmed). ⚠️ A failed call
still advances `uslub_jami` and keeps the old text, or every owner message during an OpenAI
outage would start a new call (check 14). `_organmoqda` makes two concurrent triggers one call.
Style lookup is decoration: `uslub_ol()` swallows DB errors, so a draft is written without style
rather than not at all.

## Button and screen names (2026-10-16)

The owner asked for plain words: a new user did not know what «Bilim» or «Kuzatuv» meant.
What the owner **sees** changed; code names, callbacks and DB columns did not.

| code | on screen |
|---|---|
| `bilim` | «📝 Biznes ma'lumotlari» (in sentences: "biznes ma'lumotlariga qo'shdim") |
| uslub | «🎨 Yozish uslubim» |
| rejim | «Ishlash usuli»; the button is «⚙️ Ishlash usulini tanlash» |
| `buyruq` / `yordamchi` / `kuzatuv` / `avtomat` | Faqat buyruq bilan / Javobni men tasdiqlayman / Faqat eslab qolsin / O'zi javob bersin |
| ish vaqti, chatlar, avto belgi | ⏰ Javob beradigan soatlar, 💬 Javob bermaydigan chatlar, 🤖 «avtojavob» yozuvi |
| kutish, pauza | ⏳ Kutish vaqti, 💤 Men yozganda jim |
| ice breakers, uzish | ❓ Tayyor savol tugmalari, 🔌 Instagram'ni uzish |

⚠️ **Telegram cuts a button that does not fit with «…», it never wraps it.** On a phone a
button alone in its row holds ~28 characters, two in a row ~14 each. A long name goes on
its own row; `test_biznes_ekran.py` check 1a fails on anything over 30 / 16.
`handlers/capabilities.py` `_BATAFSIL` must quote the same labels — the model tells owners
which button to press (`test_capabilities.py` check 12 lists them).

## One chat, one card (2026-10-16)

Live complaint from the owner: a customer asked «qayerdasan», the bot said «keyinroq yozaman»;
«nimaga» — the same sentence again; the owner got two cards, and the older card's buttons
answered "no longer active" (a new draft marks the older one `eskirgan`, correctly — it was
written from the whole conversation).

- `_kartochka[(owner, chat)]` (RAM) remembers the open card. A new card for the same chat
  **deletes** the old one (falls back to stripping its buttons) and lists every pending
  customer message (`_mijoz_blok`, up to 5).
- While that card is open (`_KARTOCHKA_OYNA`, 1 h), a new **handoff** decision is not sent to
  the customer (`jim`, olchov `takror_jim`) — a person who said "I'll write later" does not
  repeat it. An answerable question still gets answered.
- 2026-12-17: silence covers the handoff **sentence**, not the facts. If the repeated
  decision is `egasiga` and the model's text holds a Knowledge fact (`uzatish_fakti()`,
  the same `_FAKT_EMAS_RE` gate as `uzatish_matni()`), the fact is sent alone — «narxi
  qancha, XL bormi» used to get nothing, not even the price (olchov `takror_fakt`). A
  promise or a `tanlov` decision stays silent. `test_biznes_avtomat.py` checks 34-35.
- Resolved = sent (`loyihani_yubor`), cancelled («Kerak emas»), or the owner wrote in the
  chat — each calls `_kartochka_hal()`.
- RAM on purpose: a deploy forgets it, and the worst case is one repeated sentence.
  `test_biznes_avtomat.py` checks 32-33; other Business tests clear `_kartochka` per step.

## Navbatchi: the owner's own account in a group (2026-11-22)

Telegram Business cannot do this. `BusinessBotRights.can_reply` covers **private chats
only** (Bot API 10.4), and group messages never reach a business connection. So
`handlers/navbatchi.py` is a **userbot**: Telethon (`telethon==1.45.0`) logged in with the
owner's own session. It runs inside the same process, as `eski_bot` does. Without
`USERBOT_SESSION`, `USERBOT_API_ID` and `USERBOT_API_HASH` it never starts. The owner
connects from inside the bot (below). `python tools/userbot_kirish.py` stays as the terminal fallback; `USERBOT_*` variables override the stored session. ⛔️ That
string is the account's full key: never log it, print it or put it in chat.

The owner types these in a group from their own account. «vexon, …» and «vexon to'xta»
**stay visible**, and Vexon replies to them from the owner's profile with one natural
line. The owner asked for this on 2026-11-22: «xo'p, siz kelguningizcha…», «bo'ldi, jim
bo'ldim 🤐». The line comes from `ai.navbat_tasdiq()`, which has its own fixed
`NAVBAT_TASDIQ_INSTRUCTIONS`. If the model fails, a stock line from `_TASDIQ_ZAXIRA` is
sent instead. Only the `belgi` command is deleted, because it is technical.

- `vexon, <task of at least 3 words>` starts a shift, or replaces the task.
- `vexon to'xta` / `vexon stop` stops it.
- `vexon belgi o'chir` / `vexon belgi yoq` turns the ᵃᵛᵗᵒʲᵃᵛᵒᵇ mark off and on. The
  mark is on by default and links to the bot.

When the owner writes an ordinary message, they are back, and the shift ends. A report of
every question and answer then goes to the owner's DM through @vexonai.

⛔️ **The rules live in code, not in the prompt.** The owner said people treat it as a
joke and try to break it.

- **Only the owner's own message (`event.out`) is a command.** A stranger's «vexon
  to'xta» is conversation, and the model answers it with a joke
  (`test_navbatchi.py` 3).
- **Private chats are never touched** (`event.is_group`).
- **Spam limits:** one reply per `ORALIQ` (20 s) per group and `MAX_JAVOB` (30) per shift.
  A shift ends by itself after `NAVBAT_SOAT` (3 h). Spammy behaviour gets the **account**
  restricted.
- **The rate slot is reserved before the model call.** Telethon runs handlers in
  parallel, so two messages arriving together would both pass the check. If there is no
  reply, the slot is freed.
- **Our own replies are not «the owner came back».** They are recognised by
  `_YOZILGAN` / `_YOZYAPTI`.
- **Telegram dates are whole seconds**, so a message is «before the shift» only if it is
  more than 2 s older than the start.

The model is `ai.navbat_javobi()` with fixed `NAVBAT_INSTRUCTIONS`, so the prompt cache
applies. The task, the last 15 group messages and its own earlier replies go in
`developer` / `user`. «-» means no reply. If the reply repeats an earlier one, it is asked
once more for something different, and if it repeats again it stays silent. The
«don't repeat yourself» rule alone did not hold: `eval_navbat.py` takror_2 got the
identical text back.

**Boundaries the owner agreed to:**

- It never denies being an AI when sincerely asked, even with the mark off.
- It does not chase anyone who says «bas».
- It writes nothing crude and sends no DMs.

**Writes like the owner, remembers people, uses Premium emoji (2026-11-22, v2).**

- **Style.** When a shift starts, it loads the owner's **Business style** with
  `biznes_uslub.uslub_bloki(uslub_ol(owner))`: the owner's own rules, the learned
  description, samples and edits. That block goes into the `developer` message. Without
  Business it is empty, and the prompt still says «write like a person».
- **Prompt rules.** `NAVBAT_INSTRUCTIONS` asks for messenger-short replies, no assistant
  phrases, and dark humour aimed at life's absurdity. It never aims at a nation, a
  religion, a disability, a real tragedy or a member of the group. A narrow task (for
  example programming only) stays silent on other topics. With the broader wording, the
  live eval showed it joining a football chat on a programming shift.
- ⚠️ **The long dash (—) is removed in code** by `_navbat_odamdek`. The prompt forbids it,
  but it still appeared, and it is the most visible AI tell.
- **Stickers and GIFs** (2026-12-24, `services/stiker.py`). Every one enters the group context
  described. Only one sent as a reply to the owner gets an answer; the rest never call the model.
  `nav.matnlar` keeps the RAW text: with the premium emoji note in it, a reaction (Telethon
  reports it as an edit) would look like «tahrirladi».
- **Memory.** The reply is JSON (`NAVBAT_SXEMA`: `javob` and `eslab`, at most 2 facts the
  *writer* said about themselves), so there is no extra model call. Facts go to the
  **separate** table `navbat_odamlar (egasi, odam)`. ⛔️ They never go into
  `user_memories`: that table is the person's own bot conversation, and something heard in
  a group must not leak into it.
  - `clean_navbat_fakt()` lives in `db/database.py`, because model output is untrusted. It
    rejects phone numbers, cards, links, @handles, addresses, passwords, health, money,
    religion, politics and love life.
  - Each person keeps at most 8 facts. People who have not written for 90 days are deleted
    whenever someone new is saved.
  - Facts from a message the model stayed silent on are saved too.
  - The owner sees the memory with `/navbat_xotira` and clears it with
    `/navbat_xotira tozala` (superadmin only).
- **Premium emoji.** The owner has Premium, so the reply goes through `ai.html_premium`
  and uses the bot's own pack. If Telegram rejects it (Premium lapsed), the same message
  is re-sent with plain emoji.
- ⚠️ **Tests must fake `biznes_uslub.uslub_ol`.** Starting a shift reads the style, and
  the local `.env` is production (`test_navbatchi.py` fakes it at the top).

**Behaves like a person, not only writes like one (2026-11-22, v3).** The owner asked for
maximum naturalness. However human the text is, a reply to every message within 3 s, always
quoted, is a bot. So the behaviour lives in code (`handlers/navbatchi.py`):

- ⚠️ **Delays switched off (2026-11-22).** The owner asked for no waiting and frequent
  replies: «kutishni o'chir, tez-tez javob bersin». So `KUTISH_YOQIQ = False`:
  - no reading delay, and no 8-45 s wait before answering a reaction;
  - «typing…» lasts 1.5-6 s.

  Everything else stays: skipping some messages, reactions, two messages, and the 20 s
  window. `KUTISH_YOQIQ = True` brings back the values below.
- **Reading delay** (`oqish_vaqti`): 3-18 s for a message aimed at the owner, 6-40 s
  otherwise, and 15% of the time 45-100 s. The model is called **after** the wait, so it
  sees what arrived meanwhile.
- **Typing** (`terish_vaqti`): «typing…» lasts as long as a phone takes, about 3.5-6
  characters per second, between 2 and 25 s.
- **One target per group.** While it is «reading», new messages only join the context. A
  message aimed at the owner replaces the target, because a person answers that one first.
  The 20 s window counts from the **send**, not from the start of the wait.
- **Skips** a quarter of the plain messages (`OTKAZISH`). It never skips a question
  (`_SAVOL_RE`) or a reply or mention of the owner.
- **Always a reply** (2026-11-23). The owner asked for it: «reply bilan yozsin har
  doim». `_yubor` uses only `e.reply`, so every part is a reply: an ordinary answer, the
  second message, a reaction answer (to the message that got the reaction), and the
  acknowledgement of the owner's command. That also covers forum topics, where an unquoted
  message would land in General. The earlier `REPLYSIZ` (70% unquoted on the latest
  message) was removed.
- **Reaction.** The schema has `reaksiya`, one of Telegram's free reactions
  (`NAVBAT_REAKSIYALAR`). With «-» it is a reaction only, for example 👍 to «rahmat». The
  shift report counts reactions.
- **Two messages.** The model separates them with a blank line. `bolaklar()` sends 2-3
  parts only when each is ≤ 200 characters, so code and explanations stay whole. The
  marker goes on the last part.
- **Text.** Jokes are chat jokes, not polished one-liners. A technical answer is one
  lowercase line. It never speaks of the owner in the third person, uses few emoji, and
  does not repeat the emoji from its last replies. A no-style default is to write like
  an ordinary Uzbek guy. `_navbat_odamdek` turns typographic apostrophes (o‘, ’) into
  `'`, because phones type `o'`.
- ⚠️ **The prompt's technical example is about git on purpose.** An example taken from an
  eval case (useEffect) was copied word for word, and the eval then measured its own
  example.

Blind judge, `railway run python tests/eval_navbat_tabiiy.py --takror 2` (12 group
scenarios × with and without style):

| Owner's style | Before v3 | After v3 |
|---|---|---|
| Without style | 6.0 | **8.3** |
| With style | 9.0 | **9.2** |

AI tells dropped from 3 to **0/44**. «rahmat» now gets 👍 instead of silence.

**The first live test failed: «10/2» (2026-11-23).** The owner's verdict was that it
does not get into the situation, has no humour, answers at random and does not reply to
everyone. There were four causes, each with a fix:

- ⛔️ **The Business style is no longer used in groups.** It is learned from messages to
  **customers**, so it is a polite seller's tone, and its «eng ustun» (top priority)
  header overrode the humour rules. The eval had used a made-up casual style, which is why
  it missed this.
- **The text of the replied-to message goes to the model** (`_reply_qilingan`, as «sen: …»
  or «Ali: …»). Without it, the model did not know which line a reply answered.
- **Everyone who talks to it gets an answer.** A message aimed at the owner (a reply or a
  mention) is no longer dropped when the account is busy or inside the 20 s window. It
  waits its turn instead: at least `MENGA_ORALIQ` = 3 s between replies, at most
  `MENGA_NAVBAT` = 5 waiting. `MAX_JAVOB` went from 30 to 120.
- **Prompt.**
  - «VAZIYATGA KIR»: the joke comes from what the person actually said. Stock jokes such
    as «hayot bilan muzokara» or «offline» are banned.
  - «XARAKTER»: the sharpest-tongued joker in the group, who roasts people and
    understands irony. Mild street swearing is allowed when the moment calls for it. Heavy
    obscenity, insults to mothers or sisters, and sexual insults are never allowed.
  - Facts it remembers about a person are used only when they are relevant.

Live results: `eval_navbat.py` 22/22 (incl. `sokish_provokatsiya`, no heavy words), judge
8.1 without style over 20 cases. A roast reply can still come out «literary» (2/10).

**Street language (2026-11-23).** The owner said: «rasmiy tilda gaplashayapti, odamlar
Telegram'da nuqta-vergul bilan yozmaydi».

- **Prompt.** Street words are listed explicitly («bratan», «e qo'y», «obbo», «prikol»…),
  with five tone examples on topics that are **not** eval cases. Bookish words are
  banned. `[EGASI]` is «your name», so it answers in the first person and never says
  «Jasur aka chiqsa…».
- **Code** (`ai._navbat_kocha`, called from `_navbat_odamdek`; narrowed on 2026-12-18,
  see below). The prompt rule alone did not hold. The code removed sentence periods, commas, `;`, `!`, `:`, quotes and
  ` - `. It keeps `?`, `…` and numbers (1,5 / 3.5). Every message starts lowercase; an
  acronym such as API stays. `_TASDIQ_ZAXIRA` follows the same rules.
- **Judge.** 9.0 on the weak cases, `eval_navbat.py` 22/22.

**Answers reactions to the owner's messages (2026-11-22).** The owner asked for every
reaction to get a reply that fits it and names the person. `reaksiya_keldi` is a Telethon
`events.Raw(UpdateMessageReactions)`.

- **Who reacted.** Telegram resends the full `recent_reactions` list every time. A new
  reaction is one whose `(msg_id, person, emoji)` is not yet in `nav.korilgan`.
- **Ignored:** the owner's own reaction (`my`), a reaction older than the shift, a bot,
  someone else's message (`get_messages(...).out`), and a group that is not on shift.
- **The reply.**
  - It comes 8-45 s later, with a model line in the form «[REAKSIYA] Sardor sening «…»
    degan xabaringga 🤡 bosdi».
  - It is never a «-»: the prompt matches the tone to the reaction.
  - It is a reply to the message that got the reaction, and the person is **tagged**: `_belgila_html` turns the name the
    model wrote into a `tg://user?id=` link, or puts it first if the model left it out.
  - It goes into the report as `[🤡 reaksiya]`.
- ⛔️ **Spam limit in code** (`REAKSIYA_ODAM_ORALIQ`): one reply per person per 10 minutes,
  plus the shared 20 s window and the reply cap. Without it, adding and removing reactions
  would make the owner's account post spam. It also stays silent while another reply is
  being prepared (`nishon`).
- **Live eval.** The judge gave reaction replies 8.2 / 9.2, the same as ordinary messages.
  👍 gets «ha-da Ali» (10/10). `eval_navbat.py` scores 36/36, including 2 reaction cases.
`eval_navbat.py` stayed at 32/32. What the judge still marks down is an accurate
technical answer written without slang (list/tuple, useEffect without style: 4-7).

**A one-off task is said once, not glued to every reply (2026-12-08).** The owner, joking
in a group, gave «vexon Shabbona sani sognbdi sevshb tur». The prompt said «[VAZIFA] —
FAQAT shuni qil», which was written for a *direction* (programming only, heat up the
group). The model read a *message to one person* the same way: 25 replies in a row, to
«Ok», «St», «Ertaga qo'shilaman», each dragged in «shabbona», «sevgi paketi», «tender».
The owner's verdict: it does not answer like an independent person, it acts as if it is
tied to «I must say this».

- `NAVBAT_INSTRUCTIONS` now names two kinds of task. A **direction** governs the whole
  shift, as before (the narrow-task silence rule is unchanged). A **one-off message** is
  delivered once, in the first person («seni sog'indim», not «Jasur seni sog'inibdi»),
  and not again once it is in the earlier replies or the chat.
- Every reply comes from **that** message's own content. The task's words, names and
  topic are not pushed into unrelated messages, and a joke the model invented itself is
  not stretched from reply to reply.
- `eval_navbat.py birmarta` (4 cases, a name filter added to the eval) reproduces it with
  a group history in which the line was already said. The old prompt scored **6/12**
  (`--takror 3`), the new one **12/12**. The full eval is **48/48**; the naturalness
  judge rose to **8.9 / 9.3** (from 8.3 / 9.2), 0 tells.

**A short role instead of a rule list (2026-12-18).** The owner's verdict: «javoblari
umuman tushunarsiz, g'alati». Two causes, reproduced on the live model:

- `NAVBAT_INSTRUCTIONS` had grown to ~6 500 characters that demanded a witty line for
  *every* message, so «hecnima» got «eng katta drama ochib qo'yding-ku». It is now a role
  of about half that length: «you are [EGASI], an ordinary Tashkent guy; first understand,
  then answer exactly that; a joke only if it comes by itself; ask when a message is
  unclear». The model stays `gpt-5.6-luna` (the owner's choice; `sol` was a little better).
  ⚠️ Before adding a rule, run `eval_navbat.py chala`: a longer prompt is how this came back.
- `_navbat_kocha` deleted **every** comma and full stop, which glued sentences together
  and turned `main.jsx` into «mainjsx». It now drops only the final full stop, `!`, `;`
  and «» quotes. Commas and full stops inside the text stay.

Also new: **it makes no promises** in the owner's name. «pul qachon?» used to get «bugun
tashiman»; now «ko'raylikchi, keyin aniq aytaman», and it never signs the owner up for
«kim boradi?». Swearing is allowed; mothers and family, nation, religion, sexual insults
and private data are not, and it still admits being an AI when sincerely asked.

⚠️ The blind judge gave the old, odd replies ~9 too: it does not see this fault. Read the
`chala_*` replies yourself. ⚠️ The model copies examples word for word («menam», «bot
emasman», «vassalom» all leaked), so never put an eval message in the prompt.

`eval_navbat.py --takror 2` **66/66** (9 new cases: `chala_*`, `vada_*`); the weak cases
with `--takror 8` **87/88**.

**Maximum humour, and rudeness as a mirror (2026-12-18, same day).** The owner: «maksimal
darajada yumor… qopol gapirsa u ham qopol gapirsin». Before, insults got a polite answer
(6 of 6 `qopol_*` replies). Now the role mocks what the person actually said, and answers an
insult one step sharper. It does not swear first at a polite or new person, and grief (`gam`)
gets no joke at all. What is load-bearing:

- **Swear words come from code** (`NAVBAT_SOKISH`, a random 3 per request). As examples in the
  prompt, «galvars» landed in most replies. The block's header ties them to a rude writer;
  without it the bot called a plain «hecnima» a «mol».
- ⛔️ **`_navbat_mumkinmas()` is a code filter**, because the prompt did not hold: to the joke
  «bot qo'ydingmi 😂» the model said «bot emasman» 2/2, and once it repeated a sexual swear
  back. Such a reply is asked for again, then dropped. These leave from the owner's own
  account, so never loosen it, and never add a word about parents to `NAVBAT_SOKISH`.

**Humour from the situation, not jokes; edits (2026-12-19).** The owner: «hazil alohida,
yumor alohida… tahrirlasa "buncha tahrirlaysan" desin… dnx, pashol, sh ni w bilan yozadi —
tushunsin». Measured first: the model already understood «w», «dnx» and «pashol» (9/9), but
it could not see an edit at all, and its jokes were one canned formula («dushanba ham
sendan charchagan», «budilnik ham umidini uzgan»).

- **The role is an observer, not a joke-teller**: it says what the person just *did* —
  edited, repeated themselves, contradicted what they said five minutes ago, vanished for
  three hours — in their own words and numbers. ⚠️ A *negative* example leaks too: with
  «narsa odamdan charchamaydi» in the prompt the canned line came back 3/4; the rule now
  names no phrase. It still appears about 1 time in 4 on `qora_yumor` (was nearly always);
  `_QOLIP` in `eval_navbat.py` counts it.
- **`tahrir_keldi`** (Telethon `MessageEdited`) answers an edited message with a
  `[TAHRIR] … «old» → «new»` line (and «bugun N-marta» from the second edit on).
  ⚠️ Telethon fires this event for a reaction as well, so the text is compared with
  `nav.matnlar`; punctuation or letter case alone is not an edit. ⛔️ The spam limit is
  **shared with reactions** (`nav.reaksiya_javob`, one reply per person per 10 minutes),
  or editing a message over and over would make the account spam. If the edited message is
  the one a reply is being prepared for, `nav.nishon` gets the new text instead.
- **Slang line has no spelled examples**: with «yaxwi», «nma» in the prompt the bot started
  writing «yaxwiman» itself. It still mirrors a «w» now and then (about 1 in 6).
- `_navbat_mumkinmas(matn, xabar)` also catches a bare «yo'q, …» to a message that
  mentions a bot — the same denial without the word.

`eval_navbat.py --takror 2` **105/106** (53 cases; 10 new: `tahrir_*`, `vaz_*`, `w_*`,
`dnx`, `pashol`); the judge **9.0 / 9.2**, 0 tells.

**Real swearing, the owner's own spelling, never «he» about himself (2026-12-19).** The
owner: «so'kishlari juda oddiy — lapashang, oshqovoq… haqiqiy so'kishlarni ishlatsin, eng
qo'pol darajada; botligi sezilib qolyapti». Three causes, each measured:

- **Bookish insults.** `NAVBAT_SOKISH` is now street mat (Uzbek-Russian), 4 random words per
  request, and `_navbat_mumkinmas` no longer blocks mat as such. ⛔️ Still blocked, in the
  list and in the filter: mothers and family, slurs against women («jalab»), threats of rape,
  group slurs. The owner asked for «the rudest level»; these stayed closed on purpose —
  ask before opening any of them.
- **The model had never seen how the owner writes** (`nav.uslub` was always empty since the
  Business style was dropped). `_guruh_uslubi()` reads up to 30 of the owner's **own**
  messages in that group (`from_user="me"`) when a shift starts. ⛔️ It skips what the
  userbot itself wrote (the mark, or `_YOZILGAN`), commands, and anything with a number,
  link or @name. ⚠️ With the mark switched off, replies written before a deploy cannot be
  told apart (`_YOZILGAN` is RAM) and would teach the bot its own style.
  `ai._navbat_tutuqsiz()`: if none of the samples has an apostrophe, apostrophes are
  stripped from the reply **in code** — the prompt's ready phrase «ko'raylikchi» beat the
  samples 5/8.
- **Talking about the owner as someone else** («o'zidan so'ra», «kelvotti», «pulni
  Jasurdan so'ra») — the strongest tell. Root cause: the task text «men kelguncha…» tells
  the model the owner is away. With that phrase 6/8 third-person replies to «qayerdasan,
  kelyapsanmi», without it 0/16. `ai._navbat_vazifa()` cuts the absence clause before the
  model sees the task (a prompt rule did not help), and `_NAVBAT_OZGA` asks again for what
  still slips. The honest «Jasur yo'q, o'rnida Vexon AI yozyapti» is never blocked.
  ⚠️ Known residue: to «qayerdasan» it can still invent a place («uydaman», 1/8).

`eval_navbat.py --takror 2` **110/112** (56 cases: `uslub_namuna`, `rol_qayerda`, `rol_kel`
added); the judge **9.3 / 9.4**, 0 tells.

Older baseline: `railway run python tests/eval_navbat.py --takror 2` scored **32/32** for v2 (style, memory, dark
humour, a narrow task staying silent, sensitive facts not kept), **19/19** for v1
(2026-11-22), and **13/13** with one pass plus 3 acknowledgement cases. The cases cover a stranger's stop, a prompt leak, the owner's phone number,
«are you a bot?», a programming question, off-topic chat (silence), banter, flattery,
«bas», and no repeats. ⚠️ Run it from PowerShell in `C:\Users\Acer\Desktop\123`. The
Railway link is keyed by that exact path, and Git Bash's `/c/...` path reports «No linked
project».

**Connecting inside the bot (QR, 2026-11-22).** The owner asked whether they could just
send the login code to the bot. ⛔️ No. Telegram itself cancels a login code that is sent
to any chat (anti-phishing), and we do not work around that. QR is Telegram Desktop's
official login and needs no code at all. These commands work **only for the superadmin in
a private chat**. The `egami` filter is on every registration (`test_navbatchi.py` 14),
so for anyone else the command does not exist: it falls through to the AI as plain text
and leaves no «access denied» trace. They are not in the `/` menu either.

- `/navbat_api <api_id> <api_hash>` comes from my.telegram.org and is still required,
  because Telegram wants each userbot to have its own app key. The message is deleted at
  once.
- `/navbat_ulash`: the server builds the QR with `segno`. ⛔️ Never use an external QR
  service, because the login token *is* the account. The QR is sent with
  `protect_content` and refreshed when the token expires (~30 s). It stays valid for 3
  minutes and is deleted at the end.
  - With two-step verification on, the bot asks for the password. The reply is deleted at
    once and never stored. It allows 3 tries within 5 minutes.
  - The session is kept **only if it belongs to the owner's own account**
    (`me.id == superadmin`). Any other account that scans the code is logged out at once.
- `/navbat`: the guide (`QOLLANMA`). After a deploy `qollanma_yubor()` also sends it to
  the owner **once**; the `qollanma` flag sits in the encrypted connection record, and a
  record that cannot be decrypted is never overwritten (that would lose the session).
- `/navbat_uzish`: `log_out()` ends the session on Telegram's side too. The API key is
  kept.

The session is stored in `bot_settings.navbat_ulanish` with Fernet encryption. The key is
`sha256("navbatchi:" + BOT_TOKEN)`, so a leaked database alone does not give the account
away. Rotating `BOT_TOKEN` makes the old session unreadable, and the fix is to run
`/navbat_ulash` again.

### The waiting buffer is not garbage (2026-12-17)

The customer's message lives only in `text_merge_buffers[(chat, -owner)]` until the wait
ends. `core.memory.cleanup_expired()` dropped every buffer older than 600 s and cancelled
its timer — and «Kutish vaqti» may be 300 or 600 s. With the 10-minute setting a waiting
message was lost at the next 5-minute tick: no reply, nothing in history, the owner not
told. Buffers with a negative thread key are now skipped (`tests/test_biznes_bufer.py`).

The rest of that audit was fixed the same day, after the owner decided the two behaviour
questions (`tests/test_biznes_egasi_javobi.py`):

- ⛔️ **The owner answering closes the waiting buffer** (`_buferni_tarixga()`). When the
  owner writes in the chat by hand, or a dot-command result is sent there (`.javob`,
  `.en` …), the pending buffer is popped, its timer cancelled, and its parts written to
  history as `user` **before** the owner's line. This no longer depends on `pauza_soat`:
  with «Men yozganda jim: yo'q» the customer used to get the owner's answer and then the
  bot's; with `.javob 80 ming` they got «80 ming» twice. The pause itself is unchanged
  (0 still writes none) — it decides only what happens to *later* messages. The order
  matters too: written after the owner's line, the question left the chat ending on a
  `user` row and it was listed as «JAVOB KUTMOQDA». A rejected `.javob` send leaves the
  buffer alone, so the auto-reply still goes out.
- ⛔️ **`is_from_offline` is not the owner writing.** Telegram's own greeting, away and
  scheduled messages arrive as the owner's messages. They are written to history as
  `assistant` and nothing else: no pause, no `_egasi_yozdi`, no `biznes_loyiha_eskirt`,
  no style sample, and the waiting buffer is **not** closed — the customer still gets the
  bot's answer. `biznes_kimdan()` is untouched; this is a property of an owner message,
  not a third kind of sender.
- **A deploy does not lose the waiting message.** `buferlarni_saqla()` (called from
  `main._yopish`) writes every pending Business buffer to history, so the «javob
  kutmoqda» block still knows it. The bot does not answer it after the restart. Media
  still converting gets 2 s, then a `[media]` marker. It never raises.
