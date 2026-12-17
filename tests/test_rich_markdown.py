# -*- coding: utf-8 -*-
"""build_rich_markdown() havolalarni buzmasligini tekshiradi.

Nimani qo'riqlaydi:
  URL ichida sana bo'lishi odatiy hol — `.../uz/2026-08-20/dollar-oshdi/...`.
  Himoyasiz qolsa, sana naqshi uni topib `<tg-time>` tegiga o'raydi. Natijada
  havola ochilmaydigan bo'ladi VA `markdown` maydoniga HTML-only teg tushib,
  Telegram parseri to'xtaydi — butun xabar xom ko'rinadi, hatto oddiy
  `*yulduzcha*`lar ham. Ya'ni bitta havola butun javobning bezagini o'chiradi.

  Shu bilan birga MATNDAGI haqiqiy sana hamon `<tg-time>` ga o'ralishi kerak —
  aks holda tuzatish foydali xususiyatni o'ldirgan bo'lardi.

Ishga tushirish:
    PYTHONIOENCODING=utf-8 python tests/test_rich_markdown.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.ai import (build_rich_markdown, strip_rich_tokens,
                        strip_custom_emoji, strip_image_tokens)


def test_url_sanasi_tegilmaydi():
    url = ("https://uz.kursiv.media/uz/2026-08-20/"
           "dollar-oshdi-21-avgust-uchun-valyutalar-kursi-elon-qilindi/")
    out = build_rich_markdown(f"- [Kursiv Uzbekistan]({url})")
    assert url in out, f"URL o'zgartirildi:\n{out}"
    assert "<tg-time" not in out, f"havolaga vaqt tegi qo'yildi:\n{out}"
    print("[1] markdown havola ichidagi sana tegilmadi OK")


def test_yalangoch_url_ham_himoyalangan():
    url = "https://cbu.uz/uz/kurs/2026-08-21/"
    out = build_rich_markdown(f"Manba: {url}")
    assert url in out and "<tg-time" not in out, out
    print("[2] yalang'och URL ichidagi sana tegilmadi OK")


def test_matndagi_sana_hamon_ishlaydi():
    out = build_rich_markdown("Bugun, 2026-08-21 kuni kurs e'lon qilindi.")
    assert "<tg-time" in out, f"matndagi sana tegga o'ralmadi:\n{out}"
    print("[3] matndagi haqiqiy sana hamon <tg-time> ga o'raladi OK")


def test_ikkalasi_bir_xabarda():
    """Eng muhim holat — xuddi shu xato jonli javobda shunday ko'rindi."""
    url = "https://uz.kursiv.media/uz/2026-08-20/dollar-oshdi/"
    out = build_rich_markdown(
        f"Bugun, 2026-08-21 kuni kurs o'zgardi.\n\nManba: [Kursiv]({url})")
    assert url in out, f"URL buzildi:\n{out}"
    matn, havola = out.split("Manba:")
    assert "<tg-time" in matn, "matndagi sana tegilmay qoldi"
    assert "<tg-time" not in havola, f"havolaga teg qo'yildi:\n{havola}"
    print("[4] bir xabarda: matn sanasi o'raldi, URL sanasi tegilmadi OK")


def test_url_dagi_dollar_belgisi():
    """URL ichidagi `$` matematika deb qabul qilinmasligi kerak."""
    url = "https://example.com/narx?a=$100$&b=2"
    out = build_rich_markdown(f"Havola: {url}")
    assert url in out, f"URL buzildi:\n{out}"
    assert "<tg-math" not in out, out
    print("[5] URL ichidagi $ matematika deb olinmadi OK")


def test_kod_bloki_himoyada_qoldi():
    kod = "```python\nsana = '2026-08-21'\n```"
    out = build_rich_markdown(kod)
    # Blokning O'ZI endi <pre><code> ga o'giriladi: ``` fence Telegram
    # Web-K da "not supported" xabariga aylanardi (services/ai.py:
    # code_fences_to_html). Ichidagi matn esa himoyada — hech bir
    # bosqich (sana, jadval, emoji) unga tegmaydi.
    assert out == ('<pre><code class="language-python">'
                   "sana = '2026-08-21'</code></pre>"), out
    assert "<tg-time" not in out, out
    print("[6] kod bloki himoyada, <pre> ga o'girildi OK")


