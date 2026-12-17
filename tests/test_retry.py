# -*- coding: utf-8 -*-
"""«↻ Qayta so'rash» tugmasi (handlers/callbacks.py).

Jim nosozliklar:
  ⛔️ callback'ga IKKI marta javob — ikkinchisini Telegram rad etadi va
     «N soniya kuting» / «urinish tugadi» ogohlantirishi ko'rinmaydi;
  ⛔️ qayta urinish ball yechmaydi — asl so'rovning bali xatoda qaytgan,
     ya'ni tugma tekin kanal bo'lardi;
  ⛔️ Pro odam bepul model bilan, rasmsiz javob oladi (user_id/is_pro yo'q);
  ⛔️ tarixga faqat JAVOB yoziladi — model keyin savolsiz javobni ko'radi;
  ⛔️ «To'xtatish» bosilgan qayta urinish yana ikki marta o'zi boshlanadi
     (bo'sh javob «xato» deb sanalardi);
  ⛔️ javob yetib borgach fayl yuborish yiqilsa, butun so'rov qaytadan ketadi;
  ⛔️ texnik ta'tilda tugma modelni chaqiraveradi;
  ⛔️ hujjat xatosidan keyingi urinishda fayl biriktirilmaydi, tarixga esa
     faylning 15 000 belgili matni yoziladi.

Tarmoqsiz va bazasiz.
"""
import asyncio
import os
import sys
import time
from types import SimpleNamespace as NS

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import handlers.callbacks as cb     # noqa: E402
from core import memory as mem      # noqa: E402


def check(n, nom, shart):
    assert shart, f"[{n}] {nom} — YIQILDI"
    print(f"[{n}] {nom} OK")


class Xabar:
    async def edit_reply_markup(self, **kw):
        return None

    async def edit_text(self, *a, **kw):
        return None


class Query:
    def __init__(self, uid=7):
        self.data = "retry:7"
        self.from_user = NS(id=uid, full_name="Ali")
        self.message = Xabar()
        self.javoblar = []

    async def answer(self, *a, **kw):
        self.javoblar.append((a, kw))


chaqiruv = {"kvota": [], "gpt": [], "tarix": [], "qaytar": []}


async def kvota(uid, narx):
    chaqiruv["kvota"].append(narx)
    return {"allowed": True, "plan": "pro", "unlimited": False}


async def qaytar(uid, narx, q=None):
    chaqiruv["qaytar"].append(narx)


def gpt(chat_id, prompt, **kw):
    chaqiruv["gpt"].append(kw)

    async def gen():
        yield "javob"
    return gen()


HOLAT = {"toxtat": False, "tatil": None, "fayl_xato": False}


async def oqim(message, gen, images=None, vidjetlar=None, toxtadi=None):  # process_stream_draft imzosi
    if HOLAT["toxtat"]:
        # Foydalanuvchi birinchi harfdan oldin «To'xtatish»ni bosdi.
        toxtadi.append(True)
        return ""
    return "".join([c async for c in gen])


async def tarix(chat_id, matn, role="user", **kw):
    chaqiruv["tarix"].append(role)
    chaqiruv.setdefault("tarix_matn", []).append(matn)


async def tatil(uid):
    return HOLAT["tatil"]


async def fayl_yubor(chat_id, fayllar, thread_id=0):
    if HOLAT["fayl_xato"]:
        raise RuntimeError("Telegram uzildi")


async def _uxlamaydi(_):
    return None

cb.database.get_maintenance_notice_for = tatil
cb._send_output_files = fayl_yubor
cb.asyncio.sleep = _uxlamaydi


cb._check_quota, cb._refund_quota = kvota, qaytar
cb.get_gpt_reply, cb.process_stream_draft, cb.safe_update_history = gpt, oqim, tarix


def yozuv():
    mem.failed_requests.clear()
    mem.ongoing_requests.clear()
    mem.store_failed_request(chat_id=7, user_id=7, prompt="dollar kursi",
                             original_text="", error_message_id=1)


# ── 1. Cooldown: ogohlantirish — YAGONA javob ─────────────────────
yozuv()
mem.user_last_action_ts[7] = time.time()
q = Query()
asyncio.run(cb.handle_retry_callback(q))
check(1, "kutish ogohlantirishi yagona va show_alert bilan",
      len(q.javoblar) == 1 and q.javoblar[0][1].get("show_alert"))

# ── 2. Begona odam: ham yagona javob ──────────────────────────────
mem.user_last_action_ts.clear()
q = Query(uid=99)
asyncio.run(cb.handle_retry_callback(q))
check(2, "begona bosganda ham yagona ogohlantirish",
      len(q.javoblar) == 1 and q.javoblar[0][1].get("show_alert"))

# ── 3. Muvaffaqiyat: ball yechiladi, Pro uzatiladi, savol+javob tarixda ──
mem.user_last_action_ts.clear()
q = Query()
asyncio.run(cb.handle_retry_callback(q))
check(3, "qayta urinish ball yechadi", len(chaqiruv["kvota"]) == 1)
check(4, "modelga user_id, is_pro va rasm ro'yxati beriladi",
      chaqiruv["gpt"] and chaqiruv["gpt"][-1].get("user_id") == 7
      and chaqiruv["gpt"][-1].get("is_pro") is True
      and isinstance(chaqiruv["gpt"][-1].get("images_out"), list))
