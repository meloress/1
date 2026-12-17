"""Eslatmalar uchun qo'lda ishga tushiriladigan tekshiruv.
Ishga tushirish: python tests/test_reminders.py

Uchta narsa qo'riqlanadi, uchalasi ham ISHONCH CHEGARASI:
  1) parse_run_at — vaqtni MODEL yozadi, ya'ni ishonchsiz manba. O'tmish
     yoki axlat qiymat jimgina qabul qilinsa, eslatma hech qachon (yoki
     darhol) ishga tushib, foydalanuvchi buni "bot aldadi" deb biladi;
  2) next_run_at — bot bir necha kun o'chib tursa, takrorlanuvchi eslatma
     kelajakka CHIQIB OLISHI kerak, aks holda watcher bitta eslatmani
     ketma-ket o'nlab marta yuboradi;
  3) _run_reminder_task indeks mantiqi — model bergan raqam noto'g'ri
     bo'lsa DB'ga umuman tegilmasligi kerak (xotira asbobidagi bilan bir xil).
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import asyncio
from datetime import datetime, timedelta

from db.database import (
    clean_reminder_text, parse_run_at, next_run_at, _add_months, TASHKENT_TZ,
)
from core.config import REMINDER_MAX_LEN, REMINDER_MAX_AHEAD_DAYS
from services import ai

NOW = datetime(2026, 8, 7, 12, 0, tzinfo=TASHKENT_TZ)


def test_clean_text():
    # Yangi qatorlar bir qatorga siqiladi — eslatma HTML blockquote ichida
    # ko'rsatiladi, ko'p qatorli matn u yerda ko'rinishni buzadi.
    assert clean_reminder_text("Karimga\nqo'ng'iroq   qilish") == "Karimga qo'ng'iroq qilish"
    assert len(clean_reminder_text("x" * (REMINDER_MAX_LEN + 300))) == REMINDER_MAX_LEN
    for bosh in ("", "   ", None, "\n\n"):
        assert clean_reminder_text(bosh) == ""
    print("[1] matn tozalanadi, bo'shi rad etiladi OK")


def test_parse_run_at():
    assert parse_run_at("2026-08-08 09:00", NOW) == \
        datetime(2026, 8, 8, 9, 0, tzinfo=TASHKENT_TZ)
    # ISO "T" ajratgichi va soniyali format ham qabul qilinadi.
    assert parse_run_at("2026-08-08T09:00", NOW) is not None
    assert parse_run_at("2026-08-08 09:00:00", NOW) is not None
    print("[2] to'g'ri formatlar o'tadi OK")

    # O'TMISH rad etiladi — aks holda eslatma yaratilgan zahoti "kechikkan"
    # bo'lib darhol yuborilardi.
    assert parse_run_at("2026-08-06 09:00", NOW) is None
    assert parse_run_at("2026-08-07 11:00", NOW) is None
    # Bir necha soniyalik orqada qolish esa normal (model "hozir" deb yozadi).
    assert parse_run_at("2026-08-07 11:59", NOW) is not None
    print("[3] o'tmish rad etiladi, kichik og'ish kechiriladi OK")

    # Juda uzoq kelajak — model xato hisoblab 2190-yilga yozib qo'ymasin.
    uzoq = (NOW + timedelta(days=REMINDER_MAX_AHEAD_DAYS + 10)).strftime("%Y-%m-%d %H:%M")
    assert parse_run_at(uzoq, NOW) is None
    print("[4] juda uzoq kelajak rad etiladi OK")

    for axlat in ("ertaga soat 9 da", "08/08/2026", "2026-13-45 99:99",
                  "", None, "tez orada", "2026-08-08"):
        assert parse_run_at(axlat, NOW) is None, f"o'tib ketdi: {axlat!r}"
    print("[5] axlat qiymatlar rad etiladi OK")


def test_next_run_at():
    base = datetime(2026, 8, 7, 9, 0, tzinfo=TASHKENT_TZ)

    assert next_run_at(base, "once", NOW) is None
    assert next_run_at(base, "qwerty", NOW) is None
    print("[6] takrorlanmaydigan eslatma o'chiriladi OK")

    assert next_run_at(base, "daily", NOW) == \
        datetime(2026, 8, 8, 9, 0, tzinfo=TASHKENT_TZ)
    assert next_run_at(base, "weekly", NOW) == \
        datetime(2026, 8, 14, 9, 0, tzinfo=TASHKENT_TZ)
    assert next_run_at(base, "monthly", NOW) == \
        datetime(2026, 9, 7, 9, 0, tzinfo=TASHKENT_TZ)
    print("[7] daily/weekly/monthly to'g'ri suriladi OK")

    # ENG MUHIMI: bot 10 kun o'chib turgan bo'lsa ham natija KELAJAKDA
    # bo'lishi kerak — aks holda watcher bitta eslatmani 10 marta yuboradi.
    eski = datetime(2026, 7, 28, 9, 0, tzinfo=TASHKENT_TZ)
    nxt = next_run_at(eski, "daily", NOW)
    assert nxt > NOW, f"kelajakda bo'lishi kerak edi, keldi {nxt}"
    assert nxt == datetime(2026, 8, 8, 9, 0, tzinfo=TASHKENT_TZ)
    print("[8] uzoq to'xtashdan keyin kelajakka chiqadi OK")

    # Oy oxiri qirqiladi: 31-yanvar + 1 oy = 28-fevral (2026 kabisa emas).
    assert _add_months(datetime(2026, 1, 31, 9, 0, tzinfo=TASHKENT_TZ), 1) == \
        datetime(2026, 2, 28, 9, 0, tzinfo=TASHKENT_TZ)
    # Kabisa yilda 29-fevral.
    assert _add_months(datetime(2028, 1, 31, 9, 0, tzinfo=TASHKENT_TZ), 1) == \
        datetime(2028, 2, 29, 9, 0, tzinfo=TASHKENT_TZ)
    # Yil chegarasidan o'tish.
    assert _add_months(datetime(2026, 12, 15, 9, 0, tzinfo=TASHKENT_TZ), 1) == \
        datetime(2027, 1, 15, 9, 0, tzinfo=TASHKENT_TZ)
    print("[9] oy oxiri va yil chegarasi to'g'ri OK")

    # ⚠️ PRODUCTION SHAKLI: asyncpg `run_at` ni UTC'da qaytaradi. «Har oyning
    # 1-kuni 03:00» UTC'da oldingi oyning oxirgi kuni 22:00 — oy hisobi UTC
    # kalendarida qilinsa fevraldan keyin 29-kunga siljib qolardi.
    from datetime import timezone
    joriy = datetime(2026, 2, 1, 3, 0, tzinfo=TASHKENT_TZ).astimezone(timezone.utc)
    kunlar = []
    for _ in range(4):
        joriy = next_run_at(joriy, "monthly", joriy).astimezone(timezone.utc)
        kunlar.append(joriy.astimezone(TASHKENT_TZ).strftime("%m-%d %H:%M"))
    assert kunlar == ["03-01 03:00", "04-01 03:00", "05-01 03:00", "06-01 03:00"], kunlar
    print("[25] oylik eslatma UTC'dan kelgan vaqtda ham o'z kunida qoladi OK")

    # «Har oyning 31-kuni»: fevralda 28-ga qirqiladi, lekin martda YANA 31.
    # Asl kun saqlanmaganda qirqilgan 28 keyingi hamma oyga o'tib qolardi.
    joriy = datetime(2026, 1, 31, 9, 0, tzinfo=TASHKENT_TZ).astimezone(timezone.utc)
    kunlar = []
    for _ in range(5):
        joriy = next_run_at(joriy, "monthly", joriy, oy_kuni=31).astimezone(timezone.utc)
        kunlar.append(joriy.astimezone(TASHKENT_TZ).strftime("%m-%d %H:%M"))
    assert kunlar == ["02-28 09:00", "03-31 09:00", "04-30 09:00",
                      "05-31 09:00", "06-30 09:00"], kunlar
    # Asl kun noma'lum (eski qator) — avvalgidek joriy kundan hisoblanadi.
    eski = next_run_at(datetime(2026, 2, 28, 9, 0, tzinfo=TASHKENT_TZ), "monthly",
                       datetime(2026, 2, 28, 9, 0, tzinfo=TASHKENT_TZ))
    assert eski == datetime(2026, 3, 28, 9, 0, tzinfo=TASHKENT_TZ), eski
    print("[29] «har oyning 31-kuni» qisqa oydan keyin yana 31-ga qaytadi OK")


class _Conn:
    """Baza o'rnida: nima yozilganini eslab qoladi (haqiqiy bazaga tegilmaydi)."""
    def __init__(self):
        self.yozildi = []

    async def fetchval(self, sql, *a):
        return 0

    async def execute(self, sql, *a):
        self.yozildi.append((sql, a))
        return "INSERT 0 1"

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False


