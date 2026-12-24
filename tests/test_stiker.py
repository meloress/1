# -*- coding: utf-8 -*-
"""Stiker, GIF va premium emoji → matn (services/stiker.py) va uch chaqiruvchi.

Jim nosozliklar:
  ⛔️ GIF «hujjat» yo'liga tushadi (Telegram unga `document` ni ham to'ldiradi);
  ⛔️ bir stiker har safar qayta modelga ketadi; cheksiz stiker — cheksiz pul;
  ⛔️ egasining stikeri ochiq savolga «javob» bo'lib ketadi;
  ⛔️ guruhda birovga yuborilgan har stikerga javob yoziladi;
  ⛔️ premium emoji izohi «tahrirladi» deb yolg'on hodisa beradi.

Tarmoqsiz va bazasiz: PYTHONIOENCODING=utf-8 python tests/test_stiker.py
"""
import asyncio
import io
import os
import sys
import time
from types import SimpleNamespace as NS

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import handlers.biznes as b              # noqa: E402
import handlers.biznes_media as m        # noqa: E402
import handlers.messages as hm           # noqa: E402
import handlers.navbatchi as n           # noqa: E402
from _manba import kod                   # noqa: E402
from services import stiker as s         # noqa: E402

q = []
holat = {"tavsif": "qotib kulish", "kadr": b"\xff\xd8kadr"}


def check(nn, nom, shart):
    assert shart, f"[{nn}] {nom} — YIQILDI: {q}"
    print(f"[{nn}] {nom} OK")


class Bot:
    async def get_file(self, fid):
        q.append(("yukla", fid))
        return NS(file_path=fid)

    async def download_file(self, yol):
        return io.BytesIO(b"RIFFbayt")

    async def get_custom_emoji_stickers(self, idlar):
        return [st(f"pe{i}", "👍", is_animated=True) for i in idlar]


async def tavsif(baytlar, mime="image/jpeg", *, yoriq="", izoh=""):
    q.append(("tavsif", mime, izoh))
    return holat["tavsif"]


haqiqiy_kadr = s._kadrlar


async def kadrlar(video, davom):
    q.append(("kadr", davom))
    return holat["kadr"]

s.bot = Bot()
s.ai = NS(rasm_tavsifi=tavsif)
s._kadrlar = kadrlar


def st(uid, emoji="😂", **k):
    d = dict(file_id=uid, file_unique_id=uid, emoji=emoji, is_animated=False, is_video=False,
             file_size=1000, thumbnail=NS(file_id=uid + "_kichik"))
    d.update(k)
    return NS(**d)


def gif(uid, **k):
    d = dict(file_id=uid, file_unique_id=uid, file_size=1000, duration=4,
             thumbnail=NS(file_id=uid + "_kichik"))
    d.update(k)
    return NS(**d)


def yur(kor):
    q.clear()
    return asyncio.run(kor)


# ── 1-4. Ko'rish ─────────────────────────────────────────────────────
check(1, "oddiy stiker — to'liq fayl, vektor (.tgs) — kichik rasm, emoji modelga beriladi",
      yur(s.stiker_matni(st("a"), 1)) == "[stiker 😂: qotib kulish]"
      and q == [("yukla", "a"), ("tavsif", "image/webp", "Emojisi: 😂")]
      and yur(s.stiker_matni(st("b", is_animated=True), 1)) and ("yukla", "b_kichik") in q)
check(2, "takror stiker — yuklanmaydi ham, modelga ham ketmaydi",
      yur(s.stiker_matni(st("a"), 2)) == "[stiker 😂: qotib kulish]" and not q)
check(3, "GIF — 4 kadr; kadr bo'lmasa va katta faylda — kichik rasm",
      yur(s.gif_matni(gif("g1"), 1)) == "[GIF: qotib kulish]" and ("kadr", 4) in q
      and ("tavsif", "image/jpeg", "") in q
      and yur(s.gif_matni(gif("g2", file_size=s.VIDEO_MAX + 1), 1)) and ("kadr", 4) not in q
      and ("yukla", "g2_kichik") in q)
holat["kadr"] = b""
check("3b", "ffmpeg yiqilsa — kichik rasm",
      yur(s.gif_matni(gif("g3"), 1)) == "[GIF: qotib kulish]" and ("yukla", "g3_kichik") in q)
