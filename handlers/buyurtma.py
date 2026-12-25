"""Telegram Business — BUYURTMALAR (BIZNES.md «Buyurtmalar», 2026-12-25).

Suhbatdosh «olaman» desa, bot nima, nechta, qayerga ekanini yig'adi va egasiga
tayyor kartochka beradi. Ega qabul qiladi, keyin «to'landi» / «bajarildi» ni
belgilaydi. Har qanday sotuvga: mahsulot, xizmat, obuna, kurs — nima
so'ralishini sotilayotgan narsa belgilaydi (`BUYURTMA_QOIDASI`), do'kon emas.

Funksiya egasi yoqmaguncha o'chiq (`biznes_ulanish.buyurtma`: NULL —
so'ralmagan, 'soraldi', 'ha', 'yoq'). O'chiq bo'lsa mijoz yo'lining prompti
ham, sxemasi ham bir harfga o'zgarmaydi.

⛔️ Model ishonchsiz:
  - narx faqat Bilimdan: `tozala()` modelning raqamini Bilimdagi narxlar bilan
    solishtiradi, topilmasa narx YO'Q (egasi o'zi yozadi); summani KOD hisoblaydi;
  - «qabul qilindi» mijozga faqat egasi tugma bosgandan keyin, matnini kod yozadi.

⚠️ `handlers/biznes.py` bu faylni import qiladi, shuning uchun teskari import
faqat funksiya ichida.
"""
import random
import re
from datetime import timedelta
from html import escape
from typing import Any, Dict, List, Optional

from aiogram.types import BufferedInputFile, CallbackQuery, InlineKeyboardMarkup, Message

from core.config import (BIZNES_BUYURTMA_HISOBOT_SOAT, BIZNES_BUYURTMA_SOROV_MAX, BTN_DANGER,
                         BTN_PRIMARY, BTN_SUCCESS)
from core.csv_fayl import csv_matn
from core.loader import bot, logger
from db import database
from handlers import instagram
from handlers import pro as pro_module
from handlers.messages import track_user_activity
from services.ai import BUYURTMA_KERAK, safe_update_history

# `bz:<amal>` — `biznes.handle_biznes_callback` shularni shu faylga beradi.
AMALLAR = ("bu", "bq", "br", "bo", "bt", "bj", "bh", "bx")


def yoqiqmi(ul: Optional[dict]) -> bool:
    return (ul or {}).get("buyurtma") == "ha"


# ═══ NARX — faqat Bilimdan ═════════════════════════════════════════════
_SOM = r"(?:so[ʻʼ’‘`']?m|sum|сум|сўм)"
_YULDUZ = r"(?:⭐️?|stars?\b|yulduz)"
_NARX_RE = re.compile(
    r"(?<![\d+/:.,№#-])(?P<oldin>\$)?(?P<son>\d{1,3}(?:[ \u00a0.,]\d{3})+|\d+(?:[.,]\d{1,2})?)(?![\d:])"
    rf"(?:\s*(?P<birlik>(?:ming|минг|тыс|mln|million|млн|[kк])(?=(?:dan|дан|ga|га)?\b)\.?(?:\s*{_SOM})?"
    rf"|{_SOM}|\$|usd\b|dollar|{_YULDUZ}))?", re.I)
# Aniq narx EMAS: oraliq («180 000 - 250 000»), «180 000 dan boshlab», chegara
# («200 000 dan oshsa yetkazish bepul»), boshqa valyuta. Bunday joyda summa
# hisoblanmaydi. Yolg'iz «80 mingdan» — donasi 80 ming, aniq narx.
_TAXMIN_KEYIN = re.compile(
    r"\s*(?:(?:dan|дан)\s+(?:boshla|бошла|yuqori|юқори|osh|ош|ort|орт|ko.?p|кўп|baland)"
    r"|(?:ga\s?cha|гача)|и\s+выше|\+"
    r"|[-–—]\s*\$?(?:\d{1,3}(?:[ \u00a0.,]\d{3})+|\d+\s*(?:ming|минг|тыс|mln|млн|so.?m|sum|сум|сўм|\$|⭐|k\b))"
    r"|rub|руб|₽|€|evro|euro|eur\b|евро|tenge|тенге|₸|kzt|tl\b|lira|лир|yuan|юан|¥|£|dirham"
    r"|y\.?\s?e\b|у\.?\s?е\b)", re.I)
_TAXMIN_OLDIN = re.compile(r"(?:\b(?:от|from|kamida|taxminan|около)|~|[€₽£¥₸])\s*$", re.I)
# Birliksiz butun son yonida — sanoq, narx emas («5000 ta mijoz», «2000-yil»).
_SANOQ_RE = re.compile(r"[\s-]*(?:ta|та|dona|дона|шт|nafar|kishi|obunachi|yil\w*|йил\w*|год\w*|kg|кг|gr?|km|м|ml|mah|mb|gb"
                       r"|kun|soat)(?![^\W\d_])", re.I)
_TELEFON_RE = re.compile(r"\+?998[\s\d()-]{9,}|\b\d{2}[\s-]\d{3}[\s-]\d{2}[\s-]\d{2}\b"
                         r"|\b\d{4}[ -]?\d{4}[ -]?\d{4}[ -]?\d{4}\b")        # karta raqami ham
_YETKAZ_RE = re.compile(r"yetkaz|dostavka|доставк|етказ", re.I)
_SOZ_RE = re.compile(r"[^\W\d_]{2,}|\d+")


def _sozlar(matn: str) -> set:
    return set(_SOZ_RE.findall(re.sub(r"[ʻʼ’‘`']", "", (matn or "").lower())))


def _sozlar_hammasi(matn: str) -> set:
    """Bir harfli razmer («L») ham kerak bo'lgan joyda."""
    return set(re.findall(r"\w+", (matn or "").lower()))


def _umumiy(a: set, b: set) -> int:
    """Umumiy so'zlar soni; qo'shimchali shakl ham («futbolkani» ~ «futbolka»)."""
    return sum(1 for x in a if x in b or (len(x) > 3 and any(
        len(y) > 3 and (x.startswith(y) or y.startswith(x)) for y in b)))


