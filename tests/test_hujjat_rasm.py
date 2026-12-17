"""Fayl (hujjat) qilib yuborilgan RASMNI model ko'radimi?
Ishga tushirish: python tests/test_hujjat_rasm.py

Jonli (2026-12-09 log): foydalanuvchi iPhone'dan skrinshotni «fayl» qilib
yubordi (IMG_1751.PNG). Hujjat yo'li rasmni modelga KO'RSATMAGAN: izoh «rasmda
nima borligi so'ralsa tool kerak emas, shunchaki javob bering» der, yonida esa
«binar fayl, mazmunini ko'rish uchun tool ishlating» turardi. Model sandbox'da
ikki raund urinib hech narsa bermadi, odam rasmni qayta — bu safar oddiy rasm
qilib — yuborishga majbur bo'ldi.

Bu yerda baza ham, Telegram ham, model ham SOXTA: faqat handle_document
modelga nimani uzatayotgani tekshiriladi.
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import asyncio
import base64
import io

from PIL import Image

from handlers import messages as hm


def _png(en: int, boy: int) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (en, boy), (10, 120, 200)).save(buf, "PNG")
    return buf.getvalue()


class _Bot:
    def __init__(self, baytlar: bytes):
        self.baytlar = baytlar

    async def send_chat_action(self, *a, **k):
        pass

    async def get_file(self, file_id):
        return type("F", (), {"file_path": "documents/x"})()

    async def download_file(self, path, dest):
        dest.write(self.baytlar)


def _xabar(nom: str, hajm: int, izoh):
    kim = type("U", (), {"id": 77, "username": "u", "full_name": "Sinov"})()
    chat = type("C", (), {"id": 77, "type": "private"})()
    hujjat = type("D", (), {"file_id": "f", "file_name": nom, "file_size": hajm})()

    async def _answer(*a, **k):
        pass
    return type("M", (), {"from_user": kim, "chat": chat, "document": hujjat,
                          "caption": izoh, "message_id": 5, "answer": _answer})()


async def _yubor(nom: str, baytlar: bytes, izoh="bu rasmda nima yozilgan?") -> dict:
    """handle_document'ni soxta muhitda yuritadi; modelga ketgan kwargs qaytadi."""
    ketgan: dict = {}

    async def _hech(*a, **k):
        return None

    async def _kvota(*a, **k):
        # Haqiqiy _check_quota qaytaradigan kalitlar (handle_document o'qiydiganlari)
        return {"allowed": True, "plan": "free", "unlimited": False}

    async def _band(*a, **k):
        return "kalit"

    async def _bosh(*a, **k):
        return False

    def _gpt(chat_id, prompt, **kw):
        ketgan.update(kw, prompt=prompt)

        async def _oqim():
            yield "javob"
        return _oqim()

    async def _draft(*a, **k):
        return "javob"

    hm._pending_files.clear()
    hm.bot = _Bot(baytlar)
    hm.track_user_activity = lambda *a, **k: None
    hm.notify_watchers = lambda *a, **k: None
    hm._thread_key = lambda m: 0
    hm._vidjet_royxati = lambda m: []
    hm.check_and_clear_session = _hech
    hm._check_quota = _kvota
    hm._band, hm._bosh = _band, _bosh
    hm._wait_for_instruction = _hech
    hm.get_gpt_reply = _gpt
    hm.process_stream_draft = _draft
    hm._send_output_files = _hech
    hm._after_file_task = _hech
    hm.safe_update_history = _hech
    hm._maybe_warn_long = _hech
    hm._refund_quota = _hech

    await hm.handle_document(_xabar(nom, len(baytlar), izoh), object())
    return ketgan


async def main():
    # 1) PNG fayl qilib keldi — model uni KO'RADI (JPEG, 1600 px dan oshmaydi),
    #    xom baytlar esa sandbox uchun o'zgarmay boradi.
    xom = _png(3000, 2000)
    k = await _yubor("IMG_1751.PNG", xom)
    rasm = k.get("input_image")
    assert rasm and len(rasm) == 1, f"rasm modelga uzatilmadi: {rasm!r}"
    jpeg = base64.b64decode(rasm[0])
    assert jpeg[:2] == b"\xff\xd8", "modelga JPEG ketishi kerak (data:image/jpeg)"
    assert max(Image.open(io.BytesIO(jpeg)).size) <= 1600
    assert k["input_file_bytes"] == xom and k["input_filename"] == "IMG_1751.PNG"
    print("[1] fayl qilib yuborilgan PNG modelga rasm bo'lib boradi OK")

    # 2) Izoh o'ziga zid emas: «binar, tool bilan ko'ring» yo'q, rasm izohi bor
    assert "[RASM BIRIKTIRILGAN]" in k["prompt"], k["prompt"]
    assert "binar" not in k["prompt"] and "o'qilmadi" not in k["prompt"], k["prompt"]
    assert "bu rasmda nima yozilgan?" in k["prompt"]
    print("[2] rasm ko'rinib turganda «binar fayl» deyilmaydi OK")

    # 3) Nomi .png, ichi rasm emas — eski yo'l: rasm uzatilmaydi, oqim yiqilmaydi
    k = await _yubor("buzuq.png", bytes(range(256)) * 4)
    assert not k.get("input_image"), "ochilmagan fayl rasm deb uzatildi"
    assert k["input_file_bytes"] and "binar" in k["prompt"], k["prompt"]
    print("[3] ochilmaydigan «rasm» eski yo'lda qoladi OK")

    # 4) Oddiy matnli hujjatga tegilmagan
    k = await _yubor("eslatma.txt", "Salom dunyo".encode(), izoh="qisqacha ayt")
    assert not k.get("input_image")
    assert "Fayl mazmunidan namuna" in k["prompt"] and "Salom dunyo" in k["prompt"]
    print("[4] matnli hujjat avvalgidek OK")

    # 5) Izohsiz rasm-fayl: «hujjat mazmuni» emas, rasm haqida so'raladi
    k = await _yubor("skrin.jpg", _png(400, 300), izoh=None)
    assert k.get("input_image") and "rasm" in k["prompt"].split("so'rovi:")[-1].lower(), k["prompt"]
    print("[5] izohsiz rasm-faylda rasm tushuntiriladi OK")

    hm._pending_files.clear()
    print("\nhujjat_rasm: barcha tekshiruvlar o'tdi (5/5).")


if __name__ == "__main__":
    asyncio.run(main())
