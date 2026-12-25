"""Biznes ilovasi (mini app) — Pro obunachining O'Z do'koni uchun API.

Panel (`web/api.py`) dan farqi: u yerda bir necha admin hamma narsani
ko'radi, bu yerda esa minglab begona odam — har biri FAQAT o'zinikini.
Shuning uchun:
  * har handler `@ega_only` (Telegram imzosi + Pro), `owner_id` faqat imzodan;
  * bu yerda SQL yo'q — hammasi `db/database.py` da va `owner_id` bilan
    filtrlangan (`tests/test_biznes_owner.py`);
  * `chat_id` so'rovdan keladi — ishonchsiz: `_mijoz()` uni egasining o'z
    kartotekasidan tasdiqlaydi.

Mahsulot va narxlar uchun ALOHIDA JADVAL YO'Q: ular egasining «Biznes
ma'lumotlari» matnidagi qatorlar (`bilim_qatorla`). Bot mijozga shu matndan
javob beradi — ikkinchi ro'yxat bo'lsa, ilovada bir narx, botda boshqasi turardi.
"""

import hashlib
import json
import logging
import re
from bisect import bisect_left, bisect_right
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from aiohttp import web

from core.config import BIZNES_BILIM_MAX
from db import database as database_module
from handlers import biznes as biznes_module
from handlers import instagram
from handlers import pro as pro_module
from web.api import BIGINT_MAX, biznes_holati
from web.auth import bir_marta, ega_only

logger = logging.getLogger(__name__)

OYLAR = ("yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust",
         "sentabr", "oktabr", "noyabr", "dekabr")
HAFTA = ("dushanba", "seshanba", "chorshanba", "payshanba", "juma", "shanba", "yakshanba")


# ══ BIZNES MA'LUMOTLARI — QATORLAR ══════════════════════════════════
_SOM = r"(?:so[ʻʼ’‘`']?m|sum|сум|сўм)"
_NARX_RE = re.compile(
    r"(?<![\d+/:.,№#-])(?P<son>\d{1,3}(?:[ \u00a0.,]\d{3})+|\d+(?:[.,]\d{1,2})?)(?![\d])"
    rf"(?:\s*(?P<birlik>(?:ming|mln|million)(?:\s*{_SOM})?|{_SOM}|\$|usd|dollar)(?![\w'’ʻ]))?",
    re.I)
_TELEFON_RE = re.compile(r"\+?998[\s\d()-]{9,}|\b\d{2}[\s-]\d{3}[\s-]\d{2}[\s-]\d{2}\b")
# Mahsulot emas, egasi haqidagi ma'lumot: (kalit, ekrandagi nom, qidiruv).
_MALUMOT = (
    ("nomi", "Nomi", re.compile(r"^\s*(?:[\w'’ʻ`]+\s+)?nomi\s*[:—–-]", re.I)),
    ("yetkazish", "Yetkazish", re.compile(r"yetkaz|dostavka|доставк", re.I)),
    ("manzil", "Manzil", re.compile(r"manzil|lokatsiya|joylash|адрес", re.I)),
    ("vaqt", "Ish vaqti", re.compile(
        r"ish\s*(?:vaqt|soat|kun)|dam olish|\d[:.]\d{2}.*(?:ishlaymiz|ochiq)"
        r"|(?:ishlaymiz|ochiq).*\d[:.]\d{2}", re.I)),
)
_SOAT_RE = re.compile(r"(\d{1,2})(?:[:.](\d{2}))?\s*(?:[-–—]|dan)\s*(\d{1,2})(?:[:.](\d{2}))?")
_TOLOV_RE = re.compile(r"to[ʻʼ’‘`']?lov|\bnaqd|оплат", re.I)
_FAKT_RE = re.compile(r"^-\s*«(?P<savol>.*)»\s*→\s*(?P<javob>.*)$")
_PREFIKS_RE = re.compile(r"^([^\d:]{2,28}:\s*)(.+)$")


def pul(son: int) -> str:
    return f"{son:,}".replace(",", " ")