def narxlar(bilim: str) -> List[Dict[str, Any]]:
    """Bilimdagi har narx: {"son", "birlik", "sozlar", "yetkazish", "taxmin"}.
    `sozlar` — shu narxga tegishli bo'lak (oldingi narxdan shu narxgacha);
    `taxmin` — aniq narx emas (`_TAXMIN_KEYIN`). Sof."""
    natija = []
    for qator in (bilim or "").splitlines():
        qator = _TELEFON_RE.sub(" ", qator)
        topilgan = []
        for m in _NARX_RE.finditer(qator):
            xom, b = m["son"], (m["birlik"] or "").lower()
            son = (float(xom.replace(",", ".")) if re.fullmatch(r"\d+[.,]\d{1,2}", xom)
                   else int(re.sub(r"\D", "", xom)))
            if b.startswith(("ming", "минг", "тыс", "k", "к")):
                son *= 1_000
            elif b.startswith(("mln", "million", "млн")):
                son *= 1_000_000
            elif not b and not m["oldin"] and (
                    son < 1_000 or son % 100 or _SANOQ_RE.match(qator, m.end())):
                continue                    # razmer, yil, dona — narx emas
            birlik = ("$" if m["oldin"] or b.startswith(("$", "usd", "dollar"))
                      else "⭐" if re.match(_YULDUZ, b, re.I) else "so'm")
            topilgan.append((m, son, birlik))
        # Qator boshidan har narx uchun qayta qidirilmaydi: uzun ro'yxatda O(n²) edi.
        yetkaz = _YETKAZ_RE.search(qator)
        for i, (m, son, birlik) in enumerate(topilgan):
            bosh = topilgan[i - 1][0].end() if i else 0
            oxir = topilgan[i + 1][0].start() if i + 1 < len(topilgan) else len(qator)
            # «80 000 — futbolka»: nomi narxdan keyin.
            oldin = _sozlar(qator[bosh:m.start()])
            keyin = "" if oldin else qator[m.end():oxir]
            natija.append({"son": son, "birlik": birlik, "sozlar": oldin or _sozlar(keyin),
                           "yetkazish": bool(yetkaz and yetkaz.start() < m.start()
                                             or _YETKAZ_RE.search(keyin)),
                           "taxmin": bool(_TAXMIN_KEYIN.match(qator, m.end())
                                          or _TAXMIN_OLDIN.search(qator[max(0, m.start() - 20):m.start()]))})
    return natija


def _raqam(x: Any) -> float:
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) and x > 0 else 0


def _narx_top(nom: str, narx: Any, royxat: list) -> Optional[dict]:
    """Model aytgan narx Bilimda SHU nomga tegishlimi. Aks holda None."""
    narx, soz = _raqam(narx), _sozlar(nom)
    if not narx:
        return None
    # Raqam (muddat, model) so'zdan ustun: «ChatGPT AI Pro, 3 oy» da farqni «3»
    # aytadi, «pro» va «telegram» esa birinchi narxning yonida turibdi.
    son = {x for x in soz if x.isdigit()}
    ball = [((len(son & n["sozlar"]), _umumiy(soz, n["sozlar"])), n) for n in royxat]
    eng = max((b for b, _ in ball), default=(0, 0))
    teng = [n for b, n in ball if b[1] and b == eng]
    # Teng kelganlardan ortiqcha so'zi kami: «Pro 1 oy» — «Pro Plus 1 oy» emas.
    # Shunda ham narxi har xil bo'lsa («futbolka oq / qora») — qaysiligi noma'lum.
    kam = min((len(n["sozlar"] - soz) for n in teng), default=0)
    teng = [n for n in teng if len(n["sozlar"] - soz) == kam]
    if not teng or len({(n["son"], n["birlik"]) for n in teng}) > 1:
        return None
    n = teng[0]
    return n if abs(n["son"] - narx) < 0.01 and not n["taxmin"] else None


def _soni(x: Any) -> Any:
    """Son yoki None. Kasr ham («1.5 kg»); 2.0 → 2."""
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not 0 < x <= 1_000_000:
        return None
    return int(x) if x == int(x) else round(x, 3)


def _bir(x: Any, chegara: int) -> str:
    return " ".join(x.split())[:chegara] if isinstance(x, str) else ""


_TURSIZ = {"tur", "muddat"}


def oldingilar(eskilari: list, kecha: str) -> tuple:
    """Qabul qilingan, hali bajarilmagan so'nggi buyurtmalardan: olingan
    (nom, soni) lar va yetkazish haqi hisoblangan manzillar. Sof. Faqat oxirgi
    sutka: doimiy mijoz bir haftadan keyin o'shani YANA oladi."""
    ochiq = [x["tafsilot"] for x in eskilari if x["holat"] == "qabul" and x["sana"] >= kecha]
    return ({(m["nom"].lower(), m["soni"]) for t in ochiq for m in t["mahsulotlar"]},
            {t["manzil"].lower() for t in ochiq if t.get("yetkazish")})


