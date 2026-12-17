"""
Pro ovozi va uning zaxira yo'li uchun tekshiruv.
Ishga tushirish: python tests/test_voice_fallback.py

IKKI ASOSIY KAFOLAT:
  1. BEPUL TARIF O'ZGARMAGAN — is_pro=False bo'lganda OpenAI ovoz API'si
     UMUMAN chaqirilmaydi (na xarajat, na kechikish qo'shiladi).
  2. Pro yo'li ishlamay qolsa, foydalanuvchi xato emas, bepul sifatdagi
     natija oladi — ovozli xabar hech qachon "yo'qolmaydi".
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import asyncio
import tempfile

from services import ai


class Calls:
    """Qaysi yo'l chaqirilganini yozib boradi."""
    def __init__(self):
        self.pro = 0
        self.free = 0


def _patch(calls, *, pro_result=None, pro_error=None):
    """Pro va bepul yo'llarni soxtalashtiradi, tiklovchi funksiyani qaytaradi."""
    real = {
        "stt_pro": ai.speech_to_text_pro,
        "tts_pro": ai.text_to_speech_pro,
        "stt_free": ai.speech_to_text,
        "tts_free": ai.text_to_speech,
    }

    async def fake_stt_pro(audio_bytes, filename="voice.ogg"):
        calls.pro += 1
        if pro_error:
            raise pro_error
        return pro_result

    async def fake_tts_pro(text, filename):
        calls.pro += 1
        if pro_error:
            raise pro_error
        return pro_result

    async def fake_stt_free(path):
        calls.free += 1
        return "BEPUL NATIJA"

    async def fake_tts_free(text, filename):
        calls.free += 1
        return "bepul.mp3"

    ai.speech_to_text_pro = fake_stt_pro
    ai.text_to_speech_pro = fake_tts_pro
    ai.speech_to_text = fake_stt_free
    ai.text_to_speech = fake_tts_free

    def restore():
        ai.speech_to_text_pro = real["stt_pro"]
        ai.text_to_speech_pro = real["tts_pro"]
        ai.speech_to_text = real["stt_free"]
        ai.text_to_speech = real["tts_free"]

    return restore