def _narx_top(qator: str) -> Optional[tuple]:
    """(match, son, «so'm»|«$») — qatorda ANIQ BITTA narx bo'lsa. Ikkitasi
    bo'lsa (ulgurji/dona) — None: qaysi biri o'zgarayotganini taxmin qilmaymiz."""
    if _TELEFON_RE.search(qator):
        return None
    topilgan = []
    for m in _NARX_RE.finditer(qator):
        xom, birlik = m["son"], (m["birlik"] or "").lower()
        if re.fullmatch(r"\d+[.,]\d{1,2}", xom):
            son = float(xom.replace(",", "."))
        else:
            son = int(re.sub(r"\D", "", xom))
        if birlik.startswith("ming"):
            son *= 1_000
        elif birlik.startswith(("mln", "million")):
            son *= 1_000_000
        elif not birlik and (son < 1_000 or son % 100):
            continue                    # razmer, yil, dona — narx emas
        topilgan.append((m, round(son), "$" if birlik in ("$", "usd", "dollar") else "so'm"))
    return topilgan[0] if len(topilgan) == 1 else None


def mahsulot(qator: str) -> Optional[Dict[str, Any]]:
    """«Qishki palto — 890 000 so'm (46, 48)» → nom, narx, izoh. Mahsulotga
    o'xshamasa None: u ekranda oddiy matn qatori bo'lib qoladi. Sof."""
    topilgan = _narx_top(qator)
    if not topilgan:
        return None
    m, son, birlik = topilgan
    chet = " \t-–—:=•*·,;.()"
    nom, keyin = qator[:m.start()], qator[m.end():].strip(chet)
    if re.match(rf"{_SOM}", keyin, re.I):
        return None                     # «100 000 so'mdan oshsa…» — shart, narx emas
    izoh = ""
    if qavs := re.search(r"\(([^)]*)\)?", nom):
        izoh, nom = qavs[1].strip(), nom[:qavs.start()] + nom[qavs.end():]
    nom = re.sub(r"^\s*\d+[.)]\s*", "", nom).strip(chet)
    if not nom or len(nom) > 40 or len(nom.split()) > 5 or not re.search(r"[^\W\d_]", nom):
        return None
    return {"nom": nom, "narx": pul(son), "birlik": birlik,
            "izoh": ", ".join(q for q in (izoh, keyin) if q)[:60]}


def bilim_qatorla(bilim: str) -> List[Dict[str, Any]]:
    """Bilim matni → ekran qatorlari. `i` — matndagi haqiqiy qator raqami,
    o'zgartirish shu raqam bilan qaytadi (`bilim_tahrir`). Sof."""
    natija, faktda = [], False
    for i, xom in enumerate((bilim or "").splitlines()):
        q = xom.strip()
        if not q:
            continue
        if q == biznes_module.FAKT_SARLAVHA:
            faktda = True
            continue
        d: Dict[str, Any] = {"i": i, "matn": q}
        if faktda and (f := _FAKT_RE.match(q)):
            d.update(tur="fakt", savol=f["savol"], javob=f["javob"])
        elif kalit := next((k for k in _MALUMOT if k[2].search(q)), None):
            d.update(tur="malumot", kalit=kalit[0], nom=kalit[1])
            p = _PREFIKS_RE.match(q)
            d["prefiks"], d["qiymat"] = (p[1], p[2]) if p else ("", q)
        elif m := mahsulot(q):
            d.update(tur="mahsulot", **m)
        elif _TOLOV_RE.search(q):       # mahsulotdan KEYIN: «Kurs to'lovi 500 000 so'm» — narx
            p = _PREFIKS_RE.match(q)
            d.update(tur="malumot", kalit="tolov", nom="To'lov",
                     prefiks=p[1] if p else "", qiymat=p[2] if p else q)
        else:
            d["tur"] = "boshqa"
        natija.append(d)
    return natija


def _bir_qator(matn: Any, chegara: int = 500) -> str:
    return " ".join(str(matn if isinstance(matn, str) else "").split())[:chegara]


