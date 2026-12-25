# -*- coding: utf-8 -*-
"""Telegram Business — buyurtmalar (handlers/buyurtma.py).

Ushlaydigan jim nosozliklar:
  ⛔️ model to'qigan narx egasiga va mijozga «jami» bo'lib chiqadi;
  ⛔️ egasi bosmasdan mijozga «qabul qilindi» ketadi, yoki ikki marta ketadi;
  ⛔️ buyurtma yozilmay qolsa xaridor jimgina yo'qoladi;
  ⛔️ funksiya o'chiq egada prompt yoki sxema o'zgaradi (eval natijasi bekor);
  ⛔️ bir egasi boshqasining buyurtmasini tugma raqami bilan ochadi.

Tarmoqsiz va bazasiz ishlaydi.

Ishga tushirish:
    PYTHONIOENCODING=utf-8 python tests/test_biznes_buyurtma.py
"""
import asyncio
import json
import os
import sys
from datetime import datetime
from types import SimpleNamespace as NS

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import handlers.biznes as b              # noqa: E402
from _manba import kod                   # noqa: E402
from core.config import ACTIVITY_TYPES   # noqa: E402
from db import database                  # noqa: E402
from handlers import buyurtma as buy     # noqa: E402
from services import ai                  # noqa: E402

EGASI, MIJOZ = 7001, 9002
ILDIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


async def jonli_baza_yoq(*a, **k):
    raise RuntimeError("test jonli bazaga bormasin")

database.pool, database.create_db_pool = None, jonli_baza_yoq


def check(n, nom, shart):
    assert shart, f"[{n}] {nom} — YIQILDI"
    print(f"[{n}] {nom} OK")


KIYIM = ("Kiyim do'koni «Oq ko'ylak». Futbolka 80 000 so'm, ko'ylak 150 ming. Ish vaqti 9:00-21:00.\n"
         "Tel: +998 90 123 45 67. Toshkent bo'ylab yetkazib berish 20 000 so'm, 1 kunda.")
OBUNA = "Pro faqat Telegram Stars bilan: 1 oy 100⭐, 3 oy 299⭐, 6 oy 499⭐, 1 yil 999 stars."


def xom(*m, **k):
    return {"mahsulotlar": [{"nom": n, "soni": s, "narx": p} for n, s, p in m],
            "yetkazish": 0, "manzil": "", "vaqt": "", "izoh": "", "yetishmaydi": [], **k}


def yozuv(**k):
    """Shakli — `_BUYURTMA` ustunlari (db/database.py)."""
    d = dict(id=1, owner_id=EGASI, conn_id="c1", chat_id=MIJOZ, mijoz="Ali", username="ali",
             til="uz", tafsilot={}, summa=None, birlik=None, holat="yangi", tolandi=False,
             tayyor=True, soraldi=0, karta_id=None, kun="25.12", sana="2026-12-25 10:00")
    d.update(k)
    return d


# ── 1-5. Narx faqat Bilimdan, summani kod hisoblaydi ─────────────────
t = buy.tozala(xom(("Futbolka L", 3, 80000), yetkazish=20000, manzil=" Chilonzor \n 5 "), KIYIM)
check(1, "mahsulot: 3 × 80 000 + yetkazish 20 000 = 260 000",
      t["summa"] == 260000 and t["birlik"] == "so'm" and t["yetkazish"] == 20000
      and t["manzil"] == "Chilonzor 5" and buy.pul(t["summa"], t["birlik"]) == "260 000 so'm")
