"""edge-tts (Madina) uchun o'zbekcha matn: raqam, birlik va belgilar so'z bilan.

NEGA (o'lchangan, 2026-12-24, sintez → gpt-4o-transcribe): Madina «3,5 mln» ni
«uch, besh ming», «12%» ni «o'n ikki», «-5 °C» ni «besh», «1-oyda» ni «bir oyda»
deb o'qiydi; ASCII tutuq belgisida «ko'p» — «qop», U+02BB (ʻ) da esa toza.

2-o'lchov (o'sha kuni): «USB» — «usflash», «VPN», «CV», «BMT» tanib bo'lmaydi,
«$100» — «nafaqa yuz», «XXI asr» — «fasl», «1/2» — «bir ikki», «+» tushib qoladi,
«+998 90 123…» da «90 123» minglik bo'lib ketardi. Harflab yozilgani toza chiqdi.

Faqat edge-tts yo'lida: Gemini bularni o'zi to'g'ri o'qiydi (valyutadan tashqari —
`valyuta_soz()` ikkala ovozga). Sof funksiyalar.
"""
import re

from services.vidjet import _latex

_BIR = ["", "bir", "ikki", "uch", "toʻrt", "besh", "olti", "yetti", "sakkiz", "toʻqqiz"]
_ON = ["", "oʻn", "yigirma", "oʻttiz", "qirq", "ellik", "oltmish", "yetmish",
       "sakson", "toʻqson"]
_DARAJA = [(10 ** 12, "trillion"), (10 ** 9, "milliard"), (10 ** 6, "million"),
           (1000, "ming"), (100, "yuz")]
_OYLAR = ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust",
          "sentabr", "oktabr", "noyabr", "dekabr"]
# Uzuni oldin: «km/soat» «km» dan, «mln» «m» dan oldin topilsin.
_BIRLIK = {
    "km/soat": "kilometr soatiga", "km/h": "kilometr soatiga",
    "km²": "kvadrat kilometr", "m²": "kvadrat metr", "m³": "kub metr",
    "mlrd": "milliard", "mln": "million", "trln": "trillion",
    "°C": "gradus", "°": "gradus", "%": "foiz",
    "km": "kilometr", "sm": "santimetr", "mm": "millimetr", "kg": "kilogramm",
    "mg": "milligramm", "ml": "millilitr", "GB": "gigabayt", "MB": "megabayt",
    "m": "metr", "g": "gramm", "l": "litr",
}
_QOSHIMCHA = r"(?:gacha|ning|dan|lik|ga|ni|da|li)"
_SON = r"\d+(?:[.,]\d+)?"

_BIRLIK_RE = re.compile(
    rf"({_SON})\s?({'|'.join(re.escape(b) for b in sorted(_BIRLIK, key=len, reverse=True))})"
    rf"(?:\s?({_QOSHIMCHA})\b|(?![\w²³/]))")
