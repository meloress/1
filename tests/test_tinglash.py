# -*- coding: utf-8 -*-
"""Javob tagidagi 🔊 tugma: qachon chiqadi, nimani o'qiydi, bosilganda nima bo'ladi."""
import asyncio
import os
import sys
from types import SimpleNamespace as N

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from aiogram.exceptions import TelegramBadRequest  # noqa: E402
from aiogram.types import RichMessage  # noqa: E402

from handlers import messages as m  # noqa: E402
from services.ovoz_matni import bolaklarga, jadval_ovozga, rich_ovozga  # noqa: E402
from tests._manba import kod  # noqa: E402

UZUN = "Telefonni o'chirib yoqing va sozlamalarni tekshiring. " * 6

# [1] Tugma qachon chiqadi: shaxsiy chat, ovozsiz, o'qishga arzigulik matn.
shaxsiy, guruh = N(chat=N(type="private")), N(chat=N(type="supergroup"))
assert m._tinglasa_boladimi(shaxsiy, UZUN, "text")
assert not m._tinglasa_boladimi(guruh, UZUN, "text")
assert not m._tinglasa_boladimi(shaxsiy, UZUN, "voice")        # ovozi allaqachon keladi
assert not m._tinglasa_boladimi(shaxsiy, "Salom! Yordam kerakmi?", "text")
assert not m._tinglasa_boladimi(shaxsiy, "```python\n" + "print(1)\n" * 80 + "```", "text")
print("[1] tugma faqat kerakli javobda OK")

# [2] Bitta qator, faqat ikonkalar; hech biri bo'lmasa — bo'sh.
q = m._javob_tugmalari("Kod:\n```python\nprint(1)\n```", True)
assert q.count("<tg-button-row") == 1 and q.index("🔊") < q.index("📋"), q
assert f'data="{m.TINGLASH_CB}"' in q and m._javob_tugmalari("matn", False) == "", q
print("[2] ikonkalar bitta qatorda OK")

# [3] TURI bo'yicha tashlash: kod, rasm izohi, tugma, footer, yig'ilgan qism,
#     formula bloki, izoh raqami, premium emoji, spoyler — o'qilmaydi.
P = lambda *t: {"type": "paragraph", "text": list(t)}  # noqa: E731
xabar = RichMessage.model_validate({"blocks": [
    {"type": "heading", "size": 3, "text": "Batareya"},
    P("Avval ", {"type": "bold", "text": "o'chiring"},
      {"type": "custom_emoji", "custom_emoji_id": "1", "alternative_text": "🔋"},
      {"type": "reference_link", "text": "[1]", "reference_name": "a"},
      {"type": "spoiler", "text": "YASHIRIN"}, "."),
    {"type": "pre", "text": "KODMATN", "language": "python"},
    {"type": "mathematical_expression", "expression": "FORMULA"},
    {"type": "list", "items": [{"label": "1.", "blocks": [P("bir")]}]},
    {"type": "list", "items": [{"label": "•", "blocks": [P("ikki")]}]},
    {"type": "table", "cells": [
        [{"align": "left", "valign": "top", "text": "SARLAVHA", "is_header": True}],
        [{"align": "left", "valign": "top", "text": "Olma"},
         {"align": "left", "valign": "top", "text": "100 so'm"}]]},
    {"type": "details", "summary": "BATAFSIL", "blocks": [P("YOPIQ")]},
    {"type": "expandable_blockquote", "blocks": [P("MANBALAR kun.uz")]},
    {"type": "footer", "text": "PASTKI"},
    {"type": "buttons", "buttons": [{"text": "TUGMA", "callback_data": "x"}]},
]})
assert rich_ovozga(xabar.blocks) == "Batareya\nAvval o'chiring.\n1. bir\nikki\nOlma, 100 so'm.", \
    repr(rich_ovozga(xabar.blocks))
print("[3] keraksiz bloklar o'qilmaydi OK")