t = buy.tozala(xom(("Pro 6 oy", 1, 499)), OBUNA)
check(2, "obuna: 499⭐, «ming» va yulduz birliklari ham tanilaldi",
      t["summa"] == 499 and buy.pul(t["summa"], t["birlik"]) == "499⭐"
      and buy.tozala(xom(("Ko'ylak", 2, 150000)), KIYIM)["summa"] == 300000
      and buy.tozala(xom(("Pro 1 yil", 1, 999)), OBUNA)["birlik"] == "⭐"
      and buy.pul(4.99, "$") == "$4.99"
      # Nom cho'zilsa ham farqni raqam aytadi (jonli model shunday yozdi).
      and buy.tozala(xom(("Telegram boti — Pro faqat, 3 oy", 1, 299)), OBUNA)["summa"] == 299
      and buy.tozala(xom(("Pro 3 oy", 1, 499)), OBUNA)["summa"] is None)
check(3, "to'qilgan, boshqa mahsulotniki yoki yo'q narx — summa YO'Q",
      all(buy.tozala(xom(x), KIYIM)["summa"] is None for x in (
          ("Futbolka", 2, 45000), ("Futbolka", 1, 150000), ("Shim", 1, 90000),
          ("Futbolka", 1, 0), ("Futbolka", 1, -80000), ("Futbolka", 1, "80000")))
      and buy.tozala(xom(("Futbolka", 1, 80000), ("Shim", 1, 0)), KIYIM)["summa"] is None
      # Manzil aytilmagan — yetkazish haqi qo'shilmaydi.
      and buy.tozala(xom(("Futbolka", 1, 80000), yetkazish=20000), KIYIM)["summa"] == 80000)
assert [buy.tozala(xom(("Futbolka L", 2, 80000), *y), KIYIM, {("futbolka l", 2)})["summa"]
        for y in ([("Ko'ylak", 1, 150000)], [])] == [150000, 160000], "eskisi qayta sanalmaydi"
# Model turini o'zi tanlab qo'ysa («tort» → Medovik) — summa taxmin bo'lardi.
t = buy.tozala(xom(("Futbolka", 1, 80000), yetishmaydi=["tur"]), KIYIM)
assert t["summa"] is None and "qaysi turini" in buy.karta_matni(yozuv(tafsilot=t)), t
check(4, "ish vaqti va telefon narx deb o'qilmaydi",
      sorted(n["son"] for n in buy.narxlar(KIYIM)) == [20000, 80000, 150000]
      and buy.narxlar("Men Olimjon, 1995 yilda tug'ilganman, tel 90 123 45 67") == [])
check(5, "buzuq obyekt: None yoki xavfsiz qiymat (soni bool/ulkan → 1)",
      buy.tozala(None, "") is None and buy.tozala({"mahsulotlar": []}, "") is None
      and buy.tozala({"mahsulotlar": [{"nom": " "}, 5]}, "") is None
      and [m["soni"] for m in buy.tozala(xom(("a1", True, 0), ("b2", 10**9, 0), ("c3", 2, 0)),
                                         "")["mahsulotlar"]] == [1, 1, 2]
      and [buy.tozala({"mahsulotlar": [{"nom": n, "turi": t}]}, "")["mahsulotlar"][0]["nom"]
           for n, t in (("Futbolka", "L"), ("Pro 3 oy", "3 oy"), ("Shim", ""))]
      == ["Futbolka (L)", "Pro 3 oy", "Shim"]
      and buy.tozala({"mahsulotlar": [{"nom": "x"}], "manzil": 5}, "")["manzil"] == "")

# ── 6-8. O'chiq egada hech narsa o'zgarmaydi ─────────────────────────
ochiq = b.mijoz_yoriqnomasi(KIYIM, avtomat=True, buyurtmalar="")
yopiq = b.mijoz_yoriqnomasi(KIYIM, avtomat=True)
check(6, "o'chiq: «olaman» → egasiga, buyurtma haqida gap yo'q; yoqiq: aksincha",
      "aniq sotib olmoqchi yoki buyurtma bermoqchi («olaman»" in yopiq
      and "`buyurtma`" not in yopiq and buy.BUYURTMA_QOIDASI in ochiq
      and "aniq sotib olmoqchi yoki" not in ochiq
      and buy.BUYURTMA_QOIDASI in b.mijoz_yoriqnomasi(KIYIM, buyurtmalar=""))
