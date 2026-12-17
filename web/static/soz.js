/* Panelning YAGONA lug'ati.
 *
 * ⚠️ Nega alohida fayl: matnlar `panel.js` ning o'n xil joyiga sochilib
 * ketgan edi va shuning uchun bir xil narsa ikki xil atalardi — pastki
 * navigatsiyada «Userlar», sahifa sarlavhasida «Foydalanuvchilar»;
 * ustunlarda «Matn · guest», izohda «mehmon rejimi». Bitta faylda
 * turgani bunday farqni KO'RINADIGAN qiladi: ikki qator yonma-yon
 * yozilsa, mos kelmagani darhol ko'zga tashlanadi.
 *
 * ⚠️ BU YERDA RO'YXAT YO'Q. Tarif nomlari, limit nomlari, qamrov
 * nomlari va audit amallari serverdan keladi (`/api/meta`,
 * `core/config.py`) — chunki ularni bot ham ishlatadi va ikki nusxa
 * bo'lishi mumkin emas. Bu fayl faqat PANELNING O'Z matnlari uchun.
 */
window.SOZ = {
  /* ── Ekranlar ──────────────────────────────────────────────── */
  ekran: {
    dash:      ["Boshqaruv", null],
    users:     ["Foydalanuvchilar", "yuklanmoqda…"],
    report:    ["Hisobot", "faollik, daromad, audit, xatolar"],
    promo:     ["O'sish", "promokod, sovg'a, referal, tarqatma"],
    system:    ["Sozlamalar", "limit, ta'til, karta, adminlar"],
    profil:    ["Foydalanuvchi", null]
  },

  /* ── Umumiy holatlar ───────────────────────────────────────── */
  yoq: "—",
  yuklanmoqda: "Yuklanmoqda…",
  bajarilmoqda: "Bajarilmoqda…",
  yangilandi: "Yangilandi",
  qaytaUrinish: "Qayta urinish",
  yuklanmadi: "Ma'lumot yuklanmadi.",
  /* 409 \u2014 kartadagi ma'lumot eskirgan, panel profilni qayta yuklaydi. */
  eskirdi: "Profil yangilandi \u2014 raqamlarni tekshirib qayta urinib ko'ring.",
  saqlandi: "Saqlandi",
  bekorQilish: "Bekor qilish",
  bekorQilindi: "Bekor qilindi",
  nusxa: "Nusxalandi",

  /* Bo'sh holatlar — har biri «nega bo'sh» ni ham aytadi. */
  bosh: {
    token:     "Hali token sarfi yozilmagan.",
    xato:      "Bugun xato qayd etilmagan.",
    amal:      "Bu davrda amal qayd etilmagan.",
    audit:     "Hali admin amali yo'q.",
    promo:     "Hali promokod yaratilmagan.",
    kuzatuv:   "Kuzatuvda hech kim yo'q.",
    tolov:     "To'lov yo'q.",
    tarqatma:  "Rejalashtirilgan tarqatma yo'q.",
    user:      "Bu toifada foydalanuvchi yo'q.",
    qidiruv:   "Bunday foydalanuvchi topilmadi. Boshqa ism, ID yoki @username bilan qidiring.",
    top:       "So'nggi 7 kunda faollik qayd etilmagan."
  },

  /* KPI mini-grafiklarining ekran o'quvchi uchun nomi (aria-label). */
  mini: {
    sorov: "So'rovlar, oxirgi 7 kun",
    faol:  "Kunlik faol odamlar, oxirgi 7 kun",
    pul:   "Daromad (⭐), oxirgi 7 kun"
  },

  /* ── Sana ──────────────────────────────────────────────────── */
  oylar: ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul",
          "avgust", "sentabr", "oktabr", "noyabr", "dekabr"],
  hafta: ["Dush", "Sesh", "Chor", "Pay", "Jum", "Shan", "Yak"],
  haftaTola: ["Dushanba", "Seshanba", "Chorshanba", "Payshanba", "Juma", "Shanba", "Yakshanba"],

  /* Faollik xaritasi (Hisobot → Faollik). */
  xarita: {
    eng:  "Eng faol payt:",
    bosh: "30 kunda faollik qayd etilmagan."
  },
  bugun: "Bugun",
  kecha: "Kecha",
  hozirgina: "hozirgina",
  daqiqaOldin: " daqiqa oldin",
  soatOldin: " soat oldin",
  kunOldin: " kun oldin",

  /* ── Holat belgilari ───────────────────────────────────────── */
  holat: {
    ishlayapti: "Bot ishlayapti",
    tatil:      "Texnik ta'til",
    bazaYoq:    "Baza uzilgan"
  },
  tatilYoq: "O'chiq",
  tatilBor: "Yoqilgan",

  /* Kuzatuv guruhi banneri — Boshqaruv ekranining tepasida.
     Matn ANIQ bo'lsin: «nimadir ishlamayapti» emas, nima ishlamayapti
     va nima qilish kerak. Sabab serverdan keladi va shu yerda emas. */
  kuzatuvBanner: {
    yoq:         "Kuzatuv guruhi sozlanmagan",
    yoqIzoh:     "Ogohlantirishlar hech qayerga bormaydi. " +
                 "Sozlamalar → Kuzatuv bo'limidan guruhni ulang.",
    yetmayapti:  "Kuzatuv guruhiga xabar yetmayapti"
  },

  /* ── Foydalanuvchilar ──────────────────────────────────────── */
  user: {
    nomsiz:    "Foydalanuvchi",
    chip:      { all: "Hammasi", pro: "Pro", free: "Bepul",
                 ban: "Bloklangan", nofaol: "Botni bloklaganlar" },
    tartib:    { faollik: "Oxirgi faollik", yangi: "Ro'yxatdan o'tgan" },
    oxirgi:    "oxirgi faollik",
    royxatdan: "ro'yxatdan",
    cheksiz:   "cheksiz",
    gacha:     " gacha",
    yana:      "Yana yuklash",
    hammasi:   "Hammasi ko'rsatildi"
  },

  /* ── Biznes egalari (Odamlar → Biznes, profil ichidagi blok) ── */
  biznes: {
    /* Kalitlar `api.BIZNES_HOLATLARI` bilan bir xil; `ton` — `.tag` rangi. */
    holat: {
      uzilgan:       { nom: "Uzilgan",          ton: "ban",
                       izoh: "Bot egasining profilidan uzilgan — mijozlarga hech narsa ketmaydi." },
      pro_yoq:       { nom: "Pro yo'q",         ton: "ban",
                       izoh: "Ulangan, lekin Pro tugagan — Business imkoniyatlari yopiq." },
      huquq_yoq:     { nom: "Huquq yo'q",       ton: "warn",
                       izoh: "«Xabarlarga javob berish» huquqi berilmagan — bot egasi nomidan yoza olmaydi." },
      avtomat_yopiq: { nom: "Avtomat o'chiq",   ton: "warn",
                       izoh: "Ega «O'zi javob bersin» rejimida, lekin avtomat javob bot bo'ylab o'chirilgan (Sozlamalar → Ta'til)." },
      ishlayapti:    { nom: "Ishlayapti",       ton: "ok",
                       izoh: "Bot shu egasi uchun ishlayapti." }
    },
    chip:      { hammasi: "Hammasi", muammo: "Muammoli" },
    bosh:      "Hali hech kim Business'ni ulamagan.",
    boshMuammo: "Muammoli ega yo'q — hammasida bot ishlayapti.",
    ustun:     ["Ega", "Holat"],
    tozalash:  function (sana, otdi) {
      return otdi ? "suhbatlari o'chirilgan" : "suhbatlari " + sana + " o'chadi";
    },
    bilimYoq:  "Bilim yozilmagan — bot ko'p savolni egasiga uzatadi.",
    doim:      "doim"
  },

  /* ── Promokodlar ───────────────────────────────────────────── */
  kod: {
    faol:     "Faol",
    tugagan:  "Limit tugagan",
    muddat:   "Muddati o'tgan",
    bekor:    "Bekor qilingan",
    muddatsiz: "muddatsiz",
    nusxa:    "Nusxalash",
    toxtat:   "To'xtatish",
    toxtatSavol: " kodi to'xtatilsinmi? Ishlatilganlar saqlanib qoladi, yangi odam ishlata olmaydi."
  },

  /* ── Limitlar ──────────────────────────────────────────────── */
  limit: {
    ozgargan:  "o'zgartirilgan",
    aslQaytar: "Asl qiymatga qaytarish",
    aslSavol:  "Asl qiymatga qaytarilsinmi? Ikkala tarif ham config'dagi songa qaytadi.",
    ozgarishYoq: "O'zgarish yo'q.",
    kuchga:    "O'zgarish darhol kuchga kiradi — bot shu zahoti yangi qiymat bilan ishlaydi.",
    manfiy:    "Limit manfiy bo'lishi mumkin emas.",
    bosh:      "Limit bo'sh qolmasin — asl qiymat uchun ↺ tugmasini bosing.",
    katta:     "Limit juda katta. Cheksizlik uchun alohida tarif bor."
  },

  /* ── Sovg'a formasi ────────────────────────────────────────── */
  sovgaKop: function (max, soni) {
    return "Bir martada eng ko'pi " + max + " kishi — siz " + soni + " ta yozdingiz. Ikki marta yuboring.";
  },
  sovgaKun: function (max) { return "Kun 1 dan " + max + " gacha butun son bo'lsin."; },

  /* ── Tasdiq savollari ──────────────────────────────────────── */
  savol: {
    kuzat: function (kim) {
      return kim + " kuzatuvga qo'shilsinmi? Uning yozishmalari kuzatuv guruhiga nusxalanadi " +
             "(o'zi buni ko'rmaydi).";
    },
    ban:     "Foydalanuvchi bloklansinmi? U botga yoza olmay qoladi.",
    unban:   "Blok olib tashlansinmi?",
    free:    "Tarif bepulga tushirilsinmi? Qolgan kunlar bekor bo'ladi.",
    // Haqiqiy mantiq: to'lovning kunlari muddatdan AYIRILADI
    // (mark_payment_refunded). «Tarif olib tashlanadi» noto'g'ri edi.
    refund: function (yulduz, kun) {
      return "To'lov qaytarilsinmi?\n\n" + yulduz + " ⭐ Telegram orqali qaytariladi va Pro " +
             "muddatidan " + kun + " kun ayiriladi (shundan kam qolgan bo'lsa — bepul tarifga o'tadi).";
    },
    kvota:   "Bugungi sanoqlar nolga tushirilsinmi? Foydalanuvchi bugungi limitini qaytadan to'liq oladi.",
    // Oxiriga kimligi qo'shiladi (panel.js): «Bu odamga» deb so'ralganda
    // admin raqam xatosini tasdiqlab yuborardi — kimga ekanini ko'rmasdan.
    adminQosh: "To'liq admin huquqi berilsinmi?",
    adminTopilmadi: "Bu ID botda topilmadi — odam avval botga /start yozsin.",
    adminOl: function (kim) { return "Admin huquqi olib tashlansinmi?\n\n" + kim; },
    kuzatuvOl: function (kim) { return "Kuzatuvdan olib tashlansinmi?\n\n" + kim; },
    // ⛔️ Yangi raqam TO'LIQ: pul shu kartaga tushadi, bitta raqam xatosi
    // hamma to'lovni begona kartaga yuboradi — admin uni ko'rib tasdiqlasin.
    karta: function (raqam, egasi) {
      return "Karta almashtirilsinmi?\n\n" + raqam + "\n" + egasi +
             "\n\nEndi foydalanuvchilarga shu karta ko'rsatiladi va to'lovlar unga tushadi.";
    },
    kartaOchir: "Karta to'lovi o'chirilsinmi? /pro da faqat Stars qoladi; chek yuborganlar baribir sizga keladi.",
    tatil:   "Texnik ta'til yoqilsinmi? Adminlardan boshqa hamma javob o'rniga ogohlantirish oladi.",
    avtomat: "Business Avtomat HAMMA uchun o'chirilsinmi? Bot mijozlarga o'zi javob yozishni to'xtatadi.",
    sovga: function (soni, kun) {
      return soni + " kishiga " + kun + " kun Pro qo'shilsinmi? " +
             "Qolgan muddatining ustiga qo'shiladi, har biriga botdan xabar boradi.";
    },
    tarqatma: "Rejalashtirilgan tarqatma bekor qilinsinmi?",

    /* ⚠️ TASDIQ MATNI AMALNI AYTSIN, "Ishonchingiz komilmi?" emas.
       Tasdiq odamni to'xtatish uchun emas — U NIMA QILAYOTGANINI
       KO'RSATISH uchun. "Ishonchingiz komilmi?" hech qanday yangi
       ma'lumot bermaydi, ya'ni o'qilmay bosiladi va tasdiq bo'lishdan
       to'xtaydi. Shuning uchun bu uchtasi funksiya: ular KIMGA,
       QANCHA va NIMA yuborilishini aytadi. */
    /* ⚠️ MATN HOZIRGI HOLATNI AYTSIN. Bu amal muddatni ALMASHTIRADI,
       ya'ni kartadagi «20 kun» ni o'chiradi \u2014 va admin buni tasdiq
       oynasida KO'RMASA, yo'qotganini ham bilmaydi. */
    /* Ism alohida «Kimga:» qatorida: «Ali ga», «@user ga» — o'zbekchada
       qo'shimcha ajratib yozilmaydi, ism ichiga qo'shib yozish esa
       «Foydalanuvchiga» kabi hamma ismga to'g'ri kelmaydi. */
    proFree: function (kim, kun) {
      return kun + " kunlik Pro berilsinmi? Hozir bepul tarifda.\n\nKimga: " + kim;
    },
    proMuddat: function (kim, kun, qolgan, sana) {
      return kim + ": hozir " + qolgan + " kuni bor (" + sana +
             " gacha) \u2014 u o'chadi, muddat bugundan boshlab " + kun +
             " kun bo'ladi.";
    },
    /* ⛔️ ENG QATTIQ HOLAT: cheksiz tarif muddatliga almashadi va eski
       qiymat auditdan boshqa hech qayerda qolmaydi. */
    proCheksizdan: function (kim, kun) {
      return kim + ": hozir CHEKSIZ Pro bor. U O'CHADI va o'rniga " +
             kun + " kunlik muddat qo'yiladi. Cheksiz tarif qaytarilmaydi.";
    },
    /* Cheksiz — alohida matn: u boshqa chiplar bilan yonma-yon turadi
       va bitta bosishda MUDDATSIZ tarif beradi. */
    proCheksizga: function (kim) {
      return "CHEKSIZ Pro berilsinmi?" +
             " Bu muddatsiz: avtomatik tugamaydi va faqat qo'lda" +
             " bekor qilinadi.\n\nKimga: " + kim;
    },
    eksport: function (nima, max) {
      return nima + " CSV fayli tayyorlansinmi? Eng ko'pi bilan " + max +
             " qator. Fayl Telegram chatingizga hujjat bo'lib keladi" +
             " \u2014 undan forward qilish mumkin.";
    },
    xabar: function (kim, parcha) {
      return "Botdan xabar yuborilsinmi?\n\nKimga: " + kim + "\n\n\u00ab" + parcha + "\u00bb";
    }
  },

  /* Eksport turlarining ko'rinadigan nomlari. Bu PANELNING o'z matni
     (bot uni ishlatmaydi), shuning uchun shu yerda. Chegara soni esa
     serverdan keladi (`/api/meta`) — u `api.py` dagi `EKSPORT_MAX`. */
  eksportNomi: {
    users:    "Foydalanuvchilar",
    audit:    "Admin amallari jurnali",
    payments: "To'lovlar"
  },

  /* ── Amal natijalari ───────────────────────────────────────── */
  natija: {
    kuzat:     "Kuzatuvga qo'shildi — yozishmalari kuzatuv guruhiga nusxalanadi.",
    pro:       "Pro berildi.",
    free:      "Bepul tarifga o'tkazildi.",
    kvota:     "Kunlik sanoqlar tiklandi.",
    ban:       "Bloklandi.",
    unban:     "Blok olib tashlandi.",
    xabar:     "Xabar yuborildi.",
    refund:    "Pul qaytarildi.",
    xabarYetmadi: " — lekin xabar yetmadi (botni bloklagan bo'lishi mumkin)",
    adminQosh: "Admin qo'shildi — «Panel» tugmasi unda darhol paydo bo'ladi.",
    adminOl:   "Admin o'chirildi.",
    kuzatuvQosh: "Kuzatuvga qo'shildi.",
    kuzatuvOl: "Kuzatuvdan olindi.",
    guruh:     "Kuzatuv guruhi yangilandi.",
    karta:     "Karta saqlandi — /pro da darhol shu karta chiqadi.",
    kartaOchiq: "Karta to'lovi o'chirildi — /pro da faqat Stars qoldi.",
    tatilYoq:  "Texnik ta'til o'chirildi.",
    tatilBor:  "Texnik ta'til YOQILDI.",
    avtoOchiq: "Business Avtomat ochildi.",
    avtoYopiq: "Business Avtomat hamma uchun TO'XTATILDI.",
    matn:      "Matn saqlandi.",
    bajarilmadi: "Bajarilmadi"
  },

  /* ── Kirish ekrani ─────────────────────────────────────────── */
  kirish: {
    ruxsatYoq:  ["Ruxsat yo'q",
                 "Bu panel faqat adminlar uchun. Agar bu xato deb hisoblasangiz, superadminga murojaat qiling."],
    ulanmadi:   ["Ulanmadi",
                 "Server javob bermadi. Internetni tekshirib, qayta urinib ko'ring."],
    kop:        ["Juda ko'p urinish", "Bir daqiqadan so'ng qayta urinib ko'ring."],
    rad:        ["Kirish rad etildi", "Panelni Telegram ichidagi «Panel» tugmasi orqali oching."],
    yopildi:    ["Sessiya yopildi", "Panelni qayta ochish uchun Telegramdagi «Panel» tugmasini bosing."],
    tugadi:     ["Sessiya tugadi",
                 "Xavfsizlik uchun 12 soatdan keyin chiqiladi. Panelni yoping va Telegramdagi «Panel» tugmasi orqali qayta oching."]
  },

  /* ── Bosib turish menyusi ──────────────────────────────────── */
  menyu: {
    och:   "Profilni ochish",
    id:    function (uid) { return "ID'ni nusxalash · " + uid; },
    tg:    "Telegram'da ochish",
    kuzat: "Kuzatuvga qo'shish",
    tglinkKetdi: "Botdagi chatingizga yuborildi — ismni bosing"
  },

  /* ── Asosiy ekranda ikonka ─────────────────────────────────── */
  uy: {
    qoshildi: "Panel asosiy ekranga qo'shildi.",
    bolmadi:  "Telegram ikonkani qo'sha olmadi — Telegram'ni yangilab ko'ring."
  },

  /* ── Face ID qulfi ────────────────────────────────────────── */
  /* `nom` — qurilmadagi biometriya nomi: «Face ID», «Touch ID»,
     Android'da «Barmoq izi» / «Yuz». Panel o'zi tanlaydi (`bioNomi()`). */
  qulf: {
    // Telegram'ning Face ID oynasida chiqadigan sabab.
    sabab: "Vexon AI panelini ochish",
    kut:    function (nom) { return ["Panel qulflangan", nom + " bilan tasdiqlang."]; },
    rad:    function (nom) { return ["Panel qulflangan", nom + " tasdiqlanmadi. Qayta urinib ko'ring."]; },
    ruxsat: function (nom) {
      return [nom + " uchun ruxsat yo'q",
              "Panel " + nom + " bilan qulflangan, lekin Telegram'ga ruxsat berilmagan. " +
              "«Sozlamalarni ochish» → ruxsatni yoqing va qayta urining."];
    },
    yoq:    function (nom) {
      return [nom + " ishlamayapti",
              "Panel " + nom + " bilan qulflangan, lekin telefonda u hozir o'chiq. " +
              "Telefon sozlamalarida Telegram uchun " + nom + " ni yoqing, keyin «Qayta tekshirish»."];
    },
    och:    function (nom) { return nom + " bilan ochish"; },
    qayta:  "Qayta tekshirish",
    // Sozlamalar → Adminlar → «Shu telefon»
    nomi:   function (nom) { return nom + " qulfi"; },
    yoqildi:  function (nom) { return nom + " qulfi yoqildi — panel har ochilganda so'raladi."; },
    ochirildi: function (nom) { return nom + " qulfi o'chirildi."; },
    ochirSavol: function (nom) {
      return nom + " qulfi o'chirilsinmi? Telefon qo'lingizda bo'lmaganda panelni " +
             "Telegram'ni ochgan odam ko'radi. O'chirish uchun " + nom + " bilan tasdiqlaysiz.";
    },
    yozilmadi: "Telegram sozlamani saqlamadi — internetni tekshirib, qayta urinib ko'ring.",
    vozKechildi: function (nom) {
      return nom + " qulfisiz ochildi. Yoqish: Sozlamalar → Adminlar.";
    }
  },

  /* ── Karta to'lovi (Sozlamalar → Karta) ────────────────────── */
  karta: {
    yoq:        "qo'yilmagan — karta to'lovi o'chiq",
    faqatSuper: "Kartani faqat bosh admin o'zgartiradi.",
    narx:       "Narxlar (so'mda, Stars bilan bir xil nisbatda):",
    ikkalasi:   "Karta raqami va egasining ismini yozing.",
    raqam:      "Karta raqami 16–19 ta raqam bo'lsin (bo'shliq bilan yozsa ham bo'ladi)."
  }
};
