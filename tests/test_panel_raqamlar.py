"""Paneldagi RAQAMLAR bir-biriga mos kelishini tekshiradi.

Bu fayl jonli shikoyatdan tug'ildi. Telefondan olingan bitta ekranda
quyidagilar bir vaqtda turardi:

    «Pro obunachilar 2»          (yuqoridagi KPI)
    «Pro 1 · Premium 1 · Bepul 228»  (tarif doirasi)
    «230 ta · 2 tasi Pro»        (Foydalanuvchilar sarlavhasi)
    «24 soatdagi so'rovlar 150»  (KPI)
    «121+11+5+4+1 = 142»         (So'rov turlari ustunlari)

Hech biri ochiqdan-ochiq «xato» emasdi — har bir raqam o'z so'rovida
to'g'ri edi. Muammo ta'riflarning uchta boshqa-boshqa bo'lganida:
adminni sanaydimi, bloklanganni sanaydimi, qaysi turlarni sanaydi.
Admin bunday farqni ko'rsa butun paneldagi raqamga ishonmay qoladi.

Shuning uchun bu yerdagi tekshiruvlar SQL ning MATNINI o'qiydi: baza
ham, tarmoq ham kerak emas, lekin ta'rif ikkinchi marta yozilsa darhol
yiqiladi. Qolgan tekshiruvlar — sof funksiyalar (muddat chegarasi,
foiz, yig'indi).

Ishga tushirish:  PYTHONIOENCODING=utf-8 python tests/test_panel_raqamlar.py
"""

import datetime
import os
import pathlib
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _manba import kod
os.environ.setdefault("BOT_TOKEN", "123456:TEST-TOKEN-FOR-PANEL-NUMBERS")

from core.config import (LIMIT_IZOHI, LIMIT_NOMI, PLAN_LIMITS,  # noqa: E402
                         TARIF_NOMI, TARIF_RANGI)
from db import database as db  # noqa: E402
from web import api  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
TASHKENT = datetime.timezone(datetime.timedelta(hours=5))
UTC = datetime.timezone.utc


def _funksiya(manba: str, nom: str) -> str:
    """Faylning shu funksiyasi tanasi — keyingi `async def` gacha."""
    bosh = manba.index(f"async def {nom}(")
    keyingi = manba.find("\nasync def ", bosh + 1)
    return manba[bosh:keyingi if keyingi > 0 else len(manba)]


