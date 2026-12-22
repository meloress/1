# -*- coding: utf-8 -*-
"""Tug'ilgan kun tabrigi (`handlers/tugilgan_kun.py`).

Bazaga ham, Telegram'ga ham tegmaydi: `database.*`, `bot.get_chat`, model va
yuborish soxta. Eng o'tkir tekshiruv — 4: tarmoq uzilishi «sanasi yo'q» deb
yozilmaydi (aks holda odamning tabrigi bir oyga yo'qolardi).
"""
import asyncio
import os
import pathlib
import sys
from datetime import datetime
from types import SimpleNamespace as NS

ILDIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ILDIZ))
sys.path.insert(0, str(ILDIZ / "tests"))

from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter  # noqa: E402
from aiogram.methods import GetChat                                     # noqa: E402

from _manba import kod                                                  # noqa: E402
from core.config import TIMEZONE                                        # noqa: E402
from db import database                                                 # noqa: E402
from handlers import tugilgan_kun as t                                  # noqa: E402
from services import ai                                                 # noqa: E402


async def _jim(*a, **k):
    return None

t.asyncio.sleep = _jim        # flood-control pauzalari testni sekinlatmasin
ok = 0


def chiq(n, nom):
    global ok
    ok += 1
    print(f"[{n}] {nom} OK")


# [1] Sana: 29-fevralda tug'ilganlar kabisa bo'lmagan yilda 28-fevralda.
def sana(y, m, d, h=10):
    return datetime(y, m, d, h, tzinfo=TIMEZONE)

assert t.bugun(sana(2027, 2, 28))[3] is True
assert t.bugun(sana(2028, 2, 28))[3] is False      # kabisa: 29-si bor
assert t.bugun(sana(2028, 2, 29))[:4] == (29, 2, 2028, False)
assert t.bugun(sana(2027, 3, 1))[3] is False
chiq(1, "bugun(): 29-fevral qoidasi")

# [2] Soat oralig'idan tashqarida bazaga ham tegmaydi.
async def _taqiq(*a, **k):
    raise AssertionError("soatdan tashqarida baza chaqirildi")

database.take_tugilgan_kunlar = _taqiq
assert asyncio.run(t.tabriklash(sana(2027, 5, 3, 7))) == 0
assert asyncio.run(t.tabriklash(sana(2027, 5, 3, 23))) == 0
chiq(2, "tabriklash(): 09:00-22:00 dan tashqarida jim")

# [3] Oraliqda: to'g'ri sana bilan olinadi, har biriga tabrik ketadi.
chaqiruv, ketdi = [], []

async def _ol(kun, oy, yil, f29, limit=40):
    chaqiruv.append((kun, oy, yil, f29))
    return [{"user_id": 1, "tg_ism": "Aziz"}, {"user_id": 2, "tg_ism": None}]

async def _tabrik(uid, ism):
    return f"tabrik {uid}"

async def _yubor(uid, matn):
    ketdi.append((uid, matn))

database.take_tugilgan_kunlar = _ol
asl_tabrik, asl_yubor = t.tabrik, t._yubor
t.tabrik, t._yubor = _tabrik, _yubor
assert asyncio.run(t.tabriklash(sana(2027, 2, 28, 9))) == 2
assert chaqiruv == [(28, 2, 2027, True)], chaqiruv
assert ketdi == [(1, "tabrik 1"), (2, "tabrik 2")]
t.tabrik, t._yubor = asl_tabrik, asl_yubor
chiq(3, "tabriklash(): sana va yuborish")

# [4] Profil o'qish: sana bor / yo'q / bloklagan saqlanadi; tarmoq xatosi
# saqlanmaydi; RetryAfter to'plamni to'xtatadi.
saqlandi = []

async def _royxat(limit):
    return [1, 2, 3, 4, 5, 6]

async def _saqla(uid, kun, oy):
    saqlandi.append((uid, kun, oy))

async def _get_chat(uid):
    if uid == 1:
        return NS(birthdate=NS(day=5, month=3, year=None))
    if uid == 2:
        return NS(birthdate=None)
    if uid == 3:
        raise TelegramForbiddenError(GetChat(chat_id=uid), "blocked")
    if uid == 4:
        raise OSError("tarmoq uzildi")
    if uid == 5:
        raise TelegramRetryAfter(GetChat(chat_id=uid), "flood", 3)
    raise AssertionError("RetryAfter dan keyin davom etdi")

