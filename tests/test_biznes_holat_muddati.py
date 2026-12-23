# -*- coding: utf-8 -*-
"""Telegram Business — matn kutayotgan holat (FSM) abadiy emas: 10 daqiqa.

Egasi tugmani bosadi («✏️ O'zgartirib yuborish», «📝 Biznes ma'lumotlari»,
«Qoidalarni yozish», …) va bot keyingi xabarni kutadi. Holatda muddat yo'q
edi (2026-12-17 auditi), shuning uchun bir soatdan keyin yozilgan ODDIY SAVOL:

  ⛔️ `tahrir` — mijozga egasining nomidan yuborilardi;
  ⛔️ `bilim` — butun Biznes ma'lumotlarining O'RNIGA yozilardi;
  ⛔️ `qoidalar` — egasining uslub qoidalari o'rniga yozilardi;
  ⛔️ `profil` — bio/ism so'rovi bo'lib ball yechardi; `vaqt` — «Tushunmadim».

Tarmoqsiz va bazasiz ishlaydi.

Ishga tushirish:
    PYTHONIOENCODING=utf-8 python tests/test_biznes_holat_muddati.py
"""
import asyncio
import os
import sys
import time
from types import SimpleNamespace as NS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _manba import kod  # noqa: E402

import handlers.biznes as b              # noqa: E402
import handlers.biznes_uslub as bu       # noqa: E402
from db import database                  # noqa: E402

EGASI = 7001


def check(n, nom, shart):
    assert shart, f"[{n}] {nom} — YIQILDI"
    print(f"[{n}] {nom} OK")


async def jonli_baza_yoq():
    # ⚠️ `.env` dagi DATABASE_URL — JONLI baza: soxtalanmagan chaqiruv shu yerda yiqiladi.
    raise AssertionError("test jonli bazaga chiqmoqchi bo'ldi")

database.pool = None
database.create_db_pool = jonli_baza_yoq

yozuvlar = []           # mijozga yuborish / bazaga yozish / model chaqiruvi


class Holat:
    """`FSMContext` ning shu handlerlar ishlatadigan qismi (RAM)."""

    def __init__(self):
        self.h, self.data = None, {}

    async def get_state(self):
        return self.h

    async def set_state(self, h):
        self.h = getattr(h, "state", h)

    async def update_data(self, **kw):
        self.data.update(kw)

    async def get_data(self):
        return dict(self.data)

    async def clear(self):
        self.h, self.data = None, {}


class Xabar:
    def __init__(self, matn):
        self.text, self.caption, self.photo = matn, None, None
        self.from_user = NS(id=EGASI, language_code="uz", username="egasi")
        self.chat = NS(id=EGASI, type="private")
        self.javoblar = []

    async def answer(self, matn, **kw):
        self.javoblar.append(matn)


class Tugma:
    def __init__(self, data):
        self.data, self.from_user, self.message = data, NS(id=EGASI, language_code="uz"), Xabar("")

    async def answer(self, *a, **k):
        pass


async def rost(*a):
    return True


async def bilim_ol(o):
    return "Do'kon: kiyim\nNarx: 40 000"


async def bilim_yoz(o, matn):
    yozuvlar.append(("bilim", matn))


async def uslub_ol(o, n=None):
    return {"namunalar": [], "tahrirlar": [], "uslub": "", "uslub_egasi": "doim siz deb yoz"}


async def uslub_yoz(o, matn):
    yozuvlar.append(("qoidalar", matn))


async def ish_vaqti_yoz(o, oraliq):
    yozuvlar.append(("vaqt", oraliq))


async def kvota(uid, narx):
    yozuvlar.append(("ball", narx))
    return {"allowed": True, "unlimited": False, "banned": False}


async def yubor(lid, egasi, yangi_matn=None, variant=None):
    yozuvlar.append(("mijozga", lid, yangi_matn))
    return "✅ Yuborildi."


async def ekran(uid, message=None):
    return "EKRAN", None


async def hech(*a, **k):
    return None


async def model(prompt, *a, **k):
    yozuvlar.append(("model", prompt))
    return "Kiyim do'koni"


database.pro_tarifmi = rost
database.biznes_bilim_ol = bilim_ol
database.biznes_bilim_yoz = bilim_yoz
database.biznes_uslub_ol = uslub_ol
database.biznes_uslub_egasi_yoz = uslub_yoz
database.biznes_ish_vaqti_yoz = ish_vaqti_yoz
database.check_and_consume_quota = kvota
database.refund_quota = hech
database._biznes_kesh["c1"] = {
    "owner_id": EGASI, "owner_chat": EGASI, "yoqilgan": True, "rejim": "yordamchi",
    "huquqlar": {"can_reply": True, "can_read_messages": True, "can_change_bio": True,
                 "can_edit_bio": True, "can_edit_name": True}}