def _son(xom: Any) -> Optional[int]:
    raqam = re.sub(r"\D", "", str(xom if isinstance(xom, (str, int)) else ""))
    return int(raqam) if raqam and len(raqam) <= 10 and int(raqam) else None


def bilim_tahrir(bilim: str, amallar: Any) -> tuple:
    """Ekrandagi o'zgarishlar → yangi matn. (matn, xato). Sof.

    Amallar: {"i", "narx"} | {"i", "matn"} | {"i", "ochir": true} |
    {"yangi": {"nom", "narx", "izoh"}} | {"qosh": "Manzil: …"}. Narxda FAQAT
    son almashadi: egasining qolgan so'zlari (razmer, shart) o'z o'rnida qoladi."""
    q: List[Optional[str]] = list((bilim or "").splitlines())
    if not isinstance(amallar, list) or not 1 <= len(amallar) <= 60:
        return None, "O'zgarish yo'q."
    yangilar = []
    for a in amallar:
        if not isinstance(a, dict):
            return None, "So'rov noto'g'ri."
        if "yangi" in a:
            y = a["yangi"] if isinstance(a["yangi"], dict) else {}
            nom, narx, izoh = _bir_qator(y.get("nom"), 40), _son(y.get("narx")), _bir_qator(
                y.get("izoh"), 60)
            if not nom or not narx:
                return None, "Mahsulot nomi va narxini yozing."
            yangilar.append(f"{nom} — {pul(narx)} so'm" + (f" ({izoh})" if izoh else ""))
            continue
        if "qosh" in a:
            if not (matn := _bir_qator(a["qosh"])):
                return None, "Matn bo'sh."
            yangilar.append(matn)
            continue
        i = a.get("i")
        if isinstance(i, bool) or not isinstance(i, int) or not 0 <= i < len(q) or q[i] is None:
            return None, "Bunday qator yo'q. Sahifani yangilang."
        if a.get("ochir") is True:
            q[i] = None
        elif "narx" in a:
            topilgan, son = _narx_top(q[i]), _son(a["narx"])
            if not topilgan:
                return None, "Bu qatorda narx topilmadi. Sahifani yangilang."
            if not son:
                return None, "Narxni raqam bilan yozing."
            m, _, birlik = topilgan
            q[i] = (f"{q[i][:m.start()]}{pul(son)}{'' if birlik == '$' else ' '}{birlik}"
                    f"{q[i][m.end():]}")
        elif matn := _bir_qator(a.get("matn")):
            q[i] = matn
        else:
            return None, "Matn bo'sh. O'chirish uchun «O'chirish»ni bosing."
    qatorlar = [x for x in q if x is not None]
    if yangilar:
        # Eslab qolingan javoblar bloki (`FAKT_SARLAVHA`) doim oxirida qolsin.
        joy = next((k for k, x in enumerate(qatorlar)
                    if x.strip() == biznes_module.FAKT_SARLAVHA), len(qatorlar))
        while joy and not qatorlar[joy - 1].strip():
            joy -= 1
        qatorlar[joy:joy] = yangilar
    if qatorlar and qatorlar[-1].strip() == biznes_module.FAKT_SARLAVHA:
        qatorlar.pop()                  # oxirgi eslab qolingan javob o'chirildi
    matn, xato = database_module.clean_biznes_bilim("\n".join(qatorlar))
    if xato:
        return None, ("Kamida bitta ma'lumot qolsin, bot shunga tayanib javob beradi."
                      if xato == "bo'sh" else f"Saqlanmadi: {xato}.")
    return matn, None


def ish_soati(bilim: str) -> Optional[str]:
    """Do'kon ochiq vaqti «09:00-20:00» yoki None. ⚠️ `biznes_ulanish.ish_vaqti`
    EMAS — u BOT javob beradigan soatlar, odatda do'kon yopiq payti. Sof."""
    qatorlar = [d["matn"] for d in bilim_qatorla(bilim) if d.get("kalit") == "vaqt"]
    for q in qatorlar:
        for m in _SOAT_RE.finditer(q):
            bosh, oxir = int(m[1]), int(m[3])
            if bosh <= 23 and oxir <= 24 and bosh != oxir and int(m[2] or 0) < 60 > int(m[4] or 0):
                return f"{bosh:02d}:{int(m[2] or 0):02d}-{oxir % 24:02d}:{int(m[4] or 0):02d}"
    return None


