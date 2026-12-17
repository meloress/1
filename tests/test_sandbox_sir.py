# -*- coding: utf-8 -*-
"""Sandbox: model yozgan kod botning sirlarini (token, kalit, baza manzili) ola olmaydi.

  ⛔️ `output/` ichidagi HAVOLA (symlink) — faylni bola emas, BOT o'qiydi; havola
     tashqaridagi faylga qarasa, o'sha fayl foydalanuvchiga «natija» bo'lib ketardi;
  ⛔️ bola jarayon ota (bot) jarayonning muhitini o'qiy oladi — bot o'zini
     «o'qib bo'lmaydigan» (non-dumpable) qilmagan edi;
  ⛔️ seccomp filtri begona arxitektura chaqiruvlarini va AF_PACKET kabi
     boshqa tarmoq oilalarini o'tkazib yuborardi.

Tarmoqsiz, bazasiz. Linux'ga xos qismlar (prctl, seccomp) bu yerda jadval va
manba darajasida tekshiriladi; jonli holatni deploydan keyingi log aytadi
(`🔒 [Sandbox] sirlar: …`).

Ishga tushirish:
    PYTHONIOENCODING=utf-8 python tests/test_sandbox_sir.py
"""
import asyncio
import os
import platform
import sys
import tempfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from services import sandbox  # noqa: E402
from tests._manba import kod  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def check(n, nom, shart):
    assert shart, f"[{n}] {nom} — YIQILDI"
    print(f"[{n}] {nom} OK")


# ── 1) output/ ichidagi havola yig'ilmaydi ─────────────────────────────
ish = Path(tempfile.mkdtemp(prefix="sir_"))
chiqish = ish / "output"
chiqish.mkdir()
(ish / "tashqi.txt").write_text("MAXFIY", encoding="utf-8")
(chiqish / "halol.txt").write_text("ok", encoding="utf-8")
try:
    os.symlink(ish / "tashqi.txt", chiqish / "havola.txt")
    fayllar, ogoh = sandbox._collect_output_files(chiqish)
    usul = "haqiqiy symlink"
except OSError:
    # Windows'da symlink uchun alohida huquq kerak — havolani soxtalashtiramiz.
    (chiqish / "havola.txt").write_text("MAXFIY", encoding="utf-8")
    with mock.patch.object(Path, "is_symlink", lambda self: self.name == "havola.txt"):
        fayllar, ogoh = sandbox._collect_output_files(chiqish)
    usul = "soxta is_symlink (bu tizimda symlink huquqi yo'q)"
check(1, f"output/ ichidagi havola o'qilmaydi, oddiy fayl qoladi — {usul}",
      [n for n, _ in fayllar] == ["halol.txt"] and all(b != b"MAXFIY" for _, b in fayllar)
      and any("havola" in o for o in ogoh))


# ── 2-4) seccomp jadvali — kichik BPF emulyatori bilan ────────────────
def _bpf(q, arch, nr, a0=0):
    malumot, a, i = {0: nr, 4: arch, 16: a0}, 0, 0
    while True:
        code, jt, jf, k = q[i]
        if code == 0x20:
            a, i = malumot[k], i + 1
        elif code == 0x15:
            i += 1 + (jt if a == k else jf)
        elif code == 0x35:
            i += 1 + (jt if a >= k else jf)
        else:
            return k


with mock.patch.object(platform, "machine", lambda: "x86_64"):
    massiv, _ = sandbox._seccomp_dasturi()
q = [(f.code, f.jt, f.jf, f.k) for f in massiv]
RUXSAT, X64, I386 = 0x7FFF0000, 0xC000003E, 0x40000003
check(2, "begona arxitektura (i386) chaqiruvlari — hammasi rad",
      all(_bpf(q, I386, nr, 2) != RUXSAT for nr in (359, 102, 1, 3)))
check(3, "socket: faqat AF_UNIX ruxsat; INET, INET6, PACKET, NETLINK — rad",
      _bpf(q, X64, 41, 1) == RUXSAT
      and all(_bpf(q, X64, 41, d) != RUXSAT for d in (2, 10, 17, 16)))
check(4, "oddiy chaqiruvlar (read/write/openat) ochiq; x32 va io_uring yopiq",
      all(_bpf(q, X64, nr) == RUXSAT for nr in (0, 1, 257))
      and _bpf(q, X64, 0x40000000 + 41, 2) != RUXSAT and _bpf(q, X64, 425) != RUXSAT)

# ── 5) bot o'z muhitini bolalardan yopadi (Linux: prctl PR_SET_DUMPABLE=0)
check(5, "ota_muhitini_yop(): Linux bo'lmagan tizimda jim False, yiqilmaydi",
      (sandbox.ota_muhitini_yop() is False) if not sandbox._HAS_RESOURCE else True)
sk = kod(os.path.join(ROOT, "services/sandbox.py"))
mk = kod(os.path.join(ROOT, "main.py"))
check(6, "main.py uni sandbox tekshiruvlaridan OLDIN chaqiradi va natijani logga yozadi",
      "prctl(4, 0" in sk
      and 0 < mk.find("sandbox.ota_muhitini_yop()") < mk.find("sandbox.tarmoq_tekshir()")
      and "sandbox.sirlar_tekshir()" in mk)

# ── 7) sinov kodi sirni EMAS, faqat «OCHIQ/YOPIQ» so'zini chiqaradi
r = asyncio.run(sandbox.sirlar_tekshir())
check(7, "sirlar_tekshir() yiqilmaydi va bir qatorli hukm qaytaradi",
      isinstance(r, str) and r and "\n" not in r and len(r) < 200)

print("\nHammasi o'tdi: 7/7")
