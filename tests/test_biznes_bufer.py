"""Business: javob kutayotgan mijoz xabari RAM tozalashda yo'qolmaydi.
Ishga tushirish: python tests/test_biznes_bufer.py

Business kutish buferi umumiy `text_merge_buffers` da yashaydi (kalit:
mijoz chat id, -egasi). `cleanup_expired()` har 5 daqiqada 600 soniyadan eski
HAR buferni o'chirib, taymerini bekor qilardi. Egasi «Kutish vaqti»ni 5 yoki
10 daqiqa qilgan bo'lsa (ruxsat etilgan qiymatlar), kutayotgan mijoz xabari
shu tozalashga tushardi: javob yo'q, tarixga yozilmagan, egasiga xabar yo'q.

Sof RAM — baza ham, tarmoq ham yo'q.
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import time

from core import memory
from core.config import BIZNES_KUTISH_VARIANT

eski = time.time() - memory.TEXT_MERGE_BUFFER_TTL - 60
memory.text_merge_buffers.clear()
memory.text_merge_buffers[(555, -42)] = {"created_at": eski, "parts": ["narxi qancha?"]}
memory.text_merge_buffers[(555, 0)] = {"created_at": eski, "parts": ["osilib qolgan"]}
memory.cleanup_expired()

assert max(BIZNES_KUTISH_VARIANT) >= memory.TEXT_MERGE_BUFFER_TTL, (
    "kutish variantlari qisqargan bo'lsa bu test endi kerak emas")
print("[1] eng uzun kutish (10 daqiqa) tozalash muddatiga teng — to'qnashuv haqiqiy OK")

assert (555, -42) in memory.text_merge_buffers, (
    "kutayotgan mijoz xabari tozalab yuborildi — javobsiz va izsiz yo'qoladi")
print("[2] Business buferi (manfiy mavzu kaliti) tozalashda saqlanadi OK")

assert (555, 0) not in memory.text_merge_buffers
print("[3] oddiy chatning osilib qolgan buferi avvalgidek tozalanadi OK")

memory.text_merge_buffers.clear()
print("\nbiznes_bufer: barcha tekshiruvlar o'tdi (3/3).")