_MINGLIK_RE = re.compile(r"(?<![\d.,])[1-9]\d{0,2}(?:([ \u00a0\u202f.,])\d{3})(?:\1\d{3})*(?![\d]|[.,]\d)")
_SANA_ISO_RE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_SANA_RE = re.compile(r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b")
_VAQT_RE = re.compile(rf"\b([01]?\d|2[0-3]):([0-5]\d)\b(?:\s({_QOSHIMCHA})\b)?")
# «2020–2025-yillarda»: oraliqdan keyingi son ham tartib («…beshinchi yillarda»).
_TARTIB_RE = re.compile(rf"(?<![\w.,])(?<!\d-)(\d+)-(?!{_QOSHIMCHA}\b|ta\b)(?=[^\W\d_])")
_ORALIQ_RE = re.compile(r"(?<=\d)[ ]?[-–—][ ]?(?=\d)")
_MINUS_RE = re.compile(r"(?<![\w)-])[-−](?=\d)")
_TUTUQ_RE = re.compile(r"([oOgG])['‘’ʼ`]")
_VALYUTA = {"$": "dollar", "€": "yevro", "₽": "rubl", "£": "funt",
            "USD": "dollar", "EUR": "yevro", "RUB": "rubl", "UZS": "soʻm"}
_VALYUTA_OLD_RE = re.compile(
    r"([$€₽£])\s?(\d[\d.,\u00a0\u202f ]*?(?:\s?(?:mlrd|mln|trln|ming)\b)?)(?=[^\d.,\u00a0\u202f ]|[., ]+(?!\d)|$)")
# «+998 90 123 45 67», «90 123 45 67»: guruhlab o'qiladi, minglik emas.
_TEL_RE = re.compile(
    r"(?<![\w+])(?:\+\d[\d ()-]{7,}\d|\(?\d{2}\)?[ -]\d{3}[ -]\d{2}[ -]\d{2})(?![\w-])")
_RIM_RE = re.compile(r"\b([IVX]{1,5})[ -](?=(?:asr|jahon|bob|qism|bosqich|chorak|kurs|"
                     r"daraja|sinf|tom|mingyillik|boʻlim))")
_KASR_RE = re.compile(r"(?<![\d/.,])(\d{1,2})/(\d{1,2})(?![\d/]|[.,]\d)")
_BAND_SON_RE = re.compile(r"^(\d{1,2})[.)][ \t]+(?=\S)", re.M)
_HARF = {"A": "a", "B": "be", "C": "se", "D": "de", "E": "e", "F": "ef", "G": "ge",
         "H": "ha", "I": "i", "J": "je", "K": "ka", "L": "el", "M": "em", "N": "en",
         "O": "o", "P": "pe", "Q": "qe", "R": "er", "S": "es", "T": "te", "U": "u",
         "V": "ve", "W": "ve", "X": "xa", "Y": "ye", "Z": "ze",
         "SH": "she", "CH": "che"}
# O'LCHANGAN: xom holda tanib bo'lmadi, shu yozuvda toza chiqdi. Inglizcha
# o'qiladiganlar; qolgan unlisiz qisqartma (BMT, DTM, SMS) — o'zbekcha harflab.
# ⚠️ Yozilishi ham o'lchangan: «ay ti» toza, «ay-ti» esa «aytish» bo'lib chiqdi.
# «MDH», «GPT» uchun toza yozuv topilmadi (to'rt variantdan hech biri).
_TALAFFUZ = {
    "USB": "yu-es-bi", "GPS": "ji-pi-es", "VPN": "vi-pi-en", "CV": "si-vi",
    "API": "ey-pi-ay", "IT": "ay ti", "ID": "ay-di", "IQ": "ay-kyu", "HR": "eych-ar", "QR": "kyu-ar",
    "PR": "pi-ar", "GPT": "ji-pi-ti", "IELTS": "ayilts", "OTM": "o-te-em",
    "Wi-Fi": "vay-fay", "WiFi": "vay-fay", "Excel": "eksel",
}
_TALAFFUZ_RE = re.compile(
    rf"(?<![\w-])(?:{'|'.join(re.escape(k) for k in sorted(_TALAFFUZ, key=len, reverse=True))})(?!\w)")
# Unlisiz 2-5 bosh harf. Faqat rim raqami harflaridan iborati (XL, CD, MD) qoladi.
_QISQARTMA_RE = re.compile(r"\b(?![IVXLCDM]+\b)[B-DF-HJ-NP-TV-Z]{2,5}\b")


def son(n: int) -> str:
    """Butun son so'z bilan: 384400 → «uch yuz sakson toʻrt ming toʻrt yuz»."""
    if n == 0:
        return "nol"
    qism = []
    for daraja, nom in _DARAJA:
        if n >= daraja:
            k, n = divmod(n, daraja)
            # «ming», «yuz» — oldida «bir»siz: «bir ming» sun'iy eshitiladi.
            qism.append(nom if k == 1 and daraja <= 1000 else f"{son(k)} {nom}")
    if n >= 10:
        qism.append(_ON[n // 10])
        n %= 10
    if n:
        qism.append(_BIR[n])
    return " ".join(qism)


def tartib(n: int) -> str:
    """Tartib son: 1 → birinchi, 2 → ikkinchi, 6 → oltinchi."""
    s = son(n)
    return s + ("nchi" if s[-1] in "aeiou" else "inchi")


def _son_matn(x: str) -> str:
    """«3,5» → «uch yarim», «2.75» → «ikki butun yuzdan yetmish besh»."""
    butun, _, kasr = x.replace(".", ",").partition(",")
    if len(butun) > 15:                      # karta, hisob raqami — raqamlab
        return " ".join(son(int(r)) for r in butun)
    if len(butun) > 1 and butun[0] == "0":   # 007, telefon kodi
        return " ".join(son(int(r)) for r in butun)
    if not kasr.strip("0"):
        return son(int(butun))
    if kasr == "5" and int(butun):
        return f"{son(int(butun))} yarim"
    if len(kasr) > 3:
        return f"{son(int(butun))} butun " + " ".join(son(int(r)) for r in kasr)
    maxraj = {1: "oʻndan", 2: "yuzdan", 3: "mingdan"}[len(kasr)]
    return f"{son(int(butun))} butun {maxraj} {son(int(kasr))}"


def _rim(s: str) -> int:
    q = {"I": 1, "V": 5, "X": 10}
    return sum(-q[a] if q[a] < q[b] else q[a] for a, b in zip(s, s[1:] + s[-1]))


def _telefon(m: re.Match) -> str:
    guruh = re.findall(r"\d+", m[0])
    if len(guruh) == 1:                      # «+998901234567» — yopishib yozilgan
        d = guruh[0]
        guruh = ([d[:3], d[3:5], d[5:8], d[8:10], d[10:]]
                 if len(d) == 12 and d.startswith("998") else re.findall(r"\d{1,2}", d))
    return ("plyus " if m[0][0] == "+" else "") + ", ".join(_son_matn(g) for g in guruh)


def _kasr(m: re.Match) -> str:
    a, b = int(m[1]), int(m[2])
    if (a, b) == (24, 7):
        return "kecha-yu kunduz"
    # «1/2» — «ikkidan bir»; «16/9», «15/12» kasr emas — ikki son.
    return f"{son(b)}dan {son(a)}" if 0 < a < b <= 10 else f"{a} {b}"


def valyuta_soz(matn: str) -> str:
    """«$100», «100$», «$3,5 mln», «300 USD» → «100 dollar», «3,5 mln dollar».
    IKKALA o'zbek ovoziga (Gemini ham): belgi qolsa, so'z tartibi ovozga bog'liq."""
    t = _VALYUTA_OLD_RE.sub(lambda m: f"{m[2].rstrip()} {m[1]}", matn)
    # Faqat songa (yoki «mln»ga) tegib turgani: yakka belgi narx emas.
    t = re.sub(r"(?:(?<=\d)|(?<=mln)|(?<=mlrd)|(?<=trln)|(?<=ming))[ \t]?([$€₽£])",
               lambda m: " " + _VALYUTA[m[1]], t)
    return re.sub(r"\b(USD|EUR|RUB|UZS)\b", lambda m: _VALYUTA[m[1]], t)


def _sana(yil: str, oy: str, kun: str, asl: str) -> str:
    if not (1 <= int(oy) <= 12 and 1 <= int(kun) <= 31):
        return asl
    return f"{tartib(int(yil))} yil {tartib(int(kun))} {_OYLAR[int(oy) - 1]}"


JADVAL_OVOZ_MAX = 5


def jadval_ovozga(qatorlar: list[list[str]]) -> str:
    """Jadval qatorlari (sarlavhasiz) → «Olma, 100 soʻm.» Uzun jadval — boʻsh:
    quloq bilan kuzatib boʻlmaydi, ekranda esa turibdi."""
    if len(qatorlar) > JADVAL_OVOZ_MAX:
        return ""
    return "\n".join(", ".join(k.strip() for k in q if k.strip()) + "." for q in qatorlar if any(q))


# ── 🔊 tugmasi: xabarning O'ZIDAN matn ────────────────────────────────
# Tugma bosilganda Telegram xabarni tuzilmasi bilan (`rich_message.blocks`)
# qaytaradi. Shuning uchun matn hech qayerda saqlanmaydi (deploydan keyin ham
# ishlaydi) va keraksiz narsa naqsh bilan emas, TURI bilan tashlanadi: kod,
# rasm, xarita, tugma, blok formula, yig'ilgan qism (manbalar, «batafsil»).
_JIM_MATN = {"custom_emoji", "button", "anchor", "reference", "reference_link", "spoiler"}


def _rich_matn(t) -> str:
    if t is None or isinstance(t, str):
        return t or ""
    if isinstance(t, (list, tuple)):
        return "".join(map(_rich_matn, t))
    if t.type in _JIM_MATN:
        return ""
    if t.type == "mathematical_expression":
        return _latex(t.expression)
    return _rich_matn(getattr(t, "text", None))


def rich_ovozga(bloklar) -> str:
    """Qabul qilingan `RichMessage.blocks` → o'qiladigan matn (bo'sh bo'lishi mumkin)."""
    q = []
    for b in bloklar or []:
        if b.type in ("paragraph", "heading", "pullquote"):
            q.append(_rich_matn(b.text))
        elif b.type == "blockquote" or (b.type == "details" and b.is_open):
            q.append(rich_ovozga(b.blocks))
        elif b.type == "list":
            for i in b.items:
                # «1.» o'qiladi, «•» — yo'q.
                raqam = f"{i.label} " if (i.label or "")[:1].isdigit() else ""
                q.append(raqam + rich_ovozga(i.blocks))
        elif b.type == "table":
            q.append(jadval_ovozga([[_rich_matn(k.text) for k in r] for r in b.cells
                                    if not all(k.is_header for k in r)]))
    return "\n".join(x.strip() for x in q if x.strip())


# «1. Yorqinlikni…» dagi nuqta — gap oxiri emas.
_GAP_RE = re.compile(r"(?<=[.!?…])(?<!\b\d\.)(?<!\b\d\d\.)\s+")


def bolaklarga(matn: str, hajm: int = 500) -> list[str]:
    """Gap chegarasi bo'yicha bo'laklar — parallel sintez uchun."""
    q = [""]
    for qator in matn.split("\n"):
        for gap in _GAP_RE.split(qator.strip()):
            if q[-1] and len(q[-1]) + len(gap) > hajm:
                q.append("")
            q[-1] += gap + " "
        q[-1] = q[-1].rstrip() + "\n"
    return [x.strip() for x in q if x.strip()]


def madina_uchun(matn: str) -> str:
    """Tozalangan (`clean_text_for_speech`) lotincha matn → Madina to'g'ri
    o'qiydigan matn. Kirill matnga tegilmaydi: lotin so'z aralashib qolardi."""
    if re.search(r"[\u0400-\u04FF]", matn):
        return matn
    t = _TUTUQ_RE.sub(r"\1ʻ", matn)
    t = re.sub(r"\bva h\.\s?k\.", "va hokazo.", t)
    t = re.sub(r"\bva b\.(?=\s|$)", "va boshqalar.", t)
    # «1. Suv iching» — «Birinchi. Suv iching»: sanoq emas, tartib.
    t = _BAND_SON_RE.sub(lambda m: tartib(int(m[1])).capitalize() + ". " if int(m[1]) else m[0], t)
    t = _TEL_RE.sub(_telefon, t)                        # minglikdan OLDIN
    t = _SANA_ISO_RE.sub(lambda m: _sana(m[1], m[2], m[3], m[0]), t)
    t = _SANA_RE.sub(lambda m: _sana(m[3], m[2], m[1], m[0]), t)
    # Qo'shimcha songa yopishadi: «9:00 dan» — «toʻqqizdan» (alohida so'z bo'lib urg'u olardi).
    t = _VAQT_RE.sub(lambda m: son(int(m[1])) + (f" {son(int(m[2]))}" if int(m[2]) else "")
                     + (m[3] or ""), t)
    t = valyuta_soz(t)                                   # minglikdan OLDIN: «$1,250»
    t = _MINGLIK_RE.sub(lambda m: re.sub(r"\D", "", m[0]), t)
    t = _RIM_RE.sub(lambda m: tartib(_rim(m[1])) + " ", t)
    t = _KASR_RE.sub(_kasr, t)
    # Yakka harf nomi bilan: «B2» — «be ikki» (xom holda «B» tushib qolardi), «X5» — «iks besh».
    t = re.sub(r"(?<![A-Za-z])([A-Z])-?(?=\d)",
               lambda m: ("iks" if m[1] == "X" else _HARF[m[1]]) + " ", t)
    t = re.sub(r"(?<=[A-Za-z])-?(?=\d)", " ", t)        # GPT-5 → GPT 5
    t = re.sub(r"(\d+)([DKG])\b", lambda m: f"{m[1]} " + {"D": "de", "K": "ka", "G": "ji"}[m[2]], t)
    # «AI» xom holda «ayol» bo'lib eshitildi, «ey-ay» — «yerda». Brend nomida qoladi.
    t = re.sub(r"(?<!Vexon )(?<![\w-])AI(?!\w)", "sun'iy intellekt", t)
    t = _TALAFFUZ_RE.sub(lambda m: _TALAFFUZ[m[0]], t)
    t = _QISQARTMA_RE.sub(lambda m: "-".join(_HARF[h] for h in re.findall(r"SH|CH|[A-Z]", m[0])), t)
    t = _MINUS_RE.sub("minus ", t)
    t = re.sub(r"\s?\+\s?(?=\d)|(?<=\d)\s?\+", " plyus ", t)
    # Oraliq birlikdan OLDIN: «5–10%» → «besh-oʻn foiz» (og'zaki nutqda shunday).
    t = re.sub(rf"({_SON})(?:{_ORALIQ_RE.pattern})", lambda m: _son_matn(m[1]) + "-", t)
    t = _BIRLIK_RE.sub(lambda m: f"{m[1]} {_BIRLIK[m[2]]}{m[3] or ''}", t)
    t = _TARTIB_RE.sub(lambda m: tartib(int(m[1])) + " " if len(m[1]) < 10 else m[0], t)
    t = re.sub(rf"({_SON})(?!\d|[A-Z])(?:\s({_QOSHIMCHA})\b)?",
               lambda m: _son_matn(m[1]) + (m[2] or ""), t)
    t = t.replace("×", " karra ").replace("=", " teng ").replace("&", " va ")
    t = t.replace("№", " nomer ").replace("≈", " taxminan ")
    # Tinish belgisisiz qator (ro'yxat, sarlavha) — nuqta: pauza bo'lmasa
    # bandlar bitta gap bo'lib qo'shilib ketadi.
    qatorlar = [q.strip() for q in t.split("\n") if q.strip()]
    qatorlar = [q if q[-1] in ".!?…:;," else q + "." for q in qatorlar]
    return re.sub(r"[ \t]{2,}", " ", "\n".join(qatorlar))