class _Pool:
    def __init__(self, conn):
        self.conn = conn

    def acquire(self):
        return self.conn


async def test_oy_kuni_saqlanadi():
    """Oylik eslatmaning asl kuni bazaga yoziladi va surishda ishlatiladi."""
    from db import database as db
    conn = _Conn()
    asl = db.pool
    db.pool = _Pool(conn)
    try:
        ertaga = datetime.now(TASHKENT_TZ) + timedelta(days=1)
        vaqt = ertaga.strftime("%Y-%m-%d 09:00")
        await db.create_scheduled_task(7, "Ijara", vaqt, repeat="monthly")
        await db.create_scheduled_task(7, "Bir marta", vaqt, repeat="once")
        oylik, bir = conn.yozildi[0], conn.yozildi[1]
        assert "oy_kuni" in oylik[0] and oylik[1][-1] == ertaga.day, oylik
        assert bir[1][-1] is None, bir
        print("[30] oylik eslatmaning asl kuni yoziladi, bir martalikda — yo'q OK")

        conn.yozildi.clear()
        # 28-fevralda yuborildi, asl kun 31 — keyingisi 31-mart bo'lishi kerak.
        fev = datetime(2099, 2, 28, 9, 0, tzinfo=TASHKENT_TZ)
        await db.advance_scheduled_task(5, fev, "monthly", 31)
        sql, a = conn.yozildi[0]
        assert "UPDATE scheduled_tasks SET run_at" in sql, sql
        assert a[1].astimezone(TASHKENT_TZ).strftime("%m-%d") == "03-31", a
        print("[31] surishda asl kun ishlatiladi: 28-fevral -> 31-mart OK")
    finally:
        db.pool = asl