check(5, "tarixga SAVOL ham, JAVOB ham yoziladi (shu tartibda)",
      chaqiruv["tarix"] == ["user", "assistant"])
check(6, "muvaffaqiyatda ball qaytarilmaydi va yozuv tozalanadi",
      not chaqiruv["qaytar"] and 7 not in mem.failed_requests)
check(7, "callback'ga yagona javob", len(q.javoblar) == 1)



def tozala():
    for k in chaqiruv:
        chaqiruv[k] = []
    mem.user_last_action_ts.clear()


# ── 8. «To'xtatish»: qayta boshlanmaydi, ball qaytadi, tugma qoladi ──
yozuv(); tozala()
HOLAT["toxtat"] = True
asyncio.run(cb.handle_retry_callback(Query()))
HOLAT["toxtat"] = False
check(8, "to'xtatilgan qayta urinish o'zi qayta BOSHLANMAYDI (model bir marta chaqirildi)",
      len(chaqiruv["gpt"]) == 1)
check(9, "hech narsa yetmagani uchun ball qaytadi, yozuv qoladi (yana bosish mumkin)",
      len(chaqiruv["qaytar"]) == 1 and 7 in mem.failed_requests)

# ── 10. Javob yetdi, fayl yuborish yiqildi — qaytadan so'ralmaydi ──
yozuv(); tozala()
HOLAT["fayl_xato"] = True


def gpt_fayl(chat_id, prompt, **kw):
    chaqiruv["gpt"].append(kw)
    kw["output_files"].append(("a.pdf", b"x"))

    async def gen():
        yield "mana fayl"
    return gen()


cb.get_gpt_reply = gpt_fayl
asyncio.run(cb.handle_retry_callback(Query()))
cb.get_gpt_reply = gpt
HOLAT["fayl_xato"] = False
check(10, "javob yetib borgach fayl yuborish yiqilsa butun so'rov qaytadan ketmaydi",
      len(chaqiruv["gpt"]) == 1 and chaqiruv["tarix"] == ["user", "assistant"]
      and not chaqiruv["qaytar"])

# ── 11. Texnik ta'til: model chaqirilmaydi, ball yechilmaydi ──────
yozuv(); tozala()
HOLAT["tatil"] = "Texnik ishlar ketmoqda"
q = Query()
asyncio.run(cb.handle_retry_callback(q))
HOLAT["tatil"] = None
check(11, "ta'tilda tugma modelni chaqirmaydi va ball yechmaydi — ogohlantirish chiqadi",
      not chaqiruv["gpt"] and not chaqiruv["kvota"]
      and len(q.javoblar) == 1 and q.javoblar[0][1].get("show_alert"))

# ── 12-13. Hujjat xatosidan keyin: fayl biriktiriladi, tarix qisqa ──
import handlers.messages as hm     # noqa: E402

UZUN = "[Fayl: hisobot.xlsx]\n\nFayl mazmunidan namuna:\n" + "x" * 15000 + "\n\nFoydalanuvchi so'rovi: jami"
mem.failed_requests.clear(); mem.ongoing_requests.clear(); tozala()
mem.store_failed_request(chat_id=7, user_id=7, prompt=UZUN,
                         original_text="", error_message_id=1,
                         tarix="[Fayl yuborildi: hisobot.xlsx]: jami")
hm._pending_files.clear()
hm._remember_file(7, b"PK-baytlar", "hisobot.xlsx")
asyncio.run(cb.handle_retry_callback(Query()))
kw = chaqiruv["gpt"][-1]
check(12, "hujjat qayta so'ralganda fayl baytlari yana sandbox'ga beriladi",
      kw.get("input_file_bytes") == b"PK-baytlar" and kw.get("input_filename") == "hisobot.xlsx")
check(13, "tarixga faylning 15 000 belgili matni emas, qisqa qator yoziladi",
      chaqiruv["tarix_matn"][0] == "[Fayl yuborildi: hisobot.xlsx]: jami")

# ── 14. Fayl xotiradan chiqib ketgan — yolg'on so'rov yuborilmaydi ──
mem.failed_requests.clear(); mem.ongoing_requests.clear(); tozala()
mem.store_failed_request(chat_id=7, user_id=7, prompt=UZUN,
                         original_text="", error_message_id=1,
                         tarix="[Fayl yuborildi: hisobot.xlsx]: jami")
hm._pending_files.clear()
asyncio.run(cb.handle_retry_callback(Query()))
check(14, "fayl eslab qolinmagan bo'lsa model chaqirilmaydi, ball yechilmaydi (faylni qayta so'raydi)",
      not chaqiruv["gpt"] and not chaqiruv["kvota"])

# ── 15. Deploydan keyingi tugma (tiklanish.py): original_text = prompt ──
mem.failed_requests.clear(); mem.ongoing_requests.clear(); tozala()
mem.store_failed_request(7, 7, "dollar kursi", "dollar kursi", 1)
asyncio.run(cb.handle_retry_callback(Query()))
check(15, "deploydan keyingi oddiy so'rov hujjat deb o'ylanmaydi — odatdagidek ishlaydi",
      len(chaqiruv["gpt"]) == 1 and not chaqiruv["gpt"][0].get("input_file_bytes"))

print("\nretry: barcha tekshiruvlar o'tdi (15/15).")
