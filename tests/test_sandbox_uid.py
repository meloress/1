# -*- coding: utf-8 -*-
"""Sandbox: model yozgan kod botdan BOSHQA foydalanuvchi (uid) nomidan ishlaydi.

  ⛔️ Bir xil foydalanuvchi bo'lganda bola-jarayon botni o'chira olardi
     (`os.kill(os.getppid(), 9)`), boshqa odamning shu paytdagi ish papkasini
     (`/tmp/filetask_*`) o'qiy olardi va ish papkasidan tashqariga yoza olardi;
  ⛔️ uid tushmasa (huquq yo'q) sandbox butunlay yiqilmasligi kerak: ishga
     tushishdagi sinov buni sezib, eski holatga qaytaradi va ochiq aytadi;
  ⛔️ sinovdan o'tgandan KEYINGI nosozlik esa jim «root bo'lib davom etish»
     emas — bajarilish to'xtaydi.

Tarmoqsiz, bazasiz. uid almashtirish faqat Linux'da (root) ishlaydi — bu yerda
tartib va qarorlar soxta `os` chaqiruvlari bilan tekshiriladi; jonli holatni
deploydan keyingi log aytadi (`🔒 [Sandbox] foydalanuvchi: …`).

Ishga tushirish:
    PYTHONIOENCODING=utf-8 python tests/test_sandbox_uid.py
"""
import asyncio
import os
import sys
import types
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from services import sandbox  # noqa: E402


def check(n, nom, shart):
    assert shart, f"[{n}] {nom} — YIQILDI"
    print(f"[{n}] {nom} OK")


# ── 1) uid'lar: har bajarilishga boshqa, hech qachon root yoki tizimniki ──
uidlar = [sandbox._keyingi_uid() for _ in range(500)]
check(1, "har bajarilishga alohida uid; root (0) ham, tizim (<1000) ham, nobody (65534) ham emas",
      len(set(uidlar)) == 500 and all(1000 <= u < 65534 for u in uidlar))


# ── 2-3) run_in_sandbox: papka o'sha uid'ga beriladi, bola o'sha uid bilan ──
class _Proc:
    returncode = 0
    pid = 1

    async def communicate(self):
        return b"", b""


def _yugur(chown_xato=False):
    """Linux+root holatini soxtalashtirib bitta bajarilish; (chown'lar, preexec) qaytaradi."""
    chownlar, ushlandi = [], {}

    def chown(path, uid, gid):
        if chown_xato:
            raise PermissionError("chown taqiqlangan")
        chownlar.append((os.path.basename(str(path)), uid, gid))

    async def exec_(*a, **kw):
        ushlandi.update(kw)
        return _Proc()

    with mock.patch.object(sandbox, "_ALOHIDA_UID", True), \
         mock.patch.object(sandbox, "_HAS_RESOURCE", True), \
         mock.patch.object(os, "chown", chown, create=True), \
         mock.patch.object(asyncio, "create_subprocess_exec", exec_):
        asyncio.run(sandbox.run_in_sandbox("print(1)"))
    return chownlar, ushlandi.get("preexec_fn")


chownlar, pre = _yugur()
uid = pre.keywords.get("uid") if pre is not None and hasattr(pre, "keywords") else None
check(2, "bola-jarayon alohida uid bilan ishga tushadi (preexec'ga uid beriladi)",
      isinstance(uid, int) and 1000 <= uid < 65534)
nomlar = {n for n, _, _ in chownlar}
check(3, "ish papkasi, output/, script.py — hammasi o'sha uid'ga beriladi (aks holda bola yoza olmaydi)",
      {"output", "script.py", "_qoriqchi.py"} <= nomlar
      and any(n.startswith("filetask_") for n in nomlar)
      and {u for _, u, _ in chownlar} == {uid} and {g for _, _, g in chownlar} == {uid})

chownlar, pre = _yugur(chown_xato=True)
check(4, "papkani berib bo'lmasa — bajarilish to'xtaydi (jim «root bo'lib» ishlamaydi)",
      pre is None)

# ── 5) flag o'chiq bo'lsa eski xulq: uid yo'q, chown yo'q ──────────────
chownlar2, ushlandi2 = [], {}


async def _exec2(*a, **kw):
    ushlandi2.update(kw)
    return _Proc()


