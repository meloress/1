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
    rf"(?:\s*(?P<birlik>(?:ming|минг|тыс|mln|million|млн)\b\.?(?:\s*{_SOM})?|{_SOM}|\$|usd\b|dollar|{_YULDUZ}))?",
    re.I)
_TELEFON_RE = re.compile(r"\+?998[\s\d()-]{9,}|\b\d{2}[\s-]\d{3}[\s-]\d{2}[\s-]\d{2}\b")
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
    """Bilimdagi har narx: {"son", "birlik", "sozlar", "yetkazish"}. `sozlar` —
    shu narxga tegishli bo'lak (oldingi narxdan shu narxgacha). Sof."""
    natija = []
    for qator in (bilim or "").splitlines():
        qator = _TELEFON_RE.sub(" ", qator)
        topilgan = []
        for m in _NARX_RE.finditer(qator):
            xom, b = m["son"], (m["birlik"] or "").lower()
            son = (float(xom.replace(",", ".")) if re.fullmatch(r"\d+[.,]\d{1,2}", xom)
                   else int(re.sub(r"\D", "", xom)))
            if b.startswith(("ming", "минг", "тыс")):
                son *= 1_000
            elif b.startswith(("mln", "million", "млн")):
                son *= 1_000_000
            elif not b and not m["oldin"] and (son < 1_000 or son % 100):
                continue                    # razmer, yil, dona — narx emas
            birlik = ("$" if m["oldin"] or b.startswith(("$", "usd", "dollar"))
                      else "⭐" if re.match(_YULDUZ, b, re.I) else "so'm")
            topilgan.append((m, son, birlik))
        for i, (m, son, birlik) in enumerate(topilgan):
            bosh = topilgan[i - 1][0].end() if i else 0
            oxir = topilgan[i + 1][0].start() if i + 1 < len(topilgan) else len(qator)
            # «80 000 — futbolka»: nomi narxdan keyin.
            sozlar = _sozlar(qator[bosh:m.start()]) or _sozlar(qator[m.end():oxir])
            natija.append({"son": son, "birlik": birlik, "sozlar": sozlar,
                           "yetkazish": bool(_YETKAZ_RE.search(qator[:m.start()]))})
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
    return next((n for b, n in ball if b[1] and b == eng and abs(n["son"] - narx) < 0.01), None)


def _bir(x: Any, chegara: int) -> str:
    return " ".join(x.split())[:chegara] if isinstance(x, str) else ""


_TURSIZ = {"tur", "muddat"}


def tozala(xom: Any, bilim: str, olingan: set = frozenset()) -> Optional[Dict[str, Any]]:
    """Modelning `buyurtma` obyekti → tekshirilgan tafsilot yoki None (hech
    narsa yo'q). `summa` None — kamida bitta narx noma'lum. `olingan` — qabul
    qilingan buyurtmadagi (nom, soni): «yana ko'ylak ham» da model eskisini ham
    qo'shib yuborsa, o'sha narsa ikki marta sanalmaydi. Sof."""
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
        soni = m.get("soni")
        if isinstance(soni, bool) or not isinstance(soni, int) or not 1 <= soni <= 10_000:
            soni = 1
        n = _narx_top(nom, m.get("narx"), royxat)
        narsalar.append({"nom": nom, "soni": soni, "narx": n["son"] if n else None,
                         "birlik": n["birlik"] if n else None})
    if not narsalar:
        return None
    narsalar = [n for n in narsalar if (n["nom"].lower(), n["soni"]) not in olingan] or narsalar
    # Manzilsiz yetkazish haqi qo'shilmaydi: mijoz o'zi olib ketishi ham mumkin.
    y = _raqam(xom.get("yetkazish")) if _bir(xom.get("manzil"), 200) else 0
    yetkazish = next((n for n in royxat if y and n["yetkazish"] and n["son"] == y), None)
    birliklar = {n["birlik"] for n in narsalar} | ({yetkazish["birlik"]} if yetkazish else set())
    summa = birlik = None
    kerak = xom.get("yetishmaydi")
    yetishmaydi = [k for k in BUYURTMA_KERAK if k in kerak] if isinstance(kerak, list) else []
    # Turi hali noma'lum bo'lsa model o'zi bittasini tanlab qo'yishi mumkin
    # («tort» → Medovik, 180 000) — bunday summa taxmin, hisoblanmaydi.
    if len(birliklar) == 1 and None not in birliklar and not _TURSIZ & set(yetishmaydi):
        birlik = birliklar.pop()
        summa = round(sum(n["narx"] * n["soni"] for n in narsalar)
                      + (yetkazish["son"] if yetkazish else 0), 2)
    return {"mahsulotlar": narsalar, "yetkazish": yetkazish["son"] if yetkazish else None,
            "yetkazish_birlik": yetkazish["birlik"] if yetkazish else None,
            "manzil": _bir(xom.get("manzil"), 200), "vaqt": _bir(xom.get("vaqt"), 100),
            "izoh": _bir(xom.get("izoh"), 200), "summa": summa, "birlik": birlik,
            "yetishmaydi": yetishmaydi}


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
    "aytmagan bo'lsa bo'sh; soni; narx — BITTASINING shu turi uchun "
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
                  "hali bajarilmagan", "bajarildi": "bajarilgan", "rad": "egasi rad etgan"}


