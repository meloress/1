"""«Nima qila olaman?» — imkoniyatlar ekrani.

NEGA KERAK: bot nima qila olishi FAQAT /start salomlashuvida yozilgan edi.
Uni odam bir marta — hali botni sinamagan, birinchi kuni — o'qiydi va
unutadi. Natijada eng qimmat imkoniyatlar (PPTX yasash, Excel tahrirlash,
ovozli javob) ishlatilmay yotardi: foydalanuvchi botni oddiy chat deb
o'ylardi.

Ekran UCHTA joydan ochiladi va shu bilan uchta muammoni yopadi:
  1. /help buyrug'i        — menyuda doim turadi (kashf qilinmaslik)
  2. /start ostidagi tugma — birinchi kundan
  3. AVTOMATIK             — foydalanuvchi qo'llab-quvvatlanmagan narsa
     (video, GIF, kontakt) yuborganda. Ilgari bunda bot MUTLAQO jim
     qolardi va bu "bot buzildi" deb qabul qilinardi.

Har bo'limda nusxa olinadigan MISOL bor (<code> ichida — Telegram'da
bosilsa nusxalanadi). Ro'yxatni o'qish emas, birinchi muvaffaqiyatli
natijani ko'rish ishonch tug'diradi.
"""

import asyncio
import re

from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message, ReactionTypeEmoji

from core.config import (
    BTN_PRIMARY, BTN_SUCCESS, CONTEXT_WINDOW, CONTEXT_WINDOW_PRO,
    DOCUMENT_MAX_SIZE_FREE, DOCUMENT_MAX_SIZE_PRO, daily_limit,
)
from core.loader import logger
from handlers import pro as pro_module
from services import stiker
from services.ai import safe_update_history

# Raqamlar core/config.py dan olinadi — bu yerda takrorlansa, tarif
# o'zgarganda ekran jimgina yolg'on ko'rsata boshlardi.
_MB_FREE = DOCUMENT_MAX_SIZE_FREE // (1024 * 1024)
_MB_PRO = DOCUMENT_MAX_SIZE_PRO // (1024 * 1024)


class _Limit:
    """`_PRO['files']` — HAR CHAQIRUVDA `daily_limit()` dan: panelda
    o'zgartirilgan limit ekranda ham darhol ko'rinsin (PLAN_LIMITS emas)."""
    def __init__(self, tarif):
        self.tarif = tarif

    def __getitem__(self, kalit):
        return daily_limit(self.tarif, kalit)


_PRO, _FREE = _Limit("pro"), _Limit("free")


# (kalit, tugma matni, emoji nomi, sarlavha, tavsif, misol, izoh)
# `emoji` — core/config.py: CUSTOM_EMOJI kaliti; topilmasa pe() jimgina
# oddiy emojiga tushadi.
#
# ⚠️ `body` va `note` MATN YOKI FUNKSIYA bo'lishi mumkin. Funksiya bo'lsa
# unga `is_pro` beriladi. Sabab: ilgari ekran tarifni umuman bilmasdi va
# "bepulda 3, Pro'da 20" deb yozardi — bepul odam buni O'ZIDA ishlaydi
# deb o'qirdi, so'rardi, rad javob olardi. Endi ekran FAQAT o'sha odamda
# nima ishlashini aytadi.
def _mavzular_yoqilgan() -> bool:
    """Botda mavzu rejimi bormi (getMe, ishga tushganda o'qiladi)."""
    from handlers import messages as _m          # ⚠️ tsiklik import
    return bool(getattr(_m, "TOPICS_ENABLED", False))


def _vidjet() -> bool:
    """Vidjetlar (kartalar, bosiladigan test) yoqiqmi. ⛔️ 2026-11-19 dan
    Telegram tomonida o'chiq: bu shartsiz ekran va `open_capabilities`
    «karta chiqadi» deb va'da berardi, odam esa oddiy matn olardi."""
    from handlers import messages as _m          # ⚠️ tsiklik import
    return bool(getattr(_m, "VIDJET_YOQIQ", False))


def _mavzular_matni() -> str:
    return ("🗂 <b>Suhbatlar</b> — bitta chat ichida bir nechta suhbat "
            "yuritsangiz bo'ladi va <b>har biri o'z xotirasida</b> qoladi. "
            "Yangi suhbat: /new — eskisi o'chmaydi, yon panelda qoladi; "
            "birinchi javobdan keyin unga o'zim nom qo'yaman. Suhbat juda "
            "uzaysa, o'zim yangisini ochishni taklif qilaman.\n\n")