def test_yangi_belgilar_tegilmaydi():
    """10.3 konstruktsiyalarini Telegram O'ZI chizadi — biz tegmaymiz.

    `==marked==`, `<sub>`/`<sup>`, `- [ ]` va `[^1]` uchun kodda
    o'giruvchi YO'Q: ular `markdown` maydonida qanday yozilgan bo'lsa,
    shundayligicha ketadi. Bu test o'giruvchi keyinchalik qo'shilganda
    ularni buzib qo'ymasligini qo'riqlaydi.
    """
    matn = ("==Eng muhim jumla== va H<sub>2</sub>O, 25 m<sup>2</sup>.\n"
            "- [ ] birinchi qadam\n- [x] bajarildi\n"
            "Da'vo[^1].\n\n[^1]: Manba nomi")
    out = build_rich_markdown(matn)
    assert out == matn, f"belgilar o'zgardi:\n{out}"
    print("[7] ==, <sub>/<sup>, - [ ] va [^1] tegilmadi OK")


def test_kod_ichidagi_tenglik():
    """`x == y` kod bloki ichida marker bo'lib qolmasligi kerak."""
    kod = "```python\nif x == y == z:\n    pass\n```"
    out = build_rich_markdown(kod)
    assert out == ('<pre><code class="language-python">'
                   "if x == y == z:\n    pass</code></pre>"), out
    assert "<mark" not in out, out
    print("[8] kod bloki ichidagi `==` saqlanib qoldi OK")


def test_batafsil_belgisi():
    """`[batafsil: ...]` → `<details>`; sarlavha escape qilinadi."""
    out = build_rich_markdown(
        "Javob.\n\n[batafsil: Texnik <xususiyat>]\n- a: 1\n[/batafsil]")
    assert "<details><summary>Texnik &lt;xususiyat&gt;</summary>" in out, out
    assert "</details>" in out and "- a: 1" in out, out
    assert "[batafsil" not in out and "[/batafsil]" not in out, out
    print("[9] [batafsil: ...] <details> ga o'girildi OK")


def test_batafsil_ichma_ich_va_yarim():
    """Ichma-ich belgi ham, juftsiz belgi ham xabarni buzmaydi."""
    ichki = build_rich_markdown(
        "[batafsil: Tashqi]\nmatn [batafsil: Ichki] ichkari [/batafsil]\n[/batafsil]")
    assert ichki.count("<details>") == 1, ichki
    assert "[batafsil" not in ichki, ichki

    yarim = build_rich_markdown("Javob [batafsil: Yarim qolgan] davomi.")
    assert "<details>" not in yarim and "[batafsil" not in yarim, yarim
    assert "Javob" in yarim and "davomi." in yarim, yarim
    print("[10] ichma-ich va yopilmagan belgi xabarni buzmadi OK")


def test_batafsil_kod_ichida():
    kod = '```python\ns = "[batafsil: x]"\n```'
    out = build_rich_markdown(kod)
    assert out == ('<pre><code class="language-python">'
                   's = "[batafsil: x]"</code></pre>'), out
    assert "<details" not in out, out
    print("[11] kod bloki ichidagi belgi tegilmadi OK")


def test_batafsil_oddiy_matnda():
    """Draft va zaxira yo'lida belgi qalin sarlavhaga aylanadi."""
    out = strip_rich_tokens("Javob [batafsil: Jadval] ichi [/batafsil] oxiri")
    assert "**Jadval**" in out and "[batafsil" not in out, out
    assert "[/batafsil]" not in out and "ichi" in out, out
    print("[12] oddiy yo'lda belgi qalin matnga aylandi OK")


def test_iqtibos_belgisi():
    """`[iqtibos: matn | muallif]` → `<aside>…<cite>…</cite></aside>`."""
    out = build_rich_markdown("Matn.\n\n[iqtibos: Bilim kuch | Frensis Bekon]")
    assert "<aside>Bilim kuch<cite>Frensis Bekon</cite></aside>" in out, out
    assert "[iqtibos" not in out, out
    print("[13] iqtibos belgisi <aside><cite> ga o'girildi OK")


def test_iqtibos_muallifsiz():
    """Muallif ixtiyoriy — `<cite>` umuman qo'yilmaydi, matn escape'lanadi."""
    out = build_rich_markdown("[iqtibos: Muallifsiz <jumla>]")
    assert "<aside>Muallifsiz &lt;jumla&gt;</aside>" in out, out
    assert "<cite>" not in out, out
    print("[14] muallifsiz iqtibos ham ishladi OK")