s = ai.BIZNES_SXEMA_BUYURTMA["schema"]
check(7, "sxema: asosiysi tegilmagan, buyurtmaliki qat'iy (hamma maydon majburiy)",
      ai.BIZNES_SXEMA["schema"]["properties"]["qaror"]["enum"] == ["javob", "tanlov", "egasiga"]
      and "buyurtma" not in ai.BIZNES_SXEMA["schema"]["properties"]
      and all(set(o["required"]) == set(o["properties"]) and o["additionalProperties"] is False
              for o in (s, s["properties"]["buyurtma"],
                        s["properties"]["buyurtma"]["properties"]["mahsulotlar"]["items"]))
      and list(s["properties"]) == s["required"]
      and s["required"].index("buyurtma") < s["required"].index("matn"))
check(8, "`buyurtma` yoqilmagan: NULL, 'soraldi', 'yoq' — o'chiq",
      not any(buy.yoqiqmi(u) for u in (None, {}, {"buyurtma": "soraldi"}, {"buyurtma": "yoq"}))
      and buy.yoqiqmi({"buyurtma": "ha"}))

# ── Soxta dunyo ──────────────────────────────────────────────────────
q, holat = [], {"model": "", "yoz_xato": False, "yubor_xato": False}
UL = {"owner_id": EGASI, "owner_chat": EGASI, "yoqilgan": True, "rejim": "avtomat",
      "huquqlar": {"can_reply": True, "can_read_messages": True}, "ish_vaqti": None,
      "avto_belgi": False, "kutish_soniya": 0, "pauza_soat": 3, "buyurtma": "ha"}
baza: dict = {}


class SoxtaBot:
    async def send_message(self, chat_id, text, business_connection_id=None, **kw):
        if business_connection_id and holat["yubor_xato"]:
            raise RuntimeError("24 soat o'tgan")
        q.append(("mijozga" if business_connection_id else "egasiga", text, kw.get("reply_markup")))
        return NS(chat=NS(id=chat_id), message_id=len(q) + 900)

    async def delete_message(self, chat_id, mid):
        q.append(("ochdi", mid, None))

    async def send_chat_action(self, *a, **k):
        pass

    async def read_business_message(self, *a, **k):
        pass

    async def me(self):
        return NS(username="vexonai")


async def soxta_gpt(chat_id, prompt, **kw):
    q.append(("gpt", kw["javob_formati"], kw["biznes_yoriqnoma"]))
    yield holat["model"]


async def yoz(owner, conn, chat, mijoz, username, til, tafsilot, tayyor, sorov_max):
    if holat["yoz_xato"]:
        raise RuntimeError("baza yiqildi")
    if holat.get("takror"):
        return None
    eski = baza.get(1)
    taf = {k: v for k, v in tafsilot.items() if k not in ("summa", "birlik")}
    if eski:
        tayyor = tayyor or eski["soraldi"] >= sorov_max
    ozgardi = not eski or eski["tafsilot"] != taf or eski["tayyor"] != tayyor
    baza[1] = yozuv(owner_id=owner, conn_id=conn, chat_id=chat, mijoz=mijoz, username=username,
                    til=til, tafsilot=taf, summa=tafsilot["summa"], birlik=tafsilot["birlik"],
                    tayyor=tayyor, soraldi=(eski or {}).get("soraldi", 0) + (not tayyor),
                    karta_id=(eski or {}).get("karta_id"))
    return dict(baza[1], ozgardi=ozgardi)


async def karta(owner, bid, mid):
    baza[bid]["karta_id"] = mid


async def holat_yoz(owner, bid, eski, yangi):
    r = baza.get(bid)
    if not r or r["owner_id"] != owner or r["holat"] != eski:
        return None
    r["holat"] = yangi
    return dict(r)


async def ol(owner, bid):
    r = baza.get(bid)
    return dict(r) if r and r["owner_id"] == owner else None


