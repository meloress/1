# -*- coding: utf-8 -*-
"""Telegram Business, 3-bosqich — "Avtomat" rejim.

Bot mijozga O'ZI javob beradi. Bu test ushlaydigan JIM nosozliklar
(REJA.md 3-bosqich):

  ⛔️ `[egasiga: …]` markeri (yoki buzilgani) mijozga ko'rinsa — mijoz
     botning ichki buyrug'ini o'qiydi.
  ⛔️ Texnik xato matni mijozga ketsa.
  ⛔️ Kunlik sanoq tugaganda mijozga "limit tugadi" deyilsa, yoki egasiga
     har xabarda qayta yozilsa.
  ⛔️ Egasi chatga o'zi yozgach bot aralashishda davom etsa (pauza yo'q).
  ⛔️ Ish vaqti yarim tun chegarasida noto'g'ri hisoblansa.
  ⛔️ Bitta chatda ikki parallel javob.

Tarmoqsiz va bazasiz ishlaydi.

Ishga tushirish:
    PYTHONIOENCODING=utf-8 python tests/test_biznes_avtomat.py
"""
import asyncio
import io
import os
import sys
from datetime import datetime
from types import SimpleNamespace as NS

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _manba import kod  # noqa: E402

import handlers.biznes as b              # noqa: E402
from core import config as c             # noqa: E402
from db import database                  # noqa: E402
from services import ai                  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EGASI, MIJOZ, DM = 7001, 9002, 7001


def check(n, nom, shart):
    assert shart, f"[{n}] {nom} — YIQILDI"
    print(f"[{n}] {nom} OK")


def soat(h, m=0):
    return datetime(2026, 9, 25, h, m, tzinfo=database.TASHKENT_TZ)


# ── 1-3. Ish vaqti (Toshkent, yarim tun) ─────────────────────────
tun = "20:00-09:00"
check(1, "20:00-09:00: 23:00 va 08:59 — ishlaydi; 09:00 va 12:00 — yo'q",
      b.ish_vaqtimi(tun, soat(23)) and b.ish_vaqtimi(tun, soat(8, 59))
      and b.ish_vaqtimi(tun, soat(20)) and b.ish_vaqtimi(tun, soat(0))
      and not b.ish_vaqtimi(tun, soat(9)) and not b.ish_vaqtimi(tun, soat(12))
      and not b.ish_vaqtimi(tun, soat(19, 59)))
check(2, "kunduzgi oraliq va «doim»",
      b.ish_vaqtimi("09:00-18:00", soat(12)) and not b.ish_vaqtimi("09:00-18:00", soat(18))
      and b.ish_vaqtimi(None, soat(3)))
check(3, "vaqt_ajrat: qisqa yozuv, tire turlari, yaroqsiz qiymat",
      b.vaqt_ajrat("20-9") == "20:00-09:00" and b.vaqt_ajrat("21:30 – 08:15") == "21:30-08:15"
      and b.vaqt_ajrat("25-9") is None and b.vaqt_ajrat("9-9") is None
      and b.vaqt_ajrat("salom") is None)

# ── 4. Marker ajratish ───────────────────────────────────────────
check(4, "egasiga_ajrat: to'g'ri, buzilgan, yo'q, bo'sh sabab",
      ai.egasiga_ajrat("[egasiga: chegirma] Aniqlab aytaman.") == ("Aniqlab aytaman.", "chegirma")
      and ai.egasiga_ajrat("Salom! [egasiga: narx") == ("Salom!", None)
      and ai.egasiga_ajrat("Oddiy javob") == ("Oddiy javob", None)
      and ai.egasiga_ajrat("[ EGASIGA : ]")[1] == "—")

yoriq_a = b.mijoz_yoriqnomasi("bilim", avtomat=True)
yoriq_y = b.mijoz_yoriqnomasi("bilim")
check(5, "avtomat yo'riqnomasida uzatish (egasiga) qarori bor, qoralamada ishlatilmaydi",
      'qaror=\"egasiga\" — egasining biznesi' in yoriq_a and "TO'G'RIDAN-TO'G'RI" in yoriq_a
      and 'qaror=\"egasiga\" ishlatilmaydi' in yoriq_y and b.BUYRUQ_QOIDASI in yoriq_a)

