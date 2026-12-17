# -*- coding: utf-8 -*-
"""Rejalashtirilgan tarqatma: jim yo'qolmaydi va yarim qolgani aytiladi.

  ⛔️ Oluvchilar ro'yxati o'qilmay qolsa (baza uzildi) tarqatma «yuborildi»
     deb belgilanib, adminga «✅ 0 ta · ❌ 0 ta» ketardi — xabar butunlay yo'qolardi;
  ⛔️ yuborish paytida bot qayta ishga tushsa (deploy), qolgan odamlar xabarni
     olmasdi va buni hech kim bilmasdi: panelda «yuborilgan» deb turardi.

Tarmoqsiz, bazasiz: `database.*` va `bot.send_message` soxta.

Ishga tushirish:
    PYTHONIOENCODING=utf-8 python tests/test_rejali_tarqatma.py
"""
import asyncio
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from handlers.admin import daily, broadcast  # noqa: E402


def check(n, nom, shart):
    assert shart, f"[{n}] {nom} — YIQILDI"
    print(f"[{n}] {nom} OK")


class _Baza:
    """`database_module` o'rnida. Kalitlar haqiqiy SELECT'dagi bilan bir xil."""
    def __init__(self, users_xato=False):
        self.voqea = []
        self.users_xato = users_xato

    async def due_scheduled_broadcasts(self):
        return [{"id": 9, "admin_id": 77, "src_chat_id": 77, "src_message_id": 5,
                 "buttons": [], "segment": "all"}]

    async def get_all_users(self):
        if self.users_xato:
            raise ConnectionError("baza uzildi")
        return [{"user_id": 1, "is_active": True, "is_premium": False, "is_unlimited": False},
                {"user_id": 2, "is_active": True, "is_premium": False, "is_unlimited": False}]

    async def mark_broadcast_sent(self, bid):
        self.voqea.append(("sent", bid))

    async def mark_broadcast_done(self, bid):
        self.voqea.append(("done", bid))

    async def uzilgan_tarqatmalar(self, gacha):
        self.voqea.append(("uzilgan?", gacha))
        return [{"id": 4, "admin_id": 77,
                 "sent_at": datetime(2026, 12, 17, 5, 3, tzinfo=timezone.utc)}]


class _Bot:
    def __init__(self):
        self.xabarlar = []

    async def send_message(self, chat_id, text, **kw):
        self.xabarlar.append((chat_id, text))


async def _yubor(baza, bot):
    """Bitta aylanish; (voqealar, adminga ketgan xabarlar) qaytaradi."""
    async def send_many(src_chat_id, src_message_id, buttons, target_ids, **kw):
        baza.voqea.append(("yuborish", list(target_ids)))
        return len(target_ids), 0, False, False

    asl = (daily.database_module, daily.bot, broadcast.database_module, broadcast._send_to_many)
    daily.database_module, daily.bot = baza, bot
    broadcast.database_module, broadcast._send_to_many = baza, send_many
    try:
        await daily._rejali_tarqatmalarni_yubor()
    finally:
        (daily.database_module, daily.bot,
         broadcast.database_module, broadcast._send_to_many) = asl


async def main():
    # ── 1) ro'yxat o'qilmasa: belgilanmaydi, «0 ta» deb aytilmaydi ──────
    baza, bot = _Baza(users_xato=True), _Bot()
    await _yubor(baza, bot)
    check(1, "oluvchilar o'qilmasa tarqatma «yuborildi» deb BELGILANMAYDI (keyingi aylanishda qayta urinadi)",
          ("sent", 9) not in baza.voqea and not bot.xabarlar)

    # ── 2-3) oddiy holat: tartib va yakun belgisi ───────────────────────
    baza, bot = _Baza(), _Bot()
    await _yubor(baza, bot)
    check(2, "avval «yuborildi» belgisi, keyin yuborish (ikki marta ketmasin), oxirida «tugadi»",
          baza.voqea == [("sent", 9), ("yuborish", [1, 2]), ("done", 9)])
    check(3, "adminga natija aytiladi", len(bot.xabarlar) == 1 and "2 ta" in bot.xabarlar[0][1])

    # ── 4-5) deploy yarmida uzgan tarqatma: bir marta aytiladi ──────────
    baza, bot = _Baza(), _Bot()
    asl = (daily.database_module, daily.bot)
    daily.database_module, daily.bot = baza, bot
    chegara = datetime(2026, 12, 17, 5, 10, tzinfo=timezone.utc)
    try:
        await daily._uzilgan_tarqatmalarni_ayt(chegara)
    finally:
        daily.database_module, daily.bot = asl
    check(4, "faqat SHU jarayondan oldin boshlangan va tugamagan tarqatmalar so'raladi",
          baza.voqea[0] == ("uzilgan?", chegara))
    check(5, "adminga yarim qolgani aytiladi va qator yopiladi (har deployda takrorlanmasin)",
          ("done", 4) in baza.voqea and len(bot.xabarlar) == 1
          and bot.xabarlar[0][0] == 77 and "#4" in bot.xabarlar[0][1]
          and "olmagan" in bot.xabarlar[0][1])

    print("\ntest_rejali_tarqatma.py: 5/5 OK")


if __name__ == "__main__":
    asyncio.run(main())