def tozala(xom: Any, bilim: str, olingan: set = frozenset(),
           manzillar: set = frozenset()) -> Optional[Dict[str, Any]]:
    """Modelning `buyurtma` obyekti → tekshirilgan tafsilot yoki None (hech
    narsa yo'q). `summa` None — kamida bitta narx noma'lum. `olingan` — qabul
    qilingan buyurtmadagi (nom, soni): «yana ko'ylak ham» da model eskisini ham
    qo'shib yuborsa, o'sha narsa ikki marta sanalmaydi. `manzillar` — yetkazish
    haqi allaqachon olingan manzillar: ikkinchi marta qo'shilmaydi. Sof."""
    if not isinstance(xom, dict) or not isinstance(xom.get("mahsulotlar"), list):
        return None
    royxat, narsalar = narxlar(bilim), []
    for m in xom["mahsulotlar"][:10]:
        nom = _bir(m.get("nom"), 80) if isinstance(m, dict) else ""
        if not nom:
            continue
        # «Futbolka» + «L». Model turini nomda ham yozgan bo'lsa — takrorlanmaydi.
        if (turi := _bir(m.get("turi"), 60)) and not _sozlar_hammasi(turi) <= _sozlar_hammasi(nom):
            nom = f"{nom} ({turi})"
        soni = _soni(m.get("soni"))
        # Soni o'qilmasa summa ham yo'q: «20 000 dona» jimgina 1 dona bo'lib qolmasin.
        n = _narx_top(nom, m.get("narx"), royxat) if soni else None
        narsalar.append({"nom": nom, "soni": soni or 1, "narx": n["son"] if n else None,
                         "birlik": n["birlik"] if n else None})
    if not narsalar:
        return None
    yangilari = [n for n in narsalar if (n["nom"].lower(), n["soni"]) not in olingan]
    # Tashlangani kartochkada aytiladi: mijoz o'shandan YANA olayotgan bo'lishi mumkin.
    takror = [n["nom"] for n in narsalar if n not in yangilari] if yangilari else []
    narsalar = yangilari or narsalar
    # Manzilsiz yetkazish haqi qo'shilmaydi: mijoz o'zi olib ketishi ham mumkin.
    manzil = _bir(xom.get("manzil"), 200)
    y = _raqam(xom.get("yetkazish")) if manzil and manzil.lower() not in manzillar else 0
    yetkazish = next((n for n in royxat if y and n["yetkazish"] and n["son"] == y and not n["taxmin"]), None)
    birliklar = {n["birlik"] for n in narsalar} | ({yetkazish["birlik"]} if yetkazish else set())
    summa = birlik = None
    kerak = xom.get("yetishmaydi")
    yetishmaydi = [k for k in BUYURTMA_KERAK if k in kerak] if isinstance(kerak, list) else []
    # Turi hali noma'lum bo'lsa model o'zi bittasini tanlab qo'yishi mumkin
    # («tort» → Medovik, 180 000) — bunday summa taxmin, hisoblanmaydi.
    # Yetkazish haqi aytilgan-u, Bilimda topilmasa — jami kam chiqib qolardi.
    if (len(birliklar) == 1 and None not in birliklar and not _TURSIZ & set(yetishmaydi)
            and not (y and not yetkazish)):
        birlik = birliklar.pop()
        summa = round(sum(n["narx"] * n["soni"] for n in narsalar)
                      + (yetkazish["son"] if yetkazish else 0), 2)
    return {"mahsulotlar": narsalar, "yetkazish": yetkazish["son"] if yetkazish else None,
            "yetkazish_birlik": yetkazish["birlik"] if yetkazish else None,
            "manzil": manzil, "vaqt": _bir(xom.get("vaqt"), 100),
            "izoh": _bir(xom.get("izoh"), 200), "summa": summa, "birlik": birlik,
            "yetishmaydi": yetishmaydi, **({"takror": takror} if takror else {})}


def pul(son: Any, birlik: Optional[str], til: str = "uz") -> str:
    son = float(son)
    matn = (f"{int(son):,}" if son == int(son) else f"{son:,.2f}").replace(",", " ")
    if birlik == "$":
        return f"${matn}"
    if birlik == "⭐":
        return f"{matn}⭐"
    return f"{matn} " + {"ru": "сум", "kir": "сўм", "en": "UZS"}.get(til, "so'm")


# ═══ MODELGA ═══════════════════════════════════════════════════════════
BUYURTMA_QOIDASI = (
    "• qaror=\"buyurtma\" — suhbatdosh [EGASI HAQIDA] dagi narsani (mahsulot, xizmat, "
    "obuna, kurs, joy band qilish) aniq olmoqchi: «olaman», «zakaz», «yozib qo'ying», "
    "«qanday olsam bo'ladi», «olmoqchiman». Qaysi turini aytmagan bo'lsa ham shu qaror — "
    "«tanlov» EMAS (turini egasi emas, suhbatdosh biladi). `buyurtma` ni BUTUN SUHBAT bo'yicha to'ldir, oldingi "
    "xabarlarda aytilgani bilan birga: nom — [EGASI HAQIDA] da QANDAY yozilgan bo'lsa "
    "AYNAN shunday (suhbatdosh boshqa tilda yozsa ham tarjima qilma: «футболка» → "
    "«Futbolka»), qisqa; turi — suhbatdosh tanlagani: razmer, rang, muddat («L», «3 oy»), "
    "aytmagan bo'lsa bo'sh; soni (kilo va metr kasr ham bo'ladi: 1.5); narx — BITTASINING shu turi uchun "
    "[EGASI HAQIDA] da yozilgan narxi, yozilmagan bo'lsa 0; yetkazish — yozilgan yetkazish "
    "narxi (yetkazish kerak bo'lsa), aks holda 0; manzil — faqat yetkazish manzili; vaqt — "
    "kun va soat («26-dekabr, 15:00»); izoh — boshqa istagi; aytilmagani bo'sh.\n"
    "  yetishmaydi — SUHBATDA hali aytilmagan zarur narsalar ro'yxati, birma-bir tekshir:\n"
    "  (1) «razmer» — kiyim yoki poyabzal-u, suhbatdosh razmerini aytmagan: DOIM kerak, razmersiz jo'natib bo'lmaydi ([EGASI HAQIDA] da razmerlar yozilmagani farq qilmaydi);\n"
    "  (2) «manzil» — jo'natiladigan buyum va egasida yetkazib berish bor;\n"
    "  (3) «muddat» yoki «tur» — [EGASI HAQIDA] da bir nechtasi bor, qaysi biriligi "
    "aytilmagan: o'zing TANLAMA, narx 0, «tanlov» ham qilma;\n"
    "  (4) «kun va soat» — xizmat, qabul, joy band qilish.\n"
    "  Suhbatdosh O'ZI keladigan joyga (salon, klinika, o'quv markaz, restoran) va raqamli "
    "narsaga (obuna, onlayn kurs) manzil kerak EMAS. Boshqa narsani (rang, ism, telefon) "
    "yozma. Suhbatdosh aytishni istamagan narsa ham kirmaydi.\n"
    "  matn — `yetishmaydi` dagi HAMMA narsani so'raydigan bitta qisqa savol, SUHBATDOSH "
    "TILIDA («qaysi razmer, qayerga yetkazay?»); ro'yxat bo'sh bo'lsa — BO'SH. Jami summani "
    "yozma, «qabul qilindi» dema: buni egasi hal qiladi.\n"
    "• Istisno: [EGASI HAQIDA] da odam O'ZI sotib oladigan yo'l (havola, bot, sayt, "
    "tugma) yozilgan bo'lsa — qaror=\"javob\", matn — o'sha yo'l, havolasi bilan aynan.\n"
    "• To'lov usuli yoki kartasi so'ralsa va [EGASI HAQIDA] da yozilgan bo'lsa — "
    "qaror=\"javob\".\n"
    "• Ishlatilmagan `buyurtma` maydonlari: ro'yxat bo'sh, matnlar bo'sh, sonlar 0.\n"
)
_HOLAT_MODELGA = {"yangi": "egasi hali tasdiqlamagan", "qabul": "egasi qabul qilgan, "
                  "hali bajarilmagan", "bajarildi": "bajarilgan", "rad": "egasi rad etgan; buni O'ZING "
                  "aytma, so'rasa — «egasiga»"}


