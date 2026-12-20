"""OpenAI Responses API'ning bot ishlatadigan qismi — Claude ustida.

NEGA TARJIMON, 15 TA CHAQIRUVNI QAYTA YOZISH EMAS: bot modelga 15 joydan
murojaat qiladi va hammasi Responses shaklida (input elementlari,
`function_call`, `output_text`, oqim hodisalari). Shu fayl o'sha shaklni
Messages API'ga o'giradi va javobni bot kutgan ko'rinishda qaytaradi — qolgan
kod bir baytga o'zgarmaydi, OpenAI'ga qaytish esa bitta Railway sozlamasi
(`AI_PROVAYDER=openai`, `core/config.py`). Rasm (`images`) va ovoz (`audio`)
asl OpenAI mijoziga o'tadi: Claude ularni qila olmaydi.

⚠️ FIKRLASH O'CHIQ (`thinking: disabled`). Yoqiq bo'lsa Claude fikrlash
bloklarini asbob natijasi bilan BIRGA qaytarishni talab qiladi va undan oldingi
hamma narsa (`system`, `tools`) o'zgarmasligi shart — bizning asbob halqamiz esa
raundlar orasida asboblar ro'yxatini ham (fayl eshigi ochiladi, byudjet
asbobni oladi), developer xabarini ham (`_SYNTHESIS_SYSTEM`) o'zgartiradi.
O'chiq fikrlash shuni butunlay olib tashlaydi va javob tezroq. Effort
`high` dan oshmaydi: o'chiq fikrlash `xhigh`/`max` bilan 400 qaytaradi.
"""
import json
import logging
import os
from types import SimpleNamespace as NS

import anthropic

logger = logging.getLogger(__name__)

CLAUDE_MODEL = os.getenv("CLAUDE_MODEL") or "claude-haiku-5-5"

# OpenAI darajasi → Claude. «none»/«minimal» Claude'da yo'q — eng pasti `low`.
_EFFORT = {"none": "low", "minimal": "low", "low": "low",
           "medium": "medium", "high": "high", "xhigh": "high"}


def _matn(content) -> str:
    if isinstance(content, str):
        return content
    return "".join(q.get("text", "") for q in content or []
                   if isinstance(q, dict) and "text" in q)


def _qism(q: dict) -> dict | None:
    t = q.get("type")
    if t in ("input_text", "output_text", "text"):
        return {"type": "text", "text": q["text"]} if q.get("text", "").strip() else None
    if t == "input_image":
        url = q.get("image_url") or ""
        if url.startswith("data:"):
            bosh, _, data = url.partition(",")
            turi = bosh[5:].split(";")[0] or "image/jpeg"
            return {"type": "image", "source": {"type": "base64", "media_type": turi, "data": data}}
        return {"type": "image", "source": {"type": "url", "url": url}}
    return None


def xabarlar(kirish) -> tuple[list[str], list[dict]]:
    """Responses `input` → (developer matnlari, Claude `messages`).

    Developer/system xabarlari `system` ga ko'chadi: Claude'da o'rta-suhbat
    system xabarining joy qoidalari bor (faqat user'dan keyin, ortidan
    assistant yoki oxir), bizning tarixda esa ular istalgan joyda turadi.
    Fikrlash o'chiq bo'lgani uchun `system` ning raundlar orasida o'sishi
    xavfsiz (modul izohi)."""
    if isinstance(kirish, str):
        kirish = [{"role": "user", "content": kirish}]
    tizim, msgs = [], []

    def qosh(rol, bloklar):
        if msgs and msgs[-1]["role"] == rol:
            msgs[-1]["content"].extend(bloklar)
        else:
            msgs.append({"role": rol, "content": list(bloklar)})

    # Bot bir raunddagi chaqiruvlarni juft-juft yozadi (chaqiruv, natija,
    # chaqiruv, natija). Claude'da bir raund = BITTA assistant xabari (hamma
    # chaqiruvlar) + BITTA user xabari (hamma natijalar) — ketma-ket to'plab qo'yamiz.
    chaqiruv, natija = [], []

    def raundni_yop():
        if chaqiruv:
            qosh("assistant", chaqiruv)
            qosh("user", natija or [{"type": "text", "text": "…"}])
        chaqiruv.clear()
        natija.clear()

    for el in kirish or []:
        tur, rol = el.get("type"), el.get("role")
        if tur == "function_call":
            try:
                args = json.loads(el.get("arguments") or "{}")
            except ValueError:
                args = {}
            chaqiruv.append({"type": "tool_use", "id": el["call_id"],
                             "name": el["name"], "input": args})
            continue
        if tur == "function_call_output":
            natija.append({"type": "tool_result", "tool_use_id": el["call_id"],
                           "content": str(el.get("output") or "(bo'sh)")})
            continue
        if rol in ("developer", "system"):
            # Raund ichida (natijadan keyin) kelgan developer — system'ga, raund uzilmaydi.
            if m := _matn(el.get("content")).strip():
                tizim.append(m)
            continue
        raundni_yop()
        if rol in ("user", "assistant"):
            c = el.get("content")
            bloklar = ([{"type": "text", "text": c}] if c.strip() else []) if isinstance(c, str) \
                else [b for b in map(_qism, c or []) if b]
            if bloklar:
                qosh(rol, bloklar)
    raundni_yop()
    # Claude: birinchi xabar user bo'lishi shart (tarix bot salomi bilan boshlanishi mumkin).
    if not msgs or msgs[0]["role"] != "user":
        msgs.insert(0, {"role": "user", "content": [{"type": "text", "text": "…"}]})
    return tizim, msgs