async def tolandi(owner, bid):
    if baza[bid]["owner_id"] == owner:
        baza[bid]["tolandi"] = not baza[bid]["tolandi"]


async def royxat(owner, limit=10, chat_id=None):
    return [dict(r) for r in baza.values() if r["owner_id"] == owner]


def qiymat(x):
    async def f(*a, **k):
        return x
    return f

b.bot = buy.bot = SoxtaBot()
b.get_gpt_reply = soxta_gpt
b.safe_update_history = buy.safe_update_history = qiymat(None)
b.track_user_activity = buy.track_user_activity = lambda *a: q.append(("faollik", a[2], None))
b.biznes_mavzusi = qiymat(None)
b._ulanish = qiymat(UL)
b.biznes_uslub.uslub_ol = qiymat({})
b._egasi_ismi = qiymat("Olimjon")
database.biznes_bilim_ol = qiymat(KIYIM)
database.biznes_chat_holati = qiymat({"ochirilgan": False, "pauza": False})
database.get_maintenance_notice_for = qiymat(None)
database.check_and_consume_daily = qiymat({"allowed": True, "unlimited": True})
database.check_and_consume_quota = qiymat({"allowed": True, "unlimited": True})
database.biznes_uzatish_yoz = qiymat(None)
database.biznes_loyiha_yarat = qiymat(5)
database.pro_tarifmi = qiymat(True)
database.biznes_ulanish_ol = lambda c: UL
database.biznes_egasi_ulanishi = lambda uid, instagram=None: ("c1", UL)
database.biznes_buyurtma_yoz = yoz
database.biznes_buyurtma_karta = karta
database.biznes_buyurtma_holat = holat_yoz
database.biznes_buyurtma_ol = ol
database.biznes_buyurtma_tolandi = tolandi
database.biznes_buyurtmalar = royxat
database.biznes_buyurtma_kun = qiymat([])


def xabar(matn):
    return NS(chat=NS(id=MIJOZ), business_connection_id="c1", message_id=5, text=matn,
              from_user=NS(id=MIJOZ, full_name="Ali <b>", username="ali"))


def model(matn="", *m, **k):
    holat["model"] = json.dumps({"qaror": "buyurtma", "matn": matn, "savol": "", "variantlar": [],
                                 "buyurtma": xom(*m, **k)}, ensure_ascii=False)


def yurit(matn, rejim="avtomat"):
    q.clear()
    UL["rejim"] = rejim
    m = xabar(matn)
    if rejim == "avtomat":
        asyncio.run(b._avtojavob(m, matn, UL))
    else:
        asyncio.run(b._loyiha({"last_message": m, "parts": [matn]}))


def ketdi(kimga):
    return [x[1] for x in q if x[0] == kimga]


# ── 9-15. Suhbat yo'li ───────────────────────────────────────────────
model("qaysi razmer kerak?", ("Futbolka", 2, 80000), yetishmaydi=["manzil", "razmer", "<b>"])
yurit("2 ta futbolka olaman")
check(9, "yetishmasa: mijozga savol, egasiga kartochka SHU ZAHOTI (xaridor yo'qolmaydi)",
      ketdi("mijozga") == ["qaysi razmer kerak?"] and len(ketdi("egasiga")) == 1
      and "Hali aytmagan: razmer, manzil\n" in ketdi("egasiga")[0]
      and "160 000 so'm" in ketdi("egasiga")[0] and "Ali &lt;b&gt;" in ketdi("egasiga")[0]
      and next(x for x in q if x[0] == "gpt")[1] is ai.BIZNES_SXEMA_BUYURTMA)
model("", ("Futbolka L", 2, 80000), yetkazish=20000, manzil="Chilonzor 5")
eski_karta = baza[1]["karta_id"]
yurit("L, chilonzor 5")
check(10, "to'ldi: mijozga «yozib oldim» (qabul EMAS), eski kartochka o'chadi",
      ketdi("mijozga")[0] in buy.YOZIB_OLDIM["uz"] and ("ochdi", eski_karta, None) in q
      and "180 000 so'm" in ketdi("egasiga")[0])
