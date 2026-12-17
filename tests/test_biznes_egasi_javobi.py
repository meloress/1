# -*- coding: utf-8 -*-
"""Telegram Business — egasi mijozga O'ZI javob berganda kutayotgan xabar.

Mijozning xabari kutish (`kutish_soniya`) tugaguncha faqat RAM buferida
turadi. Bu test ushlaydigan jim nosozliklar (2026-12-17 auditi):

  ⛔️ «Men yozganda jim: yo'q» (pauza_soat = 0) da egasi javob berdi, bot ham
     kutish tugagach javob yozdi — mijoz IKKI javob oldi;
  ⛔️ egasi `.javob 80 ming` yozdi — bot uni yubordi va kutish tugagach
     o'zi ham javob berdi («80 ming» ikki marta);
  ⛔️ bot to'g'ri jim qolganda ham tarixda egasining javobi mijozning
     savolidan OLDIN turdi — chat «JAVOB KUTMOQDA» bo'lib ko'rindi;
  ⛔️ Telegram'ning o'z avtomatik xabari (salomlashuv / «hozir yo'qman» /
     rejalashtirilgan — `is_from_offline`) «egasi yozdi» deb o'qilib, chatni
     pauzaga qo'ydi va mijozning savoli javobsiz qoldi;
  ⛔️ deploy (jarayon to'xtashi) kutayotgan mijoz xabarini izsiz yo'qotdi.

Tarmoqsiz va bazasiz ishlaydi.

Ishga tushirish:
    PYTHONIOENCODING=utf-8 python tests/test_biznes_egasi_javobi.py
"""
import asyncio
import os
import sys
from types import SimpleNamespace as NS

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import handlers.biznes as b              # noqa: E402
from db import database                  # noqa: E402

EGASI, MIJOZ, DM = 7001, 9002, 7001
KALIT = (MIJOZ, -EGASI)


def check(n, nom, shart):
    assert shart, f"[{n}] {nom} — YIQILDI"
    print(f"[{n}] {nom} OK")


# ── Soxta dunyo ──────────────────────────────────────────────────
q = []
holat = {"pauza": None, "tarix_xato": False}


async def jonli_baza_yoq():
    # ⚠️ `.env` dagi DATABASE_URL — JONLI baza. Soxtalanmagan chaqiruv shu
    # yerda yiqiladi, bazaga yetib bormaydi.
    raise AssertionError("test jonli bazaga chiqmoqchi bo'ldi")

database.pool = None
database.create_db_pool = jonli_baza_yoq


class SoxtaBot:
    async def send_message(self, chat_id, text, business_connection_id=None, **kw):
        q.append(("send", chat_id, text, business_connection_id))
        return NS(chat=NS(id=chat_id), message_id=len(q) + 900)

    async def send_chat_action(self, *a, **k):
        pass

    async def read_business_message(self, *a, **k):
        pass

    async def delete_business_messages(self, conn_id, ids):
        q.append(("ochir", ids))


async def soxta_gpt(chat_id, prompt, **kw):
    # Avtojavob tuzilgan qaror (`javob_formati`) so'raydi, `.javob` — yo'q.
    yield "AVTO" if kw.get("javob_formati") else "QOLDA"


async def hech(*a, **k):
    return None


async def rost(*a):
    return True


async def sanoq(*a):
    return {"allowed": True, "unlimited": False}


async def kvota(uid, narx):
    return {"allowed": True, "unlimited": False, "banned": False}


async def bilim(_):
    return ""


async def uslub(owner, namuna=None):
    return {}


async def chat_holati(owner, chat):
    p = holat["pauza"]
    return {"ochirilgan": False, "pauza": p is not None, "uzatish": p == "uzatish"}


async def pauza(owner, chat, soat, sabab="egasi"):
    holat["pauza"] = sabab
    q.append(("pauza", soat))


async def eskirt(owner, chat, egasi_matni=None):
    q.append(("eskirt", egasi_matni))


async def namuna(owner, matn):
    q.append(("namuna", matn))
    return 1, 0


async def tarix(chat_id, content, role="user", thread_id=0, **kw):
    if holat["tarix_xato"]:
        raise RuntimeError("baza uzildi")
    q.append(("tarix", content, role, chat_id, thread_id))


