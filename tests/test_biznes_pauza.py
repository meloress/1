# -*- coding: utf-8 -*-
"""Telegram Business — uzatishdan keyin jim qolmaslik va alifbo.

Jonli sinov (2026-09-26): bot "10 da CS2 ga borasanmi?" savolini to'g'ri
egasiga uzatdi va "кейин aytaman" (ikki alifbo aralash!) deb yozdi. Keyin
suhbatdosh yana yozdi — javobsiz qoldi. Avval 3 soat pauza + bir marta
"Hozir bandman" qilingan edi; egasi buni ham "javob bermayapti" deb ko'rdi
va so'radi: "Og'abek online bo'lganda o'zi javob beradi" desin, keyin
javob beraversin. Bu test ushlaydigan jim nosozliklar:

  ⛔️ uzatishdan keyin suhbatdosh javobsiz qoladi (pauza qaytib kelgan);
  ⛔️ bazada qolgan eski 'uzatish' pauzasi botni jim qiladi;
  ⛔️ egasi O'ZI yozgan suhbatga bot aralashadi (u pauza qolishi shart);
  ⛔️ lotinda yozgan suhbatdoshga kirill harfli javob ketadi.

Tarmoqsiz va bazasiz ishlaydi.

Ishga tushirish:
    PYTHONIOENCODING=utf-8 python tests/test_biznes_pauza.py
"""
import asyncio
import os
import sys
from types import SimpleNamespace as NS

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import handlers.biznes as b              # noqa: E402
from db import database                  # noqa: E402

EGASI, MIJOZ, DM = 7001, 9002, 7001


def check(n, nom, shart):
    assert shart, f"[{n}] {nom} — YIQILDI"
    print(f"[{n}] {nom} OK")


# ── 1-3. Alifbo ──────────────────────────────────────────────────
L = b.uz_lotinga
check(1, "o'zbek kirill → lotin: ў, ғ, қ, ҳ, ш, ё, е (so'z boshida ye)",
      [L(x) for x in ("кейин aytaman.", "Ўзбекистон", "ғалаба", "Қўқон", "Шаҳар",
                      "Ёшлар", "ер", "кечаси")]
      == ["keyin aytaman.", "O'zbekiston", "g'alaba", "Qo'qon", "Shahar",
          "Yoshlar", "yer", "kechasi"])
check(2, "suhbatdosh lotinda — javobdagi kirill o'giriladi",
      b.alifboga_mosla("кейин aytaman", "bugun borasanmi") == "keyin aytaman")
check(3, "suhbatdosh kirillda (rus/o'zbek) yoki javob toza lotin — TEGILMAYDI",
      b.alifboga_mosla("Завтра напишу", "завтра придешь?") == "Завтра напишу"
      and b.alifboga_mosla("Salom!", "salom") == "Salom!")

# ── Soxta dunyo ──────────────────────────────────────────────────
q = []
holat = {"model": "Salom!", "pauza": None, "band_yuborildi": False, "tanlov": None}


class SoxtaBot:
    async def send_message(self, chat_id, text, business_connection_id=None, **kw):
        q.append(("send", chat_id, text, business_connection_id, kw.get("reply_markup")))
        return NS(chat=NS(id=chat_id), message_id=len(q) + 900)

    async def send_chat_action(self, *a, **k):
        pass

    async def read_business_message(self, *a, **k):
        pass


async def soxta_gpt(chat_id, prompt, **kw):
    yield holat["model"]


async def hech(*a, **k):
    return None


async def rost(*a):
    return True


async def ruxsat(*a):
    return {"allowed": True, "unlimited": False}


async def bosh(*a, **k):
    return {}


async def bilim(_):
    return ""


async def chat_holati(owner, chat):
    p = holat["pauza"]
    return {"ochirilgan": False, "pauza": p is not None, "uzatish": p == "uzatish"}


async def pauza(owner, chat, soat, sabab="egasi"):
    holat["pauza"], holat["band_yuborildi"] = sabab, False
    q.append(("pauza", sabab))


async def band_ol(owner, chat):
    # SQL kabi atomik: faqat uzatish pauzasida va bir marta.
    if holat["pauza"] == "uzatish" and not holat["band_yuborildi"]:
        holat["band_yuborildi"] = True
        return True
    return False


async def kutayotgan(owner, chat):
    return holat["tanlov"]


async def yarat(*a):
    return 1


async def tarix(chat_id, content, role="user", thread_id=0, **kw):
    q.append(("tarix", content, role))


async def birinchi(*a, **k):
    return True

