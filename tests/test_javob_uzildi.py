"""Model javobi `response.incomplete` bilan tugasa nima bo'ladi?
Ishga tushirish: PYTHONIOENCODING=utf-8 python tests/test_javob_uzildi.py

OpenAI SDK'da `get_final_response()` faqat `response.completed` hodisasidan
keyin javob qaytaradi; oqim `response.incomplete` bilan tugasa (chiqish limiti
16 000 token — fikrlash tokenlari bilan birga — yoki kontent filtri) u
`RuntimeError("Didn't receive a response.completed event")` otadi.

  ⛔️ Uzun javob: odam butun matnni ekranda ko'rib turadi, oxirida u «❌ Xatolik
     yuz berdi» ga almashadi; «Qayta so'rash» ham xuddi shu limitga uriladi.
  ⛔️ Asbob chaqiruvi yarmida uzilsa — keyingi raund chala chaqiruv bilan ketadi.

Model, baza, Telegram — SOXTA.
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services import ai  # noqa: E402


def check(n, nom, shart):
    assert shart, f"[{n}] {nom} — YIQILDI"
    print(f"[{n}] {nom} OK")


class _Hodisa:
    def __init__(self, type_, **kw):
        self.type = type_
        self.__dict__.update(kw)


class _Javob:
    def __init__(self, status):
        self.status = status
        self.incomplete_details = {"reason": "max_output_tokens"}
        self.usage = None
        self.output = []


class _Oqim:
    """SDK xulqi: `completed` kelmagan bo'lsa get_final_response() yiqiladi."""
    def __init__(self, hodisalar):
        self._h = hodisalar

    def __aiter__(self):
        async def gen():
            for e in self._h:
                yield e
        return gen()

    async def get_final_response(self):
        for e in self._h:
            if e.type == "response.completed":
                return e.response
        raise RuntimeError("Didn't receive a `response.completed` event.")


async def _yur(raundlar):
    holat = {"i": 0}

    async def ochuvchi(stack, modellar, **kw):
        i = holat["i"]
        holat["i"] += 1
        return _Oqim(raundlar[i]), "soxta"

    async def bosh(*a, **k):
        return []

    asl = ai._open_response_stream, ai.safe_get_chat_history
    ai._open_response_stream, ai.safe_get_chat_history = ochuvchi, bosh
    bolaklar, xato = [], None
    try:
        async for b in ai.get_openai_reply(1, "uzun maqola yoz", output_files=[]):
            bolaklar.append(b)
    except Exception as e:
        xato = e
    finally:
        ai._open_response_stream, ai.safe_get_chat_history = asl
    return bolaklar, xato, holat["i"]


MATN = _Hodisa("response.output_text.delta", delta="Uzun javobning boshi va davomi.")
UZILDI = _Hodisa("response.incomplete", response=_Javob("incomplete"))
TUGADI = _Hodisa("response.completed", response=_Javob("completed"))

# 1) Matn oqib bo'lgach limitga yetdi — javob YETKAZILADI, xato emas
bolaklar, xato, _ = asyncio.run(_yur([[MATN, UZILDI]]))
check(1, "limitga yetgan uzun javob xatoga aylanmaydi — matn odamda qoladi",
      xato is None and "Uzun javobning boshi" in "".join(bolaklar))

# 2) Oddiy tugash avvalgidek
bolaklar, xato, _ = asyncio.run(_yur([[MATN, TUGADI]]))
check(2, "oddiy tugagan javob avvalgidek", xato is None and "".join(bolaklar).startswith("Uzun"))

# 3) Asbob chaqiruvi YARMIDA uzildi (added bor, done yo'q), matn ham yo'q:
#    jimlik emas — xato (odam «Qayta so'rash»ni oladi), keyingi raund ochilmaydi
chala = type("I", (), {"type": "function_call", "name": "start_file_task",
                       "arguments": "", "call_id": "c1"})()
bolaklar, xato, raund = asyncio.run(_yur([
    [_Hodisa("response.output_item.added", item=chala), UZILDI], [MATN, TUGADI]]))
check(3, "chala asbob chaqiruvi bilan keyingi raund ochilmaydi, odam jim qolmaydi",
      raund == 1 and xato is not None and "uzildi" in str(xato))

# 4) UMUMIY raund byudjeti tugayotganini fayl asbobi BILADI. Ilgari «so'nggi
#    urinish» ogohlantirishi faqat fayl byudjetidan hisoblanardi: /research'da
#    (5 qidiruv + eshik) ikkinchi sandbox raundi aslida oxirgisi edi, lekin
#    modelga «kodni tuzatib qayta chaqiring» deyilar, keyingi raundda esa asbob
#    yo'q — model yo'q PDF haqida yozib, kunlik tadqiqot sanog'i kuyardi.
qolgan = []


async def _soxta_fayl(code, **kw):
    qolgan.append(kw["rounds_left"])
    return "XATO — kod bajarilmadi"


def _chaqiruv(nom):
    it = type("I", (), {"type": "function_call", "name": nom,
                        "arguments": '{"code": "x"}', "call_id": "c"})()
    return [_Hodisa("response.output_item.added", item=it),
            _Hodisa("response.output_item.done", item=it), TUGADI]


async def _soxta_qidiruv(**kw):
    return "SOXTA QIDIRUV NATIJASI"


async def _tadqiqot():
    """5 qidiruv + eshik + 2 sandbox = 8 raund (umumiy chegara)."""
    raundlar = ([_chaqiruv("internet_search")] * 5 + [_chaqiruv("start_file_task")]
                + [_chaqiruv("run_python_sandbox")] * 2 + [[MATN, TUGADI]])
    holat = {"i": 0}

    async def ochuvchi(stack, modellar, **kw):
        holat["i"] += 1
        return _Oqim(raundlar[holat["i"] - 1]), "soxta"

    async def bosh(*a, **k):
        return []

    asl = (ai._run_file_task, ai.multi_source_deep_search, ai._open_response_stream,
           ai.safe_get_chat_history)
    (ai._run_file_task, ai.multi_source_deep_search, ai._open_response_stream,
     ai.safe_get_chat_history) = _soxta_fayl, _soxta_qidiruv, ochuvchi, bosh
    try:
        async for _ in ai.get_openai_reply(1, "chuqur tadqiqot", output_files=[],
                                           research=True):
            pass
    finally:
        (ai._run_file_task, ai.multi_source_deep_search, ai._open_response_stream,
         ai.safe_get_chat_history) = asl


asyncio.run(_tadqiqot())
check(4, f"umumiy byudjetning oxirgi raundida fayl asbobiga «so'nggi urinish» aytiladi {qolgan}",
      qolgan == [2, 1])

print("\nHammasi o'tdi: 4/4")
