"""Ob-havo asbobi modelga ERTANGI kunning HOLATINI ham beradi.
Ishga tushirish: python tests/test_obhavo_matn.py

`prognoz()` har soat va har kun uchun holat kodini hisoblaydi, lekin modelga
boradigan matnda faqat harorat bor edi: «Ertaga: -4…2°». Vidjetlar o'chiq —
ikonkali karta ham chiqmaydi. «Toshkentda ertaga yomg'ir yog'adimi?» savoliga
asbob javobida yog'in haqida BIR SO'Z yo'q edi: model uydirar yoki chaynalar edi.

Sof funksiya — tarmoq yo'q.
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services import obhavo

holat = {"j": "Toshkent, O'zbekiston", "v": "14:00", "h": 3, "s": "Bulutli", "k": "b",
         "tun": 0, "f": 0, "w": 9, "nm": 70,
         "s2": [["16:00", "b", 3, 0], ["18:00", "qr", 1, 1], ["20:00", "qr", 0, 1]],
         "k3": [["Bugun", "b", 5, -1], ["Ertaga", "qr", 2, -4], ["Ju", "y", 6, -3]],
         "c": [41.3, 69.28], "t": 0}
m = obhavo.matn(holat)

assert "Ertaga: -4…2°, qor" in m, m
assert "Ju: -3…6°, yomg'ir" in m and "Bugun: -1…5°, bulutli" in m, m
print("[1] kunlar: harorat yonida holat (qor, yomg'ir, bulutli) OK")

assert "18:00 1° qor" in m and "16:00 3° bulutli" in m, m
print("[2] soatlar: har birida holat OK")

assert "Hozir 3°, bulutli" in m and "Shamol 9 km/soat" in m
print("[3] hozirgi holat qatori avvalgidek OK")

# Har belgi turining so'zi bor — yangi tur qo'shilsa jim tushib qolmasin
turlar = {tur for _nom, tur in obhavo._WMO.values()}
assert turlar <= set(obhavo._TUR_SOZI), turlar - set(obhavo._TUR_SOZI)
print(f"[4] har belgi turining ({len(turlar)} ta) so'zi bor OK")

print("\nobhavo_matn: barcha tekshiruvlar o'tdi (4/4).")
