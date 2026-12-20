"""services/claude_yoli.py — Responses shakli ↔ Claude Messages tarjimoni.

Tarmoqsiz: Claude mijozi soxta. Eng o'tkir tekshiruv [2]: bot bir raunddagi
chaqiruvlarni juft-juft yozadi (chaqiruv, natija, chaqiruv, natija), Claude esa
bitta assistant + bitta user xabarini kutadi.
"""
import asyncio
import json
import os
import sys
from types import SimpleNamespace as NS

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import anthropic  # noqa: E402

from services import claude_yoli as cy  # noqa: E402

# [1] developer → system, tarix bot salomi bilan boshlansa user o'rinbosar
tizim, m = cy.xabarlar([
    {"role": "assistant", "content": "Salom!"},
    {"role": "developer", "content": "XOTIRA: ismi Aziz"},
    {"role": "user", "content": "qalaysan"},
])
assert tizim == ["XOTIRA: ismi Aziz"], tizim
assert [x["role"] for x in m] == ["user", "assistant", "user"], m
print("[1] developer → system, birinchi xabar user OK")

# [2] juft-juft chaqiruvlar bitta raundga yig'iladi, keyingi developer system'ga
tizim, m = cy.xabarlar([
    {"role": "user", "content": "ob-havo va kurs"},
    {"type": "function_call", "call_id": "t1", "name": "ob_havo", "arguments": '{"shahar": "Toshkent"}'},
    {"type": "function_call_output", "call_id": "t1", "output": "+5"},
    {"type": "function_call", "call_id": "t2", "name": "valyuta", "arguments": "{}"},
    {"type": "function_call_output", "call_id": "t2", "output": "12 800"},
    {"role": "developer", "content": "SINTEZ"},
])
assert [x["role"] for x in m] == ["user", "assistant", "user"], m
assert [b["id"] for b in m[1]["content"]] == ["t1", "t2"]
assert m[1]["content"][0]["input"] == {"shahar": "Toshkent"}
assert [b["tool_use_id"] for b in m[2]["content"]] == ["t1", "t2"]
assert tizim == ["SINTEZ"]
print("[2] parallel chaqiruvlar bitta raund OK")

# [3] rasm: data URL → base64, http → url; bo'sh matn tashlanadi
_, m = cy.xabarlar([{"role": "user", "content": [
    {"type": "input_text", "text": "bu nima"},
    {"type": "input_image", "image_url": "data:image/png;base64,QUJD", "detail": "auto"},
    {"type": "input_image", "image_url": "https://x.uz/a.jpg"},
    {"type": "input_text", "text": "  "},
]}])
b = m[0]["content"]
assert len(b) == 3 and b[1]["source"] == {"type": "base64", "media_type": "image/png", "data": "QUJD"}
assert b[2]["source"] == {"type": "url", "url": "https://x.uz/a.jpg"}
print("[3] rasm bloklari OK")

# [4] so'rov: model doim Claude, fikrlash o'chiq, effort ≤ high, sxema va asboblar
NAVBAT = {"type": "json_schema", "name": "n", "strict": True,
          "schema": {"type": "object", "properties": {"javob": {"type": "string"}}}}
p = cy.sorov(dict(model="gpt-5.6-luna", input="ok", instructions="ROL", store=False,
                  prompt_cache_key="free", reasoning={"effort": "none", "context": "x"},
                  text={"format": NAVBAT}, timeout=30,
                  tools=[{"type": "function", "name": "f", "description": "d",
                          "parameters": {"type": "object", "properties": {}}}]))
assert p["model"] == cy.CLAUDE_MODEL and "store" not in p and "prompt_cache_key" not in p
assert p["thinking"] == {"type": "disabled"} and p["output_config"]["effort"] == "low"
assert p["output_config"]["format"] == {"type": "json_schema", "schema": NAVBAT["schema"]}
assert p["system"][0] == {"type": "text", "text": "ROL", "cache_control": {"type": "ephemeral"}}
assert p["tools"][0]["input_schema"] == {"type": "object", "properties": {}} and p["timeout"] == 30
assert cy.sorov({"input": "x", "reasoning": {"effort": "xhigh"}})["output_config"]["effort"] == "high"
assert "tools" not in cy.sorov({"input": "x", "tools": []})
print("[4] so'rov parametrlari OK")


