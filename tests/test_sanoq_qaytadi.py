# -*- coding: utf-8 -*-
"""Kunlik sanoq (fayl / rasm) natija chiqmasa qaytadi; tayyor fayl yo'qolmaydi.

  ⛔️ «To'xtatish» bosilsa yoki javob xato bilan uzilsa, yechilgan kunlik sanoq
     qaytmasdi: Pro odam rasm kutib turib to'xtatsa, kuniga 3 ta rasmdan biri
     hech narsa olmasdan ketardi (bepulda — 2 ta fayldan biri);
  ⛔️ fayl sandbox'da TAYYOR bo'lgach modelning oxirgi qisqa raundi yiqilsa,
     fayl tashlab yuborilar, sanoq esa sarflangan bo'lib qolardi — «Qayta
     so'rash» yana yasab, yana sanardi;
  ⛔️ qaytarish ikki joydan chaqiriladi (ai.py va handler) — ikki marta
     qaytarsa odam limitdan ortiq oladi.

Tarmoqsiz, bazasiz: `check_and_consume_daily` / `refund_daily` soxta.

Ishga tushirish:
    PYTHONIOENCODING=utf-8 python tests/test_sanoq_qaytadi.py
"""
import asyncio
import os
import sys
from types import SimpleNamespace as NS

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from services import file_task_quota as fq   # noqa: E402
import handlers.messages as hm               # noqa: E402
from tests._manba import kod                 # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def check(n, nom, shart):
    assert shart, f"[{n}] {nom} — YIQILDI"
    print(f"[{n}] {nom} OK")


QAYTDI = []


async def _yech(user_id, kind):
    # Haqiqiy `check_and_consume_daily` kalitlari.
    return {"allowed": True, "unlimited": False, "used": 1, "limit": 3, "plan": "pro",
            "banned": False}


async def _qaytar(user_id, kind):
    QAYTDI.append((user_id, kind))


fq.check_and_consume_daily, fq.refund_daily = _yech, _qaytar


async def _kvota(kind="images", muvaffaqiyat=False):
    q = fq.DailyQuota(7, kind)
    await q.ensure_charged()
    if muvaffaqiyat:
        q.mark_success()
    return q


async def main():
    # ── 1) qaytarish bir marta ─────────────────────────────────────────
    q = await _kvota()
    await q.refund_if_unused()
    await q.refund_if_unused()
    check(1, "ikki marta chaqirilsa ham sanoq BIR marta qaytadi", QAYTDI == [(7, "images")])

    # ── 2) «To'xtatish»: oqim odatdagidek tugaydi, natija yo'q ──────────
    QAYTDI.clear()
    xabar = NS(from_user=NS(id=7, username="a", full_name="A"), chat=NS(id=7))
    q = await _kvota()
    await hm._after_file_task(xabar, [q], False)
    check(2, "to'xtatilgan rasm/fayl: natija chiqmagan sanoq qaytadi", QAYTDI == [(7, "images")])

    QAYTDI.clear()
    hm.track_user_activity = lambda *a, **k: None
    q = await _kvota("files", muvaffaqiyat=True)
    await hm._after_file_task(xabar, [q], True)
    check(3, "natija chiqqan sanoq qaytmaydi", not QAYTDI)

    # ── 4-6) javob xato bilan uzildi ───────────────────────────────────
    ketgan = []

    async def yubor(chat_id, fayllar, thread_id=0):
        ketgan.append((chat_id, [n for n, _ in fayllar], thread_id))

    hm._send_output_files = yubor
    QAYTDI.clear()
    q = await _kvota("files", muvaffaqiyat=True)
    natija = await hm._xatoda_tayyorini_yubor(xabar, [("hisobot.pdf", b"%PDF")], [q], 5)
    check(4, "fayl tayyor bo'lgach xato: fayl baribir yuboriladi (True — «Xatolik» chiqmaydi)",
          natija is True and ketgan == [(7, ["hisobot.pdf"], 5)] and not QAYTDI)

    ketgan.clear()
    q = await _kvota("files")
    natija = await hm._xatoda_tayyorini_yubor(xabar, [], [q], 0)
    check(5, "fayl yo'q: False (odatdagi xato yo'li) va ishlatilmagan sanoq qaytadi",
          natija is False and not ketgan and QAYTDI == [(7, "files")])

    async def yiqiladi(*a, **k):
        raise RuntimeError("Telegram uzildi")

    hm._send_output_files = yiqiladi
    natija = await hm._xatoda_tayyorini_yubor(xabar, [("a.pdf", b"x")], [], 0)
    check(6, "faylni yuborish ham yiqilsa — False: odam «Xatolik» va «Qayta so'rash»ni oladi",
          natija is False)

    # ── 7) to'rtala yo'l ham shu yordamchidan o'tadi ───────────────────
    manba = kod(os.path.join(ROOT, "handlers", "messages.py"))
    check(7, "matn, rasm, hujjat, ovoz — to'rtalasining xato shoxi tayyor faylni yuboradi",
          manba.count("await _xatoda_tayyorini_yubor(") == 4)

    print("\ntest_sanoq_qaytadi.py: 7/7 OK")


if __name__ == "__main__":
    asyncio.run(main())
