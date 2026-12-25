"""Savol tili — status matni («Думаю», «Thinking») qaysi tilda chiqishi uchun.

NEGA `ai.detect_speech_lang` EMAS: u javobning UZUN matniga mo'ljallangan (ovoz
tanlash) va doim bitta tilni aytadi. Qisqa savolda adashadi (o'lchangan,
2026-12-25): «hello», «How do I center a div?» → uz, «Салом, яхшимисиз» → ru.
Bu yerda uchinchi javob ham bor: `None` — «bilmadim», shunda odamning oldingi
savoli tili olinadi. Model chaqirilmaydi: status birinchi soniyada kerak.
"""
import re
from contextvars import ContextVar

# Joriy so'rov tili. ContextVar — status kadri 5 ta joyda chiziladi va hammasi
# shu so'rovning vazifasida (create_task kontekstni nusxalaydi): parametr
# qo'shilsa, testlardagi soxta funksiyalar imzosi jimgina eskirardi.
HOLAT_TILI: ContextVar[str] = ContextVar("holat_tili", default="uz")

# user_id → "ru" / "en" (o'zbekcha — yozilmaydi, sukut shu).
# ponytail: RAM — deploydan keyin izohsiz rasm bir marta o'zbekcha status
# oladi, xolos. Bezak uchun bazaga ustun ochilmaydi.
_oxirgi: dict[int, str] = {}

_KESILADI = re.compile(r"```.*?```|`[^`\n]*`|https?://\S+|www\.\S+|[@/#]\w+", re.S)
_IQTIBOS = re.compile(r"«[^»]*»|“[^”]*”|\"[^\"]*\"")
_SOZ = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)*")
_KIRILL = re.compile(r"[\u0400-\u04FF]")
# Rus alifbosida yo'q harflar: o'zbek (ўғқҳ), qozoq, tojik, ukrain. Qolgan
# tillarga ham status o'zbekcha.
_RUS_EMAS = re.compile(r"[ўғқҳәөүұіңһӣӯҷїєґ]")

_EN = set("""
the and is are was were be been to of in for with that this these those it its
you your my me we our they them he she his her i i'm i'd i've it's what's that's don't
doesn't can't isn't won't let's what why how when where who which whose can could would
should will do does did have has had not but if from at by about into than then
there here any some please hi hello hey thanks thank bye good morning evening
write make create explain translate show tell give find help fix summarize draw
want need know mean much many best movie movies today tomorrow price weather between without using
""".split())
_UZ = set("""
salom assalom assalomu alaykum rahmat raxmat iltimos xayr ha yoq yo'q mayli
va bu shu men sen siz biz ular uchun bilan ham emas yoki lekin kerak mumkin
nima nega nimaga qanday qancha qachon qayerda qayer kimga necha nechta qaysi
qil qilib qilish qiling ber bering berib yoz yozib yozing ayt ayting toping
tushuntir tarjima bor edi ekan deb kabi har eng agar juda faqat yana keyin hozir
bugun ertaga kecha haqida menga senga sizga menda mening meni bir ikki uch
qalay qale yaxshi zo'r bo'ladi boladi bo'lsa narxi kursi havo ob
""".split())
# Lotincha o'zbek so'zi: qo'shimchasi yoki «u» siz «q». Inglizchada uchraydigan
# «-ning» (morning), «-man» (human) ATAYLAB yo'q.
_UZ_QOLIP = re.compile(
    r"q(?!u)|[og]'[a-z]"
    r"|.{2}(?:yap(?:man|san|ti|siz|miz)|yapsizmi|moqda|lar(?:ni|da|ga|dan|i|ning)|"
    r"ingiz|aman|asan|asiz|ydi|dagi|misiz|misan|chasiga|chaga|ganda)$")
# «об», «топ», «бор», «ким» YO'Q: ruscha ham o'qiladi («топ 10 фильмов»).
_UZ_KIR = set("""
салом ассалом ассалому алайкум рахмат илтимос хайр йук йўқ майли
ва бу шу мен сен сиз биз улар учун билан хам эмас ёки лекин керак мумкин
нима нега нимага кандай канча качон каерда кимга неча нечта кайси
кил килиб килиш бер беринг бериб ёз ёзиб айт айтинг таржима эди экан
деб каби хар энг агар жуда факат яна кейин хозир бугун эртага кеча хакида
менга сенга сизга менинг мени бир икки уч калай яхши нархи хаво
""".split())
_UZ_KIR_QOLIP = re.compile(
    r".{2}(?:япман|япсан|япти|япсиз|моқда|мокда|ларни|ларда|ларга|[аоулмнтк]нинг|мисиз|"
    r"мисан|ингиз|аман|асан|асиз)$")


