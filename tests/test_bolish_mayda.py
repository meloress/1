"""Uzun javobni bo'lish: qayerdan kesiladi va qancha vaqt oladi.
Ishga tushirish: python tests/test_bolish_mayda.py

  ⛔️ kesish joyi «bo'sh qator → qator → bo'sh joy» tartibida emas, doim ENG
     OXIRGI bo'shliqdan tanlanardi: abzas chegarasi turganda ham gap o'rtasidan,
     qalin ibora yoki jadval qatori ichidan kesardi;
  ⛔️ yopilmagan `[` lardan iborat bitta qator havola regexini kvadratik
     ishlatardi: 30 000 belgida ~10 soniya, va bu vaqtda bot hamma uchun qotardi.

Sof funksiyalar — baza ham, tarmoq ham yo'q.
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import time

from handlers import messages as m

# 1) Abzas chegarasi bo'lsa — o'sha yerdan kesiladi
birinchi = "Birinchi abzas. " * 11                     # ~176 belgi
ikkinchi = "Ikkinchi abzas boshi **juda muhim qalin ibora shu yerda** davom etadi. " * 4
qismlar = m._split_for_telegram(birinchi.strip() + "\n\n" + ikkinchi.strip(), 300)
assert qismlar[0] == birinchi.strip(), repr(qismlar[0][-60:])
assert all(q.count("**") % 2 == 0 for q in qismlar[:1]), qismlar[0]
print("[1] abzas chegarasi bor joyda gap o'rtasidan kesilmaydi OK")

# 2) Abzas yo'q — qator chegarasi bo'shliqdan ustun
qatorlar = "\n".join(f"| Mahsulot {i} | {i}000 so'm | yaxshi tanlov bo'ladi |" for i in range(12))
for q in m._split_for_telegram(qatorlar, 300)[:-1]:
    assert q.endswith("|"), f"jadval qatori o'rtasidan kesildi: {q[-50:]!r}"
print("[2] qator chegarasi bo'sh joydan ustun (jadval qatori butun qoladi) OK")

# 3) Hech qanday chegara yo'q — qattiq kesish avvalgidek ishlaydi
uzun_soz = "a" * 1000
assert [len(q) for q in m._split_for_telegram(uzun_soz, 300)] == [300, 300, 300, 100]
print("[3] chegarasiz matn avvalgidek qattiq kesiladi OK")

# 4) Yopilmagan `[` lar botni muzlatmaydi
t0 = time.perf_counter()
m._split_for_telegram("[" * 30000, 4000)
vaqt = time.perf_counter() - t0
assert vaqt < 2.0, f"havola regexi {vaqt:.1f} s ishladi — bu vaqtda bot hamma uchun qotadi"
print(f"[4] 30 000 ta yopilmagan `[` — {vaqt * 1000:.0f} ms (ilgari ~10 s) OK")

# 5) Haqiqiy havola hamon kesilmaydi
havola = "so'z " * 55 + "[manba](https://example.com/juda/uzun/yol/sahifa) oxiri"
for q in m._split_for_telegram(havola, 300):
    assert q.count("[") == q.count("](") and q.count("](") == q.count(")"), q[-80:]
print("[5] havola o'rtasidan kesilmaydi (avvalgidek) OK")

print("\nbolish_mayda: barcha tekshiruvlar o'tdi (5/5).")