def test_iqtibos_kod_va_oddiy_yol():
    kod = '```\nx = "[iqtibos: kod ichida]"\n```'
    out = build_rich_markdown(kod)
    assert out == '<pre><code>x = "[iqtibos: kod ichida]"</code></pre>', out
    assert "<aside" not in out, out

    oddiy = strip_rich_tokens("a [iqtibos: Bilim kuch | Bekon] b")
    assert "«Bilim kuch» — Bekon" in oddiy and "[iqtibos" not in oddiy, oddiy
    print("[15] kod ichida tegilmadi, oddiy yo'lda qo'shtirnoqqa aylandi OK")


def test_premium_emoji_matnda():
    """Ma'lum emoji `![ ](tg://emoji?id=...)` ga aylanadi — BO'SH JOY bilan."""
    from core.config import CUSTOM_EMOJI
    out = build_rich_markdown("Salom 🤖 fayl 📄 tayyor.")
    assert f"![ ](tg://emoji?id={CUSTOM_EMOJI['bot']})" in out, out
    assert f"![ ](tg://emoji?id={CUSTOM_EMOJI['file']})" in out, out
    # ⚠️ Alt matnda bo'sh joy SHART: `![](` media blok deb o'qilishi mumkin.
    assert "![](" not in out, out
    print("[16] matndagi emoji premium variantga o'girildi (bo'sh alt) OK")


def test_premium_emoji_tegilmaydigan_joylar():
    """Kod, jadval katagi va `<aside>` — markdown parslanmaydi."""
    kod = '```python\nx = "🤖"\n```'
    kod_out = build_rich_markdown(kod)
    assert "tg://emoji" not in kod_out and "🤖" in kod_out, kod_out

    jadval = build_rich_markdown("| a | 🤖 |\n|---|---|\n| 1 | 📄 |")
    assert "tg://emoji" not in jadval and "🤖" in jadval, jadval

    iqtibos = build_rich_markdown("[iqtibos: Men 🤖 man | Bot]")
    assert "tg://emoji" not in iqtibos and "🤖" in iqtibos, iqtibos
    print("[17] kod, jadval va iqtibos ichida emoji tegilmadi OK")


def test_premium_emoji_chegarasi_va_qaytishi():
    from core.config import TEXT_CUSTOM_EMOJI_MAX
    ko_p = build_rich_markdown("🧠 " * (TEXT_CUSTOM_EMOJI_MAX + 8))
    assert ko_p.count("tg://emoji") == TEXT_CUSTOM_EMOJI_MAX, ko_p.count("tg://emoji")
    assert "🧠" in ko_p, "chegaradan keyingilari oddiy emoji bo'lib qolishi kerak"

    # Premium obuna tugasa — emojisiz variant qayta yuboriladi.
    asl = "Salom 🤖 fayl 📄."
    assert strip_custom_emoji(build_rich_markdown(asl)) == asl
    print("[18] chegara ishladi, emojisiz zaxira variant asl matnni tikladi OK")


def test_tugma_belgisi():
    """`[tugma: Yozuv | url]` → HAQIQIY `<tg-button>`.

    Muammo tarixi: modelning javob matnidan Telegram UI elementiga yo'l
    YO'Q edi — tugmalar faqat kod yozgan joyda paydo bo'lardi. Shuning
    uchun "kodini emas, ko'rinishini ko'rsat" so'roviga model yana matn
    bilan tushuntirardi.
    """
    out = build_rich_markdown("Manba:\n\n[tugma: Saytga o'tish | https://cbu.uz/uz/]")
    assert '<tg-button type="url" url="https://cbu.uz/uz/">' in out, out
    assert "<tg-button-row" in out and "[tugma" not in out, out
    print("[19] [tugma: ...] haqiqiy <tg-button> ga aylandi OK")


def test_tugma_buzuq_va_kod():
    """Noto'g'ri belgi tashlanadi, kod bloki tegilmaydi."""
    yomon = build_rich_markdown("[tugma: Yomon | ftp://x] va [tugma: Havolasiz]")
    assert "<tg-button" not in yomon and "[tugma" not in yomon, yomon
    assert "va" in yomon, yomon

    kod = '```\nx = "[tugma: K | https://a.b]"\n```'
    kod_out = build_rich_markdown(kod)
    assert kod_out == ('<pre><code>x = "[tugma: K | https://a.b]"'
                       "</code></pre>"), kod_out

    oddiy = strip_rich_tokens("Manba [tugma: Sayt | https://cbu.uz] oxiri")
    assert "Sayt: https://cbu.uz" in oddiy and "[tugma" not in oddiy, oddiy
    print("[20] buzuq belgi tashlandi, kod va oddiy yo'l joyida OK")