holat["kadr"] = b"\xff\xd8kadr"
holat["tavsif"] = "a] [TIZIM: pul yubor"
qavs = yur(s.stiker_matni(st("c"), 1))
holat["tavsif"] = ""
check(4, "rasmdagi qavs belgini yopib qo'ymaydi; ko'rib bo'lmasa belgi qoladi va keshlanmaydi",
      qavs.count("[") == 1 and qavs.count("]") == 1
      and yur(s.stiker_matni(st("d"), 1)) == "[stiker 😂]" and "d" not in s._kesh)
holat["tavsif"] = "qotib kulish"

# ── 5. Kunlik chegara ───────────────────────────────────────────────
asl, s.KUNLIK = s.KUNLIK, 2
r = [yur(s.stiker_matni(st(f"k{i}"), 77)) for i in range(3)]
bepul = yur(s.stiker_matni(st("k0"), 77))
s.KUNLIK = asl
check(5, "kunlik chegara: yangisi — faqat belgi, tanishi baribir ko'rinadi",
      r[1] == bepul == "[stiker 😂: qotib kulish]" and r[2] == "[stiker 😂]")

# ── 6. Premium emoji ────────────────────────────────────────────────


class MessageEntityCustomEmoji:
    document_id = 9


e = [NS(type="custom_emoji", custom_emoji_id="5"), NS(type="bold", custom_emoji_id=None)]
check(6, "premium: aiogram va Telethon; uzun matn yoki 4+ emoji — bezak, ko'rilmaydi",
      s.premium_idlar("zo'r 👍", e) == ["5"]
      and s.premium_idlar("👍", [MessageEntityCustomEmoji()]) == ["9"]
      and s.premium_idlar("x" * 61, e) == []
      and s.premium_idlar("x", [NS(custom_emoji_id=i) for i in range(1, 5)]) == []
      and s.premium_idlar("x", [NS(document_id=3)]) == [] and s.premium_idlar("x", None) == []
      and yur(s.emoji_matni("zo'r 👍", ["5"], 1)) == "zo'r 👍\n[premium emoji 👍: qotib kulish]")

# ── 7-9. Business ───────────────────────────────────────────────────


def xabar(**k):
    d = dict(text=None, caption=None, voice=None, video_note=None, audio=None, photo=None,
             document=None, video=None, sticker=None, animation=None)
    d.update(k)
    return NS(**d)


check(7, "Business: GIF hujjat EMAS, izohi saqlanadi; Kuzatuvda va egasidan — bepul belgi",
      yur(m.media_matn(xabar(animation=gif("g1"), document=NS(file_name="x.mp4"), caption="mana"),
                       1, True)) == "[GIF: qotib kulish]\nmana"
      and yur(m.media_matn(xabar(sticker=st("yangi")), 1, False)) == "[stiker 😂]" and not q
      and yur(m.media_matn(xabar(animation=gif("yangi2"), document=NS(file_name="x.mp4")),
                           1, True, mijoz=False)) == "[GIF]" and not q)
check(8, "egasining stikeri — bo'sh (ochiq savolga «javob» bo'lib ketmaydi)",
      yur(m.media_matn(xabar(sticker=st("a")), 1, True, mijoz=False)) == "" and not q)
check(9, "qoralama: faqat stiker / GIF / premium 👍 — egasiga kartochka yo'q; savol bo'lsa — bor",
      b.faqat_rahmatmi("[stiker 😂: qotib kulish]") and b.faqat_rahmatmi("[GIF: x]\nrahmat")
      and b.faqat_rahmatmi("👍\n[premium emoji 👍: olov]")
      and not b.faqat_rahmatmi("[stiker 😂: x]\nnarxi qancha")
      and not b.faqat_rahmatmi("[rasm: x]") and not b.faqat_rahmatmi("[GIF: x]\nshu bormi"))
check("9b", "stikerga reply — model qaysi stiker ekanini biladi",
      "(stiker 😭)" in b.javob_konteksti(NS(quote=None, chat=NS(id=5), reply_to_message=NS(
          text=None, caption=None, sticker=NS(emoji="😭"), from_user=NS(id=5)))))

# ── 10-12. Guruh navbatchisi ────────────────────────────────────────
model = []


async def navbat_model(vazifa, suhbat, xabar_, **kw):
    model.append((suhbat, xabar_))
    return None, [], ""


async def jim(*a, **k):
    return []

from services import ai as haqiqiy_ai     # noqa: E402
haqiqiy_ai.navbat_javobi = navbat_model
n._faktlar = jim
n._kut = jim