def main() -> None:
    dbs = kod(ROOT / "db" / "database.py")

    # ── 1) Tarif ta'rifi BITTA JOYDA ────────────────────────────
    # Uchta so'rov «Pro nima?» degan savolga javob beradi:
    # foydalanuvchilar jadvalidagi chip, tarif doirasi va KPI. Ilgari
    # uchtasi uch xil edi va aynan shu «2 / 1+1 / 2» ni bergan.
    assert '_PRO_SHART = ' in dbs and '_FREE_SHART = ' in dbs and '_BAN_SHART = ' in dbs, \
        "tarif shartlari yagona nom sifatida ajratilmagan"
    for nom in ("list_users", "activity_stats", "daily_report_stats"):
        tana = _funksiya(dbs, nom)
        assert "_PRO_SHART" in tana or "_FREE_SHART" in tana or "_TARIF_SHARTI" in tana, \
            f"{nom} tarifni O'ZI ta'riflayapti — ikkinchi nusxa"
    # Qo'lda yozilgan nusxa qaytib kelmasin.
    nusxa = re.findall(r"COALESCE\(plan_type,'free'\)\s*<>\s*'free'", dbs)
    assert len(nusxa) == 1, (
        f"«pro» ta'rifi {len(nusxa)} marta yozilgan — bittasi bo'lishi kerak "
        "(_PRO_SHART)")
    print("[1] tarif ta'rifi bitta joyda, uchala so'rov ham o'shandan OK")

    # ── 2) ADMIN HECH QAYERDA SANALMAYDI ────────────────────────
    # ⚠️ `daily_report_stats()` ilgari adminlarni sanardi,
    # `activity_stats()` esa sanamasdi — ya'ni bitta ekranning
    # yuqorisi va pasti bir-biriga mos kelmasdi va farq aynan
    # admin edi.
    tana = _funksiya(dbs, "daily_report_stats")
    sanoqlar = re.findall(r"\)\s+AS\s+(\w+)", tana)
    kutilgan = {"new_users", "total_users", "active_users", "pro_users",
                "prev_actions", "active_7d", "pro_expiring"}
    assert kutilgan <= set(sanoqlar), f"sanoq nomlari o'zgargan: {sanoqlar}"
    # Har bir odam sanog'i `_ODDIY_USER` bilan yopilgan bo'lsin.
    # (`sales`, `stars`, `errors` — to'lov va xato jadvallari, odam
    # sanog'i emas, shuning uchun ro'yxatda yo'q.)
    for nom in kutilgan:
        joy = tana.index(f"AS {nom}")
        parcha = tana[:joy].rsplit("(SELECT", 1)[-1]
        assert "_ODDIY_USER" in parcha, (
            f"«{nom}» sanog'i adminlarni ham qo'shib sanayapti:\n{parcha[:200]}")
    print("[2] daily_report_stats ning har bir odam sanog'i adminlarsiz OK")

    # ── 3) «FAOL» va «JAMI» — IKKI BOSHQA SAVOL ─────────────────
    # 230 — ro'yxatdagi hamma odam; 49 — oxirgi 7 kunda yozganlar.
    # Panelda ikkalasi ham bor va ikkalasi ham «faol» deb atalardi.
    html = (ROOT / "web" / "static" / "panel.html").read_text(encoding="utf-8")
    korinadigan = re.sub(r"<!--.*?-->", "", html, flags=re.S)
    assert "Faol foydalanuvchilar. Adminlar sanoqqa kirmaydi." not in korinadigan, (
        "tarif doirasidagi son «faol» deb atalgan — u JAMI foydalanuvchi")
    assert "Faol (7 kun)" in korinadigan, "«faol» ta'rifi ekrandan yo'qolgan"
    assert "_ODDIY_USER" in _funksiya(dbs, "activity_stats"), \
        "jami sanog'i adminlarni qo'shib sanayapti"
    print("[3] «jami» va «faol (7 kun)» ekranda ajratilgan OK")

    # ── 4) YIG'INDI = UMUMIY SON ────────────────────────────────
    # `actions` KPI si tur kesimining O'ZIDAN hisoblanadi, ya'ni
    # ular ta'rifan mos keladi — ikki alohida so'rov emas.
    assert "out['actions'] = sum(" in tana, (
        "«24 soatdagi so'rovlar» hali ham alohida so'rovdan hisoblanyapti")
    # ⚠️ Faqat SO'ROV MATNI tekshiriladi, izohlar emas: shu funksiyaning
    # ustida «na `LIMIT 5`, na tur filtri» degan izoh turibdi va u
    # o'z o'rnida. Izohni ushlab testni yiqitish — bu loyihada
    # to'rt marta takrorlangan xato.
    kesim_sorovi = tana.split("turlar = await conn.fetch(", 1)[1].split("''')", 1)[0]
    assert "LIMIT" not in kesim_sorovi, "tur kesimi hali ham kesilgan"
    assert "= ANY(" not in kesim_sorovi, "tur kesimi hali ham filtrlangan"
    # Notanish tur — `yangi_tur`. `start` 2026-11-05 dan `ACTIVITY_TYPES` da
    # (nomi bor), ya'ni u endi «Boshqa» emas — o'z ustuni bo'ladi.
    kesim = [("text_message", 121), ("guest_text_message", 11),
             ("voice_message", 5), ("photo_message", 4),
             ("file_task", 1), ("yangi_tur", 8)]
    ustunlar = api._turlar(kesim)
    assert sum(u["soni"] for u in ustunlar) == 150, ustunlar
    assert ustunlar[-1] == {"nom": "Boshqa", "soni": 8, "boshqa": True}, ustunlar
    start = api._turlar([("text_message", 2), ("start", 3)])
    assert {"nom": "Botni ochdi (/start)", "soni": 3} in start, start
    print("[4] tur ustunlari yig'indisi umumiy songa teng OK")

    # ── 5) «-10.7%» — bir xil uzunlikdagi ikki oraliq ────────────
    # ⚠️ Ikkalasi ham AYLANMA oyna (24 soat va undan oldingi 24
    # soat), ya'ni mintaqa vaqti bu hisobga umuman ta'sir qilmaydi.
    assert "INTERVAL '48 hours'" in tana and "INTERVAL '24 hours'" in tana
    assert api._foiz(150 - 168, 168, 1) == -10.7
    assert api._foiz(168 - 150, 150, 1) == 12.0
    # Kecha nol bo'lsa «+100%» — yolg'on. O'zgarish ko'rsatilmaydi.
    assert api._foiz(5, 0, 1) is None
    # «0%» va «ma'lumot yo'q» aralashmasin.
    assert api._foiz(0, 10, 1) == 0.0
    print("[5] o'zgarish foizi teng uzunlikdagi ikki oraliqdan hisoblanadi OK")

    # ── 6) ⭐ PROMOKOD MUDDATI — TOSHKENT KUNINING OXIRI ─────────
    # ⚠️ Ilgari sana UTC yarim tuniga tushardi, ya'ni panel uni
    # «21.09.2026 05:00» deb ko'rsatardi va kod tanlangan kunning
    # deyarli hammasida ALLAQACHON o'lik bo'lardi. Bu faqat
    # ko'rinish emas edi: `redeem_promo()` ham o'sha lahzani
    # tekshiradi.
    kelasi = (datetime.datetime.now(TASHKENT) + datetime.timedelta(days=30)).date()
    spec, xato = db.clean_promo_spec("TEST", 7, 5, kelasi.isoformat())
    assert not xato, xato
    # ⚠️ KUN — butun son bo'lib qoladi. `kun` o'zgaruvchisi muddat sanasi uchun
    # qayta ishlatilgan edi: muddatli kod `days INT` ustuniga datetime yozishga
    # urinib, panelda 500 berardi (87567f2 dan beri muddatli promokod
    # yaratib bo'lmagan; soxta `create_promo_code` turni bilmaydi).
    assert spec[1] == 7 and type(spec[1]) is int, f"kun buzildi: {spec[1]!r}"
    muddat = spec[3].astimezone(TASHKENT)
    assert (muddat.date(), muddat.hour, muddat.minute, muddat.second) == \
        (kelasi, 23, 59, 59), muddat
    # Tanlangan kunning 23:59:59 da kod HALI ISHLAYDI…
    oxiri = datetime.datetime.combine(kelasi, datetime.time(23, 59, 59),
                                      tzinfo=TASHKENT)
    assert spec[3] >= oxiri, "kod tanlangan kun tugamasdan o'lik bo'lib qoladi"
    # …ertasi kuni 00:00:00 da esa yo'q.
    ertasi = datetime.datetime.combine(kelasi + datetime.timedelta(days=1),
                                       datetime.time(0, 0, 0), tzinfo=TASHKENT)
    assert spec[3] < ertasi, "kod ertangi kunga o'tib ketdi"
    # O'tgan sana — darhol o'lik kod, rad etiladi.
    _s, x = db.clean_promo_spec("TEST", 7, 5, "2020-01-01")
    assert x, "o'tgan sanali kod qabul qilindi"
    print("[6] promokod Toshkent vaqti bilan kun oxirida tugaydi OK")

    # ── 7) MUDDATSIZ PRO «tugaydiganlar» ga tushmaydi ───────────
    # `premium_until IS NULL` — muddati yo'q, ya'ni tugamaydi ham.
    assert "premium_until IS NOT NULL" in tana, (
        "muddatsiz Pro «7 kunda tugaydi» sanog'iga tushib ketishi mumkin")
    print("[7] muddatsiz Pro «7 kunda tugaydi» sanog'iga kirmaydi OK")

    # ── 8) PANEL «Pro» DEGANDA `pro` YOZADI ─────────────────────
    # ⚠️ Eng qimmat topilma: `set_user_premium()` ning standart tarifi
    # `'premium'` edi — CHEKSIZ limitli alohida tarif. Ya'ni
    # paneldagi «Pro berish · 7 kun» tugmasi odamga cheksiz limit
    # berardi, Limitlar ekrani esa uni umuman boshqara olmasdi.
    imzo = re.search(r"async def set_user_premium\(.*?\) -> None:", dbs, re.S).group(0)
    assert "plan: str = 'pro'" in imzo, f"standart tarif hali 'pro' emas: {imzo}"
    assert set(TARIF_NOMI) == set(PLAN_LIMITS), (
        f"tarif nomlari va limitlar ro'yxati ajralib ketgan: "
        f"{set(TARIF_NOMI) ^ set(PLAN_LIMITS)}")
    assert set(TARIF_RANGI) == set(TARIF_NOMI) | {"ban"}
    print("[8] «Pro berish» endi `pro` yozadi, tariflar yagona ro'yxatda OK")

    # ── 9) Limit izohlari ro'yxat bilan bir xil kalitda ─────────
    assert set(LIMIT_IZOHI) == set(LIMIT_NOMI), (
        f"izohsiz limit bor: {set(LIMIT_NOMI) - set(LIMIT_IZOHI)}")
    assert set(LIMIT_NOMI) <= set(PLAN_LIMITS["free"]), "limit kaliti PLAN_LIMITS da yo'q"
    print("[9] har limitning nomi ham, izohi ham bor OK")

    # ── 10) Audit tafsiloti odam tilida, lekin XOM QIYMAT YO'QOLMAYDI ──
    holatlar = [
        ("set_premium", "inf", "Muddatsiz"),
        ("set_premium", "30", "30 kun"),
        ("set_premium", "sovga 30 kun", "Sovg'a · 30 kun"),
        ("set_plan", "free", "Bepul"),
        ("limit_change", "free.points = 500", "Bepul · Kunlik ballar → 500"),
        ("limit_change", "pro.files = asl", "Pro · Fayl yaratish → asl qiymat"),
        ("create_promo", "BEHRUZ 7d x1", "BEHRUZ · 7 kun · 1 marta"),
        ("send_promo", "BEHRUZ -> 1 ta", "BEHRUZ · 1 kishiga yuborildi"),
        ("send_referral", "3 ta", "3 kishiga yuborildi"),
        ("referral_config", "3 ta -> 7 kun", "3 do'st → 7 kun Pro"),
        ("broadcast", "segment=all yuborildi=5 xato=0", "Hammaga · 5 kishiga yetdi"),
        ("maintenance", "yoqildi + matn", "Yoqildi · matn yangilandi"),
        ("cancel_broadcast", "#3", "Tarqatma #3"),
    ]
    for amal, xom, kutilgan_matn in holatlar:
        chiqdi = api._tafsilot(amal, xom)
        assert chiqdi == kutilgan_matn, f"{amal}: {chiqdi!r} != {kutilgan_matn!r}"
    # ⚠️ Qoidaga tushmagan qiymat XOM holda chiqadi — jimgina
    # yo'qolib ketishi auditda eng yomon xatti-harakat.
    assert api._tafsilot("set_premium", "kutilmagan") == "kutilmagan"
    assert api._tafsilot("bilib_bolmaydigan", "x=1") == "x=1"
    assert api._tafsilot("set_plan", None) is None
    print("[10] audit tafsiloti odam tilida, notanish qiymat yo'qolmaydi OK")

    # ── 11) Sana — ISO, formatlash panelda ──────────────────────
    # Bitta sana uch joyda uch xil uzunlikda ko'rsatiladi («bugun»,
    # «2 soat oldin», «14.09, 21:34»), ya'ni serverdan tayyor satr
    # kelsa panel uni qaytadan ajratishga majbur bo'lardi.
    iso = api._sana(datetime.datetime(2026, 9, 14, 16, 34, tzinfo=UTC))
    assert iso == "2026-09-14T21:34:00+05:00", iso
    assert api._sana(None) is None and api._sana("2026") is None
    print("[11] sanalar Toshkent siljishi bilan ISO bo'lib keladi OK")

    # ── 12) ⭐ `CONCURRENTLY` PARAMETRSIZ CHAQIRILSIN ────────────
    # `CREATE INDEX CONCURRENTLY` tranzaksiya blokida ishlamaydi.
    # asyncpg `conn.execute(sql)` ni ARGUMENTSIZ chaqirilganda oddiy
    # so'rov protokoli bilan yuboradi va tranzaksiya ochmaydi; parametr
    # qo'shilsa tayyorlangan so'rovga o'tadi va Postgres "cannot run
    # inside a transaction block" beradi.
    #
    # Bu jonli bazasiz ko'rinmaydi — testlarda baza soxta. Shuning uchun
    # qoida MANBA MATNIDAN o'qiladi.
    import pathlib
    import re as _re
    db_matn = kod(pathlib.Path(__file__).resolve().parent.parent
               / "db" / "database.py")
    for chaqiruv in _re.findall(r"conn\.execute\(\s*f?\"[^\"]*CONCURRENTLY[^\"]*\"[^)]*\)",
                                db_matn):
        assert chaqiruv.rstrip().endswith('")'), (
            "CONCURRENTLY parametr bilan chaqirilgan — asyncpg uni "
            "tranzaksiyada yuboradi va Postgres rad etadi: " + chaqiruv)
    # ⛔️ Yiqilgan CONCURRENTLY YAROQSIZ indeks qoldiradi, `IF NOT EXISTS`
    # esa uni «bor» deb o'tkazadi — indeks abadiy yaroqsiz qoladi.
    i = db_matn.index("async def _indeks_yarat(")
    tana = db_matn[i:db_matn.index("\nasync def ", i + 1)]
    assert "indisvalid" in tana and "DROP INDEX CONCURRENTLY" in tana, (
        "_indeks_yarat yaroqsiz indeksni tanimaydi")
    assert "except Exception" in tana and "logger.warning" in tana, (
        "indeks xatosi jim yutilyapti — indekssiz bot SEKIN ishlaydi va "
        "buni hech narsa aytmaydi")
    print("[12] CONCURRENTLY parametrsiz, yaroqsiz indeks qayta quriladi OK")

    # ── 13) «Kvotani tiklash» HAMMA kunlik sanoqni tiklaydi ──────
    # Panel «Bugungi sanoqlar nolga tushirilsinmi? Foydalanuvchi bugungi
    # limitini qaytadan to'liq oladi» deb so'raydi, funksiya esa faqat ballni
    # (`daily_requests_used`) nollardi: «Fayl 2/2», «Rasm 3/3» o'z joyida
    # qolar, odam yana rad etilar, auditda esa «Kvota tiklandi» turardi.
    import asyncio
    from contextlib import asynccontextmanager
    from core.config import DAILY_COUNTERS

    class _Ulanish:
        sorovlar = []

        async def execute(self, sql, *a):
            _Ulanish.sorovlar.append(sql)

    class _Hovuz:
        @asynccontextmanager
        async def acquire(self):
            yield _Ulanish()

    asl_hovuz, db.pool = db.pool, _Hovuz()
    try:
        asyncio.run(db.reset_user_quota(5))
    finally:
        db.pool = asl_hovuz
    sql = _Ulanish.sorovlar[0]
    assert "daily_requests_used = 0" in sql
    yoq = [ustun for ustun, _sana, _kalit in DAILY_COUNTERS.values() if f"{ustun} = 0" not in sql]
    assert not yoq, f"«Kvotani tiklash» bu sanoqlarni tiklamaydi: {yoq}"
    print("[13] kvotani tiklash: ball va hamma kunlik sanoq (fayl, rasm, …) nolga tushadi OK")

    print("\npanel raqamlari: barcha tekshiruvlar o'tdi (13/13).")


if __name__ == "__main__":
    main()