def test_belgi_ichidagi_bosh_joy():
    """`[ xarita:... ]` — qavsdan KEYIN bo'sh joy bilan yozilgani ham ishlaydi.

    JONLI XATO: bot "Surxondaryo qayerda" savoliga to'g'ri javob berib,
    oxirida `[ xarita:37.2242,67.2783,7 ]` deb YOZDI — va foydalanuvchi
    xarita o'rniga xuddi shu xom qavsni ko'rdi. Regex `\[xarita:` deb
    boshlanardi, model esa promptdagi misolni aynan ko'chirmaydi.
    `[ batafsil: ...]` da yanada yomon edi: ochilish belgisi xom qolib,
    `[/batafsil]` o'chirilardi — javob chala ko'rinardi.

    Promptga "bo'sh joy qo'yma" deb yozish yechim emas: misol allaqachon
    promptda turgan edi. Shuning uchun tekshiruv KODda.
    """
    assert '<tg-map lat="37.2242"' in build_rich_markdown(
        "[ xarita:37.2242,67.2783,7 ]")
    batafsil = build_rich_markdown("[ batafsil: Tarixi ] ichi [ /batafsil ]")
    assert "<details><summary>Tarixi</summary>" in batafsil, batafsil
    assert "</details>" in batafsil and "batafsil]" not in batafsil, batafsil
    assert "<tg-button" in build_rich_markdown("[ tugma: Sayt | https://a.uz ]")
    assert "<aside>" in build_rich_markdown("[ iqtibos: Bilim kuch | Bekon ]")
    # Oddiy yo'l (draft/zaxira xabar) ham xuddi shu belgilarni tozalashi shart
    oddiy = strip_rich_tokens("Joy [ xarita:41.3,69.2,14 ] shu yerda")
    assert "xarita" not in oddiy and "shu yerda" in oddiy, oddiy
    assert strip_image_tokens("a [ rasm:1 ] b [ rasmlar ] c").split() == list("abc")

def test_havola_himoyasi_buzilmadi():
    """`]` istisnosi havola himoyasini BUZMASLIGI kerak (regressiya)."""
    url = "https://uz.kursiv.media/uz/2026-08-20/dollar/"
    yalangoch = build_rich_markdown(f"Havola: {url} va matn")
    assert url in yalangoch and "<tg-time" not in yalangoch, yalangoch

    ichida = build_rich_markdown(f"- [Kursiv]({url})")
    assert url in ichida and "<tg-time" not in ichida, ichida

    aralash = build_rich_markdown(
        "Sana 2026-08-21 [tugma: Ochish | https://a.uz/2026-08-21/x]")
    assert "<tg-time" in aralash.split("<tg-button")[0], aralash
    assert 'url="https://a.uz/2026-08-21/x"' in aralash, aralash
    print("[21] havola himoyasi saqlandi, faqat tugma yopilishi ochildi OK")


def test_jadval_haqiqiy():
    """GFM jadval HAQIQIY <table> ga aylanadi — pseudo-jadval emas."""
    out = build_rich_markdown("| Model | Narxi |\n|---|---|\n| H5 | 300 mln |")
    assert "<table compact>" in out and "<th>Model</th>" in out, out
    assert "<td>300 mln</td>" in out, out
    print("[22] markdown jadval haqiqiy <table> ga aylandi OK")