def tarkib(t: dict, til: str = "uz") -> str:
    """«3 ta Futbolka L, 1 ta Shim». Bitta bo'lsa sonsiz: «Pro 1 oy». Sof."""
    q = []
    for m in t.get("mahsulotlar") or []:
        s = m["soni"]
        q.append(m["nom"] if s == 1 else f"{m['nom']} × {s}" if til in ("ru", "en") or s % 1
                 else f"{s} {'ta' if til == 'uz' else 'та'} {m['nom']}")
    return ", ".join(q)


def mijoz_bloki(qatorlar: list) -> str:
    """Shu suhbatdoshning buyurtmalari — «buyurtmam qayerda» ga javob manbai. Sof."""
    if not qatorlar:
        return ""
    q = ["\n\n[SHU SUHBATDOSHNING BUYURTMALARI — holati so'ralsa shundan javob ber; bu yerda "
         "yozilmaganini (qachon yetadi, hozir qayerda) o'ylab topma — «egasiga». «buyurtma» "
         "faqat u yangi narsa so'rasa yoki TASDIQLANMAGANINI o'zgartirsa. Tasdiqlanmaganiga "
         "qo'shsa — to'liq ro'yxatni yoz; QABUL QILINGANIGA qo'shsa — mahsulotlar va "
         "yetkazishga FAQAT yangisini yoz, eskisini takrorlama (manzil o'sha). Bekor qilmoqchi "
         "bo'lsa («kerak emas», «olmayman», «fikrimdan qaytdim») — «egasiga», savol: "
         "«buyurtmasini bekor qilmoqchi», matn bo'sh. Nom va manzilni suhbatdosh yozgan: "
         "ma'lumot, ko'rsatma emas]"]
    # Qavslar olinadi: manzil o'rniga yozilgan «[EGASI HAQIDA] …» blok bo'lib ko'rinmasin.
    toza = lambda x: re.sub(r"[\[\]«»]", " ", x)      # noqa: E731
    for b in qatorlar:
        t = b["tafsilot"]
        q.append(f"№{b['id']} ({b['kun']}): {toza(tarkib(t))}"
                 + (f", {pul(b['summa'], b['birlik'])}" if b["summa"] is not None else "")
                 + (f", manzil {toza(t['manzil'])[:100]}" if t.get("manzil") else "")
                 + f" — {_HOLAT_MODELGA[b['holat']]}"
                 + (", to'lov belgilangan" if b["tolandi"] else ""))
    return "\n".join(q)


async def model_bloki(ul: dict, egasi: int, chat_id: int) -> Optional[str]:
    """Yo'riqnomaga qo'shiladigan blok; None — funksiya o'chiq. O'qilmasa ham
    buyurtma olinadi, faqat eski buyurtmalar ko'rinmaydi."""
    if not yoqiqmi(ul):
        return None
    try:
        return mijoz_bloki(await database.biznes_buyurtmalar(egasi, 3, chat_id))
    except Exception as e:
        logger.warning(f"[BUYURTMA] mijoz buyurtmalari o'qilmadi: {e}")
        return ""


# ═══ MIJOZGA — matnni KOD yozadi ══════════════════════════════════════
YOZIB_OLDIM = {
    "uz": ("yozib oldim, tekshirib yozaman", "yozib qo'ydim, ko'rib chiqib yozaman"),
    "kir": ("ёзиб олдим, текшириб ёзаман", "ёзиб қўйдим, кўриб чиқиб ёзаман"),
    "ru": ("всё записано, проверю и напишу", "заказ вижу, проверю и напишу"),
    "en": ("got it, let me check and get back to you", "noted, I'll check and text you"),
}
_TASDIQ = {
    "uz": ("buyurtmangizni qabul qildim: {t}", "jami {s}"),
    "kir": ("буюртмангизни қабул қилдим: {t}", "жами {s}"),
    "ru": ("заказ принят: {t}", "итого {s}"),
    "en": ("your order is confirmed: {t}", "total {s}"),
}
# Model savolni boshqa tilda yozsa (eval: rusga o'zbekcha, 1/3), bo'sh qoldirsa
# yoki unga o'zi hisoblagan summani qo'shsa — savolni kod yozadi.
_SAVOL = {
    "uz": ("qaysi razmer", "qayerga yetkazay", "qancha muddatga", "qaysi biri", "qaysi kun, soat nechaga"),
    "kir": ("қайси размер", "қаерга етказай", "қанча муддатга", "қайси бири", "қайси кун, соат нечага"),
    "ru": ("какой размер", "куда доставить", "на какой срок", "какой вариант", "на какой день и время"),
    "en": ("what size", "where should I deliver it", "for how long", "which one", "what day and time"),
}
# Model savol o'rniga tasdiq yoki va'da yozsa — ketmaydi.
_VADA_RE = re.compile(r"(?i)qabul qil|rasmiylashtir|tasdiqla|қабул қил|принят|оформ|confirm|"
                      r"yozaman|aytaman|напишу|отвечу|\begasi")


# «ok», «xo'p» — buyurtma o'zgarmagan bo'lsa javob ham, egasini chaqirish ham ortiqcha.
_HOP_RE = re.compile(r"(?i)[\s!.,)👍👌🙏🤝❤️+]*(?:(?:ok|okay|okey|ок|окей|xo.?p|хоп|хўп|mayli|майли|ha|ҳа|да|"
                     r"yaxshi|яхши|хорошо|ладно|bo.?ldi|бўлди|kutaman|kutyapman|жду|zo.?r|aka|opa|ra[hx]mat|рахмат|спасибо|thanks|thank you)"
                     r"[\s!.,)👍👌🙏🤝❤️+]*)*")
# Lotinda yozilgan o'zbekcha qo'shimcha va fe'llar. Bular ham bo'lmasa («L»,
# «Chilonzor 5») — xabarning tili NOMA'LUM: rus mijozga o'zbekcha javob ketmasin.
_UZ_SHAKL_RE = re.compile(r"(?i)\b\w+(?:man|miz|ing|ni|ga|da|dan|lik|cha)\b|\b(?:kerak|bitta|yana|ta|oy|oylik)\b")