# ── 6. Mijoz yo'li (rasm bilan ham): tool'siz, xotirasiz (haqiqiy get_openai_reply) ──
ushlangan, xotira = {}, []


class FakeStream:
    def __aiter__(self):
        async def gen():
            yield NS(type="response.output_text.delta", delta="Chiroyli gul!", item=None)
        return gen()

    async def get_final_response(self):
        return NS(status="completed", incomplete_details=None, usage=None)


async def fake_open(stack, modellar, **kw):
    ushlangan.update(kw)
    return FakeStream(), "fake"


async def bosh(*a, **k):
    return []


async def hech(*a, **k):
    return None


async def fake_xotira(*a, **k):
    xotira.append(a)
    return [], None


asl = (ai._open_response_stream, ai.safe_get_chat_history,
       ai.safe_history_summary_message, ai._memory_context)
(ai._open_response_stream, ai.safe_get_chat_history,
 ai.safe_history_summary_message, ai._memory_context) = (fake_open, bosh, hech, fake_xotira)


async def yig(gen):
    return [x async for x in gen]

chiqish = asyncio.run(yig(ai.get_openai_reply(
    MIJOZ, "bu nima?", input_image="QUJBQQ==", user_id=EGASI, is_pro=True,
    thread_id=-EGASI, output_files=[], biznes_yoriqnoma=yoriq_a)))
check(6, "mijoz yo'li (rasm bilan): tool yo'q, egasi xotirasi yo'q, yo'riqnoma developer'da",
      not ushlangan.get("tools") and xotira == []
      and yoriq_a not in ushlangan["instructions"]
      and {"role": "developer", "content": yoriq_a} in ushlangan["input"]
      and "".join(chiqish) == "Chiroyli gul!")
# Hafta kuni (2026-12-17): faqat sana aytilganda «ertaga ishlaysizlarmi» savoliga
# model kunni o'zi hisoblab, 6 tadan 3 tasida adashdi (eval_biznes hafta_*).
vaqt_xabari = next(m["content"] for m in ushlangan["input"]
                   if m["role"] == "developer" and m["content"].startswith("[TIZIM MA'LUMOTI]"))
check("6a", "mijoz yo'li: vaqt xabarida bugungi hafta kuni bor",
      ai.HAFTA_KUNLARI[datetime.now(database.TASHKENT_TZ).weekday()] in vaqt_xabari
      and len(ai.HAFTA_KUNLARI) == 7)
# O'ylash darajasi (2026-12-17): suhbat davomidagi qisqa xabar Pro tufayli «high»
# bo'lib ketardi, holbuki sifat testi «low» da o'lchangan.
ushlangan.clear()


async def davomli_tarix(*a, **k):
    return [{"role": "user", "content": "futbolka bormi"},
            {"role": "assistant", "content": "ha bor"}]

ai.safe_get_chat_history = davomli_tarix
asyncio.run(yig(ai.get_openai_reply(MIJOZ, "qancha", user_id=EGASI, is_pro=True,
                                    thread_id=-EGASI, biznes_yoriqnoma=yoriq_a)))
biznes_daraja = ushlangan["reasoning"]["effort"]
ushlangan.clear()
asyncio.run(yig(ai.get_openai_reply(MIJOZ, "qancha", user_id=EGASI, is_pro=True,
                                    tools_enabled=False)))
check("6b", "mijoz yo'li: o'ylash darajasi «low» dan oshmaydi; oddiy chat o'zgarmagan",
      biznes_daraja == "low" and ushlangan["reasoning"]["effort"] == "high")
(ai._open_response_stream, ai.safe_get_chat_history,
 ai.safe_history_summary_message, ai._memory_context) = asl


# ── Soxta dunyo ──────────────────────────────────────────────────
q = []
holat = {"model": "Atirgul 25 000 so'm.", "model_xato": None, "send_xato": None,
         "sanoq": {"allowed": True, "unlimited": False}, "soat": soat(23),
         "parallel": 0, "eng_kop": 0}
pauza = {}        # (egasi, chat) -> tugash vaqti
ochirilgan = set()
msg_id = [1000]
hamma_mijozga = []   # butun sinov davomida mijozga ketgan HAR BIR matn