yurit("rahmat")
check(11, "o'zgarishsiz takror: mijozga ham, egasiga ham qayta yozilmaydi",
      not ketdi("mijozga") and not ketdi("egasiga"))
baza.clear()
for i in range(3):
    model(f"savol {i}?", ("Futbolka", i + 1, 80000))
    yurit("futbolka olaman")
check(12, "ko'pi bilan 2 marta so'raydi, keyin borini egasiga beradi",
      ketdi("mijozga")[0] in buy.YOZIB_OLDIM["uz"] and baza[1]["tayyor"])
baza.clear()
model("Buyurtmangiz qabul qilindi, ertaga yetkazamiz", ("Futbolka", 1, 80000))
yurit("futbolka olaman")
check(13, "model «qabul qilindi» desa ham mijozga ketmaydi",
      ketdi("mijozga")[0] in buy.YOZIB_OLDIM["uz"])
baza.clear()
natija = []
for kalit in ("yoz_xato", "takror"):
    holat[kalit] = True
    b._kartochka.clear()
    yurit("futbolka olaman")
    natija.append("kutmoqda" in " ".join(ketdi("egasiga")) and len(ketdi("mijozga")) == 1)
    holat[kalit] = False
model("")
b._kartochka.clear()
yurit("olaman")
check(14, "baza yiqilsa, takror yoki bo'sh buyurtma — eski yo'l: egasi chaqiriladi",
      all(natija) and "kutmoqda" in " ".join(ketdi("egasiga")))
baza.clear()
model("Medovikmi yoki Napoleon?")
yurit("tort olmoqchiman")
assert ketdi("mijozga") == ["Medovikmi yoki Napoleon?"] and "tort olmoqchiman" in ketdi("egasiga")[0], q
baza.clear()
model("Qayerga yetkazay?", ("Futbolka", 3, 80000), yetishmaydi=["razmer", "manzil"])
yurit("Хочу заказать 3 футболки")
assert ketdi("mijozga") == ["какой размер, куда доставить?"], ("rus mijozga o'zbekcha savol", q)
baza.clear()
model("", ("Futbolka", 1, 80000))
yurit("futbolka olaman", "yordamchi")
jim = not ketdi("mijozga") and len(ketdi("egasiga")) == 1 and "№1" in ketdi("egasiga")[0]
baza.clear()
model("qayerga yetkazamiz?", ("Futbolka", 1, 80000))
yurit("futbolka olaman", "yordamchi")
check(15, "Yordamchi: mijozga hech narsa, egasiga kartochka (savol bo'lsa — qoralama ham)",
      jim and not ketdi("mijozga") and len(ketdi("egasiga")) == 2
      and "qayerga yetkazamiz?" in ketdi("egasiga")[1])
UL["buyurtma"] = "yoq"
holat["model"] = json.dumps({"qaror": "javob", "matn": "80 ming", "savol": "", "variantlar": []})
yurit("futbolka qancha")
gpt = next(x for x in q if x[0] == "gpt")
check(16, "o'chiq egada eski sxema va eski yo'riqnoma ketadi",
      gpt[1] is ai.BIZNES_SXEMA and buy.BUYURTMA_QOIDASI not in gpt[2] and ketdi("mijozga") == ["80 ming"])
UL["buyurtma"] = "ha"


# ── 17-21. Egasining tugmalari ───────────────────────────────────────
class Sorov:
    def __init__(self, data, uid=EGASI):
        self.data, self.from_user, self.javob = data, NS(id=uid, language_code="uz"), []
        self.message = NS(edit_text=self._yoz, answer=self._yoz, chat=NS(id=uid, type="private"))
        self.ekran = []

    async def _yoz(self, matn, reply_markup=None, **k):
        self.ekran.append((matn, reply_markup))

    async def answer(self, matn=None, show_alert=False):
        self.javob.append(matn)