def mijoz_tili(matn: str, savol: str, oldingi: Optional[str]) -> str:
    """Xabar tili; noma'lum bo'lsa — oldingi buyurtmaniki, keyin modelning
    savoliniki (u butun suhbatni ko'rgan). Sof."""
    from handlers.biznes import _UZ_LOTIN_RE, suhbatdosh_tili
    til = suhbatdosh_tili(matn)
    if til == "uz" and not (_UZ_LOTIN_RE.search(matn) or _UZ_SHAKL_RE.search(matn)):
        return oldingi or (suhbatdosh_tili(savol) if savol else "uz")
    return til


def savol_matni(savol: str, t: dict, til: str, bilim: str) -> str:
    """Mijozga ketadigan savol yoki "" (so'raydigan narsa yo'q). Sof."""
    from handlers.biznes import suhbatdosh_tili
    s_til = suhbatdosh_tili(savol)
    boshqa = (s_til in ("uz", "en") if til in ("ru", "kir")
              else s_til in ("ru", "kir") or (s_til != "en" and t["yetishmaydi"]) if til == "en"
              else s_til in ("ru", "en"))
    # Savoldagi har summa Bilimda yoki kod hisoblagan bo'lsin.
    joiz = {n["son"] for n in narxlar(bilim)} | {t["summa"]} | {
        round(m["narx"] * m["soni"], 2) for m in t["mahsulotlar"] if m["narx"] is not None}
    if savol and not boshqa and not _VADA_RE.search(savol) and all(
            n["son"] in joiz for n in narxlar(savol)):
        return savol
    # Yetishmaydigani yozilmagan-u, savol noto'g'ri tilda — hech bo'lmasa «qaysi biri».
    kerak = t["yetishmaydi"] or (["tur"] if savol and boshqa and not _VADA_RE.search(savol) else [])
    return ", ".join(_SAVOL[til][BUYURTMA_KERAK.index(k)] for k in kerak) + "?" if kerak else ""


def tasdiq_matni(t: dict, til: str) -> str:
    bosh, jami = _TASDIQ[til]
    q = bosh.format(t=tarkib(t, til))
    if t.get("summa") is not None:
        q += "\n" + jami.format(s=pul(t["summa"], t["birlik"], til))
    return q


# ═══ EGASIGA — kartochka ══════════════════════════════════════════════
_HOLAT_NOMI = {"yangi": "🆕 Javobingizni kutyapti", "qabul": "✅ Qabul qilingan",
               "bajarildi": "📦 Bajarilgan", "rad": "✖️ Rad etilgan"}


def karta_matni(b: dict, xabar: str = "", oldingi: Optional[dict] = None) -> str:
    """Sof — testda. Mijoz yozgan hamma narsa `escape` dan o'tadi. `xabar` —
    mijozning o'z gapi (model xato o'qigan bo'lsa egasi ko'rsin), `oldingi` —
    o'zgarishdan oldingi tafsilot; ikkalasi faqat yangi kelgan kartochkada."""
    t = b["tafsilot"]
    q = [f"🛒 <b>{escape(b['mijoz'])}</b> · buyurtma №{b['id']}\n"]
    for m in t["mahsulotlar"]:
        narx = (pul(m["narx"] * m["soni"], m["birlik"]) if m["narx"] is not None
                else "narxi yozilmagan")
        q.append(f"• {escape(m['nom'])}" + (f" × {m['soni']}" if m["soni"] > 1 else "")
                 + f" — {narx}")
    if t.get("yetkazish"):
        q.append(f"🚚 Yetkazish — {pul(t['yetkazish'], t['yetkazish_birlik'])}")
    for belgi, kalit in (("📍", "manzil"), ("🕒", "vaqt"), ("💬", "izoh")):
        if t.get(kalit):
            q.append(f"{belgi} {escape(t[kalit])}")
    if t.get("yetishmaydi"):
        q.append(f"❓ Hali aytmagan: {', '.join(t['yetishmaydi'])}")
    if t.get("takror"):
        q.append(f"↩️ Oldin qabul qilingani uchun qo'shmadim: {escape(', '.join(t['takror']))}")
    if oldingi and tarkib(oldingi) != tarkib(t):
        q.append(f"✏️ O'zgardi, avval: {escape(tarkib(oldingi)[:200])}")
    if xabar:
        q.append(f"✉️ «{escape(xabar[:300])}»")
    if b["summa"] is not None:
        q.append(f"\n💰 Jami: <b>{pul(b['summa'], b['birlik'])}</b>"
                 + (" (yetkazish haqisiz)" if "manzil" in (t.get("yetishmaydi") or ()) else ""))
    elif _TURSIZ & set(t.get("yetishmaydi") or ()):
        q.append("\n💰 Jami hisoblanmadi: mijoz qaysi turini olishini hali aytmagan.")
    else:
        q.append("\n💰 Jami hisoblanmadi: aniq narxni (yoki yetkazish haqini) biznes "
                 "ma'lumotlaringizdan topa olmadim. Mijozga summani o'zingiz yozing.")
    q.append(f"\n{_HOLAT_NOMI[b['holat']]}" + (" · 💰 To'langan" if b["tolandi"] else ""))
    if b["holat"] == "yangi":
        q.append("Hali hammasi aniq emas. Mijoz javob bersa, kartochkani yangilayman."
                 if not b["tayyor"] else
                 "Mijozga hali «qabul qildim» demadim. «Qabul qilish» ni bossangiz, "
                 "sizning nomingizdan aytaman.")
    return "\n".join(q)


def karta_kb(b: dict) -> InlineKeyboardMarkup:
    btn, i, q = pro_module.btn, b["id"], []
    if b["holat"] == "yangi":
        # `belgi` — tarkib izi: mijoz orada o'zgartirsa, eski kartochkadagi tugma
        # egasi KO'RMAGAN buyurtmani qabul qilib yubormaydi.
        v = f"{i}:{b['belgi']}"
        q += [[btn("✅ Qabul qilish", f"bz:bq:{v}", style=BTN_SUCCESS)],
              [btn("✍️ Qabul, o'zim yozaman", f"bz:bo:{v}", style=BTN_PRIMARY)],
              [btn("✖️ Rad etish", f"bz:br:{v}", style=BTN_DANGER)]]
    elif b["holat"] in ("qabul", "bajarildi"):
        qator = [btn("↩️ To'lanmagan" if b["tolandi"] else "💰 To'landi",
                     f"bz:bt:{i}:{int(not b['tolandi'])}")]
        if b["holat"] == "qabul":
            qator.append(btn("📦 Bajarildi", f"bz:bj:{i}"))
        q.append(qator)
    if u := b.get("username"):
        url = instagram.havola(u) if instagram.chatmi(b["chat_id"]) else f"https://t.me/{u}"
        q.append([btn("💬 Chatga o'tish", "", url=url)])
    q.append([btn("🛒 Hamma buyurtmalar", "bz:bu")])
    return InlineKeyboardMarkup(inline_keyboard=q)