class SoxtaBot:
    async def send_message(self, chat_id, text, business_connection_id=None, **kw):
        await asyncio.sleep(0)
        if business_connection_id and holat["send_xato"]:
            raise RuntimeError(holat["send_xato"])
        q.append(("send", chat_id, text, business_connection_id))
        if business_connection_id:
            hamma_mijozga.append(text)
        msg_id[0] += 1
        return NS(chat=NS(id=chat_id), message_id=msg_id[0])

    async def send_chat_action(self, chat_id, action, business_connection_id=None):
        q.append(("typing", chat_id, business_connection_id))

    async def delete_message(self, chat_id, message_id):
        q.append(("ochir", chat_id, message_id))

    async def read_business_message(self, conn_id, chat_id, message_id):
        q.append(("read", chat_id, message_id))

    async def get_file(self, file_id):
        return NS(file_path="x")

    async def download_file(self, path, dest=None):
        if dest:
            open(dest, "wb").close()
            return None
        return io.BytesIO(b"rasm")


async def soxta_gpt(chat_id, prompt, **kw):
    holat["parallel"] += 1
    holat["eng_kop"] = max(holat["eng_kop"], holat["parallel"])
    q.append(("gpt", prompt, kw.get("biznes_yoriqnoma")))
    await asyncio.sleep(0.01)
    holat["parallel"] -= 1
    if holat["model_xato"]:
        raise holat["model_xato"]
    yield holat["model"]


async def soxta_tarix(chat_id, content, role="user", thread_id=0, **kw):
    q.append(("tarix", content, role))


async def soxta_xato(chat_id, message_id, user_id, prompt, **kw):
    q.append(("xato", chat_id, kw.get("kind"), kw.get("retry"), kw.get("reason")))


async def soxta_stt(yol, is_pro):
    q.append(("stt", os.path.splitext(yol)[1]))
    return "atirgul bormi?"


async def soxta_tavsif(baytlar, mime="image/jpeg"):
    q.append(("tavsif", baytlar))
    return "qizil atirgul guldastasi"


async def rost(*a):
    return True


async def bilim(_):
    return "Atirgul 25 000 so'm."


async def sanoq(uid, kind):
    q.append(("sanoq", kind))
    return holat["sanoq"]


async def qaytar(uid, kind):
    q.append(("refund_daily", kind))


async def chat_holati(owner, chat):
    return {"ochirilgan": (owner, chat) in ochirilgan,
            "pauza": pauza.get((owner, chat), soat(0)) > holat["soat"]
            if (owner, chat) in pauza else False}


async def soxta_pauza(owner, chat, s, sabab="egasi"):
    q.append(("pauza", chat, s))
    pauza[(owner, chat)] = holat["soat"].replace(hour=(holat["soat"].hour + s) % 24) \
        if holat["soat"].hour + s < 24 else soat(23, 59)


b.bot = SoxtaBot()
b.get_gpt_reply = soxta_gpt
b.safe_update_history = soxta_tarix
b.send_error_with_retry = soxta_xato
b.biznes_media.speech_to_text_smart = soxta_stt
b.biznes_media.rasm_tavsifi = soxta_tavsif
b.biznes_media.bot = b.bot
b.track_user_activity = lambda *a: q.append(("faollik", a[-1]))
b.BIZNES_MERGE_WAIT = 0.01
b.BIZNES_KUTISH_SONIYA = 0      # avtomat kutishi — alohida testda
b.BIZNES_AVTOMAT_OCHIQ = True
b._hozir = lambda: holat["soat"]
# «💼 Biznes» mavzusi: bazada yo'q, soxta bot mavzu ocha olmaydi -> mavzusiz.
database.biznes_mavzu_ol = lambda *a, **k: _mavzusiz()


async def _mavzusiz():
    return None


# Dublikat himoyasi (AUDIT 7.1) — test_biznes_ishonch.py da; bu yerda
# har xabar birinchi (bazaga bormaydi).
b._birinchi_marta = lambda *a, **k: _birinchi()


async def _birinchi():
    return True