SECTIONS: dict[str, dict] = {
    "chat": {
        "button": "Suhbat",
        "emoji": ("chat", "💬"),
        "title": "SUHBAT VA INTERNET QIDIRUVI",
        "body": lambda pro: (
            "Istalgan savolni bering — javob yozilib borayotganini "
            "jonli ko'rasiz.\n\n"
            "Javob bugungi ma'lumotni talab qilsa, o'zim internetdan "
            "qidiraman va manbalarni ko'rsataman: yangiliklar, narxlar.\n\n"
            "🌤 <b>Ob-havo</b> va 💱 <b>valyuta kursi</b> — haqiqiy manbadan "
            "(Open-Meteo, Markaziy bank). «100 dollar necha so'm» ni aniq "
            "hisoblayman" + ("; shaxsiy chatda tayyor karta ham chiqadi"
                             if _vidjet() else "") + ".\n\n"
            "🕌 <b>Namoz vaqtlari</b> — O'zbekiston shaharlari uchun rasmiy "
            "jadval bo'yicha"
            + ("; shaxsiy chatda keyingi namozgacha sanoq bilan karta chiqadi. "
               "Qo'ygan eslatmangiz ham sanoq kartasi bo'ladi.\n\n"
               if _vidjet() else ".\n\n")
            + "📝 <b>Test</b> va 🗂 <b>kartochkalar</b> — «5 ta test tuz» yoki "
            "«inglizcha 10 ta so'z kartochkasi» desangiz, "
            + ("shaxsiy chatda bosib yechiladigan test yoki aylanadigan "
               "kartochka yuboraman.\n\n" if _vidjet() else
               "tayyor test (javoblari yopiq bo'limda) yoki so'z ro'yxatini "
               "yozib beraman.\n\n")
            + "🔗 <b>Havola tashlasangiz</b> — o'sha sahifani ochib o'qiyman, "
            "qidiruvga ketmayman. «Shuni qisqartir» desangiz kifoya. "
            "Javobimdan bir qismini belgilab reply qilsangiz — aynan "
            "o'sha qism haqida gaplashamiz.\n\n"
            # Mavzu rejimi o'chiq bo'lsa (getMe) — bu paragraf bajarib
            # bo'lmaydigan maslahat bo'lardi (jonli, 2026-11-10).
            + (_mavzular_matni() if _mavzular_yoqilgan() else "")
            + (f"Suhbatni eslab qolaman — oxirgi <b>{CONTEXT_WINDOW_PRO}</b> ta "
               "xabar (Pro tarifingizdagi uzaytirilgan xotira). "
               if pro else
               f"Suhbatni eslab qolaman — oxirgi <b>{CONTEXT_WINDOW}</b> ta "
               f"xabar (Pro'da <b>{CONTEXT_WINDOW_PRO}</b> ta). ")
            + "Siz haqingizdagi muhim narsalarni esa doimiy yodda saqlayman."
        ),
        "example": "Bugun dollar kursi qancha va oxirgi bir oyda qanday o'zgargan?",
        "note": "🆕 Yangi suhbat: /new",
    },
    "doc": {
        "button": "Hujjat",
        "emoji": ("file", "📄"),
        "title": "HUJJAT TAHLILI",
        "body": (
            "PDF, Word, Excel, PowerPoint yoki matnli fayl yuboring — "
            "o'qib chiqaman, xulosa qilaman, savollaringizga javob beraman.\n\n"
            "Izohsiz yuborsangiz ko'rsatmangizni kutaman — faylni tashlab, "
            "keyingi xabarda nima qilishimni yozsangiz bo'ladi."
        ),
        "example": "Shu shartnomadagi asosiy majburiyatlarni jadval qilib ber",
        "note": lambda pro: (
            f"📎 Sizda hajm chegarasi — <b>{_MB_PRO} MB</b>" if pro else
            f"📎 Sizda hajm chegarasi — <b>{_MB_FREE} MB</b> "
            f"(Pro'da {_MB_PRO} MB)"),
    },
    "photo": {
        "button": "Rasm",
        "emoji": ("photo", "📸"),
        "title": "RASM TAHLILI",
        "body": lambda pro: (
            "Rasm yuboring — uni xuddi insondek ko'rib tushuntiraman.\n\n"
            "Chek, skrinshot, dori qutisi, uy vazifasi, xato haqidagi "
            "xabar, qo'lda yozilgan matn — hammasini o'qiy olaman.\n\n"
            "Rasm bilan birga savolingizni izoh qilib yozsangiz, aynan "
            "shunga javob beraman.\n\n"
            + ("🎨 <b>Rasm chizish va tahrirlash</b> ham sizda ochiq — "
               "«chizib ber» yoki rasm yuborib «fonini o'zgartir» "
               "desangiz bo'ladi."
               if pro else
               "🔒 <b>Rasm chizish va tahrirlash</b> — Pro tarifida. "
               "Hozircha faqat tahlil qila olaman.")
        ),
        "example": "Bu chekdagi eng qimmat uchta mahsulotni ayt",
        "note": "",
    },
    "voice": {
        "button": "Ovoz",
        "emoji": ("voice", "🎙"),
        "title": "OVOZLI XABAR",
        "body": (
            "Yozishga vaqt yo'qmi — gapiring. Ovozli xabaringizni "
            "tushunaman va <b>ovozda javob qaytaraman</b>.\n\n"
            "O'zbek, rus va ingliz tilini taniyman: qaysi tilda "
            "gapirsangiz, javob ham o'sha tilda va o'sha til ona "
            "tili bo'lgan ovozda keladi.\n\n"
            "Shaxsiy chatda <b>dumaloq video</b> va <b>audio fayl</b>dagi "
            "gapni ham tushunaman: matnga aylantiraman, qisqartiraman, "
            "tarjima qilaman."
        ),
        "example": "",
        "note": "🎧 Javob matn va ovoz — ikkalasi ham keladi",
    },
    "file": {
        "button": "Fayl yaratish",
        "emoji": ("build", "🛠"),
        "title": "FAYL YARATISH VA TAHRIRLASH",
        "body": (
            "Tayyor fayl yasab beraman — chatga biriktirilgan holda "
            "keladi, hech qayerdan yuklab olish shart emas:\n\n"
            "├ 📊 Taqdimot — <b>PPTX</b>\n"
            "├ 📄 Hujjat — <b>PDF</b>, <b>Word</b>\n"
            "├ 📈 Jadval va diagramma — <b>Excel</b>\n"
            "└ 🔄 Formatdan formatga o'girish\n\n"
            "Mavjud faylni ham tahrirlay olaman: Excel'ni yuboring va "
            "nimani o'zgartirishni ayting — <b>formatini buzmasdan</b> "
            "tuzatib qaytaraman."
        ),
        "example": "Toshkent haqida 7 slaydlik chiroyli prezentatsiya yasab ber",
        "note": lambda pro: (
            f"📅 Sizda kuniga <b>{_PRO['files']} ta</b> fayl" if pro else
            f"📅 Sizda kuniga <b>{_FREE['files']} ta</b> fayl "
            f"(Pro'da {_PRO['files']} ta)"),
    },
    # ⚠️ BU BO'LIM ENG KO'P YO'QOTILGAN IMKONIYAT EDI. Guest rejimi
    # to'liq ishlaydi, lekin ekranda umuman aytilmagani uchun odamlar
    # botni FAQAT shaxsiy chatdagi narsa deb bilishardi.
    "guruh": {
        "button": "Guruhda",
        "emoji": ("chat", "👥"),
        "title": "GURUH VA KANALLARDA",
        # ⚠️ Funksiya sifatida — `BOT_USERNAME` ni main.py getMe() dan
        # KEYIN yozadi, ya'ni import paytida u hali bo'sh. Va bu yerga
        # nom qo'lda yozilsa, bot qayta nomlanganda ekran jimgina
        # yolg'on manzil ko'rsatib turardi.
        "body": lambda pro: (
            "Meni guruhga qo'shish shart emas — istalgan chatda "
            f"<b>@{pro_module.BOT_USERNAME or 'vexonai'}</b> deb "
            "yozib, savolingizni qo'shsangiz kifoya. Javob o'sha yerda, "
            "hamma ko'radigan qilib chiqadi.\n\n"
            "Guruhda ham: internetdan qidiraman, rasm topaman, jadval "
            "va tugmalar chiqara olaman, ovozli xabaringizni tushunaman.\n\n"
            "Kim so'raganini ajrataman — xotira va limitlar shaxsiy "
            "chatdagi bilan <b>bitta</b>, ya'ni bu yerda gaplashib, "
            "u yerda davom ettirsangiz bo'ladi."
        ),
        "example": "",
        "note": "📁 Guruhda fayl yasay olmayman — u faqat shaxsiy chatda",
    },
    # ⚠️ BU HAM KO'RINMAS IMKONIYAT edi: lokatsiya yuborilmaguncha
    # `find_nearby` asbobi biriktirilmaydi, ya'ni odam buni so'rab ham
    # ko'rmasdi — so'rashni bilmasdi.
    "joy": {
        "button": "Joylashuv",
        "emoji": ("limits", "📍"),
        "title": "YAQIN ATROFNI TOPISH",
        "body": (
            "Lokatsiyangizni yuboring (📎 → Joylashuv) va nima "
            "kerakligini ayting — haqiqiy xaritadan topib beraman:\n\n"
            "├ ⛽️ zapravka, ⚕️ dorixona, 🏧 bankomat\n"
            "├ 🍽 kafe, 🛒 do'kon, 🏥 shifoxona\n"
            "└ va OpenStreetMap'da belgilangan boshqa hamma narsa\n\n"
            "Har biriga masofasini yozaman, eng yaqin uchtasiga esa "
            "<b>yo'nalish tugmasi</b> qo'yaman — bosasiz, navigator "
            "ochiladi.\n\n"
            "Suhbat ichida kerak bo'lsa <b>xarita</b> ham chizaman."
        ),
        "example": "",
        "note": "⏱ Lokatsiyani 30 daqiqa eslab turaman — keyin qaytadan kerak",
    },
    # Telegram Business (REJA.md 1-bosqich). Buyruqlar ro'yxati
    # handlers/biznes.py::BUYRUQ_HUQUQI bilan bir xil bo'lishi shart —
    # `tests/test_biznes.py` solishtiradi.
    "biznes": {
        "button": "Biznes",
        "emoji": ("build", "💼"),
        "title": "TELEGRAM BUSINESS",
        "body": lambda pro: (
            ("" if pro else "🔒 <b>Pro tarifida.</b>\n\n")
            + "Meni o'z profilingizga ulang: Sozlamalar → Telegram Biznes "
            f"→ Chatni avtomatlashtirish → @{pro_module.BOT_USERNAME or 'vexonai'}. Ulandimmi — /biznes "
            "o'zi ko'rsatadi. Istalgan shaxsiy chatingizda nuqta bilan "
            "yozing — buyruq o'chadi, natija o'rniga chiqadi:\n\n"
            "├ <code>.javob</code> nima demoqchisiz — chiroyli javob\n"
            "├ <code>.en</code> / <code>.ru</code> / <code>.uz</code> — "
            "tarjima qilib yuboraman\n"
            "├ <code>.to'g'rila</code> — imlo va uslubni tuzataman\n"
            "├ <code>.tarjima</code> [til] — oxirgi xabar tarjimasi (sizga)\n"
            "├ <code>.xulosa</code> — chat xulosasi (sizga)\n"
            "└ <code>.eslat</code> qachon nima — eslatma\n\n"
            "🤖 <b>«O'zi javob bersin» rejimi</b> (/biznes): mijozga o'zim javob beraman. "
            "Avval 30 soniya kutaman — shu orada o'zingiz yozsangiz, jim "
            "turaman va o'sha chatga 3 soat aralashmayman (ikkala vaqtni "
            "🧰 Sozlamalarda o'zgartirasiz). Faqat siz biladigan savolni "
            "variant tugmalari bilan sizga o'tkazaman; «Eslab qol» bossangiz, "
            "keyingi safar o'zim javob beraman.\n"
            "🤝 <b>«Javobni men tasdiqlayman» rejimi</b>: javob qoralamasini sizga yuboraman — "
            "«Yuborish», «O'zgartirib yuborish» yoki «Kerak emas».\n"
            "📝 <b>Biznes ma'lumotlari</b> — narx, manzil, ish vaqtini bir marta yozasiz, "
            "javoblar faqat shunga tayanadi. 🎨 <b>Yozish uslubim</b> — sizning "
            "yozish uslubingizni o'rganaman. Ovoz, rasm va hujjatni ham "
            "tushunaman.\n\n"
            "💬 «💼 Biznes» mavzusida oddiy gap bilan: «soat 8 da Xusanga "
            "salom deb yoz» — sizning nomingizdan yozaman (Telegram faqat "
            "oxirgi 24 soatda sizga yozgan odamga ruxsat beradi). Yozganimni "
            "«o'chir» yoki «tuzat» desangiz bo'ladi. «Xusan nima dedi?», «bugun "
            "kim yozdi?», «narxni 50 mingga o'zgartir», «Xusan chatida avtomatni "
            "o'chir» — ham shu yerda.\n"
            "📇 /mijozlar — kartoteka (ism, telefon, nima so'radi), CSV "
            "eksport bilan.\n"
            "🖼 /biznes → Bio, Ism, Rasm, Story — so'z bilan ayting, "
            "tayyorlab ko'rsataman, siz tasdiqlaganingizdan keyingina "
            "qo'yaman.\n\n"
            "«O'zi javob bersin» rejimidan boshqa rejimlarda suhbatdoshingizga o'zim "
            "yozmayman — faqat siz buyruq berganda yoki «Yuborish»ni "
            "bosganingizda."
        ),
        "example": "",
        "note": lambda pro: ("💎 Kerak: bot Pro tarifi («O'zi javob bersin» — kuniga "
                             f"{daily_limit('pro', 'biznes')} ta javob)"),
    },
    "pro": {
        "button": "Pro",
        "emoji": ("pro", "💎"),
        "title": "PRO IMKONIYATLARI",
        "body": lambda pro: (
            ("✅ <b>Bularning hammasi sizda ochiq.</b>\n\n" if pro else
             "🔒 <b>Sizda hozir yopiq</b> — tarifingiz Bepul.\n\n")
            + f"├ 🖼 <b>Rasm chizish</b> — kuniga {_PRO['images']} ta\n"
            "├ 🎨 <b>Rasm tahrirlash</b> — yuborgan suratingizni "
            "o'zgartirish\n"
            "├ 🔎 <b>Chuqur tadqiqot</b> — 10+ manba, tayyor PDF hisobot "
            "(/research)\n"
            "├ ⏰ <b>Takroriy eslatmalar</b> — «har kuni soat 9 da eslat» "
            "(bir martalik eslatma bepulda ham bor)\n"
            "├ 🔁 <b>Vazifalar</b> — «har kuni 9 da dollar kursini yubor»: "
            "vaqti kelganda o'zim qidirib, natijani yuboraman\n"
            "├ 📰 <b>Kunlik daydjest</b> — tanlagan mavzularingiz bo'yicha "
            "(/kunlik)\n"
            "├ 💼 <b>Telegram Business</b> — shaxsiy chatlaringizda "
            "<code>.javob</code>, <code>.en</code>, <code>.xulosa</code>\n"
            f"├ 🧠 <b>Uzunroq xotira</b> ({CONTEXT_WINDOW_PRO} xabar) va "
            "chuqurroq fikrlash\n"
            "├ 🎙 <b>Tabiiyroq ovoz</b> — rus va ingliz tilidagi ovozli javoblarda\n"
            f"└ 📄 Kuniga {_PRO['files']} ta fayl, {_MB_PRO} MB gacha hujjat"
        ),
        "example": "",
        "note": lambda pro: ("💎 Tarif holati: /profile" if pro else
                             "💎 Tariflar va narxlar: /pro"),
    },
    # ⚠️ BU BO'LIM ATAYLAB BOR. G'alati tuyulishi mumkin, lekin ishonchni
    # eng kuchli oshiradigan qism aynan shu: chegarasini o'zi aytadigan
    # botning qolgan gapiga ishonsa bo'ladi. YouTube xulosasi olib
    # tashlangandan keyin bu ayniqsa muhim — odamlar hali ham havola
    # tashlab ko'radi va sababini bilmasa botni ayblaydi.
    "limits": {
        "button": "Chegaralarim",
        "emoji": ("limits", "🚫"),
        "title": "NIMALARNI QILA OLMAYMAN",
        "body": (
            "Halol aytganim ma'qul — vaqtingizni behuda sarflamang:\n\n"
            "• <b>Video ko'ra olmayman</b> — uning mazmunini tahlil "
            "qila olmayman (dumaloq videoda faqat gapni eshitaman, "
            "GIF va stikerni esa tushunaman)\n"
            "• <b>YouTube videolarini o'qiy olmayman</b> — havola "
            "tashlasangiz ham foydasi yo'q\n"
            "• <b>Musiqani</b> tanimayman — audio fayldagi gapni esa "
            "tushunaman (5 daqiqagacha)\n"
            "• <b>Internetdan fayl yuklab</b> bera olmayman\n"
            "• Sizning nomingizdan o'zim yozmayman — faqat Telegram "
            "Business'da siz buyruq berganingizda\n"
            "• Javobni o'zim tanlab ovozda yubora olmayman — ovozli xabar "
            "yuboring yoki javob tagidagi 🔊 ni bosing\n\n"
            "Qolgan hamma narsani — bemalol so'rang."
        ),
        "example": "",
        "note": "",
    },
}