async def birinchi(*a, **k):
    return True


b.bot = SoxtaBot()
b.get_gpt_reply = soxta_gpt
b.safe_update_history = tarix
b.track_user_activity = lambda *a, **k: None
b.BIZNES_MERGE_WAIT = 0.01
b._birinchi_marta = birinchi
for nom, f in dict(pro_tarifmi=rost, get_maintenance_notice_for=hech,
                   biznes_mijoz_korildi=hech, check_and_consume_daily=sanoq,
                   refund_daily=hech, check_and_consume_quota=kvota, refund_quota=hech,
                   biznes_bilim_ol=bilim, biznes_uslub_ol=uslub,
                   biznes_namuna_qosh=namuna, biznes_chat_holati=chat_holati,
                   biznes_pauza=pauza, biznes_kutayotgan_tanlov=hech,
                   biznes_loyiha_eskirt=eskirt, biznes_mavzu_ol=hech).items():
    setattr(database, nom, f)

UL = {"owner_id": EGASI, "owner_chat": DM, "yoqilgan": True, "rejim": "avtomat",
      "ish_vaqti": None, "avto_belgi": False, "kutish_soniya": 0.3, "pauza_soat": 5,
      "huquqlar": {"can_reply": True, "can_read_messages": True}}
database._biznes_kesh["c1"] = UL


async def ulanish_bor(conn_id):
    return database.biznes_ulanish_ol(conn_id)

b._ulanish = ulanish_bor
mid = [100]


def xabar(matn, kimdan=MIJOZ, **qosh):
    mid[0] += 1
    d = dict(business_connection_id="c1", text=matn, caption=None,
             sender_business_bot=None, voice=None, photo=None,
             from_user=NS(id=kimdan, username="ali", full_name="Ali", language_code="uz"),
             chat=NS(id=MIJOZ), message_id=mid[0], reply_to_message=None)
    d.update(qosh)
    return NS(**d)


def kutib(*qadamlar, keyin=None):
    """(xabar, keyin_kutish) juftlari; `keyin` — oxirida chaqiriladigan korutina."""
    q.clear()
    b.text_merge_buffers.clear()
    b._kartochka.clear()
    holat.update(pauza=None, tarix_xato=False)

    async def run():
        for x, t in qadamlar:
            await b.biznes_xabar(x)
            await asyncio.sleep(t)
        if keyin:
            await keyin()
    asyncio.run(run())


def mijozga():
    return [x[2] for x in q if x[0] == "send" and x[3]]


def tarixda():
    return [(x[1], x[2]) for x in q if x[0] == "tarix"]


# ── 1-2. Egasi kutish paytida qo'lda yozdi (pauza 5 soat) ────────
kutib((xabar("narxi qancha?"), 0.1), (xabar("80 ming", kimdan=EGASI), 0.5))
check(1, "egasi kutish paytida yozdi: bot JIM, bufer yopilgan, pauza yozilgan",
      mijozga() == [] and KALIT not in b.text_merge_buffers and ("pauza", 5) in q)
check(2, "tarixda mijozning savoli egasining javobidan OLDIN (chat «javob kutmoqda» emas)",
      tarixda() == [("narxi qancha?", "user"), ("80 ming", "assistant")]
      and all(x[3:] == (MIJOZ, -EGASI) for x in q if x[0] == "tarix"))

# ── 3. «Men yozganda jim: yo'q» — kutayotgan xabarga baribir JIM ──
UL.update(pauza_soat=0)
kutib((xabar("narxi qancha?"), 0.1), (xabar("80 ming", kimdan=EGASI), 0.5))
check(3, "pauza_soat = 0: pauza YOZILMAYDI, lekin kutayotgan xabarga bot javob bermaydi",
      mijozga() == [] and not any(x[0] == "pauza" for x in q)
      and tarixda() == [("narxi qancha?", "user"), ("80 ming", "assistant")])
kutib((xabar("narxi qancha?"), 0.1), (xabar("80 ming", kimdan=EGASI), 0.1),
      (xabar("yetkazib berasizmi?"), 0.6))
