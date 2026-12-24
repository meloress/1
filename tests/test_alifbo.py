# -*- coding: utf-8 -*-
"""Chat javobi: lotinda yozganga kirill aralashmasin (`messages._alifbo`)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from handlers.messages import _alifbo  # noqa: E402

# [1] Jonli holat (eval_chat `rahmat`): lotin savol, javob oxiri kirillda.
j = _alifbo("Arzimaydi, xursandman. Кейин яна керак бўлса, ёзаверинг.", "rahmat")
assert j == "Arzimaydi, xursandman. Keyin yana kerak bo'lsa, yozavering.", j
print("[1] aralash kirill lotinga o'girildi OK")

# [2] Kirillda yozgan — uning alifbosi, tegilmaydi.
s = "Кейин яна керак бўлса, ёзаверинг."
assert _alifbo(s, "раҳмат") == s
print("[2] kirill suhbatdosh — o'zgarmaydi OK")

# [3] «kirillda yoz» so'ralgan — javob kirill bo'lishi shart.
s = "Kirillda: **Қишлоқ**"
assert _alifbo(s, "qishloq so'zini kirillda yoz") == s
print("[3] kirill so'ralgan — o'zgarmaydi OK")

# [4] Ruscha iqtibos (o'zbekcha harfsiz) — tegilmaydi.
s = "Basta'ning «Кинолента» qo'shig'i 2024-yilda chiqqan."
assert _alifbo(s, "Kinolenta qachon chiqqan") == s
print("[4] ruscha iqtibos — o'zgarmaydi OK")

# [5] Kirillsiz javob — o'zgarishsiz.
assert _alifbo("Salom!", "salom") == "Salom!"
assert _alifbo("", "salom") == ""
print("[5] lotin javob — o'zgarmaydi OK")

# [6] JONLI (2026-11-05): «krillcha» — i harfisiz. Model to'g'ri kirill
#     yozdi, kod 4 marta lotinga o'girdi.
s = "Жумаева Хилола Убайдулла қизи"
for savol in ("Jumayeva Xilola Ubaydulla qizi\n\nshuni krillcha yozib ber",
              "krillcha yozib ber", "kirilda yoz", "lotincha demadim"):
    assert _alifbo(s, savol) == s, savol
s = "Mana: Жумаева Хилола Убайдулла қизи"
for savol in ("krillcha yozib ber", "eski alifboda yoz"):
    assert _alifbo(s, savol) == s, savol
print("[6] «krillcha», «kirilda» va sof kirill javob — o'zgarmaydi OK")

# [7] Javobning o'zi alifbo haqida gapirsa — tegilmaydi.
s = "Uzr, xato ketdi. To'g'ri kirillchasi: **Жумаева Хилола Убайдулла қизи**"
assert _alifbo(s, "nega yana lotincha yuborayabsan") == s
print("[7] javobda «kirillchasi» — o'zgarmaydi OK")

# ── Boshqa til va iqtiboslar: o'girish ularni BUZMASLIGI kerak ─────
# Ilgari shart bajarilsa butun javob o'girilardi: «рақмет» → «raqmet»,
# «Спасибо большое» → «Spasibo bolshoye», koddagi satr ham.

# [8] Qozoqcha so'ralgan — javobdagi qozoqcha so'zlar o'z yozuvida qoladi.
s = "Qozoqcha «рақмет» yoki «көп рақмет» deyiladi."
assert _alifbo(s, "Qozoq tilida rahmat nima bo'ladi?") == s
s = "Qozoqcha: рақмет, katta rahmat esa — көп рақмет."
assert _alifbo(s, "Qozoq tilida rahmat nima bo'ladi?") == s
print("[8] qozoqcha javob — o'zgarmaydi OK")

# [9] O'zbek alifbosida yo'q harf (ӯ, ө, ы …) — bu boshqa til, tegilmaydi.
s = "Bu gap: Ман туро дӯст медорам, ҳар доим shunday aytiladi."
assert _alifbo(s, "bu nima degani") == s
print("[9] begona kirill harfi bor javob — o'zgarmaydi OK")

# [10] Iqtibos ichidagi matn — ruschasi ham, o'zbek kirillchasi ham — qoladi.
s = "Ruscha: «Спасибо большое». Buning ma'nosi — «Катта раҳмат»."
assert _alifbo(s, "spasibo bolshoye nima degani") == s
print("[10] iqtiboslar — o'zgarmaydi OK")

# [11] Iqtibos qoladi, lekin undan tashqaridagi sirpanish baribir o'giriladi.
j = _alifbo("«Спасибо» — ruscha so'z. Кейин яна керак бўлса, ёзаверинг.", "spasibo nima")
assert j == "«Спасибо» — ruscha so'z. Keyin yana kerak bo'lsa, yozavering.", j
print("[11] iqtibos qoladi, tashqarisi o'giriladi OK")

# [12] Kod bloki va qalin ajratilgan so'z ichiga tegilmaydi.
j = _alifbo("Mana kod:\n```python\nprint('Қўшиш')\n```\nva `Ўчириш` tugmasi. Кейин ўзгартиринг.",
            "kod yoz")
assert j == "Mana kod:\n```python\nprint('Қўшиш')\n```\nva `Ўчириш` tugmasi. Keyin o'zgartiring.", j
j = _alifbo("Yozilishi: **Қишлоқ**. Кейин ёзаверинг, бўладими.", "qishloq qanday yoziladi")
assert j == "Yozilishi: **Қишлоқ**. Keyin yozavering, bo'ladimi.", j
print("[12] kod va qalin so'z — o'zgarmaydi, qolgani o'giriladi OK")

# [13] JONLI (2026-12-24): so'z o'rtasida kirillga sirpanish — «kamayса».
#      ўғқҳ yo'q, eski shart buni ko'rmasdi. Iqtibos ichidagisi qoladi.
j = _alifbo("5–10% dan ko'p kamayса, ilova sabab. «Спасибо» qoladi.", "zaryad tez tugayapti")
assert j == "5–10% dan ko'p kamaysa, ilova sabab. «Спасибо» qoladi.", j
s = "Telefon kamayса"                     # kirill savol — tegilmaydi
assert _alifbo(s, "заряд тез тугаяпти") == s
print("[13] aralash so'z lotinga o'girildi, kirill savolda tegilmaydi OK")

print("\ntest_alifbo: 13/13 OK")