# Asosiy ekranda tugmalar shu tartibda, ikkitadan qatorga.
_ROWS = (("chat", "doc"), ("photo", "voice"), ("file", "guruh"),
         ("joy", "biznes"), ("pro", "limits"))

# Pro'da ochiladigan, bepulda YO'Q imkoniyatlar soni — bosh ekrandagi
# bitta qator uchun. Qo'lda emas, `pro` bo'limidagi qulflangan
# imkoniyatlar ro'yxatidan olinadi, aks holda ro'yxat o'zgarganda bu
# raqam jimgina yolg'on aytib turardi.
_PRO_QULF = ("rasm chizish", "rasm tahrirlash", "chuqur tadqiqot",
             "takroriy eslatmalar", "kunlik daydjest", "telegram business")


def _menu_text(is_pro: bool) -> str:
    """Bosh ekran. Tarif qatori ATAYLAB birinchi ekranda.

    Ilgari ekran tarifni umuman aytmasdi, ya'ni bepul odam ro'yxatni
    o'qib "hammasi menda bor" deb o'ylardi va ishlamagan narsani
    so'rardi. Eng ko'p shikoyat shundan chiqqan.
    """
    tarif = ("💎 Tarifingiz: <b>Pro</b> — hamma imkoniyat ochiq."
             if is_pro else
             f"Tarifingiz: <b>Bepul</b> · Pro'da yana {len(_PRO_QULF)} ta "
             "imkoniyat ochiladi → /pro")
    return (
        "🎯 <b>MEN NIMA QILA OLAMAN</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        f"{tarif}\n\n"
        "<blockquote>Har bir bo'limda tayyor misol bor — bosib nusxalang va "
        "menga yuboring. Eng tez yo'l shu.</blockquote>\n\n"
        "Qaysi biri qiziq?"
    )