async def test_index_bounds():
    """Model bergan `index` noto'g'ri bo'lsa DB'ga TEGILMASLIGI kerak."""
    rows = [{"id": 501, "text": "a", "run_at": NOW, "repeat": "once"},
            {"id": 502, "text": "b", "run_at": NOW, "repeat": "daily"}]
    tegilgan = []

    async def fake_list(user_id):
        return rows

    async def fake_cancel(user_id, task_id):
        tegilgan.append(task_id)
        return "bekor qilindi"

    real_list, real_cancel = ai.list_scheduled_tasks, ai.cancel_scheduled_task
    ai.list_scheduled_tasks, ai.cancel_scheduled_task = fake_list, fake_cancel
    try:
        # True — Python'da int, indeks sifatida o'tib ketmasligi kerak.
        for yomon in (0, 3, -1, None, "2", 2.0, True):
            out = await ai._run_reminder_task(
                7, {"action": "cancel", "index": yomon})
            assert "eslatma yo'q" in out, f"{yomon!r} uchun xato kutilgan, keldi: {out}"
        assert tegilgan == [], f"noto'g'ri indeks bilan DB'ga tegildi: {tegilgan}"
        print("[10] noto'g'ri indeks DB'ga yetib bormaydi OK")

        assert await ai._run_reminder_task(
            7, {"action": "cancel", "index": 2}) == "bekor qilindi"
        assert tegilgan == [502], f"noto'g'ri id bekor qilindi: {tegilgan}"
        print("[11] pozitsiya -> haqiqiy id to'g'ri moslanadi OK")

        out = await ai._run_reminder_task(7, {"action": "list"})
        assert "501" not in out, "ichki id modelga ko'rsatilmasligi kerak"
        assert out.startswith("1. "), f"raqamlangan ro'yxat kutilgan, keldi: {out}"
        print("[12] list raqamlangan va ichki id sizib chiqmaydi OK")
    finally:
        ai.list_scheduled_tasks, ai.cancel_scheduled_task = real_list, real_cancel

    # Guest rejim (user_id=None) — asbob biriktirilmaydi, lekin himoya
    # ikkinchi qavatda ham turadi.
    assert await ai._run_reminder_task(None, {"action": "create"}) == "eslatma mavjud emas"
    assert "noma'lum amal" in await ai._run_reminder_task(7, {"action": "qwerty"})
    print("[13] guest va noma'lum amal himoyasi OK")


