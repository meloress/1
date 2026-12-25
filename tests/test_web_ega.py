"""Biznes ilovasi (`web/ega.py`) uchun qo'lda ishga tushiriladigan tekshiruv.
Ishga tushirish: python tests/test_web_ega.py

Tarmoq ham, baza ham kerak emas. Nimani qo'riqlaydi — bu API hamma
foydalanuvchiga OCHIQ (panel esa faqat adminlarga):
  1) imzosiz, bloklangan va Pro'siz odam do'kon ma'lumotiga yetmaydi;
  2) panel cookie'si bu yerda kalit bo'lmaydi;
  3) begona mijoz (`chat_id`) va begona savol (`id`) ochilmaydi;
  4) narx tahriri faqat sonni almashtiradi, eskirgan sahifa yozmaydi;
  5) bitta savolga ikki marta javob ketmaydi;
  6) buzuq so'rov (NUL, yarim emoji, ulkan son) 400 — xabar yuborilmasdan oldin.
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ⚠️ Import'dan OLDIN: core.config tokenni modul yuklanganda o'qiydi.
os.environ["BOT_TOKEN"] = "123456:TEST-TOKEN-FOR-WEB-EGA"

import asyncio
import hashlib
import hmac
import inspect
import re
import time
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from urllib.parse import urlencode

from aiohttp.test_utils import TestClient, TestServer

import web
from tests._manba import css_kod, js_kod, kod
from web import auth, ega
from handlers import biznes as b

PRO, BEPUL, BLOK, BEGONA = 501, 502, 503, 504
EGASI = {PRO, BEPUL, BEGONA}     # superadminlar: ilova yopiq paytda faqat ular kiradi
HOZIR = datetime.now(timezone.utc)
BILIM = ("Do'kon nomi: Nafosat kiyim\n"
         "Qishki palto — 890 000 so'm (46, 48 razmer)\n"
         "Jun sviter — 320 ming (kulrang)\n"
         "Krossovka 60$\n"
         "Ulgurji 500 000, donasi 600 000 so'm\n"
         "2019-yildan ishlaymiz\n"
         "Ish vaqti: har kuni 09:00-20:00\n"
         "Tel: +998 90 123 45 67\n"
         "\n"
         f"{b.FAKT_SARLAVHA}\n"
         "- «rangi qanaqa?» → Qora va kulrang.")


def imzo(user_id: int, buzuq: bool = False) -> dict:
    m = {"auth_date": str(int(time.time())), "user": '{"id":%d,"first_name":"T"}' % user_id}
    check = "\n".join(f"{k}={m[k]}" for k in sorted(m))
    kalit = hmac.new(b"WebAppData", os.environ["BOT_TOKEN"].encode(), hashlib.sha256).digest()
    h = "0" * 64 if buzuq else hmac.new(kalit, check.encode(), hashlib.sha256).hexdigest()
    return {"X-Telegram-Init-Data": urlencode({**m, "hash": h})}


def sof_funksiyalar():
    q = {d["i"]: d for d in ega.bilim_qatorla(BILIM)}
    assert (q[1]["nom"], q[1]["narx"], q[1]["izoh"]) == ("Qishki palto", "890 000", "46, 48 razmer")
    assert q[2]["narx"] == "320 000" and q[3]["birlik"] == "$"
    # Ikki narxli qator, telefon va yil mahsulot EMAS: taxmin bilan narx almashmasin.
    assert [q[i]["tur"] for i in (4, 5, 7)] == ["boshqa"] * 3, [q[i] for i in (4, 5, 7)]
    assert q[0]["kalit"] == "nomi" and q[6]["kalit"] == "vaqt" and q[10]["tur"] == "fakt"
    # To'lov usuli — ma'lumot, lekin narxi bor qator mahsulotligicha qoladi.
    t = ega.bilim_qatorla("To'lov naqd yoki karta orqali\nKurs to'lovi 500 000 so'm\nTo'lov: karta")
    assert [d["tur"] for d in t] == ["malumot", "mahsulot", "malumot"] and t[0]["kalit"] == "tolov", t
    assert (t[2]["prefiks"], t[2]["qiymat"]) == ("To'lov: ", "karta"), t
    assert ega.ish_soati(BILIM) == "09:00-20:00"
    assert ega.ish_soati("2019-yildan ishlaymiz") is None
    print("[1] matn qatorlari: mahsulot, ma'lumot, eslab qolingan javob — OK")

    matn, xato = ega.bilim_tahrir(BILIM, [{"i": 1, "narx": "950000"}, {"i": 3, "narx": "65"},
                                          {"yangi": {"nom": "Sharf", "narx": "75 000", "izoh": ""}}])
    assert xato is None, xato
    eski, yangi = BILIM.splitlines(), matn.splitlines()
    assert yangi[1] == "Qishki palto — 950 000 so'm (46, 48 razmer)" and yangi[3] == "Krossovka 65$"
    assert yangi[2] == eski[2] and yangi[4:8] == eski[4:8], "tegilmagan qator o'zgardi"
    # Yangi mahsulot «eslab qolingan javoblar» blokidan OLDIN turadi.
    assert yangi.index("Sharf — 75 000 so'm") < yangi.index(b.FAKT_SARLAVHA)
    for yomon in ([], "x", [{"i": 99, "narx": "5000"}], [{"i": True, "narx": "5000"}], [{"i": 1, "narx": ""}],
                  [{"i": 4, "narx": "5000"}], [{"i": 1, "matn": "  "}], [{"yangi": {"nom": "A"}}], [7],
                  [{"i": 1, "ochir": True}, {"i": 1, "narx": "5000"}]):
        assert ega.bilim_tahrir(BILIM, yomon)[0] is None, yomon
    assert ega.bilim_tahrir("Palto 5000 so'm", [{"i": 0, "ochir": True}])[0] is None
    assert b.FAKT_SARLAVHA not in ega.bilim_tahrir(BILIM, [{"i": 10, "ochir": True}])[0]
    print("[2] tahrir: faqat son almashadi, yaroqsiz amal hech narsa yozmaydi — OK")

    t = HOZIR.replace(microsecond=0)
    x = lambda cid, rol, matn, s: {"chat_id": cid, "role": rol, "content": matn, "created_at": t + timedelta(seconds=s)}
    v = ega.kun_voqealari(
        [{"tur": "biznes_avtojavob", "vaqt": t + timedelta(seconds=5)},
         {"tur": "biznes_uzatish", "vaqt": t + timedelta(seconds=9)},
         {"tur": "biznes_avtojavob", "vaqt": t + timedelta(hours=2)}],
        [x(11, "user", "palto?", 0), x(12, "user", "ulgurji?", 1), x(11, "assistant", "890 ming", 3),
         x(12, "assistant", "aniqlayman", 8)])
    assert [(d.get("savol"), d.get("javob"), d["uzat"]) for d in v] == [
        ("palto?", "890 ming", False), ("ulgurji?", "aniqlayman", True), (None, None, False)], v
    print("[3] kun lentasi: savol o'z javobi bilan juftlanadi, topilmasa taxmin yo'q — OK")

    m = lambda cid, q: {"chat_id": cid, "qiziqish": q}
    pufak, kimda = ega.talab(["Qishki palto", "Oq ko'ylak"], [
        m(1, "paltoni ulgurji"), m(2, "oq ko'ylagi 44"), m(3, "yetkazib berish"), m(4, None), m(5, "qishki etik")])
    assert kimda == {1: "Qishki palto", 2: "Oq ko'ylak", 3: "Yetkazish"}, kimda
    assert sum(p["soni"] for p in pufak) == 3
    print("[4] talab: «paltoni», «ko'ylagi» ham topiladi, «qishki etik» palto emas — OK")


async def api():
    bilim = {PRO: BILIM}
    yozildi, ochirildi, yuborildi, band, poyga = [], [], [], set(), []

    async def tartib(uid): return uid in (PRO, BEGONA)
    async def blok(uid): return uid == BLOK
    async def superadmin(uid): return uid in EGASI
    # Kalitlar haqiqiy `SELECT` dagidek (`biznes_mijozlar`, `biznes_ilova_kutayotgan`).
    MIJOZ = {"chat_id": 11, "ism": None, "telefon": "+998900001234", "manzil": None, "qiziqish": "palto",
             "izoh": None, "oxirgi": HOZIR, "tg_ism": "Dilnoza", "username": "dil", "ochirilgan": False}
    async def mijozlar(owner_id, *a, **k): return [dict(MIJOZ)] if owner_id == PRO else []
    async def bilim_ol(owner_id): return bilim.get(owner_id, "")
    async def bilim_yoz(owner_id, matn, eski=None):
        # Haqiqiysi `ON CONFLICT … WHERE bilim = eski`: boshqa oyna ulgurgan bo'lsa yozmaydi.
        if poyga: bilim[owner_id] = poyga.pop()
        if eski is not None and bilim.get(owner_id, "") != eski: return False
        bilim[owner_id] = matn; yozildi.append(owner_id); return True
    async def kun(owner_id, sana): return {"faollik": [], "xabarlar": [], "kunlar": {sana: 5}, "oy_javob": 5, "oy_mijoz": 1}
    async def kutayotgan(owner_id):
        return [{"id": 7, "chat_id": 11, "mijoz_matni": "44 razmeri bormi?", "loyiha": "", "variantlar": None,
                 "holat": "uzatildi", "yaratilgan": HOZIR}] if owner_id == PRO and 7 not in band else []
    async def suhbat(owner_id, chat_id, limit=40):
        return [{"role": "user", "content": "salom", "created_at": HOZIR}]
    async def holat(owner_id, chat_id): return {"ochirilgan": False, "pauza": False}
    async def ochir(owner_id, chat_id, x): ochirildi.append((owner_id, chat_id, x))
    async def bandla(lid, owner_id, holat="kutmoqda"):
        if owner_id != PRO or lid in band: return None
        band.add(lid); return {"id": lid}
    async def yakun(lid, owner_id, holat, matn=None):
        if holat == "uzatildi": band.discard(lid)
    async def topshiriq(egasi, chat_id, matn, *a, **k):
        await asyncio.sleep(0.02)
        yuborildi.append((egasi, chat_id, matn)); return natija["ketdi"], natija["tavsif"]
    async def hech(*a, **k): return None
    natija = {"ketdi": True, "tavsif": "✅"}

    d = ega.database_module
    for nom, f in dict(is_banned=blok, is_superadmin=superadmin, pro_tarifmi=tartib, biznes_mijozlar=mijozlar, biznes_bilim_ol=bilim_ol,
                       biznes_bilim_yoz=bilim_yoz, biznes_ilova_kun=kun, biznes_ilova_kutayotgan=kutayotgan, biznes_ilova_suhbat=suhbat,
                       biznes_chat_holati=holat, biznes_chat_ochir=ochir, biznes_loyiha_band=bandla,
                       biznes_loyiha_yakun=yakun).items():
        assert hasattr(d, nom), nom
        assert len(inspect.signature(f).parameters), nom
        setattr(d, nom, f)
    b._topshiriq_yubor, b._kartochka_hal, b.biznes_uslub.namuna_saqla = topshiriq, hech, hech

    async with TestClient(TestServer(web.build_app())) as c:
        async def q(uid, yol, tana=None, **k):
            r = await c.request("POST" if tana is not None else "GET", f"/api/ega/{yol}", json=tana,
                                headers=imzo(uid, **k) if uid else {})
            return r.status, await r.json()

        yollar = [(r.method, r.resource.canonical) for r in c.server.app.router.routes()
                  if r.resource and r.resource.canonical.startswith("/api/ega/") and r.method != "HEAD"]
        assert len(yollar) == 10, yollar
        for usul, yol in yollar:
            yol = yol.replace("/api/ega/", "").replace("{chat_id}", "11")
            tana = {} if usul == "POST" else None
            assert (await q(None, yol, tana))[0] == 401, yol
            assert (await q(PRO, yol, tana, buzuq=True))[0] == 401, yol
            assert (await q(BLOK, yol, tana))[0] == 403, yol
            assert (await q(BEPUL, yol, tana))[0] == (200 if yol == "men" else 402), yol
        assert (await q(BEPUL, "men"))[1]["pro"] is False
        # Ilova hammaga ochilmagan: Pro'si bor begona ham kira olmaydi, tugmasi ham yo'q.
        shaxsiy = SimpleNamespace(chat=SimpleNamespace(type="private"))
        b.WEB_APP_URL = "https://misol.uz"
        for ochiq in (False, True):
            auth.BIZNES_ILOVA_OCHIQ = b.BIZNES_ILOVA_OCHIQ = ochiq
            EGASI.discard(PRO)
            assert (await q(PRO, "men"))[0] == (200 if ochiq else 403)
            assert bool(await b._ilova_qatori(PRO, shaxsiy)) is ochiq
            EGASI.add(PRO)
            assert (await q(PRO, "men"))[0] == 200 and await b._ilova_qatori(PRO, shaxsiy)
        auth.BIZNES_ILOVA_OCHIQ = b.BIZNES_ILOVA_OCHIQ = False
        # Panel sessiyasi (haqiqiy, imzolangan cookie) bu yerda kalit EMAS.
        r = await c.get("/api/ega/bugun", headers={"Cookie": f"{auth.COOKIE_NAME}={auth.sessiya_yasa(PRO)}"})
        assert r.status == 401, r.status
        print("[5] darvoza: imzosiz 401, bloklangan 403, Pro'siz 402, yopiq paytda faqat egasi, panel cookie'si o'tmaydi — OK")

        for yol, tana in (("mijoz/99", None), ("mijoz/99/bot", {"yoniq": False}), ("mijoz/99/javob", {"matn": "a", "id": 7}),
                          ("mijoz/abc", None)):
            assert (await q(PRO, yol, tana))[0] == 404, yol
        assert (await q(BEGONA, "mijoz/11"))[0] == 404 and (await q(BEGONA, "mijoz/11/javob", {"matn": "a", "id": 7}))[0] == 404
        assert not yuborildi and not ochirildi
        st, m = await q(PRO, "mijoz/11")
        assert st == 200 and m["ism"] == "Dilnoza" and m["savol"]["id"] == 7 and m["yozsa_boladi"]
        # Instagram raqami 17 xonali: JS sonida buziladi, shuning uchun satr.
        r = (await q(PRO, "mijozlar"))[1]["mijozlar"][0]
        assert r["chat_id"] == "11" and r["savol"] == "44 razmeri bormi?", r
        assert re.fullmatch(r"\d\d:\d\d", m["suhbat"][0]["soat"]), m["suhbat"]
        assert (await q(PRO, "mijoz/11/bot", {"yoniq": False}))[0] == 200 and ochirildi == [(PRO, 11, True)]
        assert (await q(PRO, "mijoz/11/bot", {"yoniq": "yo'q"}))[0] == 400
        print("[6] begona mijoz 404, hech narsa yuborilmaydi va yozilmaydi — OK")

        natija.update(ketdi=False, tavsif="Telegram rad etdi: Bad Request")
        st, j = await q(PRO, "mijoz/11/javob", {"matn": "Ha, bor", "id": 7})
        assert st == 409 and "Bad Request" not in j["error"] and 7 not in band, "savol qaytarilmadi"
        natija.update(ketdi=True, tavsif="✅"); yuborildi.clear()
        # `@bir_marta` ni chetlab o'tadi (matn har xil): atomik egallash ushlashi shart.
        ikki = await asyncio.gather(*[q(PRO, "mijoz/11/javob", {"matn": m, "id": 7}) for m in ("Ha, bor", "Ha bor")])
        assert sorted(s for s, _ in ikki) == [200, 409] and len(yuborildi) == 1, (ikki, yuborildi)
        # NUL va yarim emojini Postgres yozmaydi, Telegram esa yuboradi: rad YUBORISHDAN oldin.
        for yomon in ({"matn": 5}, {"matn": "a", "id": True}, {"matn": "a", "id": "7"}, {"matn": "a", "id": 10**23},
                      {"matn": "a", "id": -1}, {"matn": "salom\u0000", "id": None}, {"matn": "salom \ud83d", "id": None}):
            assert (await q(PRO, "mijoz/11/javob", yomon))[0] == 400, yomon
        assert (await q(PRO, "mijoz/11/javob", {"matn": "  ", "id": None}))[0] == 409 and len(yuborildi) == 1
        assert (await q(PRO, "eslab", {"id": 10**23, "ha": True}))[0] == 400
        print("[7] javob: rad etilsa savol qaytadi, ikki bosish — bitta xabar — OK")

        st, z = await q(PRO, "biznesim")
        st, y = await q(PRO, "biznesim", {"versiya": z["versiya"], "amallar": [{"i": 1, "narx": "950 000"}]})
        assert st == 200 and "950 000 so'm" in bilim[PRO] and yozildi == [PRO]
        st, e = await q(PRO, "biznesim", {"versiya": z["versiya"], "amallar": [{"i": 1, "narx": "1000"}]})
        assert st == 409 and e["yangi"]["versiya"] == y["versiya"] and len(yozildi) == 1, "eskirgan sahifa yozdi"
        assert (await q(PRO, "biznesim", {"amallar": [{"i": 1, "narx": "1000"}]}))[0] == 400
        # Ikki oyna bir lahzada: tekshiruvdan o'tgan, lekin yozuv oldidan matn o'zgargan.
        poyga.append(BILIM + "\n- «yangi?» → Ha.")
        st, e = await q(PRO, "biznesim", {"versiya": y["versiya"], "amallar": [{"i": 1, "narx": "1000"}]})
        assert st == 409 and "yangi" in e and "«yangi?» → Ha" in bilim[PRO] and len(yozildi) == 1, "boshqa oynaning yozuvi o'chdi"
        print("[8] eskirgan sahifa ham, bir vaqtdagi ikkinchi oyna ham yozmaydi — OK")

        k = (await q(PRO, "bugun"))[1]
        assert len(k["kunlar"]) == 14 and [d["soni"] for d in k["kunlar"]] == [0] * 13 + [5] and k["sana"], k
        for yol in ("bugun", "mijozlar", "mijoz/11"):
            r = await c.get(f"/api/ega/{yol}", headers=imzo(PRO))
            assert r.headers.get("Cache-Control") == "no-store", yol

        r = await c.get("/biznes")
        csp = r.headers.get("Content-Security-Policy", "")
        assert r.status == 200 and "X-Frame-Options" not in r.headers and csp, dict(r.headers)
        for fayl in ("biznes.js", "biznes.css", "panel.css", "vexon_v.png"):
            assert (await c.get(f"/static/{fayl}")).status == 200, fayl
        print("[9] sahifa va fayllari ochiladi, Telegram ichida ko'rsatish yopilmagan — OK")


def manba():
    k = kod("web/ega.py")
    for soz in ("SELECT ", "UPDATE ", "INSERT ", "DELETE ", "conn.", "pool"):
        assert soz not in k, f"web/ega.py da SQL: {soz}"
    # `owner_id` faqat imzodan: handler uni so'rovdan o'qimasin.
    assert "owner_id" not in k and k.count('request["user_id"]') >= 8
    with open(os.path.join(os.path.dirname(web.__file__), "static", "biznes.js"), encoding="utf-8") as f:
        js = js_kod(f.read())
    # Mijoz ismi va xabari begona odam yozgan matn. h`` ichida hamma qiymat o'zi
    # ekranlanadi; sahifaga yozadigan joy BITTA (`qoy`) va oddiy satrni rad etadi.
    assert js.count("innerHTML") == 1 and "if (!(html instanceof Html)) throw" in js
    assert js.count("new Html(") == 1, "h`` dan tashqarida Html yasalgan"
    for xom in ("insertAdjacentHTML", "outerHTML", "document.write", "createContextualFragment", "eval("):
        assert xom not in js, xom
    # Panel dizayni ustida: qotirilgan rang bittasi ham tungi yoki kunduzgi temani buzadi.
    with open(os.path.join(os.path.dirname(web.__file__), "static", "biznes.css"), encoding="utf-8") as f:
        css = css_kod(f.read())
    # Istisno bitta — osmon: kechasi oq temada ham qorong'i. Uning rangi faqat `--osmon-*` da.
    osmon = dict(re.findall(r"--osmon-([\w-]+):(#[0-9A-Fa-f]{6})", css))
    ranglar = re.findall(r"#[0-9a-fA-F]{3,8}\b", re.sub(r"--osmon-[\w-]+:#[0-9A-Fa-f]{6}", "", css))
    ranglar = [r for r in ranglar if not r.startswith("#grad")]
    def yorqin(h):
        k = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        k = [c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4 for c in k]
        return .2126 * k[0] + .7152 * k[1] + .0722 * k[2]
    for p in ("tun", "tong", "kun", "shom"):
        for nom in (p, p + "-2"):
            kontrast = 1.05 / (yorqin(osmon[nom]) + .05)
            assert kontrast >= 4.5, (nom, osmon[nom], round(kontrast, 2))
    assert not ranglar, ranglar
    print("[10] API'da SQL yo'q, mijoz matni sahifaga ekranlanib tushadi — OK")


if __name__ == "__main__":
    sof_funksiyalar()
    asyncio.run(api())
    manba()
    print("\nHammasi o'tdi: Biznes ilovasi API")