def _menu_keyboard() -> InlineKeyboardMarkup:
    rows = []
    for row in _ROWS:
        rows.append([
            # icon= premium (animatsion) emoji tugmaning O'ZIGA qo'yadi.
            # Manba bitta — SECTIONS[key]["emoji"], ya'ni bo'lim sarlavhasi
            # bilan tugma har doim bir xil emojini ko'rsatadi.
            pro_module.btn(SECTIONS[key]["button"], f"cap:{key}",
                           style=BTN_PRIMARY if key != "pro" else BTN_SUCCESS,
                           icon=SECTIONS[key]["emoji"][0])
            for key in row
        ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _section_keyboard(key: str) -> InlineKeyboardMarkup:
    rows = [[pro_module.btn("⬅️ Orqaga", "cap:menu")]]  # ikonkasiz — bu navigatsiya
    # Pro bo'limidan to'g'ridan-to'g'ri sotib olish ekraniga — konversiya
    # uchun eng qulay payt aynan shu yerda.
    if key == "pro":
        rows.insert(0, [pro_module.btn("Pro tarifga o'tish", "pro:open",
                                       style=BTN_SUCCESS, icon="pro")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _matn(qiymat, is_pro: bool) -> str:
    """`body`/`note` matn ham, funksiya ham bo'lishi mumkin."""
    return qiymat(is_pro) if callable(qiymat) else qiymat


def _section_text(key: str, is_pro: bool) -> str:
    s = SECTIONS[key]
    emoji = pro_module.pe(*s["emoji"])
    parts = [f"{emoji} <b>{s['title']}</b>\n━━━━━━━━━━━━━━━━━━━━\n",
             _matn(s["body"], is_pro)]
    if s["example"]:
        parts.append(
            "\n<b>Sinab ko'ring</b> — bosib nusxalang:\n"
            f"<code>{s['example']}</code>"
        )
    izoh = _matn(s["note"], is_pro)
    if izoh:
        parts.append(f"\n{izoh}")
    return "\n".join(parts)


# ── Model uchun: bot nima qila oladi ────────────────────────────────
# ⚠️ NEGA MANBA SHU DICT. Model imkoniyatlar ro'yxatini O'ZI tuzsa,
# u faqat o'sha so'rovga biriktirilgan ASBOBLARNI ko'radi
# (`services/ai.py::_capability_manifest`) — ya'ni /research, /kunlik,
# guruh rejimi, mavzular va tarif haqida bilmaydi. Natijada javob har
# qanday chatbotda bor narsalar ro'yxatiga aylanardi.
#
# Ikkinchi nusxa yozish esa bu loyihada besh marta zarar keltirgan
# (ADMIN.md, "Five label maps"): ro'yxat ikki joyda bo'lsa, biri
# ALBATTA eskiradi. Shuning uchun ekran ham, model ham AYNAN shu
# `SECTIONS` dan o'qiydi.
_TEG_RE = re.compile(r"<[^>]+>")

# ── Faqat model uchun: har bo'limning ichki tafsiloti ───────────────
# ⚠️ NEGA ALOHIDA. /help ekrani qisqa bo'lishi kerak (telefonda o'qiladi),
# model esa «bu tugma nima qiladi?» degan savolga javob berishi kerak.
# Tafsilot FAQAT `open_capabilities(bolim=…)` shu bo'limni so'raganda
# qaytadi — `hammasi` da qo'shilmaydi, ya'ni umumiy savol narxi o'zgarmaydi,
# bitta bo'lim haqidagi savol esa butun ro'yxatdan arzonroq.
# Kalitlar SECTIONS bilan bir xil (test tekshiradi). Tugma nomlari koddagi
# bilan AYNAN bir xil yozilsin — odam ekranda shuni qidiradi.
_BATAFSIL: dict = {
    "chat": (
        "Buyruqlar: /new — YANGI suhbat: shaxsiy chatda yangi mavzu ochadi, "
        "eski suhbat o'chmaydi va yon panelda qoladi (foydalanuvchi o'zi mavzu "
        "ocha olmaydi — yangi suhbat faqat /new yoki «🆕 Yangi suhbat» tugmasi "
        "bilan); mavzu rejimi yo'q joyda — shu suhbat xotirasini tozalaydi. "
        "Doimiy xotiraga tegmaydi; /profile — tarif, muddat va "
        "bugungi limitlar; /pro — tariflar va narxlar; /promo — promokod "
        "kiritish; /gift — do'stga Pro sovg'a qilish; /help — imkoniyatlar "
        "ekrani.\n"
        "Doimiy xotira (hamma tarifda): «buni eslab qol», «buni unut», «men "
        "haqimda nimani bilasan» — ism, kasb kabi faktlarni saqlayman yoki "
        "o'chiraman.\n"
        "Javob yozilayotganda yangi xabar yuborsangiz — navbatga olaman, "
        "javob tugagach ko'rib chiqaman. Xato bo'lsa «↻ Qayta so'rash» "
        "tugmasi chiqadi.\n"
        "Juda uzun suhbatning eski qismini qisqa xulosa qilib saqlayman — "
        "butunlay unutmayman."
    ),
    "doc": (
        "Fayl ichidagi savolga javob, xulosa, tarjima, jadvalga solish — "
        "shunchaki so'rang. Faylni tahrirlab yoki boshqa formatga o'girib "
        "qaytarish — «Fayl yaratish» bo'limi."
    ),
    "photo": lambda pro: (
        "Albom (5 tagacha rasm) bitta so'rov bo'ladi — «solishtir» desa "
        "bo'ladi. Rasmdagi narsa haqida kerak bo'lsa internetdan ham "
        "qidiraman (masalan narxini).\n"
        "Internetdan rasm topib ko'rsatish — hamma tarifda: «X ning rasmini "
        "ko'rsat», 10 tagacha.\n"
        f"Pro: «chizib ber» — yangi rasm; rasm yuborib «fonini o'zgartir» — "
        f"tahrir. Ikkalasi bitta limitda: kuniga {_PRO['images']} ta."
    ),
    "voice": (
        # ⚠️ Pro ovozi faqat rus/inglizcha javobda boshqacha: o'zbekcha ovoz
        # hammada bir xil (`ai.text_to_speech_smart`). «Pro'da tabiiyroq ovoz»
        # deb umumiy yozilsa, o'zbekcha so'ragan Pro egasi va'da qilingan
        # farqni eshitmaydi.
        "O'zbekcha ovoz hamma tarifda bir xil; rus va ingliz tilidagi javobda "
        "Pro'da tabiiyroq ovoz. Ovozli javob "
        "ovozli xabarga o'zi keladi; matnli javobni eshitish uchun shaxsiy "
        "chatda uzunroq javob tagidagi 🔊 bosiladi (bepul, ball ketmaydi; "
        "kod, uzun jadval va manbalar o'qilmaydi). Ovozli javob qisqa — taxminan 1 daqiqa; uzun javobning "
        "qolgani matnda keladi. Guruhda ham ovozli xabarni tushunaman. "
        "Dumaloq video va audio fayl (5 daqiqa, 20 MB gacha) shaxsiy chatda: "
        "faqat gap o'qiladi, tasvir va musiqa emas; ball ovozli xabarnikidek. "
        "Audio fayl va uzatilgan ovozga javob matnda keladi."
    ),
    "file": (
        "Shunchaki so'rang: «… haqida 10 slaydlik taqdimot», «shu jadvalni "
        "Excel qil», «PDF ga o'gir». Taqdimot va hujjatga internetdan mos "
        "rasmlar qo'shaman. Tayyorlash 1–2 daqiqa oladi. Faqat shaxsiy "
        "chatda. Fayl chiqmasa limit qaytariladi. 30 qatordan uzun kod "
        "alohida fayl bo'lib keladi."
    ),
    "guruh": (
        "Guruhda yo'q: fayl yasash, rasm chizish va tahrirlash, eslatma — "
        "bular shaxsiy chatda. Javob @bot deb yozilgan xabar o'rnida "
        "chiqadi. Birinchi marta ishlatishdan oldin botni bir marta ochib "
        "/start bosish kerak — aks holda guruhda shu haqda eslatma chiqadi."
    ),
    "joy": (
        "Lokatsiyani 30 daqiqa eslayman — keyin qaytadan yuborish kerak. "
        "Lokatsiyasiz «eng yaqin» joyni topa olmayman. «Yo'nalish» tugmasi "
        "Yandex xaritada yo'l ochadi. Ma'lumot OpenStreetMap'dan — ba'zi joy "
        "u yerda belgilanmagan bo'lishi mumkin; manba javob bermasa, buni "
        "ochiq aytaman."
    ),
    "biznes": (
        "ULANISH: 1) Telegram: Sozlamalar → Telegram Biznes → Chatni "
        "avtomatlashtirish (inglizchada Settings → Telegram Business → Chat "
        "Automation; ruschada Настройки → Telegram для бизнеса → "
        "Автоматизация чатов). 2) @vexonai ni kiriting. 3) Huquqlar: "
        "«Xabarlarni o'qish» va «Xabarlarga javob berish» — asosiylari; "
        "«Tarjimayi holni tahrirlash», «Ismni tahrirlash», «Profil rasmini "
        "tahrirlash», «Hikoyalarni boshqarish» — faqat profilni o'zgartirish "
        "uchun. 4) Qaysi chatlarda ishlashimni Telegram'ning o'sha sahifasida "
        "tanlaysiz. 5) Botga /biznes yozing. Telegram Premium KERAK EMAS. "
        "Bepul tarifda ulansa bo'ladi, lekin hech qaysi buyruq va rejim "
        "ishlamaydi — /biznes Pro'ni taklif qiladi.\n"
        "/biznes EKRANI — faqat holat (bugungi javoblar, qoralamalarning necha foizi "
        "tahrirsiz ketgani, uslub nechta xabardan o'rganilgani) va ikki tugma: "
        "📝 Biznes ma'lumotlari, 🧰 Sozlamalar. SOZLAMALAR ichida, eng yuqorida: "
        "«⚙️ Ishlash usulini tanlash» — 4 usul: ⌨️ Faqat buyruq bilan — "
        "faqat nuqtali buyruqlar; ✍️ Javobni men tasdiqlayman — mijoz yozsa javob "
        "qoralamasini sizga yuboraman, «Yuborish»ni o'zingiz bosasiz; "
        "👀 Faqat eslab qolsin — faqat yozishmani eslab qolaman (.xulosa uchun), hech "
        "kimga yozmayman; 🤖 O'zi javob bersin — mijozga o'zim javob beraman. "
        "📝 Biznes ma'lumotlari — narx, manzil, ish vaqti, qoidalar; yozilmasa narx va "
        "mahsulot haqida umuman gapirmayman. 🎨 Yozish uslubim — mijozlarga o'zingiz "
        "yozgan xabarlar va qoralamaga tuzatishlaringizdan o'rganaman "
        "(10 ta xabardan keyin o'zi yoziladi); «✍️ Qanday yozishini aytish» — "
        "eng ustun qoida, «❌ O'rganganini o'chirish»; o'rganishni qo'lda boshlash "
        "kerak emas.\n"
        "Keyingi beshtasi faqat «O'zi javob bersin» usulida: ⏰ Javob "
        "beradigan soatlar — kun bo'yi, 20:00–09:00, 18:00–09:00 yoki o'zingiz yozasiz "
        "(Toshkent vaqti), qolgan vaqtda jim turaman; 💬 Javob bermaydigan chatlar — "
        "muayyan chatda avtomatni o'chirish/yoqish; 🤖 «avtojavob» yozuvi — javob "
        "ostidagi kichik «avtojavob» belgisi bor/yo'q; ⏳ Kutish vaqti — javobdan "
        "oldin kutish (0, 15, 30 soniya, 1, 2, 5, 10 daqiqa), 💤 Men yozganda jim — siz "
        "o'zingiz yozgan chatda jim turish (yo'q yoki 1–24 soat); bu ikkisi bosgan sari "
        "keyingi qiymatga o'tadi. ✏️ Bio, 👤 Ism, 🖼 Profil rasmi, 🎬 Story joylash — "
        "xohishingizni so'z bilan yozasiz (rasm/story uchun rasm yuborsangiz "
        "ham bo'ladi), tayyorlab ko'rsataman, «✅ Ha, tasdiqlayman» "
        "bosgandagina qo'yaman.\n"
        "TOPSHIRIQ («💼 Biznes» mavzusida, tugmasiz): «soat 8 da Xusanga salom "
        "deb yoz», «Anvarga ayt ertaga kelsin», «hozir yoz», «rejalashtirilganlarni "
        "ko'rsat / bekor qil». Bir nechta Xusan bo'lsa havolasi bilan so'rayman; "
        "matn aytilmasa «nima deb yozay?» deyman; mazmun aytilsa o'zim yozib, "
        "«shunday yuboraymi?» deyman. Telegram faqat oxirgi 24 soatda sizga "
        "yozgan odamga yozishga ruxsat beradi — bo'lmasa matnni va bir bosishda "
        "yuborish havolasini sizga qaytaraman. Yuborishdan oldin «shu odammi?» "
        "deb so'rayman. Yuborganimni: «kimlarga nima yozding?», «Xusanga "
        "yozganingni o'chir», «Anvarga yozganingni … deb tuzat» (oxirgi 7 kun; "
        "o'chirish uchun Telegram'da «Yuborilgan xabarlarni o'chirish» huquqi "
        "yoqilgan bo'lsin). Faqat o'zim yuborganlarga tegaman, siznikiga emas. "
        "Mavzuda yana: «Xusan nima dedi?» / «qisqacha ayt» (yozishmani o'qiyman), "
        "«bugun kim yozdi, kim javob kutyapti?», qoralama yoki «javob kutmoqda» "
        "xabariga REPLY qilib «unga javob ber», «narxni 50 mingga o'zgartir» / "
        "«Biznes ma'lumotlariga yetkazib berish bepul deb qo'sh», «Xusan chatida avtomatni "
        "o'chir», «2 soat jim tur», «rejimni avtomatga o'tkaz», «ish vaqti "
        "20:00–09:00». Yuborish, biznes ma'lumotlari va sozlama — doim bitta «ha» bilan "
        "tasdiqlanadi.\n"
        "AVTOMAT bilmagan savolni sizga o'tkazadi: variant tugmalari, "
        "«✏️ O'zim yozaman», «✖️ Kerak emas», ostida «💬 Chatga o'tish» va "
        "«🔕 Bu mijozga javob bermasin». Tanlagan javobingizni «Eslab "
        "qol» bilan biznes ma'lumotlariga qo'shsangiz, keyingi safar o'zim javob beraman."
    ),
    "pro": lambda pro: (
        "/kunlik: soat tugmalari (00–23), kuniga 4 tagacha soat; keyin bot "
        "mavzularni so'raydi — o'sha so'rovga javob qilib yozasiz. Mavzu "
        "yozilmaguncha daydjest KELMAYDI. Tugmalar: «✏️ Mavzularni "
        "o'zgartirish», «🧹 Tozalash», «🔕 Daydjestni to'xtatish». Daydjest "
        "/kunlik yozilgan mavzu (topic)ga keladi. Bepulda soatlar ko'rinadi, "
        "lekin bosilmaydi.\n"
        f"/research savol — 10+ manbadan chuqur qidiruv, taqqoslash va PDF "
        f"hisobot; kuniga {_PRO['research']} ta, bir necha daqiqa oladi.\n"
        "Eslatmalar: «ertaga 9 da qo'ng'iroq qilishni eslat» — bir martalik, "
        "bepulda ham bor; «har kuni / har dushanba …» — takroriy, Pro; «har "
        "kuni 9 da dollar kursini yubor» — vazifa: vaqti kelganda o'zim "
        "qidirib natijani yuboraman, Pro. «Eslatmalarimni ko'rsat», «falon "
        "eslatmani bekor qil» ham ishlaydi. "
        + ("Shaxsiy chatda eslatma qo'yilgach, qancha vaqt qolganini "
           "ko'rsatadigan karta chiqadi. " if _vidjet() else "")
        + "Eslatma qaysi mavzuda "
        "o'rnatilgan bo'lsa, o'shanga keladi.\n"
        "Pro olish: /pro — Telegram Stars bilan yoki «💳 Karta orqali» so'mda "
        "(kartaga o'tkazib, chekni yuborasiz; admin 24 soat ichida tasdiqlaydi, "
        "faqat o'zingizga), sovg'a: /gift, promokod: /promo, muddat: /profile."
    ),
}
assert set(_BATAFSIL) <= set(SECTIONS)

# `open_capabilities(bolim=…)` qiymatlari — `services/ai.py` dagi enum bilan
# bir xil bo'lishi shart (test_capabilities.py solishtiradi).
BOLIMLAR = (*SECTIONS, "hammasi")


def _bolim_matni(kalit: str, is_pro: bool, batafsil: bool) -> list:
    s = SECTIONS[kalit]
    qism = [f"## {s['title']}", _TEG_RE.sub("", _matn(s["body"], is_pro)).strip()]
    izoh = _TEG_RE.sub("", _matn(s["note"], is_pro))
    if izoh:
        qism.append(izoh.strip())
    if s["example"]:
        qism.append(f"Misol so'rov: {s['example']}")
    if batafsil and kalit in _BATAFSIL:
        qism.append("Batafsil: " + _matn(_BATAFSIL[kalit], is_pro))
    qism.append("")
    return qism


def model_uchun(is_pro: bool, bolim: str = "hammasi") -> str:
    """Modelga beriladigan imkoniyatlar matni.

    `bolim="hammasi"` — barcha bo'limlarning qisqa matni (ekrandagidek).
    Bitta bo'lim — o'sha bo'lim + `_BATAFSIL` (tugmalar, qadamlar).
    HTML teglari olib tashlanadi: model uchun ular ma'nosiz, lekin
    tokenni yeydi va javobga sirqib chiqishi mumkin.
    """
    qismlar = [
        "[BOT IMKONIYATLARI — ANIQ MA'LUMOT]",
        "Tarif: " + ("Pro — hamma narsa ochiq."
                     if is_pro else
                     "Bepul. Quyida «Pro» deb belgilangan imkoniyatlar bu "
                     "odamda HOZIR ISHLAMAYDI — ularni ochiq deb aytmang, "
                     "lekin /pro da ochilishini va Pro'da qanday "
                     "ishlashini ayting."),
        "",
    ]
    if bolim in SECTIONS:
        qismlar += _bolim_matni(bolim, is_pro, batafsil=True)
    else:
        for kalit in SECTIONS:
            qismlar += _bolim_matni(kalit, is_pro, batafsil=False)
    qismlar.append(
        "QANDAY JAVOB BERASIZ: odam nimani so'ragan bo'lsa O'SHANI "
        "tushuntiring — bitta imkoniyat yoki tugma haqida so'rasa, faqat "
        "o'sha haqida, qanday ishlashini va qanday boshlashini aniq ayting. "
        "Hammasini so'rasa — guruhlab, qisqa qilib sanang. Bu matnni "
        "so'zma-so'z ko'chirmang, o'z so'zlaringiz bilan yozing. "
        "Bu yerda YO'Q narsani qo'shmang va o'ylab topmang."
    )
    return "\n".join(qismlar)


def menu_button():
    """/start ostiga qo'yiladigan tugma (handlers/messages.py ishlatadi)."""
    return pro_module.btn("Nima qila olaman?", "cap:menu",
                          style=BTN_PRIMARY, icon="capabilities")


async def _tarif(user_id: int) -> bool:
    """Ekran uchun tarif. Baza javob bermasa — bepul deb ko'rsatamiz.

    ⚠️ Xato bo'lganda FALSE ATAYLAB: "Pro'da ochiladi" deb ko'rsatish eng
    yomoni "sizda ochiq" deb aldab qo'yishdan afzal. Va bu ekran hech
    qanday darvoza emas — haqiqiy tekshiruv baribir har bir imkoniyatning
    o'z joyida qoladi.
    """
    try:
        from db import database
        return await database.pro_tarifmi(user_id)
    except Exception as exc:
        logger.debug(f"[Imkoniyatlar] tarif o'qilmadi: {exc}")
        return False


async def _show(target: Message, text: str, kb: InlineKeyboardMarkup,
                *, edit: bool) -> None:
    """Ekranni ko'rsatadi: iloji bo'lsa joyida tahrirlab, aks holda yangi
    xabar bilan. Tahrirlash chatni xabarlarga to'ldirmaydi, lekin u
    yiqilsa (eski xabar, o'chirilgan xabar) ekran YO'QOLMASLIGI kerak —
    shuning uchun zaxira sifatida send_rich() ishlatiladi, u o'z navbatida
    bezaklarni bosqichma-bosqich tashlab bo'lsa ham yetkazadi."""
    if edit:
        try:
            await target.edit_text(text, parse_mode="HTML", reply_markup=kb)
            return
        except Exception as exc:
            logger.debug(f"[Imkoniyatlar] tahrirlash yiqildi: {exc}")
    await pro_module.send_rich(target, text, kb)


async def handle_help(message: Message) -> None:
    """/help — imkoniyatlar ekrani.

    Bu yerga `/help` dan tashqari TABIIY SAVOL ham keladi («nima qila
    olasan?»). Sabab handlers/messages.py da yozilgan: ilgari bunday
    savol modelga ketardi, model esa faqat biriktirilgan ASBOBLARNI
    ko'rgani uchun /research, /kunlik, guruh rejimi va mavzular haqida
    umuman bilmasdi — bo'shliqni "har qanday chatbot" ro'yxati bilan
    to'ldirardi.
    """
    await _show(message, _menu_text(await _tarif(message.from_user.id)),
                _menu_keyboard(), edit=False)


async def handle_capabilities_callback(query: CallbackQuery) -> None:
    """cap:menu va cap:<bo'lim> tugmalari."""
    await query.answer()
    key = (query.data or "").split(":", 1)[1] if ":" in (query.data or "") else ""
    # ⚠️ Tarif tugmani BOSGAN odamniki, xabar egasiniki emas: guruhda
    # ekran boshqa odamga ham ko'rinadi va `query.message.from_user`
    # BOTNING o'zi bo'lardi.
    is_pro = await _tarif(query.from_user.id)

    if key == "menu" or key not in SECTIONS:
        # ⚠️ Noma'lum kalit menyuga tushadi, xato xabariga EMAS: callback
        # eski xabardan ham kelishi mumkin (bot yangilangan, tugma esa
        # chatda qolgan) va bunda foydalanuvchi aybdor emas.
        await _show(query.message, _menu_text(is_pro), _menu_keyboard(), edit=True)
        return

    await _show(query.message, _section_text(key, is_pro),
                _section_keyboard(key), edit=True)


# ═══════════════════════════════════════════════════════════════════
#  QO'LLAB-QUVVATLANMAGAN KONTENT — JIMLIK O'RNIGA
# ═══════════════════════════════════════════════════════════════════
# Ilgari bu turdagi xabarlar uchun HECH QANDAY handler yo'q edi: odam
# video yuboradi, bot mutlaqo jim qoladi. Foydalanuvchi uchun bu "bot
# o'ldi" degani. Endi nosozlikka o'xshagan lahza kashfiyot lahzasiga
# aylanadi — nima qila olmasligimni aytib, nima qila olishimni ko'rsatamiz.
_UNSUPPORTED_HINTS = {
    "video": "Videoni ko'ra olmayman",
    "sticker": "Stikerni tushunmadim",
    "contact": "Kontakt bilan ishlay olmayman",
    "poll": "So'rovnoma bilan ishlay olmayman",
}

_UNSUPPORTED_EXTRA = {
    "video": "Videodagi gap kerak bo'lsa — uni <b>audio</b> qilib yuboring, "
             "tasvir kerak bo'lsa — kadrni <b>rasm</b> qilib tashlang.",
    "sticker": "Nimani nazarda tutganingizni yozib yuboring 🙂",
}


# Stikerga so'z emas, kayfiyatiga mos reaksiya (egasi, 2026-12-24): «Stikerni
# tushunmadim» jonli suhbatni uzardi. Bot faqat Telegram ruxsat bergan
# emojilarni qo'ya oladi; ulardan haqorat ma'nolilari (🖕 💩 🤮 🤬 👎) ataylab yo'q.
_REAKSIYA_OZI = frozenset(
    "❤ 👍 🔥 🥰 👏 😁 🤔 🤯 😱 😢 🎉 🤩 🙏 👌 🕊 🥱 🥴 😍 🐳 🌚 💯 🤣 ⚡ 🏆 💔 🤨 😐 🍓 😴 😭 "
    "🤓 👻 👀 🎃 🙈 😇 😨 🤝 🤗 🫡 🎅 🎄 ☃ 💅 🤪 🗿 🆒 💘 🙉 🦄 😘 🙊 😎 👾".split())
_STIKER_KAYFIYAT = {
    "🤣": "😂😹😆😝😜😛", "😁": "😀😃😄😊☺🙂😺😸😅", "🥰": "🤍💙💚💛🧡💜🖤💕💞💖💗💝😻🫶💓",
    "😘": "😗😙😚😽💋", "🤗": "👋🙋🫂", "😢": "😞😔😿🥺😥😓☹🙁😟😩😫😣😖", "🫡": "✅✔",
    "🤨": "🙄😒😏😤😠😡🤬👿😾", "😨": "😰😧😦😮😲😳🙀", "👏": "🙌💪👊", "🎉": "🥳🎂🎊🎁🍾🎈",
    "🥴": "🤒🤕🤢🤮🤧😷😵", "😴": "💤😪🌙", "❤": "🌹🌷💐🌸",
}
_STIKER_XARITA = {e: r for r, qator in _STIKER_KAYFIYAT.items() for e in qator}


def stiker_reaksiyasi(emoji: str | None) -> str:
    """Stiker emojisi → bot qo'ya oladigan reaksiya. Notanishi — 👍."""
    e = re.sub("[\ufe0f\U0001f3fb-\U0001f3ff]", "", emoji or "")
    return e if e in _REAKSIYA_OZI else _STIKER_XARITA.get(e, "👍")


_VAZIFALAR: set = set()


async def _stiker_tarixga(message: Message) -> None:
    """Stiker nima ekani tarixga — keyingi «bu nima edi?» javobsiz qolmasin. Fonda."""
    try:
        from handlers.messages import _thread_key  # ⚠️ tsiklik import
        await safe_update_history(
            message.chat.id, await stiker.stiker_matni(message.sticker, message.from_user.id),
            role="user", thread_id=_thread_key(message))
    except Exception as e:
        logger.debug(f"[Stiker] tarixga yozilmadi: {e}")


def _content_kind(message: Message) -> str:
    for kind in _UNSUPPORTED_HINTS:
        if getattr(message, kind, None) is not None:
            return kind
    return ""


async def handle_unsupported(message: Message) -> None:
    """Qo'llab-quvvatlanmagan tur — qisqa, iliq javob + imkoniyatlar tugmasi.
    Stiker — faqat reaksiya; qo'yib bo'lmasa (guruhda o'chirilgan) eski javob."""
    kind = _content_kind(message)
    if kind == "sticker":
        try:
            await message.react([ReactionTypeEmoji(emoji=stiker_reaksiyasi(message.sticker.emoji))])
            t = asyncio.create_task(_stiker_tarixga(message))
            _VAZIFALAR.add(t)
            t.add_done_callback(_VAZIFALAR.discard)
            return
        except Exception as e:
            logger.debug(f"[Stiker] reaksiya qo'yilmadi: {e}")
    hint = _UNSUPPORTED_HINTS.get(kind, "Bu turdagi xabarni tushunmadim")
    extra = _UNSUPPORTED_EXTRA.get(kind, "")

    text = f"🤔 <b>{hint}.</b>\n\n"
    if extra:
        text += f"{extra}\n\n"
    text += ("Lekin men matn, rasm, hujjat va ovoz bilan ishlayman — "
             "hamda tayyor fayl yasab beraman.")

    kb = InlineKeyboardMarkup(inline_keyboard=[[menu_button()]])
    await pro_module.send_rich(message, text, kb)