# ══ BUGUN ═══════════════════════════════════════════════════════════
# Bot javobni yozgandan keyin faollik belgisi shuncha ichida tushadi (orada
# egasiga kartochka ketadi).
_JUFT_ORALIQ = timedelta(seconds=60)


def kun_voqealari(faollik: List[Dict], xabarlar: List[Dict]) -> List[Dict[str, Any]]:
    """Bot ishining har biriga — mijoz nima so'radi va bot nima dedi. Sof.

    Tarixda botning va egasining javobi bir xil (`assistant`), shuning uchun
    juftlash VAQT bo'yicha: belgi oldidagi bir daqiqadagi eng yaqin javob.
    Topilmasa `savol` yo'q — ekran faqat sonni ko'rsatadi, taxmin qilmaydi.
    ponytail: egasi aynan o'sha soniyalarda boshqa chatga yozsa adashadi;
    kerak bo'lsa `chat_messages` ga «kim yozdi» ustuni."""
    javoblar = [(x["created_at"], n) for n, x in enumerate(xabarlar) if x["role"] == "assistant"]
    vaqtlar, band, natija = [v for v, _ in javoblar], set(), []
    for f in faollik:
        d = {"vaqt": f["vaqt"], "uzat": f["tur"] == "biznes_uzatish",
             "tasdiq": f["tur"] == "biznes_yuborildi"}
        chap = bisect_left(vaqtlar, f["vaqt"] - _JUFT_ORALIQ)
        for k in range(bisect_right(vaqtlar, f["vaqt"] + timedelta(seconds=2)) - 1, chap - 1, -1):
            n = javoblar[k][1]
            if n in band:
                continue
            j = xabarlar[n]
            savol = next((x["content"] for x in reversed(xabarlar[:n])
                          if x["chat_id"] == j["chat_id"] and x["role"] == "user"), None)
            if savol:
                band.add(n)
                d.update(chat_id=j["chat_id"], savol=savol, javob=j["content"])
            break
        natija.append(d)
    return natija


def _mahalliy(dt: datetime) -> datetime:
    return dt.astimezone(database_module.TASHKENT_TZ)


def vaqt_yozuvi(dt: Optional[datetime], hozir: datetime) -> str:
    """«14:20», «kecha», «12-dekabr»."""
    if dt is None:
        return ""
    dt = _mahalliy(dt)
    farq = (hozir.date() - dt.date()).days
    return (f"{dt:%H:%M}" if farq <= 0 else "kecha" if farq == 1
            else f"{dt.day}-{OYLAR[dt.month - 1]}")


def _savol(matn: str, chegara: int = 160) -> str:
    """Mijozning oxirgi gapi — kutayotgan bir necha xabardan eng yangisi."""
    qatorlar = [q.strip() for q in (matn or "").splitlines() if q.strip()]
    q = qatorlar[-1] if qatorlar else ""
    return q if len(q) <= chegara else q[:chegara - 1].rstrip() + "…"


async def _nomlar(egasi: int) -> Dict[int, str]:
    return {m["chat_id"]: biznes_module._mijoz_nomi(m)
            for m in await database_module.biznes_mijozlar(egasi)}