database.pro_tarifmi = rost
database.get_maintenance_notice_for = hech
database.biznes_mijoz_korildi = hech   # 4-bosqich kartotekasi — bu testda emas
database.check_and_consume_daily = sanoq
database.refund_daily = qaytar
database.biznes_bilim_ol = bilim
database.biznes_chat_holati = chat_holati
database.biznes_pauza = soxta_pauza
database.biznes_loyiha_eskirt = hech   # avtomatda ham eskiradi (tanlov)
database.biznes_kutayotgan_tanlov = hech
uzatishlar = []


async def uzatish_yoz(egasi, conn_id, chat_id, mijoz_matni, bot_matni):
    uzatishlar.append((egasi, chat_id, mijoz_matni, bot_matni))
# ⚠️ Usiz uzatish testlari .env dagi JONLI bazaga yozardi.
database.biznes_uzatish_yoz = uzatish_yoz
# Uslub (5-bosqich) — test_biznes_uslub.py da; bu yerda bo'sh.
database.biznes_uslub_ol = lambda *a, **k: bilim_uslub()
database.biznes_namuna_qosh = lambda *a, **k: namuna_qosh()


async def bilim_uslub():
    return {}


async def namuna_qosh():
    return 0, 0

UL = {"owner_id": EGASI, "owner_chat": DM, "yoqilgan": True, "rejim": "avtomat",
      "ish_vaqti": None, "huquqlar": {"can_reply": True, "can_read_messages": True},
      # 🤖 belgisi — test_biznes_tanlov.py da; bu yerda aniq matn solishtiriladi.
      "avto_belgi": False}
database._biznes_kesh["c1"] = UL


async def ulanish_bor(conn_id):
    return database.biznes_ulanish_ol(conn_id)

b._ulanish = ulanish_bor


def xabar(matn, kimdan=MIJOZ, **qosh):
    msg_id[0] += 1
    d = dict(business_connection_id="c1", text=matn, caption=None,
             sender_business_bot=None, voice=None, photo=None, video_note=None,
             audio=None, document=None, video=None,
             from_user=NS(id=kimdan, username="ali", full_name="Ali"),
             chat=NS(id=MIJOZ), message_id=msg_id[0], reply_to_message=None)
    d.update(qosh)
    return NS(**d)


def ishga(*xabarlar):
    q.clear()
    b._aytilgan.clear()
    b._kartochka.clear()   # har qadam — yangi suhbat (takror-jim alohida, 32)

    async def run():
        for x in xabarlar:
            await b.biznes_xabar(x)
        await asyncio.sleep(0.15)
    asyncio.run(run())
    return [x[0] for x in q]


def mijozga():
    """Mijozga (business_connection_id bilan) ketgan matnlar."""
    return [x[2] for x in q if x[0] == "send" and x[3]]


def egasiga():
    return [x[2] for x in q if x[0] == "send" and x[1] == DM and not x[3]]


# ── 7. Asosiy yo'l ───────────────────────────────────────────────
turlar = ishga(xabar("atirgul qancha?"))
check(7, "mijoz yozdi -> bitta javob, «yozmoqda», o'qildi, sanoq, tarix",
      mijozga() == ["Atirgul 25 000 so'm."]
      and turlar.index("typing") < turlar.index("send") < turlar.index("read")
      and ("sanoq", "biznes") in q
      and [x[2] for x in q if x[0] == "tarix"] == ["user", "assistant"]
      and ("faollik", "biznes_avtojavob") in q
      and 'qaror=\"egasiga\"' in next(x for x in q if x[0] == "gpt")[2])

# ── 8-10. Marker ─────────────────────────────────────────────────
holat["model"] = "[egasiga: chegirma so'radi] Hozir aniqlab aytaman."
ishga(xabar("10% chegirma bering"))
check(8, "uzatish: mijozga faqat uzatish gapi (model yozgan «aniqlab aytaman» va'dasi "
          "emas — `uzatish_matni`), egasiga sabab + tugma, PAUZASIZ",
      len(mijozga()) == 1 and mijozga()[0] in b.UZATISH_GAPLARI["biznes"]["uz"]
      and any("Sabab: chegirma so" in m for m in egasiga())
      and not any(x[0] == "pauza" for x in q)
      and ("faollik", "biznes_uzatish") in q)
