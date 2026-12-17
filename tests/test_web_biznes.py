"""Web panel — «Biznes egalari» (Odamlar → Biznes va profil ichidagi blok).
Ishga tushirish: python tests/test_web_biznes.py

Tarmoq, baza va Telegram kerak emas — `database` chaqiruvlari soxta.
⚠️ Soxtalar REAL funksiyalar qaytaradigan kalitlarni qaytaradi
(`biznes_panel_egalar` / `biznes_panel_ega` dagi SELECT, `biznes_ekran_stat`
dagi dict) — CLAUDE.md: soxta haqiqiy shakldan ko'chiriladi.

Eng muhimlari:
  * [1] holat jadvali — panel «ishlayapti» desa bot ham javob beradi;
  * [5] mintaqasiz `yangilangan` UTC deb o'qiladi (aks holda 5 soat siljiydi);
  * [8] Instagram kaliti hech qachon javobga chiqmaydi;
  * [11] profil bloki eskirgan javobni boshqa odamning profiliga chizmaydi.
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _manba import js_kod, kod

os.environ["BOT_TOKEN"] = "123456:TEST-TOKEN-FOR-WEB-BIZNES"

import asyncio
import datetime
import json
import pathlib
import re

from aiohttp.test_utils import TestClient, TestServer

import web
from web import api, auth
from db import database as db
from handlers import biznes as biznes_module

ROOT = pathlib.Path(__file__).resolve().parent.parent
UTC = datetime.timezone.utc


def check(n, nom, shart):
    assert shart, f"[{n}] {nom} — YIQILDI"
    print(f"[{n}] {nom} OK")


# ── Soxta baza ────────────────────────────────────────────────────
# `biznes_panel_egalar()` SELECT ustunlari bilan bir xil kalitlar.
def ega(owner_id, **k):
    q = {"owner_id": owner_id, "telegram": True, "instagram": False,
         "javob_huquqi": True, "rejim": "avtomat",
         # ⚠️ Mintaqasiz — `biznes_ulanish.yangilangan` TIMESTAMP (UTC).
         "yangilangan": datetime.datetime(2026, 12, 17, 6, 0),
         "tg_ism": f"Ega {owner_id}", "username": None, "pro": True,
         "javob": 0, "uzatish": 0, "kutayotgan": 0, "mijozlar": 0,
         "tozalash_boshi": None}
    q.update(k)
    return q


EGALAR = [
    ega(1, javob=5, mijozlar=3),
    ega(2, javob=40, uzatish=2, mijozlar=9),
    ega(3, telegram=False, tozalash_boshi=datetime.datetime(2026, 12, 15, 10, 0, tzinfo=UTC)),
    ega(4, pro=False, tozalash_boshi=datetime.datetime(2026, 12, 16, 10, 0, tzinfo=UTC)),
    ega(5, javob_huquqi=False, rejim="yordamchi",
        # Faol ega — tozalash qatori qolib ketgan bo'lsa ham ko'rsatilmaydi.
        tozalash_boshi=datetime.datetime(2026, 12, 16, 10, 0, tzinfo=UTC)),
]

# `biznes_panel_ega()` qaytaradigan dict.
EGA_TAFSILOT = {
    "ulanishlar": [
        {"instagram": False, "yoqilgan": True,
         "huquqlar": {"can_reply": True, "can_read_messages": False},
         "rejim": "avtomat", "ish_vaqti": "09:00-18:00", "avto_belgi": True,
         "kutish_soniya": 30, "pauza_soat": 3,
         "yangilangan": datetime.datetime(2026, 12, 17, 6, 0), "ig_username": None},
        {"instagram": True, "yoqilgan": False,
         "huquqlar": {"can_reply": True, "can_read_messages": True},
         "rejim": "avtomat", "ish_vaqti": None, "avto_belgi": True,
         "kutish_soniya": 30, "pauza_soat": 3,
         "yangilangan": datetime.datetime(2026, 12, 1, 6, 0), "ig_username": "dokon"},
    ],
    "bilim": 0, "uslub": True, "uslub_egasi": False, "namuna_jami": 42,
    "oy_javob": 300, "oy_uzatish": 12, "mijozlar": 50, "faol_mijozlar": 20,
    "pauza": 2, "ochirilgan": 1, "kutayotgan": 0, "tozalash_boshi": None,
}
EKRAN = {"javob": 7, "uzatish": 1, "tahrirsiz": 9, "yuborilgan": 12}
CHAQIRUV = []


def soxta_baza(ega_bormi=True, ekran=None):
    async def biznes_panel_egalar():
        return [dict(e) for e in EGALAR]

    async def biznes_panel_ega(owner_id):
        CHAQIRUV.append(("ega", owner_id))
        # Ataylab kalit qo'shilgan: real funksiya uni o'qimaydi ham,
        # lekin endpoint dict'ni ko'r-ko'rona uzatsa — 8-tekshiruv ushlaydi.
        return {**EGA_TAFSILOT, "token": "IGSIR-123"} if ega_bormi else None

    async def biznes_ekran_stat(owner_id, kun):
        CHAQIRUV.append(("ekran", owner_id, kun))
        return dict(ekran or EKRAN)

    async def biznes_javobsizlar(dan, gacha, owner_id=None):
        CHAQIRUV.append(("javobsiz", dan, gacha, owner_id))
        return [{"chat_id": i, "owner_id": owner_id, "content": "MIJOZ MATNI",
                 "created_at": None, "tg_ism": None, "username": None} for i in range(3)]

    async def pro_tarifmi(uid):
        return True

    for nom, fn in list(locals().items()):
        if nom in ("ega_bormi", "ekran", "nom", "fn"):
            continue
        setattr(db, nom, fn)


async def main():
    # [1] Holat jadvali — botning o'z shartlari, eng yomonidan.
    h = api.biznes_holati
    asos = dict(telegram=True, instagram=False, pro=True, javob_huquqi=True,
                rejim="avtomat", avtomat_ochiq=True)
    jadval = [
        ({}, "ishlayapti"),
        ({"telegram": False}, "uzilgan"),
        ({"telegram": False, "instagram": True}, "ishlayapti"),
        ({"pro": False}, "pro_yoq"),
        ({"telegram": False, "pro": False}, "uzilgan"),
        ({"javob_huquqi": False}, "huquq_yoq"),
        ({"javob_huquqi": False, "rejim": "yordamchi"}, "huquq_yoq"),
        ({"javob_huquqi": False, "rejim": "buyruq"}, "huquq_yoq"),
        # Kuzatuv rejimi hech kimga yozmaydi — huquq kerak emas.
        ({"javob_huquqi": False, "rejim": "kuzatuv"}, "ishlayapti"),
        ({"avtomat_ochiq": False}, "avtomat_yopiq"),
        ({"avtomat_ochiq": False, "rejim": "yordamchi"}, "ishlayapti"),
        ({"pro": False, "avtomat_ochiq": False}, "pro_yoq"),
    ]
    xato = [(o, kut, h(**{**asos, **o})) for o, kut in jadval if h(**{**asos, **o}) != kut]
    check(1, f"holat jadvali ({len(jadval)} holat)", not xato)
    check(2, "har holatning panel lug'atida nomi bor",
          all(f"{k}:" in (ROOT / "web" / "static" / "soz.js").read_text(encoding="utf-8")
              for k in api.BIZNES_HOLATLARI))

    soxta_baza()

    async def ha(uid):
        return True
    web.huquq_bormi = ha
    auth.huquq_bormi = ha
    sarlavha = {"Cookie": f"{auth.COOKIE_NAME}={auth.sessiya_yasa(1)}"}
    biznes_module.BIZNES_AVTOMAT_OCHIQ = True

    async with TestClient(TestServer(web.build_app())) as c:
        # [3] Cookie'siz yopiq.
        for yol in ("/api/biznes", "/api/biznes/1"):
            r = await c.get(yol)
            assert r.status == 401, f"{yol} cookie'siz ochiq: {r.status}"
        check(3, "ikkala endpoint cookie'siz 401", True)

        # [4] Ro'yxat: muammolilar tepada, eng yomoni birinchi; keyin
        #     bugun eng ko'p ishlagani.
        d = await (await c.get("/api/biznes", headers=sarlavha)).json()
        tartib = [(e["user_id"], e["holat"]) for e in d["egalar"]]
        check(4, f"tartib: muammolilar tepada, keyin faolroq ({tartib})",
              tartib == [(3, "uzilgan"), (4, "pro_yoq"), (5, "huquq_yoq"),
                         (2, "ishlayapti"), (1, "ishlayapti")])

        # [5] Mintaqasiz vaqt UTC: 06:00 UTC = 11:00 Toshkent.
        birinchi = next(e for e in d["egalar"] if e["user_id"] == 1)
        check(5, f"yangilangan UTC deb o'qiladi ({birinchi['yangilangan']})",
              birinchi["yangilangan"] == "2026-12-17T11:00:00+05:00")

        # [6] Rejim nomi botdagi bilan bir xil; tozalash faqat uzilgan /
        #     Pro'sizda (3 kun — `BIZNES_TOZALASH_KUN`).
        from core.config import BIZNES_TOZALASH_KUN
        boyicha = {e["user_id"]: e for e in d["egalar"]}
        check(6, "rejim nomi botniki; tozalash sanasi faqat uzilgan/Pro'sizda",
              birinchi["rejim_nomi"] == biznes_module.REJIM_NOMI["avtomat"][0]
              and boyicha[3]["tozalash"] == api._sana(
                  datetime.datetime(2026, 12, 15, 10, 0, tzinfo=UTC)
                  + datetime.timedelta(days=BIZNES_TOZALASH_KUN))
              and boyicha[4]["tozalash"] is not None
              and boyicha[5]["tozalash"] is None and birinchi["tozalash"] is None)

        # [7] Avtomat bot bo'ylab o'chsa — avtomatdagi ega ishlamaydi.
        biznes_module.BIZNES_AVTOMAT_OCHIQ = False
        d = await (await c.get("/api/biznes", headers=sarlavha)).json()
        biznes_module.BIZNES_AVTOMAT_OCHIQ = True
        holatlar = {e["user_id"]: e["holat"] for e in d["egalar"]}
        check(7, "avtomat o'chiq: avtomatdagilar «avtomat_yopiq», yordamchi o'zgarmaydi",
              holatlar[1] == holatlar[2] == "avtomat_yopiq" and holatlar[5] == "huquq_yoq"
              and d["avtomat_ochiq"] is False)

        # [8] Bitta ega: maxfiy narsa javobga chiqmaydi — kalit ham,
        #     mijozning matni ham.
        CHAQIRUV.clear()
        r = await c.get("/api/biznes/77", headers=sarlavha)
        matn = await r.text()
        b = json.loads(matn)
        check(8, "kalit va mijoz matni javobda yo'q",
              r.status == 200 and "IGSIR" not in matn and "MIJOZ MATNI" not in matn
              and "token" not in matn)

        # [9] Holat va raqamlar: Telegram yoqilgan + can_reply → ishlayapti;
        #     Instagram uzilgan; foiz 9/12 = 75; javobsiz 3; huquq nomlari botniki.
        tg, ig = b["ulanishlar"]
        check(9, "tafsilot: holat, foiz, javobsiz, ulanishlar",
              b["ega"] is True and b["holat"] == "ishlayapti" and b["rejim"] == "avtomat"
              and b["oy"]["tahrirsiz_foiz"] == 75 and b["oy"]["qoralama"] == 12
              and b["hozir"] == {"javobsiz": 3, "javobsiz_kop": False, "kutayotgan": 0,
                                 "pauza": 2, "ochirilgan": 1}
              and tg["turi"] == "telegram" and tg["yoqilgan"] is True
              and [x["nom"] for x in tg["huquqlar"]] == [
                  biznes_module.HUQUQ_NOMI["can_reply"], biznes_module.HUQUQ_NOMI["can_read_messages"]]
              and [x["bor"] for x in tg["huquqlar"]] == [True, False]
              and ig["turi"] == "instagram" and ig["yoqilgan"] is False
              and ig["ig_username"] == "dokon"
              and tg["yangilangan"] == "2026-12-17T11:00:00+05:00"
              and b["bilim"] == {"belgi": 0, "max": __import__("core.config", fromlist=["x"]).BIZNES_BILIM_MAX})

        # [10] Bot bilan BIR XIL so'rovlar: «javob kutayotgan» — «💼 Biznes»
        #      mavzusidagi holat blokining sharti (24 soat, 0 daqiqa), kun —
        #      Toshkent kuni.
        bugun = datetime.datetime.now(api.TIMEZONE).date()
        check(10, f"bot bilan bir xil shartlar ({CHAQIRUV})",
              ("javobsiz", 24 * 60, 0, 77) in CHAQIRUV and ("ekran", 77, bugun) in CHAQIRUV)

        # [10a] Qoralama yo'q — foiz `null` («0%» emas); ega emas — `ega:false`, 200.
        soxta_baza(ekran={"javob": 0, "uzatish": 0, "tahrirsiz": 0, "yuborilgan": 0})
        b0 = await (await c.get("/api/biznes/77", headers=sarlavha)).json()
        soxta_baza(ega_bormi=False)
        r = await c.get("/api/biznes/78", headers=sarlavha)
        yoq = await r.json()
        r400 = await c.get("/api/biznes/abc", headers=sarlavha)
        check("10a", "qoralamasiz foiz null; ega emas — 200 ega:false; yomon ID — 400",
              b0["oy"]["tahrirsiz_foiz"] is None and r.status == 200
              and yoq == {"ega": False} and r400.status == 400)

    # [11] Panel: profil bloki eskirgan javobni boshqa profilga chizmaydi,
    #      ro'yxat qatori profilni ochadi va bosib turish menyusi ishlaydi.
    js = js_kod((ROOT / "web" / "static" / "panel.js").read_text(encoding="utf-8"))
    blok = js[js.index("function biznesBlok(uid)"):]
    blok = blok[:blok.index("\n  }\n")]
    check(11, "biznesBlok uOchiq bilan solishtiradi; bz-rows profilga va menyuga ulangan",
          "uOchiq.user_id !== uid" in blok
          and re.search(r'"j-xatolar", "bz-rows"\]\.forEach', js)
          and re.search(r'\["urows", "s-top", "bz-rows"\]\.forEach', js)
          and "biznesBlok(d.user_id)" in js
          and "biznesYukla()" in js[js.index("function odamlarEkran"):][:200])

    # [11a] panel.html'da bitta id ikki marta yo'q. ⚠️ Biznes ro'yxati avval
    #       `b-rows` deb nomlangan edi — u tarqatma ro'yxatining id'si, va
    #       `$("b-rows")` birinchisini qaytargani uchun tarqatmalar Biznes
    #       varag'iga chizilardi. Hech bir test buni ko'rmasdi.
    html = (ROOT / "web" / "static" / "panel.html").read_text(encoding="utf-8")
    html = re.sub(r"<!--.*?-->", "", html, flags=re.S)
    idlar = re.findall(r'\bid="([^"]+)"', html)
    takror = sorted({i for i in idlar if idlar.count(i) > 1})
    check("11a", f"panel.html'da takror id yo'q ({len(idlar)} ta id)", not takror)

    # [12] Faqat o'qish: yangi endpointlar GET, va Biznes SQL'ida Instagram
    #      kalitiga tegilmaydi.
    manba = kod(ROOT / "db" / "database.py")
    fn = manba[manba.index("async def biznes_panel_ega("):]
    fn = fn[:fn.index("\n@with_db_retry")]
    royxat = manba[manba.index("async def biznes_panel_egalar("):]
    royxat = royxat[:royxat.index("\n@with_db_retry")]
    yollar = kod(ROOT / "web" / "api.py")
    check(12, "faqat GET; SQL'da `token` yo'q",
          'add_get("/api/biznes", biznes_egalar)' in yollar
          and 'add_get("/api/biznes/{user_id}", biznes_ega)' in yollar
          and not re.search(r'add_(post|delete|put)\("/api/biznes', yollar)
          and "token" not in fn and "token" not in royxat)

    print("\nweb biznes: barcha tekshiruvlar o'tdi (14/14).")


if __name__ == "__main__":
    asyncio.run(main())