b.loyihani_yubor = yubor
b._fakt_kb = hech
b._ekran = ekran
bu._ekran = ekran
b._model = model

SAVOL = "ertaga soat nechida ochilasizlar?"


def sinov(tugma, ishlov, kechikish, matn=SAVOL):
    """Tugma bosildi → `kechikish` soniyadan keyin egasi `matn` yozdi.
    Qaytadi: (holat, bot javoblari)."""
    yozuvlar.clear()
    h, x = Holat(), Xabar(matn)

    async def run():
        await b.handle_biznes_callback(Tugma(tugma), h)
        assert h.h is not None, f"{tugma}: holat yoqilmadi"
        # Soatni emas, belgini suramiz: holat `kechikish` soniya oldin yoqilgan.
        h.data["boshlandi"] = h.data.get("boshlandi", time.time()) - kechikish
        await ishlov(x, h)
    asyncio.run(run())
    return h, x.javoblar


ESKI, YANGI = 11 * 60, 9 * 60

# ── 1-2. «✏️ O'zgartirib yuborish» ───────────────────────────────
h, j = sinov("bz:t:5", b.process_tahrir, ESKI)
check(1, "tahrir, 11 daqiqadan keyin: savol mijozga KETMAYDI, holat tozalanadi, egasiga aytiladi",
      not yozuvlar and h.h is None and len(j) == 1 and "hech narsa" in j[0].lower()
      and "qayta" in j[0])
h, j = sinov("bz:t:5", b.process_tahrir, YANGI, "80 ming, ertaga keling")
check(2, "tahrir, 9 daqiqada: avvalgidek — egasining matni o'sha qoralama o'rniga ketadi",
      yozuvlar == [("mijozga", 5, "80 ming, ertaga keling")] and h.h is None)

# ── 3-4. «📝 Biznes ma'lumotlari» ────────────────────────────────
h, j = sinov("bz:k", b.process_bilim, ESKI)
check(3, "bilim, 11 daqiqadan keyin: savol Biznes ma'lumotlari O'RNIGA yozilmaydi",
      not yozuvlar and h.h is None and len(j) == 1 and "hech narsa" in j[0].lower())
h, j = sinov("bz:k", b.process_bilim, YANGI, "Do'kon: kiyim\nNarx: 50 000")
check(4, "bilim, 9 daqiqada: avvalgidek saqlanadi",
      yozuvlar == [("bilim", "Do'kon: kiyim\nNarx: 50 000")] and h.h is None)

# ── 5-6. «Qoidalarni yozish» (Yozish uslubim) ────────────────────
h, j = sinov("bz:uy", bu.process_uslub, ESKI)
check(5, "qoidalar, 11 daqiqadan keyin: savol uslub qoidalari o'rniga yozilmaydi",
      not yozuvlar and h.h is None and len(j) == 1)
h, j = sinov("bz:uy", bu.process_uslub, YANGI, "qisqa yoz, smaylik qo'yma")
check(6, "qoidalar, 9 daqiqada: avvalgidek saqlanadi",
      yozuvlar == [("qoidalar", "qisqa yoz, smaylik qo'yma")] and h.h is None)

# ── 7-8. Ish vaqti va profil ─────────────────────────────────────
h, j = sinov("bz:wk", b.process_vaqt, ESKI, "21:00-08:00")
check(7, "ish vaqti, 11 daqiqadan keyin: saqlanmaydi",
      not yozuvlar and h.h is None and len(j) == 1)
h, j = sinov("bz:pf:bio", b.process_profil, ESKI)
check(8, "profil (bio), 11 daqiqadan keyin: ball yechilmaydi, model chaqirilmaydi",
      not yozuvlar and h.h is None and len(j) == 1)

# ── 9. Har yoqilgan holat vaqt belgisi oladi, har ishlovchi uni tekshiradi ──
biznes = kod(os.path.join(ROOT, "handlers", "biznes.py"))
uslub = kod(os.path.join(ROOT, "handlers", "biznes_uslub.py"))
check(9, "manba: har `set_state` yonida `boshlandi=time.time()`, har process_* da tekshiruv",
      biznes.count("state.set_state(") == biznes.count("boshlandi=time.time()") == 4
      and uslub.count("state.set_state(") == uslub.count("boshlandi=time.time()") == 1
      and biznes.count("await biznes_uslub.holat_eskirdimi(message, state)") == 4
      and uslub.count("await holat_eskirdimi(message, state)") == 1)

print("\nbiznes_holat_muddati: barcha tekshiruvlar o'tdi (9/9).")