check("8a", "uzatish bilim taklifi manbai bo'lib yoziladi: mijoz savoli va unga ketgan gap; "
            "oddiy javob (7) yozilmaydi",
      uzatishlar == [(EGASI, MIJOZ, "10% chegirma bering", mijozga()[0])])
pauza.clear()

holat["model"] = "[egasiga: sotib olmoqchi]"
ishga(xabar("olaman"))
check(9, "faqat marker -> mijozga standart neytral javob",
      len(mijozga()) == 1 and mijozga()[0] in b.UZATISH_GAPLARI["biznes"]["uz"])
pauza.clear()

holat["model"] = "Salom! [egasiga: narx so'radi"
ishga(xabar("narx?"))
check(10, "buzilgan marker mijozga ko'rinmaydi, uzatish ham emas",
      mijozga() == ["Salom!"] and not egasiga() and not pauza)
holat["model"] = "Atirgul 25 000 so'm."

# ── 11-12. Pauza ─────────────────────────────────────────────────
ishga(xabar("Kelaveringlar, men shu yerdaman", kimdan=EGASI))
check(11, "egasi o'zi yozdi -> pauza qo'yildi",
      ("pauza", MIJOZ, c.BIZNES_PAUZA_SOAT) in q and not mijozga())
ishga(xabar("rahmat"))
check(12, "pauza davomida javob yo'q (xabar tarixda qoladi)",
      not mijozga() and "gpt" not in [x[0] for x in q]
      and ("tarix", "rahmat", "user") in q)
holat["soat"] = soat(23, 59)
pauza[(EGASI, MIJOZ)] = soat(23, 30)
ishga(xabar("yana savol"))
check(13, "pauza tugagach yana javob beradi", mijozga() == ["Atirgul 25 000 so'm."])
pauza.clear()
holat["soat"] = soat(23)

# ── 14. Sanoq tugadi ─────────────────────────────────────────────
holat["sanoq"] = {"allowed": False, "limit": 50}
ishga(xabar("salom"), xabar("bormisiz?"))
# ikki alohida debounce oynasi uchun ikkinchisini kechiktirib yuboramiz
q.clear()
b._aytilgan.clear()


async def ikki_oyna():
    await b.biznes_xabar(xabar("salom"))
    await asyncio.sleep(0.1)
    await b.biznes_xabar(xabar("bormisiz?"))
    await asyncio.sleep(0.1)
asyncio.run(ikki_oyna())
check(14, "sanoq tugadi: mijozga HECH NARSA, egasiga BIR marta",
      not mijozga() and len(egasiga()) == 1 and "gpt" not in [x[0] for x in q])
holat["sanoq"] = {"allowed": True, "unlimited": False}

# ── 15-16. Xatolar ───────────────────────────────────────────────
holat["model_xato"] = RuntimeError("openai 500: Internal error")
q.clear()
b._aytilgan.clear()


async def ikki_xato():
    await b.biznes_xabar(xabar("salom"))
    await asyncio.sleep(0.1)
    await b.biznes_xabar(xabar("hey"))
    await asyncio.sleep(0.1)
asyncio.run(ikki_xato())
xatolar = [x for x in q if x[0] == "xato"]
check(15, "model xatosi: mijozga hech narsa, sanoq qaytadi, egasiga soatiga bitta",
      not mijozga() and [x[0] for x in q].count("refund_daily") == 2
      and len(xatolar) == 1 and xatolar[0][1:4] == (DM, "biznes", False)
      and "500" in xatolar[0][4])
holat["model_xato"] = None

holat["send_xato"] = "Bad Request: BUSINESS_PEER_USAGE_MISSING"
ishga(xabar("salom"))
check(16, "yuborish rad etildi: sanoq qaytadi, javob tarixga yozilmaydi",
      ("refund_daily", "biznes") in q and any(x[0] == "xato" for x in q)
      and ("tarix", "Atirgul 25 000 so'm.", "assistant") not in q)
holat["send_xato"] = None

# ── 17. Debounce + qulf ──────────────────────────────────────────
holat["eng_kop"] = 0
ishga(xabar("salom"), xabar("atirgul"), xabar("qancha?"))
check(17, "uch tez xabar -> BITTA javob, birlashgan matn bilan",
      len(mijozga()) == 1
      and [x[1] for x in q if x[0] == "gpt"] == ["salom\natirgul\nqancha?"])