class Holat:
    async def get_state(self):
        return None

    async def clear(self):
        pass


def bos(data, uid=EGASI):
    q.clear()
    s = Sorov(data, uid)
    asyncio.run(b.handle_biznes_callback(s, Holat()))
    return s


def yangi(**k):
    baza.clear()
    baza[1] = yozuv(tafsilot=buy.tozala(xom(("Futbolka L", 2, 80000)), KIYIM), summa=160000.0,
                    birlik="so'm", **k)

yangi()
s = bos("bz:bq:1")
s2 = bos("bz:bq:1")
check(17, "«Qabul qilish»: tasdiq bir marta, matnini kod yozadi; ikkinchi bosish — yo'q",
      s.javob == ["✅ Qabul qilindi, mijozga yozdim."] and baza[1]["holat"] == "qabul"
      and "allaqachon" in s2.javob[0] and not ketdi("mijozga"))
yangi(til="ru")
bos("bz:bq:1")
check(18, "tasdiq mijozning tilida, summasi bilan",
      ketdi("mijozga") == ["заказ принят: Futbolka L × 2\nитого 160 000 сум"])
yangi()
holat["yubor_xato"] = True
s = bos("bz:bq:1")
holat["yubor_xato"] = False
check(19, "yuborilmasa «qabul qilindi» deyilmaydi, holat qaytadi",
      s.javob[0].startswith("❗") and baza[1]["holat"] == "yangi")
yangi()
bos("bz:bo:1")
jim = baza[1]["holat"] == "qabul" and not ketdi("mijozga")
bos("bz:bt:1"), bos("bz:bj:1")
tola = baza[1]["tolandi"] and baza[1]["holat"] == "bajarildi"
yangi()
bos("bz:br:1")
check(20, "«O'zim yozaman» va «Rad etish» mijozga yozmaydi; to'landi/bajarildi belgilanadi",
      jim and tola and baza[1]["holat"] == "rad" and not ketdi("mijozga"))
yangi()
s = [bos(f"bz:{a}:1", uid=666) for a in ("bq", "br", "bt", "bu", "bo", "bj")]
buzuq = [bos(f"bz:{a}") for a in ("bq", "bq:x", "bq:-1", "bt:", "bu:" + "9" * 30)]
check(21, "begona egasi va buzuq raqam — hech narsa o'zgarmaydi, hech narsa ko'rinmaydi",
      baza[1]["holat"] == "yangi" and not baza[1]["tolandi"]
      and all("Ali" not in str(x.ekran) for x in s) and all(not x.ekran for x in buzuq))

# ── 22-25. Ekran, hisob, taklif ──────────────────────────────────────
kunlik = [{"birlik": "so'm", "soni": 3, "jami": 460000.0, "yangi": 1, "tolangan": 2},
          {"birlik": "⭐", "soni": 1, "jami": 499.0, "yangi": 0, "tolangan": 0},
          {"birlik": None, "soni": 1, "jami": 0.0, "yangi": 0, "tolangan": 0}]
m = buy.kun_matni(kunlik)
check(22, "kunlik hisob birliklarni qo'shib yubormaydi",
      "<b>5</b> ta" in m and "460 000 so'm + 499⭐" in m and "1 tasi javobingizni" in m
      and buy.kun_matni([]) == "Bugun buyurtma yo'q.")
csv = asyncio.run(buy.excel(EGASI)).decode("utf-8")
baza[1]["mijoz"] = "=HYPERLINK(1)"
check(23, "Excel: summa raqam, formula in'eksiyasi yopiq",
      ";160000;" in csv and "'=HYPERLINK" in asyncio.run(buy.excel(EGASI)).decode("utf-8"))
blok = buy.mijoz_bloki([yozuv(tafsilot=baza[1]["tafsilot"], summa=160000.0, birlik="so'm",
                              holat="qabul", tolandi=True)])