check("3b", "pauza_soat = 0: egasidan KEYIN kelgan yangi savolga bot javob beradi",
      mijozga() == ["AVTO"] and tarixda()[-2:] == [("yetkazib berasizmi?", "user"),
                                                  ("AVTO", "assistant")])
UL.update(pauza_soat=5)

# ── 4. `.javob` — bot yuborgach kutayotgan xabarga ikkinchi javob yo'q ──
kutib((xabar("narxi qancha?"), 0.1), (xabar(".javob 80 ming", kimdan=EGASI), 0.5))
check(4, "`.javob`: mijoz BITTA javob oladi (kutish tugagach avtojavob chiqmaydi)",
      mijozga() == ["QOLDA"] and KALIT not in b.text_merge_buffers)
check("4b", "`.javob`: tarixda savol → javob tartibi, buyruq matni tarixga tushmaydi",
      tarixda() == [("narxi qancha?", "user"), ("QOLDA", "assistant")])


class RadBot(SoxtaBot):
    async def send_message(self, chat_id, text, business_connection_id=None, **kw):
        if business_connection_id:
            raise RuntimeError("BUSINESS_PEER_USAGE_MISSING")
        return await super().send_message(chat_id, text, business_connection_id, **kw)


b.bot = RadBot()
kutib((xabar("narxi qancha?"), 0.1), (xabar(".javob 80 ming", kimdan=EGASI), 0.05))
check("4c", "`.javob` yuborilmasa (Telegram rad etdi) — kutayotgan xabar buferda qoladi",
      KALIT in b.text_merge_buffers)
b.bot = SoxtaBot()

# ── 5-6. Telegram'ning o'z avtomatik xabari (`is_from_offline`) ──
tartib = b._hozirgi_tartib()
kutib((xabar("narxi qancha?"), 0.1),
      (xabar("Salom! Hozir band, keyinroq yozaman.", kimdan=EGASI, is_from_offline=True), 0.6))
check(5, "salomlashuv/«yo'qman» xabari «egasi yozdi» EMAS: pauza, eskirtish, namuna, "
         "poyga belgisi yo'q",
      not any(x[0] in ("pauza", "eskirt", "namuna") for x in q)
      and b._hozirgi_tartib() == tartib)
check(6, "…tarixga `assistant` bo'lib yoziladi va kutayotgan mijoz avtojavobini oladi",
      ("Salom! Hozir band, keyinroq yozaman.", "assistant") in tarixda()
      and mijozga() == ["AVTO"])
kutib((xabar("Salom! Hozir band.", kimdan=EGASI, is_from_offline=False), 0.05))
check("6b", "oddiy (is_from_offline=False) xabar — avvalgidek egasiniki: pauza va namuna",
      ("pauza", 5) in q and ("namuna", "Salom! Hozir band.") in q
      and b._hozirgi_tartib() == tartib + 1)


# ── 7-9. Deploy: kutayotgan buferlar tarixga ─────────────────────
async def saqla():
    b.text_merge_buffers[(555, 0)] = {"parts": ["oddiy DM"], "timer_task": None}
    await b.buferlarni_saqla()
    await asyncio.sleep(0.5)        # kutish o'tdi — taymer bekor bo'lgan bo'lishi kerak

kutib((xabar("narxi qancha?"), 0.05), (xabar("bormi?"), 0.05), keyin=saqla)
check(7, "buferlarni_saqla(): kutayotgan mijoz xabarlari tarixga `user` bo'lib yoziladi",
      tarixda() == [("narxi qancha?\nbormi?", "user")] and KALIT not in b.text_merge_buffers)
check(8, "…taymer bekor (to'xtayotgan jarayon javob yozmaydi), oddiy DM buferiga tegilmaydi",
      mijozga() == [] and (555, 0) in b.text_merge_buffers)


async def xatoli_saqla():
    holat["tarix_xato"] = True
    await b.buferlarni_saqla()

kutib((xabar("narxi qancha?"), 0.05), keyin=xatoli_saqla)
check(9, "tarix yozilmasa ham istisno tashlamaydi (to'xtash ilgagi yiqilmasin)",
      KALIT not in b.text_merge_buffers and tarixda() == [])

b.text_merge_buffers.clear()
print("\nbiznes_egasi_javobi: barcha tekshiruvlar o'tdi (13/13).")