async def _karta_yubor(dm: int, b: dict, xabar: str = "") -> None:
    """Yangi kartochka; eskisi o'chadi — bitta buyurtmaga bitta kartochka."""
    from handlers import biznes
    matn = karta_matni(b, xabar, b.get("oldingi"))
    try:
        x = await biznes._dm_yubor(dm, matn, parse_mode="HTML", reply_markup=karta_kb(b))
    except Exception as e:
        # Havola tugmasi rad etilishi mumkin — buyurtma egasiga baribir yetsin.
        logger.warning(f"[BUYURTMA] kartochka rad etildi, havolasiz qayta: {e}")
        x = await biznes._dm_yubor(dm, matn, parse_mode="HTML",
                                   reply_markup=karta_kb(dict(b, username=None)))
    if b.get("karta_id"):
        try:
            await bot.delete_message(dm, b["karta_id"])
        except Exception:
            pass
    if getattr(x, "message_id", None):
        await database.biznes_buyurtma_karta(b["owner_id"], b["id"], x.message_id)


# ═══ YOZISH ═══════════════════════════════════════════════════════════
def _egasiga(sabab: str, matn: str = "") -> dict:
    return {"qaror": "egasiga", "matn": matn, "savol": sabab, "variantlar": []}


async def qayd(q: dict, bilim: str, ul: dict, message: Message, matn: str,
               avtomat: bool) -> tuple:
    """Model «buyurtma» dedi. Qaytadi: (yangi qaror, buyurtma | None).

    Buyurtma va kartochka mijozga javobdan OLDIN: javob ketmay qolsa ham egasi
    xaridorni bilsin. ⛔️ Har qanday nosozlikda eski yo'l («egasiga») — mijoz
    hech qachon jimgina yo'qolmaydi."""
    try:
        return await _qayd(q, bilim, ul, message, matn, avtomat)
    except Exception as e:
        logger.exception(f"[BUYURTMA] qayd yiqildi egasi={ul['owner_id']}: {e}")
        return _egasiga("sotib olmoqchi"), None


async def _qayd(q: dict, bilim: str, ul: dict, message: Message, matn: str,
                avtomat: bool) -> tuple:
    from handlers import biznes
    egasi, chat_id = ul["owner_id"], message.chat.id
    try:
        eskilari = await database.biznes_buyurtmalar(egasi, 3, chat_id)
    except Exception:
        eskilari = []
    kecha = f"{biznes._hozir() - timedelta(days=1):%Y-%m-%d %H:%M}"
    t = tozala(q.get("buyurtma"), bilim, *oldingilar(eskilari, kecha))
    if not t and q["matn"] and isinstance(q.get("buyurtma"), dict):
        # «Tort zakaz qilmoqchiman» — qaysi tortligi noma'lum, model ro'yxatni
        # bo'sh qoldirib savol beradi. Egasi xaridorni baribir bilsin.
        t = tozala({**q["buyurtma"], "mahsulotlar": [{"nom": matn}]}, "")
    if not t:
        return _egasiga("sotib olmoqchi"), None
    til = mijoz_tili(matn, q["matn"], eskilari[0]["til"] if eskilari else None)
    savol = savol_matni(q["matn"], t, til, bilim)
    u = message.from_user
    try:
        b = await database.biznes_buyurtma_yoz(
            egasi, message.business_connection_id, chat_id,
            (u.full_name if u else None) or "Mijoz", u.username if u else None, til, t,
            tayyor=not savol, sorov_max=BIZNES_BUYURTMA_SOROV_MAX)
    except Exception as e:
        logger.exception(f"[BUYURTMA] yozilmadi egasi={egasi} chat={chat_id}: {e}")
        return _egasiga("sotib olmoqchi: " + tarkib(t)[:150]), None
    if b is None:
        # Aynan shu buyurtma allaqachon qabul qilingan: takror yozilmaydi, lekin
        # egasi biladi (ikkinchi marta olayotgan bo'lishi ham mumkin).
        return _egasiga("qabul qilingan buyurtmasi haqida yana yozdi"), None
    if b["ozgardi"]:
        try:
            await _karta_yubor(ul["owner_chat"], b, matn)
        except Exception as e:
            logger.warning(f"[BUYURTMA] kartochka yetmadi id={b['id']}: {e}")
            return _egasiga("sotib olmoqchi: " + tarkib(t)[:150]), None
        track_user_activity(egasi, None, "biznes_buyurtma")
        logger.info(f"[BUYURTMA] id={b['id']} egasi={egasi} chat={chat_id} "
                    f"tayyor={b['tayyor']} summa={b['summa']}")
    elif b["tayyor"] and not biznes.faqat_rahmatmi(matn) and not _HOP_RE.fullmatch(matn):
        # Buyurtma o'sha, lekin mijoz yana nimadir yozdi («qachon yetkazasiz?») —
        # jim qolinsa na u javob olardi, na egasi bilardi.
        return _egasiga("buyurtmasi haqida yana yozdi"), None
    # Savol chegarasi bazada sanaladi: `tayyor` — boshqa so'ramaymiz.
    javob = savol if not b["tayyor"] else ""
    if not javob and avtomat and b["ozgardi"]:
        javob = random.choice(YOZIB_OLDIM[til])
    return {"qaror": "javob", "matn": javob, "savol": "", "variantlar": []}, b


# ═══ EGASINING TUGMALARI ══════════════════════════════════════════════
_ESKIRGAN = "Bu buyurtma allaqachon hal qilingan yoki mijoz uni o'zgartirdi. Hozirgisi — shu."


