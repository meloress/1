"""Tug'ilgan kun tabrigi (2026-12-22, egasining so'rovi).

Telegram profilida tug'ilgan kuni ochiq turgan odamga, shu kuni ertalab
(Toshkent 09:00 dan keyin) yiliga BIR MARTA tabrik ketadi. Matnni mini model
alohida prompt bilan yozadi (`ai.tabrik_matni`); yiqilsa — tayyor shablon.

Sana `bot.get_chat(user_id).birthdate` dan keladi va faqat odam «Hamma»ga
ochgan bo'lsa ko'rinadi (Telegram'da odatiy sozlama «Kontaktlarim», bot esa
kontakt emas). Shuning uchun profillar fon rejimida sekin o'qiladi va 30 kunda
bir qayta o'qiladi: odam sanani keyin ochishi yoki yashirishi mumkin.

⛔️ FAQAT Railway'da (`tiklanish.RAILWAYDA`): lokal `.env` production bazasiga
qaraydi, lokal `BOT_TOKEN` esa boshqa bot — u har kimning profilini «topilmadi»
deb o'qib, butun bazaga «sanasi yo'q» yozib chiqardi.
"""
import asyncio
import calendar
import random
import re
from datetime import datetime
from html import escape as html_escape

from aiogram.exceptions import (TelegramBadRequest, TelegramForbiddenError,
                                TelegramRetryAfter)

from core.config import TIMEZONE
from core.loader import bot, logger
from db import database

TIK = 300               # soniya: har tikda bitta profil to'plami + tabriklar
TOPLAM = 300            # bir tikda o'qiladigan profil (≈ 86 ming/kun)
SOAT_BOSHI, SOAT_OXIRI = 9, 22   # tabrik shu oraliqda ketadi (Toshkent)
FAKT_SONI = 8           # modelga beriladigan xotira faktlari


def bugun(hozir: datetime | None = None) -> tuple:
    """(kun, oy, yil, fevral29, soat) — Toshkent vaqti bilan. `fevral29`:
    kabisa bo'lmagan yilning 28-fevrali, 29-fevralda tug'ilganlar o'sha kuni."""
    h = hozir or datetime.now(TIMEZONE)
    fevral29 = h.month == 2 and h.day == 28 and not calendar.isleap(h.year)
    return h.day, h.month, h.year, fevral29, h.hour


async def profillarni_oqi(limit: int = TOPLAM) -> int:
    """Profillardan tug'ilgan kunni o'qib saqlaydi. Qaytadi: nechtasi o'qildi."""
    n = 0
    for uid in await database.tug_tekshiriladiganlar(limit):
        try:
            chat = await bot.get_chat(uid)
        except TelegramRetryAfter as e:
            # Belgilanmaydi — keyingi tikda shu odamdan davom etadi.
            await asyncio.sleep(e.retry_after)
            return n
        except (TelegramBadRequest, TelegramForbiddenError):
            chat = None     # bloklagan / topilmadi: 30 kundan keyin yana
        except Exception as e:
            # Tarmoq uzilishi «sanasi yo'q» emas: belgilasak bir oy yo'qolardi.
            logger.debug(f"[Tug'ilgan kun] profil o'qilmadi (user={uid}): {e}")
            continue
        b = getattr(chat, "birthdate", None)
        await database.tug_saqla(uid, b.day if b else None, b.month if b else None)
        n += 1
        await asyncio.sleep(0.1)    # flood-control
    return n


def _shablon(ism: str) -> str:
    return random.choice(_ai().TABRIK_SHABLONLAR).format(ism=ism or "qadrli do'stim")


def _ai():
    from services import ai      # ⚠️ og'ir import, faqat kerak bo'lganda
    return ai


async def tabrik(user_id: int, tg_ism: str | None) -> str:
    """Tabrik matni (markdown). Model yiqilsa yoki bo'sh/uzun yozsa — shablon."""
    ai = _ai()
    ism = ai.clean_tg_name(tg_ism)
    try:
        faktlar = [str(m["content"])[:150]
                   for m in (await database.get_memories(user_id))[:FAKT_SONI]]
    except Exception:
        faktlar = []
    try:
        matn = await asyncio.wait_for(ai.tabrik_matni(ism, faktlar), timeout=40)
    except Exception as e:
        logger.warning(f"[Tug'ilgan kun] model yozmadi (user={user_id}): {e}")
        matn = ""
    if not (40 <= len(matn) <= 1200):
        matn = _shablon(ism)
    return matn


async def _yubor(user_id: int, matn: str) -> None:
    from handlers.helpers import _dm_or_deactivate, _rich_yetdi   # ⚠️ tsiklik
    try:
        if await _rich_yetdi(user_id, markdown=_ai().build_rich_markdown(matn)):
            return
    except Exception as e:
        logger.warning(f"[Tug'ilgan kun] rich yuborilmadi (user={user_id}): {e}")
    await _dm_or_deactivate(user_id, html_escape(re.sub(r"\*\*", "", matn)))


async def tabriklash(hozir: datetime | None = None) -> int:
    kun, oy, yil, fevral29, soat = bugun(hozir)
    if not SOAT_BOSHI <= soat < SOAT_OXIRI:
        return 0
    qatorlar = await database.take_tugilgan_kunlar(kun, oy, yil, fevral29)
    for q in qatorlar:
        await _yubor(q["user_id"], await tabrik(q["user_id"], q.get("tg_ism")))
        await asyncio.sleep(0.1)
    if qatorlar:
        logger.info(f"[Tug'ilgan kun] {len(qatorlar)} ta tabrik yuborildi")
    return len(qatorlar)


async def kuzatuvchi() -> None:
    from handlers.tiklanish import RAILWAYDA
    if not RAILWAYDA:
        return
    await asyncio.sleep(120)    # baza pooli va handlerlar tayyor bo'lsin
    while True:
        try:
            await profillarni_oqi()
            # Bugun tug'ilganlar bir tikda tugamasa ham keyingisi davom etadi.
            await tabriklash()
        except Exception as e:
            logger.error(f"[Tug'ilgan kun] fon vazifasida xatolik: {e}")
        await asyncio.sleep(TIK)