q.clear()
holat["eng_kop"] = 0


async def parallel():
    await asyncio.gather(b._avtojavob(xabar("a"), "a", UL),
                         b._avtojavob(xabar("b"), "b", UL))
asyncio.run(parallel())
check(18, "bitta chatda ikki javob parallel YOZILMAYDI (qulf)", holat["eng_kop"] == 1)

# ── 19-21. To'xtash sabablari ────────────────────────────────────
ochirilgan.add((EGASI, MIJOZ))
ishga(xabar("salom"))
check(19, "chatda o'chirilgan -> javob yo'q", not mijozga())
ochirilgan.clear()

UL["ish_vaqti"] = "20:00-09:00"
holat["soat"] = soat(12)
ishga(xabar("salom"))
check(20, "ish vaqtidan tashqarida -> javob yo'q, xabar tarixda",
      not mijozga() and ("tarix", "salom", "user") in q)
holat["soat"] = soat(23)
ishga(xabar("salom"))
check(21, "ish vaqti ichida -> javob bor", len(mijozga()) == 1)
UL["ish_vaqti"] = None

b.BIZNES_AVTOMAT_OCHIQ = False
ishga(xabar("salom"))
kb = b._rejim_kb(dict(UL, rejim="buyruq"))
tugmalar = [t.callback_data for qator in kb.inline_keyboard for t in qator]
check(22, "bayroq yopiq: javob yo'q va «Avtomat» tugmasi ko'rinmaydi",
      not mijozga() and "bz:r:avtomat" not in tugmalar and "bz:r:yordamchi" in tugmalar)
b.BIZNES_AVTOMAT_OCHIQ = True
tugmalar = [t.callback_data for kb in (b._ekran_kb(UL), b._rejim_kb(UL), b._sozlama_kb(UL))
            for qator in kb.inline_keyboard for t in qator]
check(23, "avtomat: rejim menyusida, ish vaqti va chatlar Sozlamalarda",
      {"bz:rm", "bz:r:avtomat", "bz:w", "bz:c", "bz:s"} <= set(tugmalar))

# ── 24. Bot o'z xabarini taniydi ─────────────────────────────────
ishga(xabar("salom"))
yuborilgan_id = b._yuborilgan[-1]
qaytgan = xabar("Atirgul 25 000 so'm.", kimdan=EGASI, message_id=yuborilgan_id[1])
check(24, "sender_business_bot yo'q bo'lsa ham bot yuborgani «bot» (pauza qo'yilmaydi)",
      b.biznes_kimdan(qaytgan, UL) == "bot"
      and ishga(qaytgan) == [])

# ── 25-27. Ovoz va rasm — MATN bo'lib oddiy yo'ldan (biznes_media) ──
ishga(xabar(None, voice=NS(file_id="v1", duration=5)))
check(25, "ovoz -> matn -> javob matnda (model ovoz ekanini biladi)",
      [x[1] for x in q if x[0] == "gpt"] == ["[ovozli xabar] atirgul bormi?"]
      and len(mijozga()) == 1)
kichik, katta = NS(file_id="p_s", width=800, height=600), NS(file_id="p_l", width=1280, height=960)
ishga(xabar(None, photo=[kichik, katta], caption="shu bormi?"))
check(26, "rasm -> tavsif (800 px, 1280 emas) -> matn yo'li, izoh bilan birga",
      [x[1] for x in q if x[0] == "gpt"] == ["[rasm: qizil atirgul guldastasi]\nshu bormi?"]
      and any(x[0] == "tavsif" for x in q) and len(mijozga()) == 1)

UL["rejim"] = "kuzatuv"
ishga(xabar(None, voice=NS(file_id="v1", duration=5)))
check(27, "kuzatuvda STT puli yo'q — tarixga faqat belgi",
      not any(x[0] in ("stt", "gpt") for x in q) and ("tarix", "[ovozli xabar]", "user") in q)
UL["rejim"] = "avtomat"