# Izohsiz kelgan fayl uchun modelga ketadigan so'rov. Model javob tilini AYNAN
# shu gapdan oladi (config: «reply in the language of the CURRENT message»),
# shuning uchun u odamning tilida: o'zbekcha gap «hello» degan odamga ham
# o'zbekcha javob berdirardi (jonli xato, 2026-12-25).
_STANDART = {
    "photo": {
        "uz": "Bu rasmda nimalar borligini to'liq tushuntirib ber.",
        "ru": "Подробно объясни, что изображено на этом фото.",
        "en": "Explain in detail what is in this picture.",
    },
    "album": {
        "uz": "Bu rasmlarda nimalar borligini tushuntirib ber.",
        "ru": "Объясни, что изображено на этих фото.",
        "en": "Explain what is in these pictures.",
    },
    "document": {
        "uz": "Shu hujjatning qisqacha mazmunini yozib ber.",
        "ru": "Напиши краткое содержание этого документа.",
        "en": "Write a short summary of this document.",
    },
    "reply": {
        "uz": "Yuqoridagi xabarga javob ber.",
        "ru": "Ответь на сообщение выше.",
        "en": "Please answer the message above.",
    },
    "tanish": {
        "uz": "Salom! Menga qanday yordam bera olasiz, o'zingizni tanishtiring.",
        "ru": "Привет! Представься и расскажи, чем ты можешь мне помочь.",
        "en": "Hi! Introduce yourself and tell me how you can help me.",
    },
}


def standart_sorov(tur: str) -> str:
    """Odam hech narsa yozmaganda uning o'rniga ketadigan so'rov.
    ⚠️ `holat_tilini_qoy()` dan KEYIN chaqiriladi."""
    return _STANDART[tur][HOLAT_TILI.get()]


def _ballar(matn: str) -> str | None:
    ru = en = uz = 0
    lotin = 0
    for s in _SOZ.findall(matn.lower()):
        if _KIRILL.search(s):
            if _RUS_EMAS.search(s) or s in _UZ_KIR or _UZ_KIR_QOLIP.search(s):
                uz += 1
            else:
                ru += 1
        else:
            lotin += 1
            if s in _UZ or _UZ_QOLIP.search(s):
                uz += 1
            elif s in _EN:
                en += 1
    # O'zbek kirillida belgili so'z oz bo'ladi («Салом, компьютер ишламади»):
    # tenglikda ham, bittasi topilganda ham rus deb shoshilmaymiz.
    if uz and uz * 2 >= ru and uz >= en:
        return "uz"
    if ru or en:
        return "ru" if ru >= en else "en"
    # Tanish so'z yo'q. Uzun lotin matn — o'zbekcha yoki boshqa til (sukut),
    # bir-ikki so'z («ok», «iPhone 17») — bilmaymiz.
    return "uz" if lotin >= 3 else None


def savol_tili(matn: str | None) -> str | None:
    """'uz' | 'ru' | 'en'; aniqlab bo'lmasa — None."""
    t = re.sub(r"[‘’ʻʼ`´]", "'", _KESILADI.sub(" ", (matn or "")[:4000]))
    # Iqtibos — ko'pincha boshqa tildagi namuna: «Как дела» nima degani?
    if til := _ballar(_IQTIBOS.sub(" ", t)):
        # «Tarjima qilib ber:\n<uzun ruscha matn>» — ko'rsatma tili hal qiladi,
        # u esa matnning birinchi yoki oxirgi bo'lagi va qisqarog'i.
        bolak = [b for b in re.split(r"\n+|:\s", t) if b.strip()]
        if len(t) > 120 and len(bolak) > 1:
            return _ballar(min(bolak[0], bolak[-1], key=len)) or til
        return til
    return _ballar(t)


def holat_tilini_qoy(user_id: int | None, matn: str | None = None) -> str:
    """Shu so'rov statuslari tilini belgilaydi. Til noaniq bo'lsa (izohsiz
    rasm, «ok», hali matnga aylanmagan ovoz) — odamning oldingi tili."""
    til = savol_tili(matn)
    if til is None:
        til = _oxirgi.get(user_id, "uz")
    elif til == "uz":
        _oxirgi.pop(user_id, None)
    elif user_id is not None:
        _oxirgi[user_id] = til
    HOLAT_TILI.set(til)
    return til