b.bot = SoxtaBot()
b.get_gpt_reply = soxta_gpt
b.safe_update_history = tarix
b.track_user_activity = lambda *a: None
b.BIZNES_MERGE_WAIT = 0.01
b.BIZNES_KUTISH_SONIYA = 0      # avtomat kutishi — alohida testda
b._birinchi_marta = birinchi
for nom, f in dict(pro_tarifmi=rost, get_maintenance_notice_for=hech,
                   biznes_mijoz_korildi=hech, check_and_consume_daily=ruxsat,
                   refund_daily=hech, biznes_bilim_ol=bilim, biznes_uslub_ol=bosh,
                   biznes_namuna_qosh=bosh, biznes_chat_holati=chat_holati,
                   biznes_pauza=pauza,
                   biznes_kutayotgan_tanlov=kutayotgan, biznes_loyiha_eskirt=hech,
                   biznes_loyiha_yarat=yarat, biznes_mavzu_ol=hech).items():
    setattr(database, nom, f)

UL = {"owner_id": EGASI, "owner_chat": DM, "yoqilgan": True, "rejim": "avtomat",
      "ish_vaqti": None, "avto_belgi": False,
      "huquqlar": {"can_reply": True, "can_read_messages": True}}
database._biznes_kesh["c1"] = UL


async def ulanish_bor(conn_id):
    return database.biznes_ulanish_ol(conn_id)

b._ulanish = ulanish_bor
mid = [100]


def xabar(matn, kimdan=MIJOZ):
    mid[0] += 1
    return NS(business_connection_id="c1", text=matn, caption=None,
              sender_business_bot=None, voice=None, photo=None,
              from_user=NS(id=kimdan, username="ali", full_name="Ali"),
              chat=NS(id=MIJOZ), message_id=mid[0], reply_to_message=None)


def ishga(*xabarlar):
    q.clear()

    async def run():
        for x in xabarlar:
            await b.biznes_xabar(x)
            await asyncio.sleep(0.05)
    asyncio.run(run())


def mijozga():
    return [x[2] for x in q if x[0] == "send" and x[3]]


def egasiga():
    return [x for x in q if x[0] == "send" and not x[3]]


# ── 4-5. Uzatish: kirill neytral gap lotinga, pauza YO'Q ─────────
holat["model"] = ("[tanlov: 10 da borasizmi? | boraman | bugun yo'q] "
                  "Олимжон онлайн бўлганда ўзи жавоб беради.")
ishga(xabar("bugun kech 10 larda cs2 ga borasanmi?"))
check(4, "uzatish: suhbatdosh lotinda yozgan — gap lotinda, model yozgan kirill "
          "matn emas (gapni kod tanlaydi)",
      len(mijozga()) == 1 and mijozga()[0] in b.UZATISH_GAPLARI["shaxsiy"]["uz"])
check(5, "uzatishdan keyin pauza qo'yilmaydi", not any(x[0] == "pauza" for x in q))

# ── 6. Uzatishdan keyin yana yozdi — har biriga javob ────────────
holat["model"] = "Salom!"
ishga(xabar("nimaga sen kimsan"), xabar("aloo"))
check(6, "uzatishdan keyin suhbatdosh yana yozsa — bot javob beraveradi",
      mijozga() == ["Salom!", "Salom!"])

# ── 7. Bazada qolgan eski 'uzatish' pauzasi e'tiborsiz ───────────
holat["pauza"] = "uzatish"
ishga(xabar("hali ham?"))
check(7, "eski 'uzatish' pauzasi botni jim qilmaydi", mijozga() == ["Salom!"])

# ── 8. Egasi o'zi yozgan pauza — jimlik ──────────────────────────
holat["pauza"] = None
ishga(xabar("kelaman", kimdan=EGASI), xabar("zo'r, kutaman"))
check(8, "egasi o'zi yozgan (uning qo'lidagi) suhbat: bot JIM",
      ("pauza", "egasi") in q and mijozga() == [])

# ── 9. Uzatish gapi ──────────────────────────────────────────────
birinchi = lambda x: x[0]  # noqa: E731
check(9, "uzatish gapi: birinchi shaxsda, suhbatdosh tilida, vaqt va'dasiz; "
         "botni fosh qiladigan «online bo'lganda» yo'q",
      b.uzatish_matni("tanlov", "Chekni ko'rdim", "ovqatlandingmi", birinchi) == "keyinroq yozaman"
      and b.uzatish_matni("egasiga", "", "Хочу заказать", birinchi) == "уточню и напишу"
      and b.uzatish_matni("egasiga", "", "нарх канча", birinchi) == "аниқлаб ёзаман"
      and b.uzatish_matni("tanlov", "", "are you free tomorrow?", birinchi) == "I'll text you later"
      and not any(any(k in g.lower() for k in ("online", "hozir", "сейчас", "daqiqa"))
                  for t in b.UZATISH_GAPLARI.values() for gl in t.values() for g in gl)
      and "online" not in b.mijoz_yoriqnomasi("", avtomat=True, ism="Og'abek"))