# ── 28. Mijozga hech qachon texnik matn ──────────────────────────
taqiq = ("egasiga", "❌", "Xatolik", "500", "BUSINESS_PEER", "limit", "Sabab")
check(28, f"mijozga ketgan {len(hamma_mijozga)} ta matnda xato/marker/limit izi yo'q",
      len(hamma_mijozga) >= 10
      and not [m for m in hamma_mijozga if any(t.lower() in m.lower() for t in taqiq)])

# ── 29-30. Sanoq tuzilishi ───────────────────────────────────────
check(29, "biznes sanog'i: DAILY_COUNTERS, PLAN_LIMITS (bepul 0), LIMIT_NOMI, LIMIT_IZOHI",
      c.DAILY_COUNTERS["biznes"] == ("daily_biznes_used", "daily_biznes_date", "biznes")
      and c.PLAN_LIMITS["free"]["biznes"] == 0 and c.PLAN_LIMITS["premium"]["biznes"] is None
      and c.PLAN_LIMITS["pro"]["biznes"] > 0
      and "biznes" in c.LIMIT_NOMI and "biznes" in c.LIMIT_IZOHI
      and {"biznes_avtojavob", "biznes_uzatish"} <= set(c.ACTIVITY_TYPES))
manba = kod(os.path.join(ROOT, "db", "database.py"))
check(30, "ustunlar migratsiyada, pauza SQL'da NOW() bilan solishtiriladi",
      "daily_biznes_used INTEGER" in manba and "daily_biznes_date DATE" in manba
      and "pauza_gacha > NOW()" in manba and "make_interval(hours => $3::int)" in manba)
# Egasi 2026-09-26 da ataylab ochdi (config izohi). Tekshiruv qiymatni
# qotiradi — keyingi o'zgarish ham ataylab bo'lsin.
check(31, "avtomat bayrog'i OCHIQ (egasining qarori, 2026-09-26)",
      c.BIZNES_AVTOMAT_OCHIQ is True)


# ── 32. Uzatilgan savolga mijoz yana yozdi (egasi so'radi, 2026-10-16) ──
# Ilgari: «qayerdasan» → «keyinroq yozaman», «nimaga» → yana «keyinroq yozaman»,
# egasiga ikki kartochka, eskisining tugmasi «endi faol emas».
holat["model"] = "[egasiga: shaxsiy savol]"
ishga(xabar("qayerdasan"))
birinchi = (list(mijozga()), b._kartochka[(EGASI, MIJOZ)]["mid"])


def davom(*xabarlar):
    q.clear()

    async def run():
        for x in xabarlar:
            await b.biznes_xabar(x)
        await asyncio.sleep(0.15)
    asyncio.run(run())


uzatishlar.clear()
davom(xabar("nimaga"))
karta = egasiga()
check("32a", "takror uzatish (mijozga jim): yozuvda kartochkadagi IKKALA savol",
      [u[2] for u in uzatishlar] == ["qayerdasan\nnimaga"])
check(32, "egasi hal qilmagan uzatish: mijozga gap TAKRORLANMAYDI, egasida bitta kartochka "
          "(eskisi o'chadi, yangisida ikkala xabar)",
      len(birinchi[0]) == 1 and mijozga() == []
      and len(karta) == 1 and "qayerdasan" in karta[0] and "nimaga" in karta[0]
      and "qaytarmadim" in karta[0]
      and ("ochir", DM, birinchi[1]) in q)
holat["model"] = "Atirgul 25 000 so'm."
davom(xabar("atirgul qancha?"))
javob_berdi = mijozga() == ["Atirgul 25 000 so'm."]
holat["model"] = "[egasiga: shaxsiy savol]"
asyncio.run(b._kartochka_hal(EGASI, MIJOZ))
davom(xabar("qachon kelasan"))
check(33, "kutish paytida oddiy savolga javob beradi; egasi hal qilgach — gap yana boradi",
      javob_berdi and len(mijozga()) == 1
      and mijozga()[0] in b.UZATISH_GAPLARI["shaxsiy"]["uz"] + b.UZATISH_GAPLARI["biznes"]["uz"])
b._kartochka.clear()

# ── 34-35. Kartochka ochiq paytda «egasiga» + Bilimdagi FAKT (2026-12-17 auditi) ──
# Ilgari takror uzatishda butun javob tashlanardi — Bilimdan olingan fakt ham:
# «atirgul qancha, XL bormi» degan mijoz narxni ham olmasdi.