async def test_cleanup_and_limits():
    """Bazada eski eslatma qolmasin va muddat bir oydan oshmasin."""
    import inspect
    from db import database as db

    # Bir martalik eslatma yuborilgach qator O'CHIRILADI, bayroq
    # qo'yilmaydi — aks holda jadval abadiy o'sardi.
    adv = inspect.getsource(db.advance_scheduled_task)
    assert "DELETE FROM scheduled_tasks WHERE id = $1" in adv
    assert "active = FALSE" not in adv, "eski bayroq usuli qolib ketgan"
    # Bekor qilinganda ham o'chiriladi, lekin BEGONA eslatmaga tegmasin.
    can = inspect.getsource(db.cancel_scheduled_task)
    assert "DELETE FROM scheduled_tasks" in can and "user_id = $2" in can
    print("[14] ishlatilgan eslatma bazadan o'chiriladi OK")

    # Bir oydan uzoq eslatma qabul qilinmaydi.
    assert REMINDER_MAX_AHEAD_DAYS <= 31, "chegara bir oydan oshib ketgan"
    uzoq = (NOW + timedelta(days=32)).strftime("%Y-%m-%d %H:%M")
    assert parse_run_at(uzoq, NOW) is None
    yaqin = (NOW + timedelta(days=25)).strftime("%Y-%m-%d %H:%M")
    assert parse_run_at(yaqin, NOW) is not None
    print("[15] eng uzog'i bir oy OK")


async def test_ai_body():
    """Eslatma matnini MODEL yozadi, yiqilsa shablon ketadi."""
    from handlers import helpers

    chaqiruv = {}
    import services.ai as ai_mod
    from types import SimpleNamespace as NS

    class _Responses:
        async def create(self, **kw):
            chaqiruv.update(kw)
            return NS(output_text="⏰ Ishga ketish vaqti!\n\nOmad!", usage=None)

    async def katta_model(*a, **k):
        chaqiruv["katta"] = True
        yield "⏰ katta modeldan"

    real = (ai_mod.openai_client, ai_mod.get_gpt_reply)
    ai_mod.openai_client, ai_mod.get_gpt_reply = NS(responses=_Responses()), katta_model
    try:
        body = await helpers._reminder_body("Ishga ketish")
    finally:
        ai_mod.openai_client, ai_mod.get_gpt_reply = real
    assert body.startswith("⏰ Ishga ketish vaqti!"), body
    # ⛔️ KICHIK model va QISQA ko'rsatma. Ilgari har eslatma asosiy model
    # ro'yxati, to'liq tizim prompti (5 891 token) va «yuqori fikrlash» bilan
    # yozilardi: 400 belgili matn uchun ~6 190 token, har kuni, har eslatmaga.
    assert "katta" not in chaqiruv, "eslatma matni yana asosiy (qimmat) yo'ldan ketdi"
    assert chaqiruv["model"] == ai_mod.HISTORY_SUMMARY_MODEL, chaqiruv.get("model")
    assert len(chaqiruv["instructions"]) < 900, len(chaqiruv["instructions"])
    # Ichki chaqiruv: tarix yo'q, asbob yo'q (internetga chiqmasin).
    assert not chaqiruv.get("tools"), "model qidiruvga chiqib ketadi — sekin va qimmat"
    assert len(chaqiruv["input"]) == 1 and "Ishga ketish" in chaqiruv["input"][0]["content"]
    print("[16] eslatma matnini kichik model yozadi: tarixsiz, asbobsiz, qisqa ko'rsatma bilan OK")

    # Model yiqilsa — eslatma BARIBIR yetib borishi kerak.
    yuborilgan = {}

    class _Yiqiladi:
        async def create(self, **kw):
            raise RuntimeError("model yiqildi")

    async def fake_dm(user_id, text, kb=None, thread_id=0):
        yuborilgan["text"] = text

    real_dm = helpers._dm_or_deactivate
    real_client = ai_mod.openai_client
    ai_mod.openai_client = NS(responses=_Yiqiladi())
    helpers._dm_or_deactivate = fake_dm
    try:
        await helpers._send_reminder(7, "Ishga ketish")
    finally:
        ai_mod.openai_client = real_client
        helpers._dm_or_deactivate = real_dm
    assert "Ishga ketish" in yuborilgan["text"], "zaxira eslatma ketmadi"
    print("[17] model yiqilsa ham eslatma yetib boradi OK")


