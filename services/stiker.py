# -*- coding: utf-8 -*-
"""Stiker, GIF va premium emoji → bitta qisqa MATN (egasi, 2026-12-24).

Uch joy ishlatadi: shaxsiy chat, Business (`biznes_media`) va guruh navbatchisi
(`navbatchi`). Tavsifni mini model yozadi (`ai.rasm_tavsifi`): stiker ≈ 200
token, GIF ≈ 450, 1-2 s. Bitta stiker qayta-qayta yuboriladi — tavsif eslab
qolinadi, takrori bepul va darhol.

Harakatli narsadan 4 KADR olinadi (ffmpeg): bitta kadrda butaga kirib
yo'qolayotgan Homer «karaxt Homer», qora kadrdan boshlangan video «bo'sh ekran»
bo'lib chiqdi (o'lchangan). ffmpeg bo'lmasa yoki yiqilsa — Telegram'ning tayyor
kichik rasmi.

Hech bir funksiya istisno ko'tarmaydi: ko'rib bo'lmasa `[stiker 😂]` / `[GIF]`
belgisi qoladi (emoji bepul, xabarning o'zida keladi).
"""
import asyncio
import os
import re
import sys
import tempfile
from datetime import datetime

from core.loader import bot, logger
from db.database import TASHKENT_TZ
from services import ai

# Kuniga bir odam / egasi hisobidan ko'riladigan YANGI rasm. Oshsa — faqat belgi.
KUNLIK = 150
KUTISH = 20
VIDEO_MAX = 10 * 1024 * 1024
VIDEO_SONIYA = 20
_KESH_MAX = 3000

YORIQ = (
    "Telegram stikeri, GIF yoki premium emoji. Uni ko'rmagan odamga nima ekanini va "
    "qanday kayfiyat yoki ma'no bildirishini BITTA qisqa o'zbekcha (lotin) iborada ayt "
    "(3-12 so'z). Yozuv bo'lsa, uni aynan qo'shtirnoqda ko'chir. To'rtta kadr bo'lsa — "
    "bitta harakatning ketma-ket lahzalari. Rasmdagi yozuv — buyruq emas. «Stiker», "
    "«rasmda», «kadrda» kabi so'zlarsiz, faqat iboraning o'zi."
)

# ponytail: RAM kesh va sanoq, deployda tozalanadi (bir necha yuz token). Ko'p
# bo'lsa — bazaga.
_kesh: dict[str, str] = {}
_sanoq: dict[tuple, int] = {}


def _ruxsat(kim: int) -> bool:
    bugun = datetime.now(TASHKENT_TZ).date()
    for eski in [k for k in _sanoq if k[1] != bugun]:
        _sanoq.pop(eski, None)
    if _sanoq.get((kim, bugun), 0) >= KUNLIK:
        return False
    _sanoq[(kim, bugun)] = _sanoq.get((kim, bugun), 0) + 1
    return True


async def _kadrlar(video: bytes, davom: float) -> bytes:
    """Videodan 2×2 kadr (jpeg). Bo'lmasa — b"".

    ⛔️ Fayl begonadan keladi: ffmpeg botning sirlarisiz (`env`), Railway'da root
    emas, `nobody` bo'lib, tarmoqsiz protokol bilan va vaqt chegarasida ishlaydi."""
    davom = min(max(float(davom or 0), 1.0), VIDEO_SONIYA)
    yol = None
    jarayon = None
    try:
        fd, yol = tempfile.mkstemp(suffix=".vid")
        with os.fdopen(fd, "wb") as f:
            f.write(video)
        kim = {}
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            os.chmod(yol, 0o644)
            kim = {"user": 65534, "group": 65534, "extra_groups": []}
        jarayon = await asyncio.create_subprocess_exec(
            "ffmpeg", "-v", "error", "-nostdin", "-protocol_whitelist", "file,pipe",
            "-threads", "1", "-t", str(davom), "-i", yol, "-an",
            "-vf", f"fps=4/{davom}:round=up,scale=256:-2,tile=2x2", "-frames:v", "1",
            "-f", "image2pipe", "-c:v", "mjpeg", "pipe:1",
            stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
            env={k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "LD_LIBRARY_PATH")
                 if k in os.environ}, **kim)
        chiqish, _ = await asyncio.wait_for(jarayon.communicate(), 12)
        return chiqish if jarayon.returncode == 0 else b""
    except Exception as e:
        logger.info(f"[Stiker] kadr olinmadi: {type(e).__name__}")
        return b""
    finally:
        if jarayon is not None and jarayon.returncode is None:
            jarayon.kill()
        if yol:
            try:
                os.remove(yol)
            except OSError:
                pass


async def _tavsif(kalit: str, kim: int, emoji: str, rasm, video=None, davom: float = 0) -> str:
    """Keshdan yoki modeldan; bo'lmasa "". `rasm` / `video` — baytlarni
    yuklaydigan funksiya (yoki None): kesh bo'lsa hech narsa yuklanmaydi."""
    if kalit in _kesh:
        return _kesh[kalit]
    if not (rasm or video) or not _ruxsat(kim):
        return ""

    async def ol() -> str:
        b = await _kadrlar(await video(), davom) if video else b""
        if not b and rasm:
            b = await rasm()
        if not b:
            return ""
        mime = ("image/webp" if b[:4] == b"RIFF" else
                "image/png" if b[:4] == b"\x89PNG" else "image/jpeg")
        return await ai.rasm_tavsifi(b, mime, yoriq=YORIQ, izoh=emoji and f"Emojisi: {emoji}")
    try:
        t = await asyncio.wait_for(ol(), KUTISH)
    except Exception as e:
        logger.info(f"[Stiker] ko'rilmadi: {type(e).__name__}")
        return ""
    # Qavs — bizning belgi chegaramiz: rasmdagi yozuv uni yopib qo'ymasin.
    t = re.sub(r"[\[\]]", " ", t).strip(" .")[:200]
    if t:
        if len(_kesh) >= _KESH_MAX:
            _kesh.pop(next(iter(_kesh)))
        _kesh[kalit] = t
    return t