@ega_only(bepulga=True)
async def men(request: web.Request):
    """Ilova ochilganda birinchi so'rov: namuna ko'rsatilsinmi yoki o'z do'konimi."""
    egasi = request["user_id"]
    javob = {"pro": request["pro"], "bot": pro_module.BOT_USERNAME or "vexonai"}
    if not request["pro"]:
        logger.info(f"[ILOVA] namuna ochildi user={egasi}")
        return web.json_response(javob)
    topilgan = database_module.biznes_egasi_ulanishi(egasi)
    ul = topilgan[1] if topilgan and topilgan[1]["yoqilgan"] else None
    ig = bool(ul) and topilgan[0].startswith("ig:")
    javob["ulangan"] = bool(ul)
    javob["holat"] = biznes_holati(
        telegram=bool(ul) and not ig, instagram=ig, pro=True,
        javob_huquqi=bool(ul and ul["huquqlar"].get("can_reply")),
        rejim=ul and ul["rejim"], avtomat_ochiq=biznes_module.BIZNES_AVTOMAT_OCHIQ)
    javob["rejim"] = ul and ul["rejim"]
    # Bosiladigan nomlar egasining Telegram tilida (`biznes._YOL`).
    javob["yol"] = biznes_module._TEG.sub("", biznes_module.sozlama_yoli(egasi))
    javob["huquqlar"] = [biznes_module.huquq_nomi(egasi, k)
                         for k in ("can_reply", "can_read_messages")]
    return web.json_response(javob)


@ega_only
async def bugun(request: web.Request):
    egasi, hozir = request["user_id"], biznes_module._hozir()
    kun = await database_module.biznes_ilova_kun(egasi, hozir.date())
    bilim = await database_module.biznes_bilim_ol(egasi)
    kutayotgan = await database_module.biznes_ilova_kutayotgan(egasi)
    nomlar = await _nomlar(egasi)
    oraliq = ish_soati(bilim)
    soatlar = [{"soni": 0, "uzat": False} for _ in range(24)]
    voqealar: Dict[int, Dict[str, Any]] = {}
    yopiqda = avto = tasdiq = 0
    for v in kun_voqealari(kun["faollik"], kun["xabarlar"]):
        t = _mahalliy(v["vaqt"])
        soatlar[t.hour]["soni"] += 1
        soatlar[t.hour]["uzat"] |= v["uzat"]
        ochiq = biznes_module.ish_vaqtimi(oraliq, t) if oraliq else None
        if not v["uzat"]:
            tasdiq += v["tasdiq"]
            avto += not v["tasdiq"]
            yopiqda += ochiq is False and not v["tasdiq"]
        if v.get("savol"):
            voqealar[t.hour] = {
                "vaqt": f"{t:%H:%M}", "ism": nomlar.get(v["chat_id"], "Mijoz"),
                "savol": " ".join(v["savol"].split())[:140],
                "javob": " ".join(v["javob"].split())[:200], "uzat": v["uzat"], "ochiq": ochiq}
    return web.json_response({
        "hozir": hozir.hour, "soatlar": soatlar, "voqealar": voqealar,
        "ochiq": [biznes_module.ish_vaqtimi(oraliq, hozir.replace(hour=h, minute=0))
                  for h in range(24)] if oraliq else None,
        "avto": avto, "tasdiq": tasdiq, "yopiqda": yopiqda,
        "sana": f"{hozir.day}-{OYLAR[hozir.month - 1]}, {HAFTA[hozir.weekday()]}",
        # Bo'sh kun ham bor (0): tashlab ketilsa grafik haqiqatdan yaxshi ko'rinardi.
        "kunlar": [{"kun": f"{k.day}-{OYLAR[k.month - 1]}", "soni": kun["kunlar"].get(k, 0)}
                   for k in (hozir.date() - timedelta(days=o) for o in range(13, -1, -1))],
        "oy": OYLAR[hozir.month - 1], "oy_javob": kun["oy_javob"], "oy_mijoz": kun["oy_mijoz"],
        "nomi": next((d["qiymat"] for d in bilim_qatorla(bilim) if d.get("kalit") == "nomi"), None),
        "bilim_bor": bool(bilim),
        "kutayotgan": [{"id": k["id"], "chat_id": str(k["chat_id"]),
                        "ism": nomlar.get(k["chat_id"], "Mijoz"), "savol": _savol(k["mijoz_matni"]),
                        "vaqt": vaqt_yozuvi(k["yaratilgan"], hozir)} for k in kutayotgan]})


# ══ MIJOZLAR ════════════════════════════════════════════════════════
PUFAK_KUN = 30
PUFAK_SONI = 4