async def _loyiha_yarat(*a, **k):
    return 77

database.biznes_loyiha_yarat = _loyiha_yarat   # ⚠️ usiz tanlov yo'li JONLI bazaga borardi
holat["model"] = "[egasiga: shaxsiy savol]"
ishga(xabar("qayerdasan"))                     # kartochka ochildi, gap bir marta ketdi
holat["model"] = "[egasiga: razmer so'radi] Atirgul 25 ming"
davom(xabar("atirgul qancha, XL bormi"))
karta = egasiga()
check(34, "kartochka ochiq: «egasiga» qaroridagi FAKT yolg'iz o'zi ketadi (uzatish gapisiz), "
          "tarixga ham; egasining kartochkasi avvalgidek",
      mijozga() == ["Atirgul 25 ming"] and ("tarix", "Atirgul 25 ming", "assistant") in q
      and len(karta) == 1 and "qaytarmadim" in karta[0])
holat["model"] = "[egasiga: chegirma so'radi] Hozir aniqlab aytaman."
davom(xabar("chegirma bormi"))
vada_jim = mijozga() == [] and not any(x[0] == "tarix" and x[2] == "assistant" for x in q)
holat["model"] = "[tanlov: ertaga kelasizmi? | ha | yo'q] Atirgul 25 ming"
davom(xabar("ertaga kelasizmi"))
check(35, "…va'da (fakt emas) yoki «tanlov» qarori — avvalgidek JIM",
      vada_jim and mijozga() == [])
b._kartochka.clear()

# ── 36-38. «Javob» (reply) qilingan xabar (2026-12-17) ───────────
# Mijoz eski xabarga reply qilib «shu bormi?» desa, model «shu» nimaligini
# bilmasdi: so'rovga faqat mijozning o'z matni ketardi.
holat["model"] = "Atirgul 25 000 so'm."
egasiniki = NS(text="Qizil atirgul keldi,\nyangi partiya", caption=None, from_user=NS(id=EGASI))
ishga(xabar("shu bormi?", reply_to_message=egasiniki))
sorov = next(x[1] for x in q if x[0] == "gpt")
check(36, "reply: model iqtibosni ko'radi (bir qatorda), tarixga mijozning o'z matni",
      "«Qizil atirgul keldi, yangi partiya»" in sorov and "sening" in sorov
      and sorov.endswith("\nshu bormi?") and ("tarix", "shu bormi?", "user") in q)

J = b.javob_konteksti
ozi = NS(text="kecha so'ragandim", caption=None, from_user=NS(id=MIJOZ))
rasm = NS(text=None, caption=None, photo=[1], from_user=NS(id=EGASI))
uzun = NS(text="a" * 900, caption=None, from_user=NS(id=EGASI))
check(37, "javob_konteksti: reply yo'q — bo'sh; o'ziniki/egasiniki farqlanadi; belgilangan "
          "parcha ustun; matnsiz rasm — belgi; uzun matn kesiladi",
      J(xabar("salom")) == ""
      and "o'zining" in J(xabar("?", reply_to_message=ozi)) and "sening" not in J(xabar("?", reply_to_message=ozi))
      and "«partiya»" in J(xabar("?", reply_to_message=egasiniki, quote=NS(text="partiya")))
      and "rasm" in J(xabar("?", reply_to_message=rasm))
      and len(J(xabar("?", reply_to_message=uzun))) < 420)

ishga(xabar("shu bormi?", reply_to_message=egasiniki),
      xabar("narxi qancha", reply_to_message=egasiniki), xabar("ertaga kerak"))
sorov = next(x[1] for x in q if x[0] == "gpt")
check(38, "ketma-ket ikki xabar bitta xabarga reply — iqtibos BIR marta; replysiz qism o'zgarmaydi",
      sorov.count("Qizil atirgul keldi") == 1
      and sorov.endswith("shu bormi?\nnarxi qancha\nertaga kerak")
      and ("tarix", "shu bormi?\nnarxi qancha\nertaga kerak", "user") in q)

print("\nHammasi o'tdi: 38/38 (+6a, 6b)")