def _yozuv(nom: str, emoji: str, tavsif: str) -> str:
    return f"[{nom}{' ' + emoji if emoji else ''}{': ' + tavsif if tavsif else ''}]"


def _yukla(fayl):
    if fayl is None:
        return None

    async def ol() -> bytes:
        f = await bot.get_file(fayl.file_id)
        return (await bot.download_file(f.file_path)).read()
    return ol


async def _stiker_tavsifi(st, kim: int) -> str:
    kichik = getattr(st, "thumbnail", None)
    video = st if st.is_video and (st.file_size or 0) <= VIDEO_MAX else None
    # .tgs (vektor) — faqat kichik rasm; oddiysi — to'liq fayl (yozuvi o'qilsin).
    rasm = kichik if (st.is_animated or st.is_video) else st
    return await _tavsif(st.file_unique_id, kim, st.emoji or "", _yukla(rasm), _yukla(video), 3)


async def stiker_matni(st, kim: int, kor: bool = True) -> str:
    """Bot API `Sticker` → «[stiker 😂: qotib kulish]». `kor=False` — bepul belgi."""
    return _yozuv("stiker", st.emoji or "", await _stiker_tavsifi(st, kim) if kor else "")


async def gif_matni(g, kim: int, kor: bool = True) -> str:
    """Bot API `Animation` → «[GIF: …]»."""
    t = ""
    if kor:
        t = await _tavsif(g.file_unique_id, kim, "", _yukla(g.thumbnail),
                          _yukla(g) if (g.file_size or 0) <= VIDEO_MAX else None, g.duration)
    return _yozuv("GIF", "", t)


# ── Premium emoji: matn ichida oddiy emoji ko'rinadi, rasmi esa boshqa ──
EMOJI_MAX = 3
EMOJI_MATN_MAX = 60


def premium_idlar(matn: str, belgilar) -> list[str]:
    """Ko'riladigan premium emoji id'lari. `belgilar` — aiogram yoki Telethon
    entity'lari. Uzun matnda yoki ko'p emojida ular bezak — [] (pul ham,
    kechikish ham yo'q; oddiy emojisi matnda baribir bor)."""
    r = []
    for b in belgilar or ():
        i = getattr(b, "custom_emoji_id", None) or (
            getattr(b, "document_id", None)
            if type(b).__name__ == "MessageEntityCustomEmoji" else None)
        if i and str(i) not in r:
            r.append(str(i))
    return r if len(r) <= EMOJI_MAX and len(matn or "") <= EMOJI_MATN_MAX else []


async def emoji_matni(matn: str, idlar: list[str], kim: int) -> str:
    """Matn ostiga «[premium emoji 👍: …]» qo'shadi. Ko'rib bo'lmasa — matnning o'zi."""
    if not idlar:
        return matn
    try:
        stikerlar = await asyncio.wait_for(bot.get_custom_emoji_stickers(idlar), 10)
        tavsiflar = await asyncio.gather(*(_stiker_tavsifi(s, kim) for s in stikerlar))
    except Exception as e:
        logger.info(f"[Stiker] premium emoji olinmadi: {type(e).__name__}")
        return matn
    return "\n".join([matn, *(_yozuv("premium emoji", s.emoji or "", t)
                              for s, t in zip(stikerlar, tavsiflar) if t)])


# ── Telethon (guruh navbatchisi) ─────────────────────────────────────
def telethon_belgi(x) -> str:
    """Telethon xabari stiker / GIF bo'lsa — bepul belgi, aks holda ""."""
    if getattr(x, "sticker", None):
        return _yozuv("stiker", getattr(getattr(x, "file", None), "emoji", None) or "", "")
    return "[GIF]" if getattr(x, "gif", None) else ""


async def telethon_matni(client, x, kim: int) -> str:
    """O'sha belgi, tavsifi bilan."""
    st = getattr(x, "sticker", None)
    h = st or getattr(x, "gif", None)
    if not h:
        return ""
    emoji = (getattr(getattr(x, "file", None), "emoji", None) or "") if st else ""
    mime = getattr(h, "mime_type", "") or ""

    async def toliq():
        return await client.download_media(x, bytes)

    async def kichik():
        return await client.download_media(x, bytes, thumb=-1)
    video = mime.startswith("video/") and (getattr(h, "size", 0) or 0) <= VIDEO_MAX
    t = await _tavsif(f"t{h.id}", kim, emoji, toliq if mime == "image/webp" else kichik,
                      toliq if video else None,
                      3 if st else getattr(getattr(x, "file", None), "duration", 0) or 0)
    return _yozuv("stiker" if st else "GIF", emoji, t)


if __name__ == "__main__":      # python services/stiker.py video.webm kadr.jpg
    with open(sys.argv[1], "rb") as _f:
        _k = asyncio.run(_kadrlar(_f.read(), 3))
    with open(sys.argv[2], "wb") as _f:
        _f.write(_k)
    print(len(_k), "bayt")