def _sozlari(matn: str) -> List[str]:
    return re.findall(r"[^\W\d_]{3,}", biznes_module._ism_norm(matn))


def talab(mahsulotlar: List[str], mijozlar: List[Dict[str, Any]]) -> tuple:
    """Kim nimani so'ragan: (pufaklar, {chat_id: mahsulot nomi}). Sof.

    `qiziqish` — mini model yozgan erkin matn («qishki palto, 46 razmer»).
    Mos: mahsulot nomining OXIRGI so'zi uchrasa (o'zbekchada ot oxirida turadi:
    «qishki PALTO») yoki kamida ikki so'zi. Bir nechtasi mos kelsa — ko'proq
    so'zi mos kelgani. So'z boshi solishtiriladi: «paltoni», «paltosi» ham palto.
    ponytail: so'z mosligi; sinonimlar («jemper» = sviter) kerak bo'lsa model."""
    def bormi(soz: str, matn: List[str]) -> bool:
        # «ko'ylaK» + «-i» = «ko'ylaGi», «qalpoQ» → «qalpoG'i»: oxirgi undosh yumshaydi.
        yumshoq = soz[:-1] + {"k": "g", "q": "g"}.get(soz[-1], soz[-1])
        return any(x.startswith((soz, yumshoq)) for x in matn)

    nomlar = [(n, _sozlari(n)) for n in dict.fromkeys(mahsulotlar)]
    kimda: Dict[int, str] = {}
    for m in mijozlar:
        matn = _sozlari(m.get("qiziqish") or "")
        eng, ball = "", 0
        for nom, sozlar in nomlar:
            mos = sum(bormi(s, matn) for s in sozlar)
            if sozlar and (mos >= 2 or bormi(sozlar[-1], matn)) and mos > ball:
                eng, ball = nom, mos
        if not eng and any(x.startswith(("yetkaz", "dostavk")) for x in matn):
            eng = "Yetkazish"
        if eng:
            kimda[m["chat_id"]] = eng
    sanoq: Dict[str, int] = {}
    for nom in kimda.values():
        sanoq[nom] = sanoq.get(nom, 0) + 1
    tartib = sorted(sanoq.items(), key=lambda x: (-x[1], x[0]))[:PUFAK_SONI]
    return [{"nom": n, "soni": s} for n, s in tartib], kimda


@ega_only
async def mijozlar(request: web.Request):
    egasi, hozir = request["user_id"], biznes_module._hozir()
    qatorlar = await database_module.biznes_mijozlar(egasi)
    bilim = await database_module.biznes_bilim_ol(egasi)
    kutadi = {k["chat_id"]: _savol(k["mijoz_matni"]) for k in await database_module.biznes_ilova_kutayotgan(egasi)}
    yangi = [m for m in qatorlar if m["oxirgi"] and hozir - m["oxirgi"] < timedelta(days=PUFAK_KUN)]
    pufaklar, kimda = talab([d["nom"] for d in bilim_qatorla(bilim) if d["tur"] == "mahsulot"], yangi)
    # Kutayotganlar tepada; `sorted` barqaror, qolgani bazadagi tartibda (yangisi oldin).
    qatorlar = sorted(qatorlar, key=lambda m: m["chat_id"] not in kutadi)
    return web.json_response({"pufaklar": pufaklar, "mijozlar": [{
        # ⚠️ SATR: Instagram suhbat raqami 17 xonali, JS sonida oxiri buziladi.
        "chat_id": str(m["chat_id"]), "ism": biznes_module._mijoz_nomi(m),
        "tel": m.get("telefon") or "", "qiziqish": m.get("qiziqish") or "",
        "vaqt": vaqt_yozuvi(m["oxirgi"], hozir), "kut": m["chat_id"] in kutadi,
        "savol": kutadi.get(m["chat_id"], ""), "tur": kimda.get(m["chat_id"], "")} for m in qatorlar]})