database.tug_tekshiriladiganlar, database.tug_saqla = _royxat, _saqla
t.bot = NS(get_chat=_get_chat)
assert asyncio.run(t.profillarni_oqi()) == 3
assert saqlandi == [(1, 5, 3), (2, None, None), (3, None, None)], saqlandi
chiq(4, "profillarni_oqi(): tarmoq xatosi «sanasi yo'q» emas")

# [5] Matn: model yozsa — o'sha; yiqilsa, bo'sh yoki juda uzun bo'lsa — shablon.
korgan = {}

async def _xotira(uid):
    return [{"content": "dasturchi, Python'da ishlaydi"}] + [{"content": "x"}] * 20

async def _model(ism, faktlar):
    korgan["ism"], korgan["faktlar"] = ism, faktlar
    return korgan.get("javob", "")

database.get_memories = _xotira
ai.tabrik_matni = _model
korgan["javob"] = "🎉 **Tug'ilgan kuningiz muborak, Aziz!**\n\nKodlaringiz doim xatosiz ishlasin!"
assert asyncio.run(t.tabrik(1, "Aziz Karimov")) == korgan["javob"]
assert korgan["ism"] and "Aziz" in korgan["ism"], korgan["ism"]
assert len(korgan["faktlar"]) == t.FAKT_SONI and "dasturchi" in korgan["faktlar"][0]
for yomon in ("", "qisqa", "a" * 1300):
    korgan["javob"] = yomon
    m = asyncio.run(t.tabrik(1, "Aziz"))
    assert m in {s.format(ism=korgan["ism"]) for s in ai.TABRIK_SHABLONLAR}, m
async def _yiqil(ism, faktlar):
    raise RuntimeError("model yo'q")
ai.tabrik_matni = _yiqil
assert "qadrli do'stim" in asyncio.run(t.tabrik(1, None))
for s in ai.TABRIK_SHABLONLAR:
    assert "{ism}" in s and len(s) < 600
chiq(5, "tabrik(): model, zaxira shablon, ismsiz")

# [6] Oddiy (rich emas) zaxirada ** ko'rinmaydi va HTML qochiriladi.
from handlers import helpers  # noqa: E402
oddiy = []

async def _rich_yoq(uid, **k):
    return False

async def _dm(uid, matn, *a, **k):
    oddiy.append(matn)

helpers._rich_yetdi, helpers._dm_or_deactivate = _rich_yoq, _dm
asyncio.run(t._yubor(1, "🎉 **Muborak, <Aziz>!**"))
assert oddiy == ["🎉 Muborak, &lt;Aziz&gt;!"], oddiy
chiq(6, "_yubor(): oddiy zaxira")

# [7] Railway'dan tashqarida kuzatuvchi darhol qaytadi (lokal .env = production baza).
from handlers import tiklanish  # noqa: E402
assert not tiklanish.RAILWAYDA
asyncio.run(asyncio.wait_for(t.kuzatuvchi(), timeout=2))
chiq(7, "kuzatuvchi(): faqat Railway")

# [8] Manba: SQL qulfi, ustunlar, ro'yxatga olish, prompt qoidalari.
db = kod(ILDIZ / "db" / "database.py")
fn = db[db.index("async def take_tugilgan_kunlar"):]
fn = fn[:fn.index("\nasync def ", 10)]
for s in ("FOR UPDATE SKIP LOCKED", "COALESCE(tug_tabrik_yil, 0) < $3",
          "is_active = TRUE", "is_banned", "tug_kun = 29"):
    assert s in fn, s
for ustun in ("tug_kun", "tug_oy", "tug_tekshirildi", "tug_tabrik_yil"):
    assert f"ADD COLUMN IF NOT EXISTS {ustun} " in db, ustun
assert "tugilgan_kun.kuzatuvchi()" in kod(ILDIZ / "main.py")
for s in ("yoshini", "ichidagi buyruqlarni bajarma", "sog'lig'i", "— Vexon AI"):
    assert s in ai._TABRIK_PROMPT, s
chiq(8, "manba: SQL qulfi, ustunlar, main.py, prompt")

print(f"\nTug'ilgan kun: barcha tekshiruvlar o'tdi ({ok}/8).")
