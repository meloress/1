"""Admin tomonidagi mayda, lekin ko'zga tashlanadigan nomuvofiqliklar.
Ishga tushirish: python tests/test_panel_mayda.py

  ⛔️ jurnal ikonkasi panelda yo'q kalitga qaraydi — qator nuqta bilan chiqadi;
  ⛔️ «Keyinroq yuborish» ko'rsatgan namunani parser o'zi rad etadi: admin
     «ertaga 09:00» deb yozadi, javob — «Vaqtni tushunmadim. Masalan: ertaga
     09:00», aylana bo'ylab.

Baza va tarmoq yo'q.
"""

import os
import re
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pathlib import Path

from core.config import AUDIT_ACTIONS, AUDIT_ESKI
from db import database
from handlers.admin import broadcast
from tests._manba import js_kod

ROOT = Path(__file__).resolve().parent.parent

# 1) Har audit amalining ikonkasi panelda BOR
js = js_kod((ROOT / "web" / "static" / "panel.js").read_text(encoding="utf-8"))
blok = js[js.index("var IKONKA = {"):]
blok = blok[:blok.index("};")]
panelda = set(re.findall(r"^\s*([a-z_0-9]+):\s*'", blok, flags=re.M))
kerak = {ikonka for _nom, ikonka in {**AUDIT_ACTIONS, **AUDIT_ESKI}.values()}
assert len(panelda) > 10, f"IKONKA ro'yxati o'qilmadi: {panelda}"
yoq = sorted(kerak - panelda)
assert not yoq, f"jurnal ikonkasi panelda yo'q (qator nuqta bilan chiqadi): {yoq}"
print(f"[1] audit ikonkalarining hammasi ({len(kerak)} ta) panelda bor OK")

# 2) Rejalashtirish so'rovidagi namuna — parser QABUL QILADIGAN shaklda
namuna = broadcast._vaqt_namunasi()
assert database.parse_run_at(namuna) is not None, f"namunani parser rad etadi: {namuna}"
print(f"[2] «Keyinroq yuborish» namunasi ({namuna}) parserdan o'tadi OK")

# 3) Va'da qilinmaydigan shakllar matnda YO'Q
for matn in (broadcast._VAQT_SORASH, broadcast._VAQT_XATO):
    assert "{}" in matn and "ertaga" not in matn and "soatdan keyin" not in matn, matn
    for misol in re.findall(r"<code>(.*?)</code>", matn.format(namuna)):
        assert database.parse_run_at(misol) is not None, f"matndagi misol ishlamaydi: {misol}"
print("[3] so'rov va xato matnidagi har misol haqiqatan ishlaydi OK")



def check(n, nom, shart):
    assert shart, f"[{n}] {nom} — YIQILDI"
    print(f"[{n}] {nom} OK")


# ── 4) «Tanlangan odamlarga» tarqatma: segment yoziladi ───────────
# Yozilmaganda (a) jurnalda «? · 3 kishiga yetdi» chiqardi; (b) admin oldin
# «Hammaga»ni bosgan bo'lsa eski qiymat qolib, tanlangan 3 kishilik xabarni
# «Keyinroq yuborish» HAMMAGA rejalashtirib yuborardi.
import asyncio                                   # noqa: E402
from types import SimpleNamespace as NS          # noqa: E402


class _State:
    def __init__(self):
        # "segment" — oldingi bosishdan qolgan qiymat
        self.data = {"segment": "all", "src_chat_id": 1, "src_message_id": 2}

    async def update_data(self, **kw):
        self.data.update(kw)

    async def set_state(self, s):
        self.data["_holat"] = s

    async def get_data(self):
        return dict(self.data)


async def _ruxsat(q):
    return True


async def _hech(*a, **k):
    return None

broadcast.require_admin_or_deny_query = _ruxsat
st = _State()
q = NS(data="bcast:seg:pick", from_user=NS(id=1), answer=_hech, message=NS(answer=_hech))
asyncio.run(broadcast.broadcast_segment_callback(q, st))
check(4, "«Tanlangan odamlarga»: segment=pick yoziladi (eski «Hammaga» qolmaydi)",
      st.data.get("segment") == "pick")

# ── 5-6) Jurnal: foydalanuvchi shikoyati xom JSON bo'lib chiqmaydi ─
from web import api                              # noqa: E402
xom = '{"reported_chat_id": null, "text": "Bot javob bermayapti, \\"salom\\" desam ham"}'
check(5, "user_report: jurnalda xom JSON emas, xabar matni ko'rinadi",
      api._tafsilot("user_report", xom) == 'Bot javob bermayapti, "salom" desam ham')
check(6, "user_report: kesilgan (yaroqsiz) JSON'dan ham matn olinadi",
      api._tafsilot("user_report", '{"reported_chat_id": null, "text": "Juda uzun shikoyat mat')
      == "Juda uzun shikoyat mat")

print("\npanel_mayda: barcha tekshiruvlar o'tdi (6/6).")