def asboblar(tools) -> list[dict]:
    return [{"name": t["name"], "description": t.get("description", ""),
             "input_schema": t.get("parameters") or {"type": "object", "properties": {}}}
            for t in tools or [] if t.get("type") == "function"]


def sorov(kw: dict) -> dict:
    """Responses kwargs → Messages kwargs. Bilmagan kalitlar (`store`,
    `prompt_cache_key`, `model` ...) tashlanadi: model doim `CLAUDE_MODEL`."""
    tizim, msgs = xabarlar(kw.get("input"))
    system = []
    if kw.get("instructions"):
        # Kesh nuqtasi asosiy promptda: u hamma uchun bir xil (`CHAT.md` «Prompt»).
        system.append({"type": "text", "text": kw["instructions"],
                       "cache_control": {"type": "ephemeral"}})
    system += [{"type": "text", "text": t} for t in tizim]
    effort = _EFFORT.get((kw.get("reasoning") or {}).get("effort"), "medium")
    p = {"model": CLAUDE_MODEL, "messages": msgs,
         "max_tokens": kw.get("max_output_tokens") or 16000,
         "thinking": {"type": "disabled"},
         "output_config": {"effort": effort},
         # Asbob halqasining keyingi raundi oldingisining prefiksini qayta o'qiydi.
         "cache_control": {"type": "ephemeral"}}
    if system:
        p["system"] = system
    fmt = (kw.get("text") or {}).get("format") or {}
    if fmt.get("type") == "json_schema":
        p["output_config"]["format"] = {"type": "json_schema", "schema": fmt["schema"]}
    if tools := asboblar(kw.get("tools")):
        p["tools"] = tools
        p["tool_choice"] = {"type": "auto"}
    if "timeout" in kw:
        p["timeout"] = kw["timeout"]
    return p


def javob(m) -> NS:
    """Claude `Message` → bot o'qiydigan Responses maydonlari."""
    u = m.usage
    keshdan = getattr(u, "cache_read_input_tokens", 0) or 0
    yozildi = getattr(u, "cache_creation_input_tokens", 0) or 0
    holat = "incomplete" if m.stop_reason == "max_tokens" else "completed"
    if m.stop_reason == "refusal":
        logger.warning(f"[CLAUDE] rad etdi: {getattr(m, 'stop_details', None)}")
    return NS(
        output_text="".join(b.text for b in m.content if b.type == "text"),
        output=[NS(type="function_call", name=b.name, call_id=b.id,
                   arguments=json.dumps(b.input, ensure_ascii=False))
                for b in m.content if b.type == "tool_use"],
        status=holat,
        incomplete_details=NS(reason="max_output_tokens") if holat == "incomplete" else None,
        # OpenAI `input_tokens` keshlanganini ham o'z ichiga oladi — shu shaklda.
        usage=NS(input_tokens=(u.input_tokens or 0) + keshdan + yozildi,
                 output_tokens=u.output_tokens or 0,
                 input_tokens_details=NS(cached_tokens=keshdan)),
        model=m.model,
    )


class _Oqim:
    """`responses.stream()` o'rnida: bot o'qiydigan to'rt hodisa turi."""

    def __init__(self, mijoz, p):
        self._boshqaruv = mijoz.messages.stream(**p)
        self._yakun = None

    async def __aenter__(self):
        self._s = await self._boshqaruv.__aenter__()
        return self

    async def __aexit__(self, *a):
        return await self._boshqaruv.__aexit__(*a)

    async def __aiter__(self):
        async for e in self._s:
            if e.type == "text":
                yield NS(type="response.output_text.delta", delta=e.text)
            elif e.type == "content_block_start" and e.content_block.type == "tool_use":
                # Faqat «band» animatsiyasi uchun signal (`get_openai_reply`).
                yield NS(type="response.output_item.added",
                         item=NS(type="function_call", name=e.content_block.name))
        self._yakun = javob(await self._s.get_final_message())
        for el in self._yakun.output:
            yield NS(type="response.output_item.done", item=el)
        yield NS(type="response." + self._yakun.status, response=self._yakun)

    async def get_final_response(self):
        if self._yakun is None:
            self._yakun = javob(await self._s.get_final_message())
        return self._yakun


class _Javoblar:
    def __init__(self, mijoz):
        self._c = mijoz

    async def create(self, **kw):
        return javob(await self._c.messages.create(**sorov(kw)))

    def stream(self, **kw):
        return _Oqim(self._c, sorov(kw))


class ClaudeQobiq:
    """`openai_client` o'rnida: `.responses` — Claude, qolgani — asl OpenAI."""

    def __init__(self, openai_mijoz, kalit: str):
        self._o = openai_mijoz
        self.responses = _Javoblar(anthropic.AsyncAnthropic(api_key=kalit))

    def __getattr__(self, nom):
        return getattr(self._o, nom)
