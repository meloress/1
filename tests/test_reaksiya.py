# -*- coding: utf-8 -*-
"""Rahmat / maqtovga ❤ reaksiya (`messages._MINNATDOR_RE`, 2026-12-24).

Reaksiya — bezak: faqat qisqa minnatdorchilik/maqtovga, faqat shaxsiy chatda,
xatosi hech qachon javob yo'lini to'xtatmaydi."""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from handlers import messages as m  # noqa: E402
from _manba import kod  # noqa: E402

# [1] Minnatdorchilik va maqtov — topiladi (har xil yozilishi).
for s in ("rahmat", "Katta raxmat!", "zo'r", "zoʻr ekan", "qoyil", "Barakalla",
          "спасибо", "раҳмат", "thanks", "thank you bro", "tashakkur"):
    assert m._MINNATDOR_RE.search(s), s
print("[1] rahmat/maqtov topildi OK")

# [2] Oddiy savol va so'z ichidagi o'xshash bo'lak — topilmaydi.
for s in ("salom", "zo'rlik nima", "rahmatullayev kim", "superkompyuter",
          "python o'rganay", "zorro filmi"):
    assert not m._MINNATDOR_RE.search(s), s
print("[2] oddiy xabarlarda reaksiya yo'q OK")


# [3] Reaksiya xatosi ko'tarilmaydi (bezak javobni to'xtatmasin).
class Xabar:
    async def react(self, *_a, **_k):
        raise RuntimeError("REACTION_INVALID")


asyncio.run(m._minnatdorlikka_reaksiya(Xabar()))
print("[3] reaksiya xatosi yutildi OK")

# [4] Manba: faqat shaxsiy chat, qisqa va savolsiz xabar; vazifa havolasi saqlanadi.
k = kod("handlers/messages.py")
i = k.index("_minnatdorlikka_reaksiya(message)")
shart = k[k.rindex("if ", 0, i):i]
assert 'chat.type == "private"' in shart and "len(text_str) <= 60" in shart \
    and '"?" not in text_str' in shart, shart
assert "_REAKSIYA_VAZIFALARI.add(t)" in k
print("[4] shaxsiy chat, qisqa, savolsiz; vazifa saqlanadi OK")

print("\ntest_reaksiya: 4/4 OK")