check(24, "«buyurtmam qayerda» uchun holat modelga boradi; buyurtmasiz — bo'sh",
      "egasi qabul qilgan" in blok and "to'lov belgilangan" in blok and buy.mijoz_bloki([]) == ""
      and blok in b.mijoz_yoriqnomasi(KIYIM, avtomat=True, buyurtmalar=blok))

soralgan = []


async def sora(uid):
    soralgan.append(uid)
    return len(soralgan) == 1


def taklif(buyurtma, bilim, rejim="avtomat"):
    q.clear()
    UL.update(buyurtma=buyurtma, rejim=rejim)
    database.biznes_bilim_ol = qiymat(bilim)
    asyncio.run(buy.taklif(EGASI, EGASI))
    return len(ketdi("egasiga"))

database.biznes_buyurtma_sora = sora
check(25, "taklif: narxli Bilimda bir marta; narxsiz, javob bergan va «buyruq» rejimida yo'q",
      [taklif(None, "Men dasturchiman"), taklif("yoq", KIYIM), taklif("soraldi", KIYIM),
       taklif(None, KIYIM, "buyruq")] == [0] * 4 and not soralgan
      and [taklif(None, OBUNA), taklif(None, OBUNA)] == [1, 0])
UL.update(buyurtma="ha", rejim="avtomat")
band = []
database.biznes_buyurtma_hisobot_band = lambda uid, kun: _band(kun)


async def _band(kun):
    band.append(kun)
    return band.count(kun) == 1


def kech(soat, kun):
    q.clear()
    database.biznes_buyurtma_kun = qiymat(kun)
    asyncio.run(buy.kechki_hisob(EGASI, EGASI, datetime(2026, 12, 25, soat)))
    return len(ketdi("egasiga"))

erta, birinchi, ikkinchi = kech(20, kunlik), kech(21, kunlik), kech(22, kunlik)
band.clear()
check(26, "kechki hisob: 21 dan keyin, kuniga bir marta, buyurtmasiz kunda yo'q",
      (erta, birinchi, ikkinchi, kech(21, [])) == (0, 1, 0, 0))

# ── 27-29. Tuzilma ───────────────────────────────────────────────────
db = kod(os.path.join(ILDIZ, "db", "database.py"))
check(27, "buyurtma sozlamasi bot almashganda ko'chadi, uzilgan egada o'chadi, 90 kun",
      db.count("buyurtma = s.buyurtma") == 2 and db.count("t.buyurtma") == 2
      and "DELETE FROM biznes_buyurtma WHERE owner_id = $1" in db
      and db.count("DELETE FROM biznes_buyurtma") == 2)
manba = kod(os.path.join(ILDIZ, "handlers", "buyurtma.py"))
check(28, "SQL faqat db/database.py da; faollik turi ro'yxatda",
      not any(x in manba for x in ("SELECT ", "UPDATE ", "INSERT ")) and "biznes_buyurtma" in ACTIVITY_TYPES)


def tugmalar(kb):
    return [t for qator in kb.inline_keyboard for t in qator]

yangi()
hamma = [tugmalar(buy.karta_kb(dict(baza[1], holat=h, tolandi=x)))
         for h in ("yangi", "qabul", "bajarildi", "rad") for x in (True, False)]
check(29, "tugmalar telefonga sig'adi, callback 64 baytdan kichik; ekranda «Buyurtmalar»",
      all(len(t.text) <= 28 and len((t.callback_data or "").encode()) <= 64 for k in hamma for t in k)
      and "bz:bu" in [t.callback_data for t in tugmalar(b._ekran_kb(UL))]
      and "bz:bu" not in [t.callback_data for t in tugmalar(b._ekran_kb(dict(UL, buyurtma=None)))]
      and "bz:bh" in [t.callback_data for t in tugmalar(b._sozlama_kb(UL))])

print("\nbiznes_buyurtma: barcha tekshiruvlar o'tdi (29/29).")