def tarkib(t: dict, til: str = "uz") -> str:
    """«3 ta Futbolka L, 1 ta Shim». Bitta bo'lsa sonsiz: «Pro 1 oy». Sof."""
    q = []
    for m in t.get("mahsulotlar") or []:
        s = m["soni"]
        q.append(m["nom"] if s == 1 else f"{s} ta {m['nom']}" if til == "uz"
                 else f"{s} та {m['nom']}" if til == "kir" else f"{m['nom']} × {s}")
    return ", ".join(q)


def mijoz_bloki(qatorlar: list) -> str:
    """Shu suhbatdoshning buyurtmalari — «buyurtmam qayerda» ga javob manbai. Sof."""
    if not qatorlar:
        return ""
    q = ["\n\n[SHU SUHBATDOSHNING BUYURTMALARI — holati so'ralsa shundan javob ber; bu yerda "
         "yozilmaganini (qachon yetadi, hozir qayerda) o'ylab topma — «egasiga». «buyurtma» "
         "faqat u yangi narsa so'rasa yoki TASDIQLANMAGANINI o'zgartirsa. Tasdiqlanmaganiga "
         "qo'shsa — to'liq ro'yxatni yoz; QABUL QILINGANIGA qo'shsa — mahsulotlar va "
         "yetkazishga FAQAT yangisini yoz, eskisini takrorlama (manzil o'sha)]"]
    for b in qatorlar:
        t = b["tafsilot"]
        q.append(f"№{b['id']} ({b['kun']}): {tarkib(t)}"
                 + (f", {pul(b['summa'], b['birlik'])}" if b["summa"] is not None else "")
                 + (f", manzil {t['manzil']}" if t.get("manzil") else "")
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
# Rus mijozga model ba'zan o'zbekcha savol yozadi (eval 1/3) — o'rniga shu.
_SAVOL_RU = {"razmer": "какой размер", "manzil": "куда доставить", "muddat": "на какой срок",
             "tur": "какой вариант", "kun va soat": "на какой день и время"}
# Model savol o'rniga tasdiq yoki va'da yozsa — ketmaydi.
_VADA_RE = re.compile(r"(?i)qabul qil|rasmiylashtir|tasdiqla|қабул қил|принят|оформ|confirm|"
                      r"yozaman|aytaman|напишу|отвечу|\begasi")


def tasdiq_matni(t: dict, til: str) -> str:
    bosh, jami = _TASDIQ[til]
    q = bosh.format(t=tarkib(t, til))
    if t.get("summa") is not None:
        q += "\n" + jami.format(s=pul(t["summa"], t["birlik"], til))
    return q


# ═══ EGASIGA — kartochka ══════════════════════════════════════════════
_HOLAT_NOMI = {"yangi": "🆕 Javobingizni kutyapti", "qabul": "✅ Qabul qilingan",
               "bajarildi": "📦 Bajarilgan", "rad": "✖️ Rad etilgan"}


def karta_matni(b: dict) -> str:
    """Sof — testda. Mijoz yozgan hamma narsa `escape` dan o'tadi."""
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
    if b["summa"] is not None:
        q.append(f"\n💰 Jami: <b>{pul(b['summa'], b['birlik'])}</b>")
    elif _TURSIZ & set(t.get("yetishmaydi") or ()):
        q.append("\n💰 Jami hisoblanmadi: mijoz qaysi turini olishini hali aytmagan.")
    else:
        q.append("\n💰 Jami hisoblanmadi: narxni biznes ma'lumotlaringizdan topa olmadim. "
                 "Mijozga summani o'zingiz yozing.")
    q.append(f"\n{_HOLAT_NOMI[b['holat']]}" + (" · 💰 To'langan" if b["tolandi"] else ""))
    if b["holat"] == "yangi":
        q.append("Mijozdan yetishmaganini so'rayapman, javob bersa shu kartochkani yangilayman."
                 if not b["tayyor"] else
                 "Mijozga hali «qabul qildim» demadim. «Qabul qilish» ni bossangiz, "
                 "sizning nomingizdan aytaman.")
    return "\n".join(q)


def karta_kb(b: dict) -> InlineKeyboardMarkup:
    btn, i, q = pro_module.btn, b["id"], []
    if b["holat"] == "yangi":
        q += [[btn("✅ Qabul qilish", f"bz:bq:{i}", style=BTN_SUCCESS)],
              [btn("✍️ O'zim yozaman", f"bz:bo:{i}", style=BTN_PRIMARY),
               btn("✖️ Rad etish", f"bz:br:{i}", style=BTN_DANGER)]]
    elif b["holat"] in ("qabul", "bajarildi"):
        qator = [btn("↩️ To'lanmagan" if b["tolandi"] else "💰 To'landi", f"bz:bt:{i}")]
        if b["holat"] == "qabul":
            qator.append(btn("📦 Bajarildi", f"bz:bj:{i}"))
        q.append(qator)
    if u := b.get("username"):
        url = instagram.havola(u) if instagram.chatmi(b["chat_id"]) else f"https://t.me/{u}"
        q.append([btn("💬 Chatga o'tish", "", url=url)])
    q.append([btn("🛒 Hamma buyurtmalar", "bz:bu")])
    return InlineKeyboardMarkup(inline_keyboard=q)


async def _karta_yubor(dm: int, b: dict) -> None:
    """Yangi kartochka; eskisi o'chadi — bitta buyurtmaga bitta kartochka."""
    from handlers import biznes
    try:
        x = await biznes._dm_yubor(dm, karta_matni(b), parse_mode="HTML", reply_markup=karta_kb(b))
    except Exception as e:
        # Havola tugmasi rad etilishi mumkin — buyurtma egasiga baribir yetsin.
        logger.warning(f"[BUYURTMA] kartochka rad etildi, havolasiz qayta: {e}")
        x = await biznes._dm_yubor(dm, karta_matni(b), parse_mode="HTML",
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
    from handlers import biznes
    egasi, chat_id = ul["owner_id"], message.chat.id
    try:
        olingan = {(m["nom"].lower(), m["soni"])
                   for x in await database.biznes_buyurtmalar(egasi, 3, chat_id)
                   if x["holat"] == "qabul" for m in x["tafsilot"]["mahsulotlar"]}
    except Exception:
        olingan = set()
    t = tozala(q.get("buyurtma"), bilim, olingan)
    if not t and q["matn"] and isinstance(q.get("buyurtma"), dict):
        # «Tort zakaz qilmoqchiman» — qaysi tortligi noma'lum, model ro'yxatni
        # bo'sh qoldirib savol beradi. Egasi xaridorni baribir bilsin.
        t = tozala({**q["buyurtma"], "mahsulotlar": [{"nom": matn}]}, "")
    if not t:
        return _egasiga("sotib olmoqchi"), None
    savol = q["matn"] if q["matn"] and not _VADA_RE.search(q["matn"]) else ""
    til = biznes.suhbatdosh_tili(matn)
    if savol and til == "ru" and not re.search("[а-яё]", savol, re.I):
        savol = ", ".join(_SAVOL_RU[k] for k in t["yetishmaydi"] or ["tur"]) + "?"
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
            await _karta_yubor(ul["owner_chat"], b)
        except Exception as e:
            logger.warning(f"[BUYURTMA] kartochka yetmadi id={b['id']}: {e}")
            return _egasiga("sotib olmoqchi: " + tarkib(t)[:150]), None
        track_user_activity(egasi, None, "biznes_buyurtma")
        logger.info(f"[BUYURTMA] id={b['id']} egasi={egasi} chat={chat_id} "
                    f"tayyor={b['tayyor']} summa={b['summa']}")
    # Savol chegarasi bazada sanaladi: `tayyor` — boshqa so'ramaymiz.
    javob = savol if not b["tayyor"] else ""
    if not javob and avtomat and b["ozgardi"]:
        javob = random.choice(YOZIB_OLDIM[til])
    return {"qaror": "javob", "matn": javob, "savol": "", "variantlar": []}, b


# ═══ EGASINING TUGMALARI ══════════════════════════════════════════════
async def qabul_qil(egasi: int, bid: int, jim: bool = False) -> tuple:
    """(xabar, buyurtma | None). Avval atomik egallash — ikki marta bosilsa
    mijozga ikki tasdiq ketmaydi; yuborilmasa holat qaytadi."""
    from handlers import biznes
    b = await database.biznes_buyurtma_holat(egasi, bid, "yangi", "qabul")
    if not b:
        return "Bu buyurtma allaqachon hal qilingan.", None
    if jim:
        return "✅ Ro'yxatga tushdi. Mijozga o'zingiz yozing.", b
    matn = tasdiq_matni(dict(b["tafsilot"], summa=b["summa"], birlik=b["birlik"]), b["til"])
    try:
        biznes._bot_yubordi(await biznes._qayta_429(lambda: biznes._mijozga(
            b["chat_id"], b["conn_id"], matn, inson=True)))
    except Exception as e:
        logger.warning(f"[BUYURTMA] tasdiq yuborilmadi id={bid}: {e}")
        try:
            await database.biznes_buyurtma_holat(egasi, bid, "qabul", "yangi")
        except Exception as x:          # orada shu chatda yangi buyurtma ochilgan
            logger.warning(f"[BUYURTMA] holat qaytmadi id={bid}: {x}")
        return ("❗ Mijozga yuborilmadi. «O'zim yozaman» ni bosing va unga chatda "
                f"yozing. Sabab: {str(e)[:80]}"), None
    ul = database.biznes_ulanish_ol(b["conn_id"]) or {}
    if ul.get("huquqlar", {}).get("can_read_messages"):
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
    if not (arg.isdigit() and len(arg) < 16):
        await query.answer()
        return
    bid, javob = int(arg), None
    if amal in ("bq", "bo"):
        javob, _ = await qabul_qil(uid, bid, jim=amal == "bo")
    elif amal == "br":
        javob = ("Rad etildi. Mijozga hech narsa yozmadim, sababini o'zingiz ayting."
                 if await database.biznes_buyurtma_holat(uid, bid, "yangi", "rad")
                 else "Bu buyurtma allaqachon hal qilingan.")
    elif amal == "bj":
        javob = ("📦 Bajarildi" if await database.biznes_buyurtma_holat(uid, bid, "qabul", "bajarildi")
                 else "Bu buyurtma allaqachon hal qilingan.")
    elif amal == "bt":
        await database.biznes_buyurtma_tolandi(uid, bid)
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
    if not await database.biznes_buyurtma_hisobot_band(egasi, hozir.date()):
        return False
    bugun = await database.biznes_buyurtma_kun(egasi, hozir.date())
    if not sum(r["soni"] for r in bugun):
        return False
    await biznes._dm_yubor(dm, "🛒 <b>Bugungi buyurtmalar</b>\n\n" + kun_matni(bugun),
                           parse_mode="HTML", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                               [pro_module.btn("🛒 Ro'yxatni ochish", "bz:bu")]]))
    return True
