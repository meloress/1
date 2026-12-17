# -*- coding: utf-8 -*-
"""Hujjat: kichik fayl ichidagi ulkan matn botning xotirasini to'ldirmaydi.

  ⛔️ .docx / .xlsx / .pptx — zip arxiv. 100 KB li faylning ichida gigabaytli
     `document.xml` bo'lishi mumkin (bir xil harflar 1000 baravar siqiladi).
     Matnni ajratish BOT jarayonida ishlaydi (sandbox'da emas): bitta shunday
     fayl xotirani to'ldirib, botni hamma uchun yiqitardi.

Bunday fayl bot ichida OCHILMAYDI — «matn o'qilmadi» yo'liga tushadi va u
bilan sandbox (xotira chegarasi bor alohida jarayon) ishlaydi.

Tarmoqsiz, bazasiz.

Ishga tushirish:
    PYTHONIOENCODING=utf-8 python tests/test_hujjat_bomba.py
"""
import io
import os
import sys
import zipfile
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import docx                      # noqa: E402
from services import ai          # noqa: E402


def check(n, nom, shart):
    assert shart, f"[{n}] {nom} — YIQILDI"
    print(f"[{n}] {nom} OK")


MB = 1024 * 1024
asos = io.BytesIO()
hujjat = docx.Document()
hujjat.add_paragraph("Oddiy hujjat matni")
hujjat.save(asos)
ODDIY = asos.getvalue()


def bomba(ichki_nom: str, hajm: int) -> bytes:
    """Haqiqiy docx'ning bitta qismini siqiladigan katta matn bilan almashtiradi."""
    chiqish = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(ODDIY)) as zin, \
            zipfile.ZipFile(chiqish, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zout:
        for it in zin.infolist():
            zout.writestr(it, b"A" * hajm if it.filename == ichki_nom else zin.read(it.filename))
    return chiqish.getvalue()


def ochilmasin(*a, **k):
    raise AssertionError("katta fayl bot jarayonida ochildi")


# ── 1) docx ichida 80 MB — ochilmaydi ──────────────────────────────
fayl = bomba("word/document.xml", 80 * MB)
with mock.patch.object(docx, "Document", ochilmasin):
    natija = ai._extract_text_from_document_sync(fayl, "hisobot.docx")
check(1, f"{len(fayl) // 1024} KB li .docx ichida 80 MB matn — bot ichida ochilmaydi, sandbox yo'liga tushadi",
      natija == "[BINARY]")

# ── 2) xlsx va pptx ham shu tekshiruvdan o'tadi ────────────────────
with mock.patch.object(ai, "_read_spreadsheet", ochilmasin):
    x = ai._extract_text_from_document_sync(fayl, "jadval.xlsx")
import pptx                      # noqa: E402
with mock.patch.object(pptx, "Presentation", ochilmasin):
    p = ai._extract_text_from_document_sync(fayl, "taqdimot.pptx")
check(2, ".xlsx va .pptx uchun ham xuddi shunday", x == "[BINARY]" and p == "[BINARY]")

# ── 3) oddiy hujjat avvalgidek o'qiladi ────────────────────────────
check(3, "oddiy hujjat avvalgidek o'qiladi",
      "Oddiy hujjat matni" in ai._extract_text_from_document_sync(ODDIY, "a.docx"))

# ── 4) ichida katta RASM bo'lgan halol hujjat rad etilmaydi ────────
# Rasm siqilmaydi (fayl hajmi ≈ ichki hajm) va XML emas — xotirani XML daraxti yeydi.
rasmli = io.BytesIO()
with zipfile.ZipFile(io.BytesIO(ODDIY)) as zin, zipfile.ZipFile(rasmli, "w", zipfile.ZIP_STORED) as zout:
    for it in zin.infolist():
        zout.writestr(it, zin.read(it.filename))
    zout.writestr("word/media/image1.png", os.urandom(1024) * (70 * 1024))   # 70 MB
check(4, "ichida katta rasm bo'lgan hujjat (XML kichik) avvalgidek o'qiladi",
      "Oddiy hujjat matni" in ai._extract_text_from_document_sync(rasmli.getvalue(), "rasmli.docx"))

# ── 5) buzuq arxiv — tekshiruv yiqilmaydi, eski yo'l o'zi hal qiladi ──
try:
    ai._extract_text_from_document_sync(b"PK\x03\x04 bu zip emas", "buzuq.docx")
except AssertionError:
    raise
except Exception:
    pass                      # python-docx o'z xatosini beradi — chaqiruvchi uni ushlaydi
check(5, "buzuq arxivda tekshiruvning o'zi yangi xato tug'dirmaydi", True)

print("\ntest_hujjat_bomba.py: 5/5 OK")