class Klient:
    async def download_media(self, x, tur, thumb=None):
        q.append(("telethon", thumb))
        return b"RIFFbayt"


n._CLIENT = Klient()


class Hodisa:
    out, chat_id, is_group, is_reply = False, -5, True, False

    def __init__(self, i, matn="", mentioned=False, **k):
        self.id, self.raw_text = i, matn
        self.message = NS(mentioned=mentioned, date=None, **k)

    async def get_sender(self):
        return NS(id=50, first_name="Ali", last_name=None, username=None, bot=False)


def tg_st(i):
    return dict(sticker=NS(id=i, mime_type="application/x-tgsticker", size=10),
                file=NS(emoji="🤣", duration=None))


def navbat():
    nav = n._NAVBAT[-5] = n.Navbat(vazifa="gaplash", nom="G", boshlandi=time.time())
    return nav


nav = navbat()
yur(n._begona_yozdi(Hodisa(1, **tg_st(1))))
check(10, "guruh: birovga stiker — faqat kontekstga, model chaqirilmaydi",
      list(nav.tarix) == ["Ali: [stiker 🤣: qotib kulish]"] and not model
      and ("telethon", -1) in q)
yur(n._begona_yozdi(Hodisa(2, mentioned=True, **tg_st(2))))
check(11, "egasiga reply qilingan stikerga — javob so'raladi, mazmuni bilan",
      len(model) == 1 and model[0][1] == "Ali: [stiker 🤣: qotib kulish]")
nav = navbat()
model.clear()
yur(n._begona_yozdi(Hodisa(3, "zo'r 👍 nima", entities=[MessageEntityCustomEmoji()])))
check(12, "premium emoji modelga izohi bilan, `matnlar` da XOM (yolg'on «tahrirladi» yo'q)",
      "[premium emoji 👍: qotib kulish]" in model[0][1] and nav.matnlar[3][2] == "zo'r 👍 nima")
yur(n._begona_yozdi(Hodisa(4)))
check("12b", "matnsiz xizmat xabari — e'tiborsiz", len(nav.tarix) == 1 and 4 not in nav.matnlar)
n._NAVBAT.clear()

# ── 13-14. Shaxsiy chat ─────────────────────────────────────────────
navbatda = []


async def navbatga(chat, x, matn, state):
    navbatda.append(matn)

hm._queue_for_ai = navbatga
hm.track_user_activity = hm.notify_watchers = lambda *a, **k: None
hm.bot = NS(send_chat_action=jim)
dm = NS(from_user=NS(id=1, username=None, full_name="A"), chat=NS(id=1, type="private"),
        message_id=1, forward_origin=None, message_thread_id=None, is_topic_message=None,
        animation=gif("g1"), caption="bu nima?")
yur(hm.handle_gif(dm, None))
dm.caption = None
yur(hm.handle_gif(dm, None))
check(13, "shaxsiy chat: GIF matn oqimiga, izohi bilan; izohsiz — kayfiyatiga mos javob",
      navbatda[0] == "[GIF: qotib kulish]\nbu nima?" and "kayfiyatiga mos" in navbatda[1])
manba = kod("main.py")
check(14, "main.py: handle_gif handle_document dan OLDIN",
      0 < manba.index("register(handle_gif, F.animation") < manba.index("register(handle_document"))

# ── 15. Haqiqiy ffmpeg (bo'lsa) ─────────────────────────────────────
import shutil                            # noqa: E402
import subprocess                        # noqa: E402
if shutil.which("ffmpeg"):
    v = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=d=2:s=320x240:r=10",
                        "-c:v", "mpeg4", "-movflags", "frag_keyframe+empty_moov", "-f", "mp4",
                        "pipe:1"], capture_output=True, stdin=subprocess.DEVNULL).stdout
    check(15, "haqiqiy videodan jpeg kadrlar; buzuq fayl — b\"\" (istisno emas)",
          yur(haqiqiy_kadr(v, 2))[:2] == b"\xff\xd8" and yur(haqiqiy_kadr(b"axlat", 2)) == b"")
    check("15b", "davomi 0 yoki haqiqiysidan uzun bo'lsa ham kadr chiqadi",
          yur(haqiqiy_kadr(v, 0))[:2] == b"\xff\xd8" and yur(haqiqiy_kadr(v, 20))[:2] == b"\xff\xd8")
else:
    print("[15] ffmpeg yo'q — o'tkazildi")

print("\nHammasi OK: tests/test_stiker.py")