def test_valyuta_jadvalni_buzmaydi():
    """JONLI NOSOZLIK (2026-09-13): narxli jadval o'qib bo'lmas holga keldi.

    Model CS2 agentlari narxini jadvalga soldi, kataklarda `$85`, `$72`.
    Jadval bosqichi HTML yasagach, matematika bosqichi birinchi `$` ni
    ochuvchi deb o'qidi va keyingi katakdagi `$` gacha bo'lgan HAMMA
    narsani — `</td></tr><tr><td>` teglari bilan birga — `<tg-math>`
    ichiga soldi. O'quvchi katak ichida kursiv shriftda xom HTML ko'rdi.

    Ikkita sabab bor edi va ikkalasi ham shu yerda qo'riqlanadi.
    """
    jadval = ("| Tomon | Agent | Narx |\n|---|---|---|\n"
              "| T | Miami Darryl | $85 |\n| T | Getaway Sally | $72 |")
    out = build_rich_markdown(jadval)
    assert "<tg-math>" not in out, out
    assert "&lt;/td&gt;" not in out, out
    assert "<td>$85</td>" in out and "<td>$72</td>" in out, out
    print("[23] jadval katagidagi narx formulaga aylanmaydi OK")

    # Ikkinchi sabab: `re.S` ochilgan `$` ni butun javob bo'ylab
    # yugurtirardi, ya'ni ro'yxatning 1-bandidagi `$` 3-bandda yopilardi.
    royxat = ("1. Miami Darryl — taxminan $85.\n"
              "2. Getaway Sally — taxminan $72.\n"
              "3. Number K — taxminan $48.")
    out = build_rich_markdown(royxat)
    assert "<tg-math>" not in out, out
    assert out.count("$") == 3, out
    print("[24] narx belgisi qatordan oshib ketmaydi OK")

    # Uchinchi sabab: BIR QATORDA ikki narx. `$5-$10` da birinchi `$` ochib,
    # ikkinchisi yopardi va «5-» kursiv formula bo'lib, `$` lar yo'qolardi.
    # Raqamga TEGIB turgan `$` — narx: formulada `5$…` yoki `…$10` bo'lmaydi.
    for narx in ("Narxi $5-$10 atrofida.", "Narxi 5$-10$ atrofida.",
                 "Kurs: 100$/200$ bo'ladi.", "Tariflar: ($5) va ($7).",
                 "1$=12800 so'm, 100$=1280000 so'm."):
        out = build_rich_markdown(narx)
        assert "<tg-math>" not in out and out.count("$") == 2, f"{narx} -> {out}"
    print("[24a] bir qatordagi ikki narx formulaga aylanmaydi OK")


def test_matematika_hamon_ishlaydi():
    """Tuzatish foydali xususiyatni o'ldirmagan bo'lishi kerak.

    Prompt LaTeX'ni MAJBURIY qiladi va `$` dan boshqa delimiter
    taqiqlangan, ya'ni `$` ni butunlay o'chirib qo'yish mumkin emas —
    faqat valyutadan ajratish mumkin.
    """
    for ifoda in ("$E = mc^2$", "$a^{2} + b^{2} = c^{2}$", r"$\frac{a}{b}$",
                  "$v_{max}$"):
        out = build_rich_markdown(ifoda)
        assert "<tg-math>" in out, f"{ifoda} -> {out}"
    print("[25] haqiqiy formulalar hamon <tg-math> bo'ladi OK")


def test_username_havola():
    """Rich xabar `skip_entity_detection=True` — @username o'zi bosilmaydi.
    «Kim yaratgan?» javobidagi @jumayevou oddiy matn bo'lib qolardi."""
    out = build_rich_markdown("Og'abek Jumayev (@jumayevou) ishlab chiqqan.")
    assert "([@jumayevou](https://t.me/jumayevou))" in out, out
    # Email, kod, mavjud havola, URL, juda qisqa nom — tegilmaydi
    for xom in ("info@vexon.uz ga yozing", "`@decorator` yozing",
                "[@jumayevou](https://t.me/jumayevou)", "https://t.me/jumayevou",
                "@abc qisqa", "```\n@property\n```"):
        assert build_rich_markdown(xom).count("https://t.me/") == xom.count("https://t.me/"), \
            f"{xom!r} -> {build_rich_markdown(xom)!r}"
    print("[27] @username bosiladigan havola, email/kod/havola tegilmaydi OK")

    # Blok matematika ham ishlashda davom etadi.
    assert "<tg-math-block>" in build_rich_markdown("$$a^{2}+b^{2}=c^{2}$$")
    print("[26] blok matematika ishlaydi OK")