check("9b", "egasiga: bilimdagi fakt + yangi qatorda gap; uchinchi shaxs yoki modelning "
            "o'z va'dasi fakt emas — tashlanadi",
      b.uzatish_matni("egasiga", "Ko'ylak 150 ming", "ko'ylak bormi", birinchi)
      == "Ko'ylak 150 ming\naniqlab yozaman"
      and b.uzatish_matni("egasiga", "XL ni egasi aniqlaydi", "XL bormi", birinchi)
      == "aniqlab yozaman"
      and b.uzatish_matni("egasiga", "Hozir aniqlab aytaman.", "chegirma bormi", birinchi)
      == "aniqlab yozaman")

check(10, "variantdan neytral gap va egasining ismi olib tashlanadi (egasi bosadi)",
      b.egasi_variantlari(["Ha, boraman", "Og'abek online bo'lganda o'zi javob beradi.",
                           "Og'abek bormaydi", "Олимжон онлайн будет"], "Og'abek")
      == ["Ha, boraman"])

# ── 11-13. Avtomat kutishi va egasining o'z vaqtlari ─────────────
# Egasi: mijoz yozsa bot `kutish_soniya` jim; shu orada egasi o'zi yozsa —
# bot umuman javob bermaydi va chat `pauza_soat` pauzada.
soatlar = []


async def pauza_soat(owner, chat, soat, sabab="egasi"):
    soatlar.append(soat)
    await pauza(owner, chat, soat, sabab)

database.biznes_pauza = pauza_soat
UL.update(kutish_soniya=0.3, pauza_soat=5)
holat["pauza"], holat["model"] = None, "Salom!"


def kutib(*qadamlar):
    """(xabar, keyin_kutish) juftlari."""
    q.clear()
    b.text_merge_buffers.clear()     # oldingi tsiklda uzilgan bufer qolmasin

    async def run():
        for x, t in qadamlar:
            await b.biznes_xabar(x)
            await asyncio.sleep(t)
    asyncio.run(run())

kutib((xabar("narxi qancha?"), 0.1))
check(11, "kutish tugamaguncha bot yozmaydi", mijozga() == [])
kutib((xabar("narxi qancha?"), 0.5))
check(12, "egasi yozmasa — kutishdan keyin avtojavob", mijozga() == ["Salom!"])
holat["pauza"] = None
kutib((xabar("narxi qancha?"), 0.1), (xabar("80 ming", kimdan=EGASI), 0.5))
check(13, "kutish paytida egasi yozdi — bot JIM, pauza egasi tanlagan 5 soat",
      mijozga() == [] and soatlar == [5])
check(14, "sozlama tugmasi: navbatdagi qiymat, oxiridan keyin boshiga; nomlari",
      b.keyingi((0, 15, 30, 60, 300), 30) == 60 and b.keyingi((0, 15, 30), 30) == 0
      and b.keyingi((1, 3, 5), 3) == 5
      and (b.davomiylik(30), b.davomiylik(300), b.davomiylik(0))
      == ("30 soniya", "5 daqiqa", "yo'q"))

# ── 15. «Men yozganda jim: yo'q» (0) — pauza yozilmaydi ──────────────
# Egasining qarori (2026-12-17): kutayotgan xabarga bot baribir JIM (egasi
# javob berdi) — faqat KEYINGI xabarlarga javob beradi
# (`test_biznes_egasi_javobi.py` 3, 3b).
from core.config import BIZNES_PAUZA_VARIANT
UL.update(pauza_soat=0)
holat["pauza"] = None
soatlar.clear()
kutib((xabar("narxi qancha?"), 0.1), (xabar("80 ming", kimdan=EGASI), 0.5))
check(15, "«yo'q»: pauza YOZILMAYDI (boshqa pauzani o'chirmasin), nomi «yo'q», tugma 24→0→1",
      soatlar == [] and mijozga() == []
      and b.pauza_nomi(0) == "yo'q" and b.pauza_nomi(5) == "5 soat"
      and BIZNES_PAUZA_VARIANT[0] == 0 and b.keyingi(BIZNES_PAUZA_VARIANT, 24) == 0
      and b.keyingi(BIZNES_PAUZA_VARIANT, 0) == 1)
UL.update(pauza_soat=5)

print("\nHammasi o'tdi: 15/15")
