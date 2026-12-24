# -*- coding: utf-8 -*-
"""edge-tts (Madina) uchun o'zbekcha matn (`services/ovoz_matni.py`)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.ovoz_matni import madina_uchun, son, tartib  # noqa: E402

# [1] Butun va tartib sonlar.
assert son(0) == "nol" and son(1000) == "ming" and son(100) == "yuz"
assert son(384400) == "uch yuz sakson toʻrt ming toʻrt yuz", son(384400)
assert son(1_500_000) == "bir million besh yuz ming"
assert [tartib(n) for n in (1, 2, 6, 7, 20, 2026)] == [
    "birinchi", "ikkinchi", "oltinchi", "yettinchi", "yigirmanchi",
    "ikki ming yigirma oltinchi"]
print("[1] sonlar OK")

# [2] JONLI xatolar (2026-12-24): Madina aynan shularni noto'g'ri o'qigan.
for asl, kutilgan in (
    ("narx 3,5 mln so'm", "narx uch yarim million soʻm."),
    ("12% ga oshdi.", "oʻn ikki foizga oshdi."),
    ("harorat -5 °C, og'irligi 2,5 kg.",
     "harorat minus besh gradus, ogʻirligi ikki yarim kilogramm."),
    ("Masofa 384 400 km.", "Masofa uch yuz sakson toʻrt ming toʻrt yuz kilometr."),
    ("60–90 daqiqa, 1-oyda 500 ta so'z.",
     "oltmish-toʻqson daqiqa, birinchi oyda besh yuz ta soʻz."),
    ("2026-yil 15-dekabrda", "ikki ming yigirma oltinchi yil oʻn beshinchi dekabrda."),
    ("Galaxy S25 ni", "Galaxy es yigirma beshni."),
    ("5–10% chegirma", "besh-oʻn foiz chegirma."),
):
    assert madina_uchun(asl) == kutilgan, (asl, madina_uchun(asl))
print("[2] jonli xatolar tuzaldi OK")

# [3] Sana, vaqt, kasr, minglik ajratuvchi.
for asl, kutilgan in (
    ("2026-06-17 15:00", "ikki ming yigirma oltinchi yil oʻn yettinchi iyun oʻn besh."),
    ("08:30 da", "sakkiz oʻttizda."),
    ("2.75 l", "ikki butun yuzdan yetmish besh litr."),
    ("1.500.000 so'm", "bir million besh yuz ming soʻm."),
    ("0,5 kg", "nol butun oʻndan besh kilogramm."),
):
    assert madina_uchun(asl) == kutilgan, (asl, madina_uchun(asl))
print("[3] sana, vaqt, kasr OK")

# [4] Tegilmasligi kerak: kirill matn, «5G», so'z ichidagi tire, oddiy gap.
assert madina_uchun("Нарх 3,5 млн сўм") == "Нарх 3,5 млн сўм"
assert madina_uchun("AQSH, DIQQAT, XL, C daraja, ChatGPT.") == "AQSH, DIQQAT, XL, C daraja, ChatGPT."
assert madina_uchun("Asta-sekin o'rganing.") == "Asta-sekin oʻrganing."
print("[4] ortiqcha o'girish yo'q OK")

# [4a] 2-O'LCHOV (2026-12-24): qisqartma, valyuta, telefon, rim raqami, kasr.
for asl, kutilgan in (
    ("USB, VPN va CV.", "yu-es-bi, vi-pi-en va si-vi."),
    # «AI» — «ayol», «IT» — «it» bo'lib eshitilgan. Brend nomi («Vexon AI») qoladi.
    ("AI yordamchi, IT sohasi, Vexon AI.", "sun'iy intellekt yordamchi, ay ti sohasi, Vexon AI."),
    ("BMT, MCHJ, BMW.", "be-em-te, em-che-je, be-em-ve."),
    ("Narxi $100 yoki 50€.", "Narxi yuz dollar yoki ellik yevro."),
    ("$3,5 mln, 300 USD", "uch yarim million dollar, uch yuz dollar."),
    # «90 123» minglik bo'lib «toʻqson ming yuz yigirma uch» o'qilardi.
    ("+998 90 123 45 67", "plyus toʻqqiz yuz toʻqson sakkiz, toʻqson, yuz yigirma uch, qirq besh, oltmish yetti."),
    ("XXI asrda, II jahon urushi", "yigirma birinchi asrda, ikkinchi jahon urushi."),
    ("1/2 qismi, 24/7, 16/9", "ikkidan bir qismi, kecha-yu kunduz, oʻn olti toʻqqiz."),
    ("2 + 2 = 4, 18+", "ikki plyus ikki teng toʻrt, oʻn sakkiz plyus."),
    ("B2 daraja, 4K, 5G ni", "be ikki daraja, toʻrt ka, besh ji ni."),
    ("9:00 dan 18:00 gacha", "toʻqqizdan oʻn sakkizgacha."),
    ("2020–2025-yillarda", "ikki ming yigirma-ikki ming yigirma beshinchi yillarda."),
    ("1. Suv iching\n2) Erta turing", "Birinchi. Suv iching.\nIkkinchi. Erta turing."),
):
    assert madina_uchun(asl) == kutilgan, (asl, madina_uchun(asl))
print("[4a] qisqartma, valyuta, telefon, rim, kasr OK")

# [5] Ro'yxat bandlari alohida gap bo'ladi (pauza), hech narsa yiqitmaydi.
assert madina_uchun("Yechimlar:\nYorqinlikni pasaytiring\n\nQayta yoqing") == \
    "Yechimlar:\nYorqinlikni pasaytiring.\nQayta yoqing."
for x in ("", "8600 1234 5678 9012", "+998 90 123 45 67", "99999999999999999999", "31.13.2026",
          "1,2,3", "...", "-", "007"):
    madina_uchun(x)
print("[5] ro'yxat pauzasi va chekka holatlar OK")

# [6] Ulanish: Gemini XOM matnni oladi, edge-tts esa o'girilganini.
import asyncio  # noqa: E402
from services import ai  # noqa: E402

olgan = {}


async def _gemini(matn, _fayl):
    olgan["gemini"] = matn


class _Edge:
    def __init__(self, matn, ovoz, rate="+0%"):
        olgan["edge"] = matn

    async def save(self, _fayl):
        pass


asl_g, asl_e = ai._gemini_tts, ai.edge_tts.Communicate
ai._gemini_tts, ai.edge_tts.Communicate = _gemini, _Edge
try:
    asyncio.run(ai.text_to_speech("Narx 12% ga oshdi, bu juda ko'p.", "yoq.mp3"))
finally:
    ai._gemini_tts, ai.edge_tts.Communicate = asl_g, asl_e
assert olgan["gemini"] == "Narx 12% ga oshdi, bu juda ko'p.", olgan
assert olgan["edge"] == "Narx oʻn ikki foizga oshdi, bu juda koʻp.", olgan
# Valyuta — istisno: ikkala ovozga so'z bilan, formula `$` i esa hech biriga.
ai._gemini_tts, ai.edge_tts.Communicate = _gemini, _Edge
try:
    asyncio.run(ai.text_to_speech("Narxi $100 yoki $120.\nFormula: $x + 5$ va $y$.", "yoq.mp3"))
finally:
    ai._gemini_tts, ai.edge_tts.Communicate = asl_g, asl_e
assert olgan["gemini"] == "Narxi 100 dollar yoki 120 dollar.\nFormula: x + 5 va y.", olgan
print("[6] faqat edge-tts matni o'giriladi OK")

# [7] Katakcha, ro'yxat belgisi va jadval chizig'i HECH BIR ovozga ketmaydi.
j = ai.clean_text_for_speech(
    "**Reja**\n- [ ] so'z yodlang\n- [x] tayyor\n• nuqta\n\n| A | B |\n|---|---|\n| bir | ikki |")
assert not any(b in j for b in ("[", "]", "---", "•", "- ")), repr(j)
assert "so'z yodlang" in j and "tayyor" in j and "bir" in j, repr(j)
assert ai.clean_text_for_speech("Harorat -5 daraja, 10 - 5 = 5.") == "Harorat -5 daraja, 10 - 5 = 5."
# Strelka — pauza (vergul): emoji bilan o'chsa, so'zlar qo'shilib ketardi.
assert ai.clean_text_for_speech("Sozlamalar → Batareya ➡️ Tejash") == "Sozlamalar, Batareya, Tejash"
for asl, kutilgan in (("Narxi $100 yoki $120.", "Narxi $100 yoki $120."),
                      ("50$ va 70$ turadi.", "50$ va 70$ turadi."),
                      ("Bu yerda $x$ va $$a + b$$ bor.", "Bu yerda x va a + b bor.")):
    assert ai.clean_text_for_speech(asl) == kutilgan, ai.clean_text_for_speech(asl)
print("[7] katakcha va jadval chizig'i o'qilmaydi OK")

print("\ntest_ovoz_matni: 8/8 OK")