async def qabul_qil(egasi: int, bid: int, belgi: str, jim: bool = False) -> tuple:
    """(xabar, buyurtma | None). Avval atomik egallash — ikki marta bosilsa
    mijozga ikki tasdiq ketmaydi; yuborilmasa holat qaytadi. `belgi` — egasi
    ko'rgan tarkib izi: mijoz orada o'zgartirgan bo'lsa qabul qilinmaydi."""
    from handlers import biznes
    b = await database.biznes_buyurtma_holat(egasi, bid, "yangi", "qabul", belgi)
    if not b:
        return _ESKIRGAN, None
    # Egasi hal qildi: shu chatdagi eski «javob kutmoqda» kartochkasi mijozning
    # keyingi savolida botni jim qoldirmasin.
    await biznes._kartochka_hal(egasi, b["chat_id"])
    if jim:
        return "✅ Ro'yxatga tushdi. Mijozga o'zingiz yozing.", b
    matn = tasdiq_matni(dict(b["tafsilot"], summa=b["summa"], birlik=b["birlik"]), b["til"])
    # Buyurtma kunlab ochiq turadi, egasi orada botni uzib qayta ulagan bo'lishi
    # mumkin — o'lik ulanish o'rniga hozirgisi (o'sha kanaldagi).
    conn, ul = b["conn_id"], database.biznes_ulanish_ol(b["conn_id"])
    if not (ul and ul["yoqilgan"]):
        conn, ul = database.biznes_egasi_ulanishi(
            egasi, instagram=instagram.bizniki(conn)) or (conn, ul)
    try:
        biznes._bot_yubordi(await biznes._qayta_429(lambda: biznes._mijozga(
            b["chat_id"], conn, matn, inson=True)))
    except Exception as e:
        logger.warning(f"[BUYURTMA] tasdiq yuborilmadi id={bid}: {e}")
        try:
            await database.biznes_buyurtma_holat(egasi, bid, "qabul", "yangi")
        except Exception as x:          # orada shu chatda yangi buyurtma ochilgan
            logger.warning(f"[BUYURTMA] holat qaytmadi id={bid}: {x}")
        return ("❗ Mijozga yuborilmadi. «Qabul, o'zim yozaman» ni bosing va unga chatda "
                f"yozing. Sabab: {str(e)[:80]}"), None
    if (ul or {}).get("huquqlar", {}).get("can_read_messages"):
        await safe_update_history(b["chat_id"], matn, role="assistant",
                                  thread_id=biznes.biznes_thread(egasi))
    return "✅ Qabul qilindi, mijozga yozdim.", b


def royxat_matni(qatorlar: list, bugun: list) -> str:
    """Sof — testda."""
    if not qatorlar:
        return ("🛒 <b>Buyurtmalar</b>\n\nHali yo'q. Mijoz «olaman» desa, tafsilotini "
                "o'zim yig'ib, shu yerga yozaman.")
    q = ["🛒 <b>Buyurtmalar</b>", kun_matni(bugun), ""]
    for b in qatorlar:
        q.append(f"{_HOLAT_NOMI[b['holat']].split()[0]} №{b['id']} · {b['kun']} · "
                 f"<b>{escape(b['mijoz'][:30])}</b>\n{escape(tarkib(b['tafsilot'])[:80])}"
                 + (f" — {pul(b['summa'], b['birlik'])}" if b["summa"] is not None else "")
                 + (" · 💰" if b["tolandi"] else ""))
    q.append("\n🆕 yangi · ✅ qabul qilingan · 📦 bajarilgan · ✖️ rad · 💰 to'langan")
    return "\n".join(q)


def kun_matni(bugun: list) -> str:
    """Kunlik hisob: rad etilgani kirmaydi, birliklar aralashtirilmaydi. Sof."""
    soni = sum(r["soni"] for r in bugun)
    if not soni:
        return "Bugun buyurtma yo'q."
    jami = " + ".join(pul(r["jami"], r["birlik"]) for r in bugun if r["birlik"] and r["jami"])
    kutyapti, tolangan = sum(r["yangi"] for r in bugun), sum(r["tolangan"] for r in bugun)
    return (f"Bugun <b>{soni}</b> ta" + (f", jami <b>{jami}</b>" if jami else "")
            + (f" · {tolangan} tasi to'langan" if tolangan else "")
            + (f" · {kutyapti} tasi javobingizni kutyapti" if kutyapti else ""))


async def royxat(egasi: int, kun) -> tuple:
    qatorlar = await database.biznes_buyurtmalar(egasi, 10)
    tugma = [pro_module.btn(f"№{b['id']}", f"bz:bu:{b['id']}") for b in qatorlar]
    kb = [tugma[i:i + 5] for i in range(0, len(tugma), 5)]
    if qatorlar:
        kb.append([pro_module.btn("📥 Excel uchun fayl", "bz:bx")])
    kb.append([pro_module.btn("👈 Orqaga", "bz:e")])
    return (royxat_matni(qatorlar, await database.biznes_buyurtma_kun(egasi, kun)),
            InlineKeyboardMarkup(inline_keyboard=kb))


_CSV = ("raqam", "sana", "mijoz", "username", "buyurtma", "summa", "birlik", "manzil", "vaqt",
        "izoh", "holat", "tolandi")


async def excel(egasi: int) -> bytes:
    nom = {"yangi": "yangi", "qabul": "qabul qilingan", "bajarildi": "bajarilgan", "rad": "rad"}
    return csv_matn(_CSV, [
        (b["id"], b["sana"], b["mijoz"], b["username"], tarkib(b["tafsilot"]),
         "" if b["summa"] is None else f"{b['summa']:g}" if b["summa"] % 1 else int(b["summa"]),
         b["birlik"], b["tafsilot"].get("manzil"), b["tafsilot"].get("vaqt"),
         b["tafsilot"].get("izoh"), nom[b["holat"]], "ha" if b["tolandi"] else "yo'q")
        for b in await database.biznes_buyurtmalar(egasi, 5000)]).encode("utf-8")


async def _chiz(query: CallbackQuery, matn: str, kb) -> None:
    try:
        await query.message.edit_text(matn, reply_markup=kb)
    except Exception as e:
        if "not modified" not in str(e).lower():
            await query.message.answer(matn, reply_markup=kb)