with mock.patch.object(sandbox, "_ALOHIDA_UID", False), \
     mock.patch.object(sandbox, "_HAS_RESOURCE", True), \
     mock.patch.object(os, "chown", lambda *a: chownlar2.append(a), create=True), \
     mock.patch.object(asyncio, "create_subprocess_exec", _exec2):
    asyncio.run(sandbox.run_in_sandbox("print(1)"))
pre2 = ushlandi2.get("preexec_fn")
check(5, "flag o'chiq: chown yo'q, preexec uid'siz (eski xulq saqlanadi)",
      not chownlar2 and pre2 is not None and getattr(pre2, "keywords", {}).get("uid") is None)


# ── 6-7) _apply_limits(uid): tartib va yopiq yiqilish ──────────────────
def _limit(uid, setuid_xato=False):
    tartib = []
    soxta_resource = types.SimpleNamespace(
        setrlimit=lambda *a: tartib.append("rlimit"),
        RLIMIT_CPU=0, RLIMIT_DATA=1, RLIMIT_FSIZE=2, RLIMIT_NPROC=3)

    def setuid(u):
        if setuid_xato:
            raise PermissionError("setuid taqiqlangan")
        tartib.append(("setuid", u))

    with mock.patch.object(sandbox, "resource", soxta_resource, create=True), \
         mock.patch.object(sandbox, "_tarmoqni_yop", lambda: tartib.append("seccomp")), \
         mock.patch.object(os, "setgroups", lambda g: tartib.append(("setgroups", list(g))), create=True), \
         mock.patch.object(os, "setgid", lambda g: tartib.append(("setgid", g)), create=True), \
         mock.patch.object(os, "setuid", setuid, create=True), \
         mock.patch.object(os, "setsid", lambda: tartib.append("setsid"), create=True):
        sandbox._apply_limits(uid=uid)
    return tartib


t = _limit(31337)
check(6, "avval guruhlar, keyin gid, keyin uid (teskari tartibda guruh tashlab bo'lmaydi)",
      t[:3] == [("setgroups", []), ("setgid", 31337), ("setuid", 31337)] and "setsid" in t)

try:
    _limit(31337, setuid_xato=True)
    yiqildi = False
except PermissionError:
    yiqildi = True
check(7, "uid tushmasa preexec xato beradi — kod root bo'lib ishga TUSHMAYDI", yiqildi)

t = _limit(None)
check(8, "uid berilmasa hech qanday uid chaqiruvi yo'q (root bo'lmagan muhit, Windows)",
      not [x for x in t if isinstance(x, tuple)])


# ── 9-11) ishga tushishdagi sinov: ishlamasa o'chiradi va aytadi ───────
def _sinov(javoblar, boshida=True, root=True):
    """javoblar — run_in_sandbox ketma-ket qaytaradigan natijalar."""
    navbat = list(javoblar)

    async def soxta(kod, **kw):
        return navbat.pop(0)

    with mock.patch.object(sandbox, "_ALOHIDA_UID", boshida), \
         mock.patch.object(sandbox, "_ROOT", root), \
         mock.patch.object(sandbox, "run_in_sandbox", soxta):
        hukm = asyncio.run(sandbox.foydalanuvchi_tekshir())
        return hukm, sandbox._ALOHIDA_UID


R = sandbox.SandboxResult
hukm, flag = _sinov([R(success=True, stdout="UID 31337\n", output_files=[("ok.txt", b"ok")])])
check(9, "ishlasa: «alohida» deb aytadi, flag yoqiq qoladi", flag is True and hukm.startswith("alohida"))

hukm, flag = _sinov([R(success=False, traceback="Sandbox xatosi: Exception occurred in preexec_fn."),
                     R(success=True, stdout="UID 0\n", output_files=[("ok.txt", b"ok")])])
check(10, "ishlamasa: flag O'CHADI (fayl yasash to'xtab qolmaydi) va hukmda ochiq aytiladi",
      flag is False and "o'chirildi" in hukm)

hukm, flag = _sinov([R(success=True, stdout="UID 0\n", output_files=[("ok.txt", b"ok")])])
check(11, "uid aslida tushmagan bo'lsa (bola hali root) — «alohida» deb yolg'on aytilmaydi",
      flag is False and not hukm.startswith("alohida"))

hukm, flag = _sinov([], boshida=False, root=False)
check(12, "bot root bo'lmasa: sinov o'tkazilmaydi, sababi aytiladi", flag is False and "root emas" in hukm)

print("\ntest_sandbox_uid.py: 12/12 OK")