async def _mijoz(request: web.Request) -> Optional[Dict[str, Any]]:
    """Manzildagi `chat_id` — faqat shu egasining kartotekasidagi mijoz."""
    xom = request.match_info["chat_id"]
    if not re.fullmatch(r"-?\d{1,19}", xom):
        return None
    return await biznes_module._kartotekadan(request["user_id"], int(xom))


def _yoq() -> web.Response:
    return web.json_response({"error": "Bunday mijoz topilmadi."}, status=404)


async def _tana(request: web.Request) -> Dict[str, Any]:
    """So'rov tanasi. ⛔️ NUL va yarim emoji (yolg'iz surrogat) — butunlay rad:
    Postgres ularni yozmaydi, Telegram esa yuboradi, ya'ni xabar mijozga ketib,
    tarixga yozilmay qolardi (2026-12-25)."""
    try:
        d = await request.json()
        matn = json.dumps(d, ensure_ascii=False)
        matn.encode()
    except Exception:
        return {}
    return d if isinstance(d, dict) and "\\u0000" not in matn else {}


def _raqam(x: Any) -> bool:
    """Savol raqami: BIGINT ichidagi musbat son (kattasi bazada 500 berardi)."""
    return isinstance(x, int) and not isinstance(x, bool) and 0 < x <= BIGINT_MAX


@ega_only
async def mijoz(request: web.Request):
    egasi, hozir = request["user_id"], biznes_module._hozir()
    if not (m := await _mijoz(request)):
        return _yoq()
    cid = m["chat_id"]
    suhbat = await database_module.biznes_ilova_suhbat(egasi, cid)
    savol = next((k for k in await database_module.biznes_ilova_kutayotgan(egasi)
                  if k["chat_id"] == cid), None)
    holat = await database_module.biznes_chat_holati(egasi, cid)
    topilgan = database_module.biznes_egasi_ulanishi(egasi, instagram=instagram.chatmi(cid))
    ul = topilgan[1] if topilgan and topilgan[1]["yoqilgan"] else None
    havola = biznes_module._havola(m)
    if savol:
        # Tayyor javoblar: tanlov variantlari yoki botning qoralamasi.
        tayyor = savol["variantlar"] or (
            [savol["loyiha"]] if savol["holat"] == "kutmoqda" and savol["loyiha"] else [])
        savol = {"id": savol["id"], "matn": _savol(savol["mijoz_matni"], 200),
                 "vaqt": vaqt_yozuvi(savol["yaratilgan"], hozir), "tayyor": tayyor[:3],
                 "qoralama": savol["holat"] == "kutmoqda" and savol["variantlar"] is None}
    return web.json_response({
        "ism": biznes_module._mijoz_nomi(m), "tel": m.get("telefon") or "",
        "qiziqish": m.get("qiziqish") or "",
        "havola": havola if havola.startswith("https://") else "",
        "kanal": biznes_module._kanal(cid), "savol": savol,
        # Telegram faqat 24 soat ichida yozgan mijozga javob yozdiradi.
        "yozsa_boladi": bool(savol) or biznes_module._necha_oldin(m.get("oxirgi"))[1],
        # Chat kaliti faqat bot o'zi javob beradigan rejimda ma'noga ega.
        "bot_yoniq": (not holat["ochirilgan"]) if ul and ul["rejim"] == "avtomat" else None,
        "suhbat": [{"mijoz": x["role"] == "user", "matn": x["content"][:2000],
                    "kun": "Bugun" if (k := vaqt_yozuvi(x["created_at"], hozir))[2:3] == ":"
                    else k.capitalize(),
                    "soat": f"{_mahalliy(x['created_at']):%H:%M}"} for x in suhbat]})


@ega_only
@bir_marta
async def javob_yubor(request: web.Request):
    if not (m := await _mijoz(request)):
        return _yoq()
    d = await _tana(request)
    lid = d.get("id")
    if not isinstance(d.get("matn"), str) or not (lid is None or _raqam(lid)):
        return web.json_response({"error": "So'rov noto'g'ri."}, status=400)
    ketdi, xulosa, sora = await biznes_module.ilovadan_javob(
        request["user_id"], m["chat_id"], d["matn"], lid)
    if not ketdi:
        return web.json_response({"error": xulosa}, status=409)
    return web.json_response({"ok": True, "eslab": sora})