def xabar(content, stop="end_turn"):
    return NS(content=content, stop_reason=stop, model=cy.CLAUDE_MODEL,
              usage=NS(input_tokens=100, output_tokens=7, cache_read_input_tokens=900,
                       cache_creation_input_tokens=0))


# [5] javob: OpenAI shaklidagi token hisobi, max_tokens → incomplete
r = cy.javob(xabar([NS(type="text", text="Salom"),
                    NS(type="tool_use", id="t9", name="f", input={"a": "ö"})], "max_tokens"))
assert r.output_text == "Salom" and r.status == "incomplete"
assert r.usage.input_tokens == 1000 and r.usage.input_tokens_details.cached_tokens == 900
assert json.loads(r.output[0].arguments) == {"a": "ö"} and r.output[0].call_id == "t9"
print("[5] javob maydonlari OK")


# [6] oqim: bot o'qiydigan hodisalar tartibi
class SoxtaOqim:
    def __init__(self, hodisalar, yakun):
        self.h, self.y = hodisalar, yakun

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def _gen(self):
        for e in self.h:
            yield e

    def __aiter__(self):
        return self._gen()

    async def get_final_message(self):
        return self.y


yakun = xabar([NS(type="text", text="Qidiraman"),
               NS(type="tool_use", id="t1", name="internet_search", input={"q": "x"})])
soxta = NS(messages=NS(stream=lambda **p: SoxtaOqim([
    NS(type="text", text="Qidir"), NS(type="text", text="aman"),
    NS(type="content_block_start", content_block=NS(type="tool_use", name="internet_search")),
], yakun)))


async def oqim():
    turlar, matn = [], ""
    async with cy._Javoblar(soxta).stream(model="x", input="savol") as s:
        async for e in s:
            turlar.append(e.type)
            if e.type == "response.output_text.delta":
                matn += e.delta
            if e.type == "response.output_item.done":
                assert e.item.name == "internet_search" and e.item.call_id == "t1"
        assert (await s.get_final_response()).status == "completed"
    return turlar, matn

turlar, matn = asyncio.run(oqim())
assert matn == "Qidiraman"
assert turlar == ["response.output_text.delta", "response.output_text.delta",
                  "response.output_item.added", "response.output_item.done",
                  "response.completed"], turlar
print("[6] oqim hodisalari OK")

# [7] qobiq: rasm/ovoz asl OpenAI mijozida qoladi
q = cy.ClaudeQobiq(NS(images="OPENAI_IMAGES", audio="OPENAI_AUDIO"), "sk-ant-test")
assert q.images == "OPENAI_IMAGES" and q.audio == "OPENAI_AUDIO"
assert isinstance(q.responses, cy._Javoblar)
print("[7] rasm va ovoz OpenAI'da OK")

# [8] avtomatik ta'til Claude xatolarini taniydi
from services import avto_tatil as at  # noqa: E402

import httpx2  # noqa: E402

sorov_ = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")


def xato(cls, kod, matn):
    return cls(matn, response=httpx2.Response(kod, request=sorov_), body=None)


assert at.jiddiy_xato(xato(anthropic.BadRequestError, 400,
                           "Your credit balance is too low to access the Anthropic API")) == "claude_kredit"
assert at.jiddiy_xato(xato(anthropic.AuthenticationError, 401, "invalid x-api-key")) == "claude_kalit"
assert at.jiddiy_xato(xato(anthropic.BadRequestError, 400, "messages: bad")) is None
assert at.jiddiy_xato(xato(anthropic.RateLimitError, 429, "rate")) is None
assert set(at.SABABLAR) == set(at.YECHIM)
print("[8] avto_tatil Claude xatolari OK")

print("\nHammasi o'tdi: 8/8")