async def test_vazifa():
    """Rejalashtirilgan VAZIFA: vaqti kelganda bot ishni o'zi bajaradi.

    ⛔️ vazifa oddiy eslatma bo'lib ketadi (faqat matn qaytadi);
    ⛔️ oddiy eslatma qimmat qidiruvli so'rovga aylanadi;
    ⛔️ Pro tugagan odamga har kuni qidiruvli so'rov (pul) ketaveradi;
    ⛔️ yiqilganda odam HECH NARSA olmaydi;
    ⛔️ natija tarixga yozilmaydi — «batafsil ayt» ishlamaydi.
    """
    from handlers import helpers
    import handlers.messages as msg
    import services.ai as ai_mod

    # 18) Model `task` ni faqat aniq True bo'lganda vazifa qiladi.
    q = []

    async def fake_create(user_id, text, when, repeat="once", vazifa=False, thread_id=0):
        q.append(vazifa)
        return "qo'yildi"

    real_create = ai_mod.create_scheduled_task
    ai_mod.create_scheduled_task = fake_create
    try:
        for t in (True, "true", None):
            await ai_mod._run_reminder_task(5, {"action": "create", "text": "x",
                                                "when": "2099-01-01 09:00", "task": t})
    finally:
        ai_mod.create_scheduled_task = real_create
    sxema = ai_mod._REMINDER_TOOL["parameters"]["properties"]
    assert q == [True, False, False] and sxema["task"]["type"] == "boolean", q
    print("[18] `task` maydoni: faqat true — vazifa OK")

    # 19-21) Bajaruvchi.
    j = {"pro": True, "chaqiruv": None, "yuborildi": [], "tarix": [], "eslatma": []}

    async def pro(uid):
        return j["pro"]

    async def reply(chat_id, prompt, **kw):
        j["chaqiruv"] = (chat_id, prompt, kw)
        yield "[STATUS]search"
        yield "qidiryapman…"
        yield "[CLEAR_TEXT]⏰ Dollar kursi\n\n1 USD = 12 000 so'm"

    async def rich(chat_id, **kw):
        j["yuborildi"].append((chat_id, kw.get("markdown", "")))
        return object()

    async def tarix(chat_id, content, role="user", **kw):
        j["tarix"].append((chat_id, role, content))

    async def eslat(user_id, text, thread_id=0):
        j["eslatma"].append(text)

    asl = (helpers.database.pro_tarifmi, ai_mod.get_gpt_reply, msg._send_rich_message,
           ai_mod.safe_update_history, helpers._send_reminder)
    helpers.database.pro_tarifmi, ai_mod.get_gpt_reply = pro, reply
    msg._send_rich_message, ai_mod.safe_update_history = rich, tarix
    helpers._send_reminder = eslat
    try:
        await helpers._vazifani_bajar(7, "Bugungi USD/UZS kursi")
        chat, prompt, kw = j["chaqiruv"]
        assert chat == 0 and "user_id" not in kw and isinstance(kw.get("images_out"), list), kw
        # (0, user_id) — yuborilgan rasmlar ro'yxati odamlar orasida aralashmaydi.
        assert kw.get("thread_id") == 7, kw
        assert "Bugungi USD/UZS kursi" in prompt and kw.get("tools_enabled", True) is True
        assert j["yuborildi"] and j["yuborildi"][0][0] == 7
        assert "qidiryapman" not in j["yuborildi"][0][1] and "12 000" in j["yuborildi"][0][1]
        assert [(c, r) for c, r, _ in j["tarix"]] == [(7, "user"), (7, "assistant")], j["tarix"]
        assert not j["eslatma"]
        print("[19] vazifa: qidiruvli halqa, natija odamga va uning tarixiga OK")

        j["pro"], j["chaqiruv"] = False, None
        await helpers._vazifani_bajar(7, "Bugungi USD/UZS kursi")
        assert j["chaqiruv"] is None and j["eslatma"] == ["Bugungi USD/UZS kursi"]
        print("[20] Pro tugagan — model chaqirilmaydi, oddiy eslatma OK")

        async def yiqil(*a, **k):
            raise RuntimeError("model yiqildi")
            yield ""
        j["pro"], j["eslatma"] = True, []
        ai_mod.get_gpt_reply = yiqil
        await helpers._vazifani_bajar(7, "Bugungi USD/UZS kursi")
        assert j["eslatma"] == ["Bugungi USD/UZS kursi"], "yiqilganda odam hech narsa olmadi"
        print("[21] yiqilsa — oddiy eslatma baribir yetib boradi OK")

        # 28) TIMEOUT — rad etish EMAS: xabar yetib borgan bo'lishi mumkin.
        # Ilgari vazifa natijasi rasmsiz QAYTA yuborilar, keyin yana model
        # yozgan uchinchi eslatma ketardi (CHAT.md «A failed send is not the
        # same as a rejected send» fon yuboruvchilarda bajarilmagan edi).
        async def noaniq(chat_id, outcome=None, **kw):
            j["yuborildi"].append((chat_id, kw.get("markdown", "")))
            if outcome is not None:
                outcome.append(msg.OUTCOME_UNKNOWN)
            return None
        j["yuborildi"], j["eslatma"], j["tarix"] = [], [], []
        ai_mod.get_gpt_reply, msg._send_rich_message = reply, noaniq
        await helpers._vazifani_bajar(7, "Bugungi USD/UZS kursi")
        assert len(j["yuborildi"]) == 1 and not j["eslatma"], (j["yuborildi"], j["eslatma"])
        print("[28] vazifa: timeout'da qayta yuborilmaydi (takror xabar yo'q) OK")
    finally:
        (helpers.database.pro_tarifmi, ai_mod.get_gpt_reply, msg._send_rich_message,
         ai_mod.safe_update_history, helpers._send_reminder) = asl

    # 22) Kuzatuvchi: vazifa — bajaruvchiga, eslatma — eslatmaga.
    from _manba import kod
    w = kod(os.path.join(ROOT, "handlers", "helpers.py"))
    w = w[w.index("async def reminder_watcher("):w.index("async def premium_expiry_watcher(")]
    assert 'if row.get("vazifa"):' in w and "_vazifani_bajar(" in w and "_send_reminder(" in w
    print("[22] kuzatuvchi vazifani bajaruvchiga, eslatmani eslatmaga yuboradi OK")

    # 26) Botni bloklagan / ban qilingan odamning eslatmasi olinmaydi: aks holda
    # har kuni model chaqirilib, yuborish rad etilar va qator ertaga surilardi.
    dbk = kod(os.path.join(ROOT, "db", "database.py"))
    dbk = dbk[dbk.index("async def due_scheduled_tasks("):dbk.index("async def advance_scheduled_task(")]
    assert "u.is_active = FALSE" in dbk and "u.is_banned" in dbk and "NOT EXISTS" in dbk, dbk
    print("[26] bloklagan/ban qilingan odamga eslatma (va model chaqiruvi) ketmaydi OK")

    # 27) Model sekin javob bersa eslatma KUTIB QOLMAYDI: shablon ketadi; oddiy
    # eslatma ham fonda — bittasi boshqalarini kechiktirmaydi.
    assert "asyncio.create_task(_send_reminder(" in w, "oddiy eslatma navbatni to'sadi"
    asl_body, asl_dm, asl_kut = helpers._reminder_body, helpers._dm_or_deactivate, helpers.ESLATMA_MATN_KUTISH
    ketgan = []

    async def _sekin(matn):
        await asyncio.sleep(5)
        return "kech keldi"

    async def _dm(uid, matn, **kw):
        ketgan.append(matn)
    helpers._reminder_body, helpers._dm_or_deactivate, helpers.ESLATMA_MATN_KUTISH = _sekin, _dm, 0.05
    try:
        await asyncio.wait_for(helpers._send_reminder(5, "dori ichish"), timeout=2)
    finally:
        helpers._reminder_body, helpers._dm_or_deactivate, helpers.ESLATMA_MATN_KUTISH = asl_body, asl_dm, asl_kut
    assert len(ketgan) == 1 and "dori ichish" in ketgan[0], ketgan
    print("[27] model sekin bo'lsa eslatma shablon bilan o'z vaqtida ketadi OK")