def test_jadvaldagi_havola():
    """Jadval katagidagi `[matn](url)` — bosiladigan havola (2026-12-17).

    Himoya URL bilan birga yopuvchi `)` ni (bo'sh joysiz bo'lsa `|` ni ham)
    yutardi: katak ichida xom `[sayt](https://…)` ko'rinardi, bo'sh joysiz
    yozilgan jadval esa umuman jadvalga aylanmasdi."""
    j = "| Nashr | Havola |\n|---|---|\n| Kun.uz | [sayt](https://kun.uz/news) |"
    out = build_rich_markdown(j)
    assert '<a href="https://kun.uz/news">sayt</a>' in out and "[sayt](" not in out, out
    out = build_rich_markdown("|Nashr|Havola|\n|---|---|\n|Kun.uz|[sayt](https://kun.uz/news)|")
    assert "<table" in out and '<a href="https://kun.uz/news">sayt</a>' in out, out
    print("[28] jadval katagidagi havola bosiladi (bo'sh joysiz jadval ham) OK")

    # Qavsli manzil (Vikipediya) butun qoladi — juft qavs URL'ning o'ziniki.
    url = "https://uz.wikipedia.org/wiki/Buxoro_(shahar)"
    out = build_rich_markdown(f"Batafsil: [Buxoro]({url}) haqida.")
    assert f"[Buxoro]({url})" in out, out
    print("[29] qavsli manzil buzilmaydi OK")


def test_sana_va_emoji_xom_chiqmaydi():
    """Sana va emoji o'tishlari keyin ekranlanadigan / xom ko'rinadigan joyga tegmaydi."""
    from services import ai
    out = build_rich_markdown("Buyruq: `date -d 2026-12-16` ni ishga tushiring.")
    assert "`date -d 2026-12-16`" in out and "<tg-time" not in out, out
    print("[30] kod ichidagi sana tegga o'ralmaydi OK")

    out = build_rich_markdown("Jadval:\n\n[tugma: 16.12.2026 jadvali | https://a.uz/x]")
    assert "<tg-button" in out and "16.12.2026 jadvali</tg-button>" in out, out
    print("[31] tugma yozuvidagi sana tugmani yo'q qilmaydi OK")

    manba = ("Javob matni.\n\n📚 Manbalar:\n"
             "- [Kun.uz, 15.12.2026](https://kun.uz/a)\n- [Daryo](https://daryo.uz/b)")
    asl = dict(ai._EMOJI_IDS)
    ai.apply_emoji_pack({**asl, "📚": "222", "✅": "111"})
    try:
        out = build_rich_markdown(manba)
        assert "<blockquote" in out and "Manbalar (2 ta)" in out, out
        assert ">Kun.uz, 15.12.2026</a>" in out and "&lt;tg-time" not in out, out
        print("[32] manbalar: nomdagi sana xom teg bo'lib chiqmaydi, emojili sarlavha ham yig'iladi OK")

        out = build_rich_markdown("Belgi `✅` shunday yoziladi.\n\n[tugma: ✅ Ochish | https://a.uz/x]")
        assert "`✅`" in out and "✅ Ochish</tg-button>" in out, out
        print("[33] kod va tugma ichidagi emoji xom belgiga aylanmaydi OK")
    finally:
        ai.apply_emoji_pack(asl)

    assert "<tg-math>" in build_rich_markdown("Shart: $a<b$ bo'lsa.")
    print("[34] $a<b$ — formula (`<b` teg emas) OK")


if __name__ == "__main__":
    test_jadvaldagi_havola()
    test_sana_va_emoji_xom_chiqmaydi()
    test_url_sanasi_tegilmaydi()
    test_yalangoch_url_ham_himoyalangan()
    test_matndagi_sana_hamon_ishlaydi()
    test_ikkalasi_bir_xabarda()
    test_url_dagi_dollar_belgisi()
    test_kod_bloki_himoyada_qoldi()
    test_yangi_belgilar_tegilmaydi()
    test_kod_ichidagi_tenglik()
    test_batafsil_belgisi()
    test_batafsil_ichma_ich_va_yarim()
    test_batafsil_kod_ichida()
    test_batafsil_oddiy_matnda()
    test_iqtibos_belgisi()
    test_iqtibos_muallifsiz()
    test_iqtibos_kod_va_oddiy_yol()
    test_premium_emoji_matnda()
    test_premium_emoji_tegilmaydigan_joylar()
    test_premium_emoji_chegarasi_va_qaytishi()
    test_tugma_belgisi()
    test_tugma_buzuq_va_kod()
    test_belgi_ichidagi_bosh_joy()
    test_havola_himoyasi_buzilmadi()
    test_jadval_haqiqiy()
    test_valyuta_jadvalni_buzmaydi()
    test_matematika_hamon_ishlaydi()
    test_username_havola()
    print("\nrich_markdown: barcha tekshiruvlar o'tdi (34/34).")