# [4] Bo'laklash: matn yo'qolmaydi, gap o'rtasidan kesilmaydi, «1.» bandidan ajralmaydi.
assert jadval_ovozga([["a", "b"]] * 6) == ""
b = bolaklarga(UZUN * 5)
assert len(b) > 2 and " ".join(b) == (UZUN * 5).strip() and all(x.endswith(".") for x in b)
assert bolaklarga("1. Suv iching.\n2. Dam oling.", 5) == ["1. Suv iching.", "2. Dam oling."]
assert bolaklarga("Bir\nIkki") == ["Bir\nIkki"]
print("[4] bo'laklash OK")


class Bot:
    def __init__(self, xato=None):
        self.xato, self.ovoz, self.audio, self.matn = xato, [], [], []

    async def send_voice(self, chat_id, voice, **kw):
        if self.xato:
            raise self.xato
        self.ovoz.append((voice, kw))
        return N(voice=N(file_id="FID"))

    async def send_audio(self, chat_id, audio, **kw):
        self.audio.append(audio)

    async def send_message(self, chat_id, matn, **kw):
        self.matn.append(matn)


class Amal:                                   # ChatActionSender o'rniga
    def __init__(self, **kw): pass
    async def __aenter__(self): pass
    async def __aexit__(self, *a): pass


def sorov(rich=xabar, mid=7):
    javob = []

    async def answer(matn=None, show_alert=False):
        javob.append((matn, show_alert))
    return N(message=N(chat=N(id=5), message_id=mid, rich_message=rich, is_topic_message=True,
                       message_thread_id=9),
             from_user=N(id=5, username="a", full_name="A"), answer=answer), javob


async def yur():
    sintez, yozuv = [], []

    async def ovoz(matn):
        sintez.append(matn)
        await asyncio.sleep(0.01)
        return b"x"
    m.tinglash_ovozi, m.ChatActionSender = ovoz, N(record_voice=Amal)
    m.track_user_activity = lambda *a, **k: yozuv.append(a[2])

    # [5] Bosish: reply + o'sha mavzu; ikkinchi bosish parallel ketmaydi.
    m.bot = Bot()
    (q1, j1), (q2, j2) = sorov(), sorov()
    await asyncio.gather(m.handle_tinglash(q1), m.handle_tinglash(q2))
    assert len(sintez) == 1 and len(m.bot.ovoz) == 1 and "⏳" in j2[0][0]
    assert "KODMATN" not in sintez[0] and "Batareya" in sintez[0]
    kw = m.bot.ovoz[0][1]
    assert kw["reply_parameters"].message_id == 7 and kw["message_thread_id"] == 9, kw
    assert len(j1) == 1 and not m._TINGLASH_BAND
    # Qayta bosish — sintezsiz, tayyor ovozdan.
    await m.handle_tinglash(sorov()[0])
    assert len(sintez) == 1 and m.bot.ovoz[1][0] == "FID" and yozuv == ["tinglash"] * 2
    print("[5] yuborish, ikki marta bosish, qayta bosish OK")

    # [6] Eski xabar, taqiqlangan ovoz, yiqilgan sintez — hech biri jim qolmaydi.
    q, j = sorov(rich=None)
    await m.handle_tinglash(q)
    assert j[0][1] is True and len(sintez) == 1
    m.bot = Bot(TelegramBadRequest(method=None, message="Bad Request: VOICE_MESSAGES_FORBIDDEN"))
    await m.handle_tinglash(sorov(mid=8)[0])
    assert m.bot.audio and not m.bot.matn

    async def yiqil(matn):
        return None
    m.tinglash_ovozi, m.bot = yiqil, Bot()
    await m.handle_tinglash(sorov(mid=10)[0])
    assert m.bot.matn and not m._TINGLASH_BAND
    print("[6] xato holatlari OK")


asyncio.run(yur())

# [7] ⛔️ Tugma Gemini kvotasi va OpenAI pulini yemaydi; main.py'da ulangan.
manba = kod("services/ai.py").split("async def tinglash_ovozi(")[1].split("\n_STT_PRO_MODEL")[0]
assert "_gemini_tts" not in manba and "openai_client" not in manba and "madina_uchun" in manba
assert "messages_module.handle_tinglash" in kod("main.py")
print("[7] bepul ovoz va ulanish OK")

print("\ntest_tinglash: 7/7 OK")