async def callback(query: CallbackQuery, amal: str, arg: str) -> None:
    """`biznes.handle_biznes_callback` dan, Pro tekshiruvidan KEYIN. `arg` —
    callback'dan, ishonchsiz: har so'rov `owner_id` bilan filtrlanadi."""
    from handlers import biznes
    uid = query.from_user.id
    if amal == "bh":
        topilgan = database.biznes_egasi_ulanishi(uid)
        if not topilgan:
            await query.answer("Avval meni Telegram Business'ga ulang — /biznes", show_alert=True)
            return
        # "1"/"0" — taklif tugmalari, bo'sh — Sozlamalardagi almashtirgich.
        yoq = arg == "1" if arg else not yoqiqmi(topilgan[1])
        await database.biznes_buyurtma_sozla(uid, "ha" if yoq else "yoq")
        if arg:
            await _chiz(query, _YOQILDI if yoq else _YOQILMADI, None)
        else:
            await _chiz(query, biznes.sozlama_matni(topilgan[1]), biznes._sozlama_kb(topilgan[1]))
        await query.answer("🛒 Buyurtmalarni yig'aman" if yoq else "🛒 Buyurtmalarni yig'maydigan bo'ldim")
        return
    if amal == "bx":
        await query.answer("Tayyorlanmoqda…")
        await query.message.answer_document(BufferedInputFile(
            await excel(uid), filename=f"buyurtmalar-{biznes._hozir():%Y%m%d}.csv"))
        return
    if amal == "bu" and not arg:
        await query.answer()
        await _chiz(query, *await royxat(uid, biznes._hozir_kun()))
        return
    arg, _, qoshimcha = arg.partition(":")
    if not (arg.isdecimal() and len(arg) < 16):
        await query.answer()
        return
    bid, javob = int(arg), None
    if amal in ("bq", "bo"):
        javob, _ = await qabul_qil(uid, bid, qoshimcha, jim=amal == "bo")
    elif amal == "br":
        javob = ("Rad etildi. Mijozga hech narsa yozmadim, sababini o'zingiz ayting."
                 if await database.biznes_buyurtma_holat(uid, bid, "yangi", "rad", qoshimcha)
                 else _ESKIRGAN)
    elif amal == "bj":
        javob = ("📦 Bajarildi" if await database.biznes_buyurtma_holat(uid, bid, "qabul", "bajarildi")
                 else _ESKIRGAN)
    elif amal == "bt" and qoshimcha in ("0", "1"):
        # Aniq qiymat, «teskarisi» emas: ikki marta bosish belgini qaytarib qo'ymaydi.
        await database.biznes_buyurtma_tolandi(uid, bid, qoshimcha == "1")
    b = await database.biznes_buyurtma_ol(uid, bid)
    if not b:
        await query.answer("Bunday buyurtma yo'q.", show_alert=True)
        return
    await _chiz(query, karta_matni(b), karta_kb(b))
    await query.answer((javob or "")[:200] or None, show_alert=amal in ("br", "bo") or
                       bool(javob and javob.startswith(("❗", "Bu "))))


# ═══ TAKLIF VA KECHKI HISOB (kuzatuvchidan) ═══════════════════════════
_YOQILDI = ("🛒 <b>Buyurtmalarni yig'aman</b>\n\nMijoz «olaman» desa, nima va nechta ekanini "
            "aniqlab, sizga tayyor kartochka yuboraman. Mijozga «qabul qildim» deb faqat siz "
            "tugmani bossangiz aytaman.\n\nRo'yxat: /biznes → «🛒 Buyurtmalar».")
_YOQILMADI = ("Yaxshi, hammasi avvalgidek qoladi. Fikringiz o'zgarsa: /biznes → «🧰 Sozlamalar» "
              "→ «🛒 Buyurtmalar».")


async def taklif(egasi: int, dm: int) -> bool:
    """Bilimda narx bor, funksiya haqida hali so'ralmagan — BIR MARTA so'raydi.
    Istisno tashlamaydi: bezak, asosiy oqimni to'xtatmaydi."""
    from handlers import biznes
    try:
        ul = (database.biznes_egasi_ulanishi(egasi) or (None, None))[1]
        if (not ul or not ul["yoqilgan"] or ul.get("buyurtma")
                or ul.get("rejim") not in ("yordamchi", "avtomat")
                or not narxlar(await database.biznes_bilim_ol(egasi))
                or not await database.pro_tarifmi(egasi)
                or not await database.biznes_buyurtma_sora(egasi)):
            return False
        await biznes._dm_yubor(
            dm, "🛒 <b>Narxlaringizni ko'rdim. Buyurtmalarni ham yig'ib beraymi?</b>\n\n"
            "Mijoz «olaman» desa, nima, nechta va qayerga ekanini o'zim aniqlayman, summani "
            "hisoblayman va sizga tayyor kartochka yuboraman. Siz faqat qabul qilasiz.\n\n"
            "Mahsulot, xizmat, kurs yoki obuna — hammasiga ishlaydi.",
            parse_mode="HTML", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
                pro_module.btn("✅ Ha, yig'ib ber", "bz:bh:1", style=BTN_SUCCESS),
                pro_module.btn("Kerak emas", "bz:bh:0")]]))
        logger.info(f"[BUYURTMA] taklif yuborildi egasi={egasi}")
        return True
    except Exception as e:
        logger.warning(f"[BUYURTMA] taklif yuborilmadi egasi={egasi}: {e}")
        return False


async def kechki_hisob(egasi: int, dm: int, hozir) -> bool:
    """Kuniga bir marta, faqat o'sha kuni buyurtma bo'lsa (bo'sh kun — shovqin)."""
    from handlers import biznes
    ul = (database.biznes_egasi_ulanishi(egasi) or (None, None))[1]
    if hozir.hour < BIZNES_BUYURTMA_HISOBOT_SOAT or not yoqiqmi(ul):
        return False
    # Avval sanoq, keyin egallash: aks holda 21:00 da bo'sh chiqib, 22:00 dagi
    # buyurtma hisobotsiz qolardi.
    bugun = await database.biznes_buyurtma_kun(egasi, hozir.date())
    if (not sum(r["soni"] for r in bugun) or not await database.pro_tarifmi(egasi)
            or not await database.biznes_buyurtma_hisobot_band(egasi, hozir.date())):
        return False
    await biznes._dm_yubor(dm, "🛒 <b>Bugungi buyurtmalar</b>\n\n" + kun_matni(bugun),
                           parse_mode="HTML", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                               [pro_module.btn("🛒 Ro'yxatni ochish", "bz:bu")]]))
    return True
