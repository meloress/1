"""Pro sotuvining chekka holatlari: guruh, texnik ta'til, username.
Ishga tushirish: python tests/test_pro_chegara.py

  ⛔️ /pro guruhda — narx va invoice butun guruhga chiqadi, boshqa a'zo o'sha
     tugmadan to'laydi (2026-12-17 auditi);
  ⛔️ texnik ta'tilda tugma orqali Pro sotiladi — darvoza faqat xabarlarni
     ushlar edi, «pro:» tugmalari undan o'tib ketardi;
  ⛔️ sovg'ada «@ali» deb yozilgan username bazadagi «Ali» ni topmaydi.

Baza va Telegram SOXTA.
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import asyncio

from db import database
from handlers import pro
from tests._manba import kod

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class _Holat:
    async def clear(self):
        pass


class _Xabar:
    def __init__(self, tur):
        self.chat = type("C", (), {"id": -100 if tur != "private" else 7, "type": tur})()
        self.from_user = type("U", (), {"id": 7})()
        self.javoblar = []
        self.ochirildi = False

    async def answer(self, matn, **kw):
        self.javoblar.append((matn, kw))

    async def delete(self):
        self.ochirildi = True


class _Tugma:
    def __init__(self, data):
        self.data = data
        self.from_user = type("U", (), {"id": 7})()
        self.message = _Xabar("private")
        self.javoblar = []

    async def answer(self, matn=None, **kw):
        self.javoblar.append((matn, kw))


async def main():
    ekran = []

    async def _ekran(message, uid, *a, **k):
        ekran.append(uid)
    pro.pro_ekranini_yubor = _ekran

    # 1) Guruhda /pro — ekran chiqmaydi, shaxsiy chatga havola beriladi
    x = _Xabar("supergroup")
    await pro.handle_pro(x, _Holat())
    assert not ekran, "guruhda Pro ekrani (narx, to'lov tugmalari) ochildi"
    tugmalar = x.javoblar[0][1]["reply_markup"].inline_keyboard
    assert "?start=pro" in tugmalar[0][0].url and "shaxsiy chatda" in x.javoblar[0][0]
    print("[1] guruhda /pro — faqat shaxsiy chatga havola OK")

    # 2) Shaxsiy chatda avvalgidek
    await pro.handle_pro(_Xabar("private"), _Holat())
    assert ekran == [7]
    print("[2] shaxsiy chatda /pro ekranni ochadi OK")

    # 3) Ta'tilda sotuv tugmalari: ogohlantirish, boshqa hech narsa
    async def _tatil(uid, *a, **k):
        return "Bot ta'mirda"
    database.get_maintenance_notice_for = _tatil

    async def _taqiq(*a, **k):
        raise AssertionError("ta'tilda sotuv yo'li ishga tushdi")
    pro._send_invoice = _taqiq
    ekran.clear()
    for data in ("pro:open", "pro:buy:30", "pro:stars", "pro:obuna", "pro:usul",
                 "pro:kartalar", "pro:karta:30", "pro:gift", "pro:promo"):
        t = _Tugma(data)
        await pro.handle_pro_callback(t, _Holat())
        assert len(t.javoblar) == 1 and t.javoblar[0][1].get("show_alert"), (data, t.javoblar)
        assert "texnik" in t.javoblar[0][0] and not t.message.javoblar, data
    assert not ekran
    print("[3] ta'tilda sotuv tugmalari yopiq — faqat ogohlantirish OK")

    # 4) Ta'tilda ham ishlashi SHART bo'lganlar ro'yxatga kirmagan
    for amal in ("close", "chek", "kb", "qayta", "kt", "kr", "obuna_bekor", "orqa", "profile"):
        assert amal not in pro._SOTUV_AMALLARI, amal
    t = _Tugma("pro:close")
    await pro.handle_pro_callback(t, _Holat())
    assert t.message.ochirildi
    print("[4] chek, admin tasdig'i, obunani o'chirish va «yopish» ta'tilda ham ochiq OK")

    # 5) Baza javob bermasa sotuv to'silmaydi (ta'til tekshiruvi — to'siq emas)
    async def _yiqil(uid, *a, **k):
        raise RuntimeError("baza yo'q")
    database.get_maintenance_notice_for = _yiqil
    t = _Tugma("pro:open")
    await pro.handle_pro_callback(t, _Holat())
    assert ekran == [7]
    print("[5] ta'til tekshiruvi yiqilsa sotuv davom etadi OK")

    # 6) Username katta-kichik harfni farqlamaydi, takrorda — oxirgi faol
    manba = kod(os.path.join(ROOT, "db", "database.py"))
    tana = manba.split("async def get_user_by_identifier(")[1].split("\nasync def ")[0]
    assert "LOWER(username) = LOWER($1)" in tana and "last_seen DESC" in tana, tana[-400:]
    print("[6] sovg'a oluvchisi username bo'yicha harf farqisiz topiladi OK")

    # 7) Bot o'chiq paytda kelgan to'lov update'i tashlab yuborilmaydi
    asosiy = kod(os.path.join(ROOT, "main.py"))
    assert "drop_pending_updates=True" not in asosiy, (
        "ishga tushishda kutib turgan update'lar o'chirilmoqda — shu oynada "
        "kelgan successful_payment yo'qoladi: pul olinadi, Pro berilmaydi")
    print("[7] ishga tushishda kutib turgan update'lar (to'lov ham) saqlanadi OK")

    print("\npro_chegara: barcha tekshiruvlar o'tdi (7/7).")


if __name__ == "__main__":
    asyncio.run(main())
