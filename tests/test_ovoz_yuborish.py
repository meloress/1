"""Ovozli javob YUBORILMASA nima bo'ladi?
Ishga tushirish: python tests/test_ovoz_yuborish.py

Matnli javob allaqachon yetkazilgan va tarixga yozilgan. Ovozni yuborish
yiqilsa (Telegram Premium foydalanuvchisi ovozli xabarlarni taqiqlagan —
VOICE_MESSAGES_FORBIDDEN, yoki yuklash timeouti) bu ilgari umumiy xato yo'liga
tushardi:
  ⛔️ to'liq javob ustidan «❌ Xatolik yuz berdi» + «Qayta so'rash»;
  ⛔️ ball qaytariladi — har ovozli savol bepul;
  ⛔️ juda uzun ovozning matn aks-sadosi (>4096) savolni modelga yetkazmay yiqitadi.

Baza, Telegram, model, STT/TTS — SOXTA.
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import asyncio
import tempfile
from contextlib import asynccontextmanager

from handlers import messages as hm


class _Bot:
    async def send_chat_action(self, *a, **k):
        pass

    async def get_file(self, file_id):
        return type("F", (), {"file_path": "voice/x"})()

    async def download_file(self, path, dest):
        pass


class _Xabar:
    def __init__(self, ovoz_yiqilsin=True, aks_yiqilsin=False):
        self.from_user = type("U", (), {"id": 77, "username": "u", "full_name": "Sinov"})()
        self.chat = type("C", (), {"id": 77, "type": "private"})()
        self.voice = type("V", (), {"file_id": "sinovovoz"})()
        self.message_id = 5
        self.javoblar, self.aks = [], []
        self._ovoz, self._aks = ovoz_yiqilsin, aks_yiqilsin

    async def answer(self, matn, **kw):
        self.javoblar.append(matn)

    async def reply(self, matn, **kw):
        if self._aks or len(matn) > 4096:
            raise RuntimeError("Bad Request: message is too long")
        self.aks.append(matn)

    async def answer_voice(self, fayl, **kw):
        if self._ovoz:
            raise RuntimeError("Bad Request: VOICE_MESSAGES_FORBIDDEN")
        self.javoblar.append("<ovoz>")


async def _yur(xabar, transkript="dollar kursi qancha"):
    hisob = {"xato": 0, "qaytdi": 0, "model": 0, "tarix": 0}

    async def _hech(*a, **k):
        return None

    async def _kvota(*a, **k):
        return {"allowed": True, "plan": "free", "unlimited": False}

    async def _band(*a, **k):
        return "kalit"

    async def _bosh(*a, **k):
        return False

    async def _stt(path, **k):
        return transkript

    def _gpt(chat_id, prompt, **kw):
        hisob["model"] += 1

        async def _oqim():
            yield "javob"
        return _oqim()

    async def _draft(*a, **k):
        return "1 dollar 12 800 so'm."

    async def _tts(matn, nom, **k):
        yol = os.path.join(tempfile.gettempdir(), nom)
        open(yol, "wb").write(b"mp3")
        return yol

    async def _xato(**kw):
        hisob["xato"] += 1

    async def _qaytar(*a, **k):
        hisob["qaytdi"] += 1

    async def _tarix(*a, **k):
        hisob["tarix"] += 1

    @asynccontextmanager
    async def _holat(*a, **k):
        yield

    hm.bot = _Bot()
    hm.track_user_activity = lambda *a, **k: None
    hm.notify_watchers = lambda *a, **k: None
    hm._thread_key = lambda m: 0
    hm._vidjet_royxati = lambda m: []
    hm.check_and_clear_session = _hech
    hm._check_quota = _kvota
    hm._band, hm._bosh = _band, _bosh
    hm.speech_to_text_smart, hm.text_to_speech_smart = _stt, _tts
    hm.get_gpt_reply, hm.process_stream_draft = _gpt, _draft
    hm._send_output_files = hm._after_file_task = hm._maybe_warn_long = _hech
    hm.safe_update_history = _tarix
    hm.send_error_with_retry, hm._refund_quota = _xato, _qaytar
    hm._status_indicator = _holat
    await hm.handle_voice(xabar, object())
    return hisob


async def main():
    # 1) Ovoz yuborilmadi — xato EMAS: ball qaytmaydi, «Qayta so'rash» yo'q,
    #    odamga matnli javobni o'qish aytiladi
    x = _Xabar(ovoz_yiqilsin=True)
    h = await _yur(x)
    assert h["xato"] == 0, "yetkazilgan javob ustidan «Xatolik» + «Qayta so'rash» chiqdi"
    assert h["qaytdi"] == 0, "javob yetkazilgan, lekin ball qaytarildi (bepul savol)"
    assert h["tarix"] == 2 and any("matnli javobni" in j for j in x.javoblar), x.javoblar
    print("[1] ovoz yuborilmasa: xato yo'q, ball qaytmaydi, «matnli javobni o'qing» OK")

    # 2) Ovoz yetib borsa — qo'shimcha xabar yo'q
    x = _Xabar(ovoz_yiqilsin=False)
    h = await _yur(x)
    assert x.javoblar == ["<ovoz>"] and h["xato"] == 0 and h["qaytdi"] == 0, x.javoblar
    print("[2] ovoz yetib borsa avvalgidek OK")

    # 3) Juda uzun ovoz: aks-sado qirqiladi, savol modelga TO'LIQ boradi
    x = _Xabar(ovoz_yiqilsin=False)
    h = await _yur(x, transkript="so'z " * 1500)
    assert h["model"] == 1 and h["xato"] == 0, "uzun ovoz modelga yetmadi"
    assert x.aks and len(x.aks[0]) < 4096 and x.aks[0].rstrip('"').endswith("…")
    print("[3] uzun ovozning aks-sadosi qirqiladi, savol yo'qolmaydi OK")

    # 4) Aks-sado umuman yuborilmasa ham savol javobsiz qolmaydi
    x = _Xabar(ovoz_yiqilsin=False, aks_yiqilsin=True)
    h = await _yur(x)
    assert h["model"] == 1 and h["xato"] == 0
    print("[4] aks-sado yiqilsa ham javob beriladi OK")

    print("\novoz_yuborish: barcha tekshiruvlar o'tdi (4/4).")


if __name__ == "__main__":
    asyncio.run(main())