async def test_bepul_va_mavzu():
    """Bepul tarif — faqat BIR MARTALIK; eslatma qo'yilgan MAVZUGA qaytadi.

    ⛔️ bepul odam "har kuni eslat" deb Pro imkoniyatini tekin oladi;
    ⛔️ mavzuda qo'yilgan eslatma chatning asosiy oqimiga tushadi;
    ⛔️ mavzu o'chirilgan — eslatma umuman yetib bormaydi.
    """
    from handlers import helpers
    import handlers.messages as msg
    import services.ai as ai_mod

    # 23) Bepul: takroriy / vazifa — rad, bazaga tegilmaydi; bir martalik — o'tadi.
    yozildi = []

    async def fake_create(user_id, text, when, repeat="once", vazifa=False, thread_id=0):
        yozildi.append((repeat, vazifa, thread_id))
        return "qo'yildi"

    real_create = ai_mod.create_scheduled_task
    ai_mod.create_scheduled_task = fake_create
    try:
        r1 = await ai_mod._run_reminder_task(5, {"action": "create", "text": "x",
                                                 "when": "2099-01-01 09:00",
                                                 "repeat": "daily"}, is_pro=False)
        r2 = await ai_mod._run_reminder_task(5, {"action": "create", "text": "x",
                                                 "when": "2099-01-01 09:00",
                                                 "task": True}, is_pro=False)
        assert not yozildi and "Pro" in r1 and "Pro" in r2, (r1, r2)
        await ai_mod._run_reminder_task(5, {"action": "create", "text": "ishga ketish",
                                            "when": "2099-01-01 10:00"},
                                        is_pro=False, thread_id=42)
        assert yozildi == [("once", False, 42)], yozildi
    finally:
        ai_mod.create_scheduled_task = real_create
    from _manba import kod
    m = kod(os.path.join(ROOT, "services", "ai.py"))
    assert "reminder_enabled = user_id is not None" in m
    print("[23] bepul: faqat bir martalik, mavzu raqami bilan saqlanadi OK")

    # 24) Yuborish: avval mavzuga, u rad etsa — mavzusiz.
    yuborish = []

    async def rich(chat_id, **kw):
        yuborish.append(kw.get("message_thread_id"))
        return None if kw.get("message_thread_id") else object()

    async def body(_):
        return "⏰ Ishga ketish vaqti!"

    asl = (msg._send_rich_message, helpers._reminder_body)
    msg._send_rich_message, helpers._reminder_body = rich, body
    try:
        await helpers._send_reminder(7, "Ishga ketish", 42)
    finally:
        msg._send_rich_message, helpers._reminder_body = asl
    assert yuborish == [42, None], yuborish
    print("[24] eslatma mavzuga boradi, mavzu yo'q bo'lsa — mavzusiz OK")


async def main():
    test_clean_text()
    test_parse_run_at()
    test_next_run_at()
    await test_index_bounds()
    await test_cleanup_and_limits()
    await test_ai_body()
    await test_vazifa()
    await test_bepul_va_mavzu()
    await test_oy_kuni_saqlanadi()
    print("\neslatmalar: barcha tekshiruvlar o'tdi (31/31).")


if __name__ == "__main__":
    asyncio.run(main())