@ega_only
@bir_marta
async def eslab(request: web.Request):
    d = await _tana(request)
    if not _raqam(d.get("id")):
        return web.json_response({"error": "So'rov noto'g'ri."}, status=400)
    ok, xulosa = await biznes_module.ilovadan_eslab(request["user_id"], d["id"], d.get("ha") is True)
    return web.json_response({"ok": True} if ok else {"error": xulosa}, status=200 if ok else 409)


@ega_only
async def bot_kaliti(request: web.Request):
    if not (m := await _mijoz(request)):
        return _yoq()
    yoniq = (await _tana(request)).get("yoniq")
    if not isinstance(yoniq, bool):
        return web.json_response({"error": "So'rov noto'g'ri."}, status=400)
    await database_module.biznes_chat_ochir(request["user_id"], m["chat_id"], not yoniq)
    return web.json_response({"ok": True, "yoniq": yoniq})


@ega_only
@bir_marta
async def excel(request: web.Request):
    if not await biznes_module.mijozlar_faylini_yubor(request["user_id"]):
        return web.json_response(
            {"error": "Fayl yuborilmadi. Botni bloklamaganingizni tekshiring."}, status=502)
    return web.json_response({"ok": True})


# ══ BIZNESIM ════════════════════════════════════════════════════════
def _versiya(bilim: str) -> str:
    return hashlib.sha256((bilim or "").encode()).hexdigest()[:16]


def _biznesim(bilim: str) -> Dict[str, Any]:
    return {"versiya": _versiya(bilim), "qatorlar": bilim_qatorla(bilim),
            "belgi": len(bilim or ""), "chegara": BIZNES_BILIM_MAX}


@ega_only
async def biznesim(request: web.Request):
    return web.json_response(_biznesim(await database_module.biznes_bilim_ol(request["user_id"])))


def _eskirgan(bilim: str) -> web.Response:
    return web.json_response({"error": "Ma'lumotlar boshqa joyda o'zgargan. Yangisi "
                              "yuklandi, o'zgarishni qayta kiriting.",
                              "yangi": _biznesim(bilim)}, status=409)


@ega_only
async def biznesim_yoz(request: web.Request):
    egasi, d = request["user_id"], await _tana(request)
    if not isinstance(d.get("versiya"), str):
        return web.json_response({"error": "So'rov noto'g'ri."}, status=400)
    bilim = await database_module.biznes_bilim_ol(egasi)
    # Qator raqamlari ekrandagi matnga tegishli: orada botda o'zgargan bo'lsa,
    # boshqa mahsulotning narxi almashib ketardi.
    if d["versiya"] != _versiya(bilim):
        return _eskirgan(bilim)
    matn, xato = bilim_tahrir(bilim, d.get("amallar"))
    if xato:
        return web.json_response({"error": xato}, status=400)
    # Tekshiruv yozuvning o'zida ham: ikki oyna bir lahzada saqlashi mumkin.
    if not await database_module.biznes_bilim_yoz(egasi, matn, eski=bilim):
        return _eskirgan(await database_module.biznes_bilim_ol(egasi))
    logger.info(f"[ILOVA] biznes ma'lumotlari egasi={egasi} belgi={len(matn)}")
    return web.json_response(_biznesim(matn))


def register(app: web.Application) -> None:
    r = app.router
    r.add_get("/api/ega/men", men)
    r.add_get("/api/ega/bugun", bugun)
    r.add_get("/api/ega/mijozlar", mijozlar)
    r.add_get("/api/ega/mijoz/{chat_id}", mijoz)
    r.add_post("/api/ega/mijoz/{chat_id}/javob", javob_yubor)
    r.add_post("/api/ega/mijoz/{chat_id}/bot", bot_kaliti)
    r.add_post("/api/ega/eslab", eslab)
    r.add_post("/api/ega/excel", excel)
    r.add_get("/api/ega/biznesim", biznesim)
    r.add_post("/api/ega/biznesim", biznesim_yoz)