async def main():
    # Haqiqiy fayl — Pro yo'li uni o'qishga urinadi
    fd, path = tempfile.mkstemp(suffix=".ogg")
    os.write(fd, b"OggS-fake-audio")
    os.close(fd)

    try:
        # ── 1) BEPUL: Pro API UMUMAN chaqirilmaydi ──────────────────
        calls = Calls()
        restore = _patch(calls, pro_result="PRO NATIJA")
        try:
            text = await ai.speech_to_text_smart(path, is_pro=False)
        finally:
            restore()
        assert calls.pro == 0, (
            "KRITIK: bepul foydalanuvchi uchun pullik OpenAI STT chaqirildi")
        assert calls.free == 1 and text == "BEPUL NATIJA"
        print("[1] bepulda Pro STT chaqirilmadi OK")

        calls = Calls()
        restore = _patch(calls, pro_result="pro.mp3")
        try:
            out = await ai.text_to_speech_smart("salom", "x.mp3", is_pro=False)
        finally:
            restore()
        assert calls.pro == 0, (
            "KRITIK: bepul foydalanuvchi uchun pullik OpenAI TTS chaqirildi")
        assert calls.free == 1 and out == "bepul.mp3"
        print("[2] bepulda Pro TTS chaqirilmadi OK")

        # ── 2) PRO muvaffaqiyatli: bepul yo'l ishlamaydi ────────────
        calls = Calls()
        restore = _patch(calls, pro_result="PRO NATIJA")
        try:
            text = await ai.speech_to_text_smart(path, is_pro=True)
        finally:
            restore()
        assert text == "PRO NATIJA"
        assert calls.pro == 1 and calls.free == 0, "ikki marta ishlamasligi kerak"
        assert os.path.exists(path), (
            "KRITIK: Pro yo'li faylni o'chirib yubordi — handle_voice'ning "
            "finally bloki va zaxira yo'li buziladi")
        print("[3] Pro STT ishladi, fayl saqlanib qoldi OK")

        # ── 3) PRO xato beradi -> bepul yo'lga tushadi ──────────────
        calls = Calls()
        restore = _patch(calls, pro_error=RuntimeError("API tushdi"))
        try:
            text = await ai.speech_to_text_smart(path, is_pro=True)
        finally:
            restore()
        assert text == "BEPUL NATIJA", "xato bo'lganda zaxira yo'lga tushishi kerak"
        assert calls.pro == 1 and calls.free == 1
        print("[4] Pro STT xatosi -> bepul zaxira OK")

        calls = Calls()
        restore = _patch(calls, pro_error=RuntimeError("API tushdi"))
        try:
            out = await ai.text_to_speech_smart("Hello, how are you today?", "x.mp3",
                                                is_pro=True)
        finally:
            restore()
        assert out == "bepul.mp3" and calls.pro == 1 and calls.free == 1
        print("[5] Pro TTS xatosi -> edge-tts zaxira OK")

        # ⛔️ JONLI SHIKOYAT (2026-11-06): Pro'ning o'zbekcha ovozi (gpt-4o-mini-tts)
        # ingliz aksentida, «tushunib bo'lmaydi». O'zbekcha — doim bepul yo'l
        # (Gemini → edge-tts Madina), OpenAI TTS umuman chaqirilmaydi.
        for matn in ("salom", "Assalomu alaykum, bugun havo yaxshi", "Ассалому алайкум, қалайсиз"):
            calls = Calls()
            restore = _patch(calls, pro_result="pro.mp3")
            try:
                out = await ai.text_to_speech_smart(matn, "x.mp3", is_pro=True)
            finally:
                restore()
            assert calls.pro == 0 and out == "bepul.mp3", (matn, calls.pro)
        print("[5b] Pro o'zbekcha ovoz — OpenAI emas, Gemini/Madina OK")

        # ── 4) PRO bo'sh natija qaytaradi -> bu ham xato ────────────
        calls = Calls()
        restore = _patch(calls, pro_result="")
        try:
            text = await ai.speech_to_text_smart(path, is_pro=True)
        finally:
            restore()
        assert text == "BEPUL NATIJA", (
            "bo'sh transkripsiya javob emas — zaxira yo'lga tushishi kerak")
        print("[6] Pro bo'sh natija -> zaxira OK")

        calls = Calls()
        restore = _patch(calls, pro_result=None)
        try:
            out = await ai.text_to_speech_smart("Hello, how are you today?", "x.mp3",
                                                is_pro=True)
        finally:
            restore()
        assert out == "bepul.mp3" and calls.pro == 1
        print("[7] Pro TTS None -> zaxira OK")

    finally:
        if os.path.exists(path):
            os.remove(path)

    # ── 5) Ovoz jadvali barcha tillarni qoplaydi ────────────────────
    assert "uz" not in ai._TTS_PRO_VOICES, "o'zbekcha OpenAI ovoziga qaytmasin"
    for lang in ("ru", "en"):
        assert lang in ai._TTS_PRO_VOICES, f"{lang} uchun Pro ovozi yo'q"
        voice, instructions = ai._TTS_PRO_VOICES[lang]
        assert voice and instructions, f"{lang}: ovoz yoki ko'rsatma bo'sh"
    # detect_speech_lang faqat shu uchtasini qaytaradi (tests/test_tts_lang.py),
    # lekin noma'lum qiymat kelsa ham yiqilmasligi kerak.
    assert ai._TTS_PRO_VOICES.get("xx", ai._TTS_PRO_VOICES["en"])[0] == "cedar"
    print("[8] ru/en uchun ovoz va ohang belgilangan OK")

    # ── 6) Uzun matn chegarasi ──────────────────────────────────────
    assert ai._TTS_PRO_MAX_CHARS <= 4096, "model chegarasidan oshmasligi kerak"
    print("[9] TTS matn chegarasi xavfsiz OK")

    # ── 7) HAVOLA OVOZDA O'QILMAYDI ─────────────────────────────────
    # JONLI SHIKOYAT (2026-09-14): ovozli javob oxirida bot manbalarni
    # o'qib berardi. `_MD_MARKERS_RE` faqat `*_#>` belgilarini oladi,
    # qavslarni EMAS — natijada butun URL harfma-harf ovozga chiqardi.
    #
    # ⚠️ Tuzatish `clean_text_for_speech()` ichida, ya'ni IKKALA tarif
    # ham undan o'tadi. Shuning uchun quyidagi tekshiruvlar bepul va Pro
    # yo'llarining ikkalasini birdan qo'riqlaydi.
    javob = (
        "Toshkentda bugun 32 daraja.\n"
        "Ertaga yomg'ir kutilmoqda[^1].\n\n"
        "**Manbalar:**\n"
        "- [meteo.uz](https://meteo.uz/uz/prognoz)\n"
        "- [kun.uz](https://kun.uz/news/2026/09/14/ob-havo)\n"
    )
    ovoz = ai.clean_text_for_speech(javob)
    assert "http" not in ovoz, f"URL ovozga tushdi: {ovoz}"
    assert "meteo" not in ovoz and "kun.uz" not in ovoz, ovoz
    assert "Manbalar" not in ovoz, ovoz
    assert "[^1]" not in ovoz, ovoz
    assert "32 daraja" in ovoz, "javob matni yo'qolmasligi kerak"
    print("[10] manbalar bloki va izoh belgisi ovozga tushmaydi OK")

    # BITTA manba ham yetarli: ekranda u ro'yxat bo'lib qoladi
    # (_SOURCES_MIN=2), ovozda esa baribir o'qilib ketardi.
    bitta = "Javob shu.\n\nManba:\n- [uz.wikipedia.org](https://uz.wikipedia.org/wiki/X)\n"
    assert "http" not in ai.clean_text_for_speech(bitta), ai.clean_text_for_speech(bitta)
    print("[11] bitta manba ham ovozga tushmaydi OK")

    # Matn ICHIDAGI havola: nom qoladi, URL ketadi — ma'no saqlanadi.
    ichki = "Batafsil [shu yerda](https://example.com/a/b) yozilgan."
    ovoz2 = ai.clean_text_for_speech(ichki)
    assert "shu yerda" in ovoz2 and "http" not in ovoz2, ovoz2
    print("[12] matn ichidagi havola nomga qisqaradi OK")

    # Yalang'och havola ham o'qilmaydi.
    assert "http" not in ai.clean_text_for_speech("Manzil: https://kun.uz/x bor.")
    print("[13] yalang'och havola olib tashlanadi OK")

    # ⚠️ EKRANDA HECH NARSA O'ZGARMAYDI — manbalar o'z joyida qolishi
    # kerak. Ovoz uchun qilingan tozalash matnli javobga tegmasin.
    ekran = ai.build_rich_markdown(javob)
    assert "meteo.uz" in ekran and "<blockquote" in ekran, ekran
    print("[14] ekranda manbalar joyida qoldi OK")

    # Manbasiz javob umuman o'zgarmaydi.
    oddiy = "Salom, qalaysiz?"
    assert ai.clean_text_for_speech(oddiy) == oddiy
    print("[15] manbasiz javob tegilmaydi OK")

    # ⚠️ ICHKI BELGILAR ham o'qilmaydi. Ekranda ular rasm, xarita va tugmaga
    # aylanadi; ovozga xom holida ketardi: «kvadrat qavs xarita qirq bir nuqta
    # uch bir bir…». Joylashuv yuborib «eng yaqin dorixona» deb OVOZ bilan
    # so'ralgan har javobda shunday edi. Iqtibos esa matn bo'lib qoladi.
    belgili = ("Eng yaqin dorixona — Oxymed, 240 m.\n\n[xarita:41.31110,69.27970,16]\n\n"
               "[tugma: Yo'nalish | https://maps.google.com/?q=41.3,69.2]\n"
               "Mana rasmi [rasm:1].\n[iqtibos: Sog'liq — boylik | Maqol]\n[rasmlar]")
    ovoz3 = ai.clean_text_for_speech(belgili)
    for xom in ("[", "]", "xarita", "41.3", "tugma", "rasm:", "rasmlar", "Yo'nalish", "|"):
        assert xom not in ovoz3, f"ichki belgi ovozga tushdi ({xom!r}): {ovoz3}"
    assert "Oxymed, 240 m" in ovoz3 and "Sog'liq — boylik" in ovoz3, ovoz3
    print("[18] rasm/xarita/tugma belgilari ovozga tushmaydi, iqtibos matni qoladi OK")

    # ⚠️ Jonli: uzun javob sintezi 20-140 s edi (Gemini uzun matnda ~60 s
    # ishlab yiqilardi). Ovoz ~1 daqiqa, gap chegarasida, «qolgani matnda» bilan.
    gaplar = " ".join(f"Bu {i}-gap, unda bir oz tushuntirish bor." for i in range(80))
    qisqa = ai.clean_text_for_speech(gaplar)
    assert len(qisqa) <= ai.OVOZ_MAX_BELGI + 40, len(qisqa)
    assert qisqa.endswith("Qolgani — matnli javobda."), qisqa[-60:]
    tana = qisqa.rsplit("\n", 1)[0]
    assert tana.endswith("bor.") and tana in gaplar, tana[-60:]
    print("[16] uzun javob ovozi ~1 daqiqa, to'liq gapda kesiladi OK")

    rus = " ".join("Это предложение для проверки длины ответа." for _ in range(40))
    assert ai.clean_text_for_speech(rus).endswith("Остальное — в текстовом ответе.")
    yaxlit = "so'z " * 400                      # nuqtasiz uzun matn — so'z bo'linmaydi
    q = ai.clean_text_for_speech(yaxlit).rsplit("\n", 1)[0]
    assert q.endswith("so'z.") and len(q) <= ai.OVOZ_MAX_BELGI + 1, q[-30:]
    print("[17] rus tilida o'z jumlasi; nuqtasiz matnda so'z bo'linmaydi OK")

    print("\nvoice_fallback: barcha tekshiruvlar o'tdi (18/18).")


if __name__ == "__main__":
    asyncio.run(main())
