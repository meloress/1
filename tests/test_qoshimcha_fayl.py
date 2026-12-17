"""Hujjatdan keyin RASM yuborilsa, hujjat ham sandbox'da qoladi.
Ishga tushirish: python tests/test_qoshimcha_fayl.py

Jonli (2026-12-10 log): odam .docx yubordi, keyin rasm — «shuni hujjatga
qo'sh». Rasm yo'li eslab qolingan hujjatni rasm bilan ALMASHTIRAR, sandbox'da
esa bitta kirish fayli bo'lardi. Model `input.docx` ni ochishga urindi
(PackageNotFoundError), papkani ko'rdi, faqat `input.jpg` topdi va odamdan
hujjatni qayta so'radi. Bot o'zi yasab bergan taqdimotga rasm qo'shish ham
xuddi shu yo'ldan o'tadi.

Baza, Telegram, model SOXTA; sandbox — haqiqiy (lokal, tarmoqsiz).
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import asyncio

from handlers import messages as hm
from services import ai

JPEG = b"\xff\xd8\xff\xe0" + b"0" * 64
DOCX = b"PK\x03\x04hujjat-baytlari"


class _Bot:
    async def send_chat_action(self, *a, **k):
        pass

    async def get_file(self, file_id):
        return type("F", (), {"file_path": "photos/x"})()

    async def download_file(self, path, dest):
        dest.write(JPEG)


def _xabar(izoh):
    kim = type("U", (), {"id": 77, "username": "u", "full_name": "Sinov"})()
    chat = type("C", (), {"id": 77, "type": "private"})()
    rasm = [type("P", (), {"file_id": "f"})()]

    async def _answer(*a, **k):
        pass
    return type("M", (), {"from_user": kim, "chat": chat, "photo": rasm, "caption": izoh,
                          "media_group_id": None, "message_id": 5, "answer": _answer})()


async def _rasm_yubor(izoh="shu rasmni hujjatga qo'sh") -> dict:
    ketgan: dict = {}

    async def _hech(*a, **k):
        return None

    async def _kvota(*a, **k):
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

    hm.bot = _Bot()
    hm.track_user_activity = lambda *a, **k: None
    hm.notify_watchers = lambda *a, **k: None
    hm._thread_key = lambda m: 0
    hm._vidjet_royxati = lambda m: []
    hm.check_and_clear_session = _hech
    hm._check_quota = _kvota
    hm._band, hm._bosh = _band, _bosh
    hm.get_gpt_reply, hm.process_stream_draft = _gpt, _draft
    hm._send_output_files = hm._after_file_task = hm._maybe_warn_long = _hech
    hm.safe_update_history = hm._refund_quota = _hech
    await hm.handle_photo(_xabar(izoh), object())
    return ketgan


async def main():
    # 1) Eslab qolingan hujjat rasm so'roviga QO'SHIMCHA fayl bo'lib boradi
    hm._pending_files.clear()
    hm._remember_file(77, DOCX, "Hisobot 2026.DOCX")
    k = await _rasm_yubor()
    assert k.get("qoshimcha_fayllar") == {"input.docx": DOCX}, k.get("qoshimcha_fayllar")
    assert k["input_filename"] == "rasm.jpg" and k["input_file_bytes"] == JPEG
    assert "input.docx" in k["prompt"] and "input.jpg" in k["prompt"], k["prompt"]
    assert "Hisobot 2026.DOCX" in k["prompt"] and "foydalanuvchi" in k["prompt"]
    print("[1] hujjatdan keyingi rasm: hujjat `input.docx` bo'lib sandbox'da qoladi OK")

    # 2) Bot O'ZI yasagan fayl — modelga shunday aytiladi
    hm._pending_files.clear()
    hm._remember_file(77, b"PK-pptx", "taqdimot.pptx", produced=True)
    k = await _rasm_yubor("shu rasmni 2-slaydga qo'y")
    assert k["qoshimcha_fayllar"] == {"input.pptx": b"PK-pptx"} and "SEN yaratib" in k["prompt"]
    print("[2] bot yasagan taqdimotga rasm qo'shish: fayl ham beriladi OK")

    # 3) Eslab qolingan narsa yo'q yoki u ham rasm — hech narsa qo'shilmaydi
    hm._pending_files.clear()
    k = await _rasm_yubor("bu nima?")
    assert not k.get("qoshimcha_fayllar") and "QO'SHIMCHA" not in k["prompt"]
    hm._remember_file(77, JPEG, "rasm.jpg")
    k = await _rasm_yubor("bu nima?")
    assert not k.get("qoshimcha_fayllar") and "QO'SHIMCHA" not in k["prompt"]
    print("[3] oddiy rasm so'rovi avvalgidek — ortiqcha izoh ham, fayl ham yo'q OK")

    # 4) Asbob halqasi uni sandbox'ga uzatadi (oldingi javob fayli bilan birga)
    ushlangan: dict = {}

    async def _sandbox(code, baytlar, nom, extra_files=None):
        ushlangan.update(extra=extra_files, nom=nom)
        from services.sandbox import SandboxResult
        return SandboxResult(success=True, stdout="ok")
    asl = ai.run_in_sandbox
    ai.run_in_sandbox = _sandbox
    try:
        await ai._run_file_task("print(1)", quota=None, input_file_bytes=JPEG,
                                input_filename="rasm.jpg", output_files=[], round_num=1,
                                oldingi_javob="avvalgi matn",
                                qoshimcha_fayllar={"input.docx": DOCX})
    finally:
        ai.run_in_sandbox = asl
    assert ushlangan["extra"]["input.docx"] == DOCX and "oldingi_javob.md" in ushlangan["extra"]
    print("[4] fayl asbobi qo'shimcha faylni sandbox'ga uzatadi OK")

    # 5) Haqiqiy sandbox: ikkala fayl ham kod ko'radigan joyda turadi
    from services.sandbox import run_in_sandbox
    r = await run_in_sandbox(
        "import os\nassert os.path.exists('input.jpg') and os.path.exists('input.docx')\n"
        "open('output/ok.txt', 'w').write(str(os.path.getsize('input.docx')))\n",
        JPEG, "rasm.jpg", extra_files={"input.docx": DOCX})
    assert r.success and r.output_files == [("ok.txt", str(len(DOCX)).encode())], r.traceback
    print("[5] sandbox ichida input.jpg ham, input.docx ham bor OK")

    hm._pending_files.clear()
    print("\nqoshimcha_fayl: barcha tekshiruvlar o'tdi (5/5).")


if __name__ == "__main__":
    asyncio.run(main())
