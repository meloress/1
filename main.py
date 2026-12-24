import asyncio
import os
from aiogram import types, F, Router
from aiogram.filters import CommandStart
from aiogram.methods import DeleteWebhook
from aiogram.types import BotCommandScopeAllPrivateChats, MessageGenerationStopped
from core.loader import dp, bot, logger
from db.database import create_db_pool, create_users_table, create_history_table
from db import database
from core import config
from handlers import admin as admin_module
from handlers.admin import daily as admin_daily
from handlers.helpers import notify_inactive_users
from handlers import messages as messages_module
from handlers.messages import (
    handle_start, handle_text, handle_photo, handle_document, handle_gif, handle_voice,
    handle_location,
    handle_research,
    router as generating_state_router,
)
from handlers.callbacks import handle_retry_callback
from handlers import capabilities
from db.history import init_db
from core.memory import start_cleanup_task
from aiogram.filters import Command
from handlers.profile import handle_profile, vidjet_mw
from db.database import ensure_profile_columns

from handlers.guest import router as guest_router
from handlers.biznes import router as biznes_router
from handlers import biznes as biznes_module
from handlers import biznes_uslub as biznes_uslub_module
from handlers import pro as pro_module
from handlers import digest as digest_module
from handlers.helpers import premium_expiry_watcher, reminder_watcher
from services import ai as ai_service
from services import menu as menu_module
from services import sandbox
from web import start_web_server

general_router = Router(name="general")


async def main():
    await create_db_pool()
    await create_users_table()
    await create_history_table()
    await ensure_profile_columns()
    # ⛔️ Qulfsiz indekslar FON'da: `CONCURRENTLY` jadvalni skanerlaydi va
    # katta jadvalda soniyalab davom etadi. Kutib turilsa bot ham, panel
    # ham o'sha vaqt davomida ishga tushmasdi — indeks esa tezlik uchun,
    # ishlashi uchun emas. Natija logda (`[indeks] …`).
    asyncio.create_task(database.indekslarni_qur())
    await database.load_watch_cache()
    # Business ulanishlari — har `business_message` shu keshdan o'qiydi.
    await database.biznes_keshni_yukla()
    # Bot almashgandan keyin ulanib, `buyruq` rejimida qolib ketgan egalar
    # (2026-10-25). Yiqilsa ham bot ishga tushadi — bu tuzatish, shart emas.
    try:
        n = await database.biznes_almashuvni_tuzat()
        if n:
            logger.info(f"[BIZNES] {n} ta egada eski ulanish sozlamasi ko'chirildi")
    except Exception:
        logger.exception("[BIZNES] almashuvni tuzatish yiqildi")
    # Admin panelida sozlangan kunlik limitlar. Bazadan BIR MARTA
    # o'qiladi va xotiraga qo'yiladi — `daily_limit()` har xabarda
    # chaqiriladi, u yerdan DB so'rovi qilib bo'lmaydi.
    try:
        config.apply_limit_overrides(await database.get_limit_overrides())
        # Avtomat o'chirgichi — panelda qo'yilgan bo'lsa (RAM, har xabarda o'qiladi).
        from handlers import biznes as _biznes
        _av = (await database.get_maintenance()).get("avtomat")
        if _av is not None:
            _biznes.BIZNES_AVTOMAT_OCHIQ = _av
            logger.info(f"[BIZNES] avtomat (panel): {'ochiq' if _av else 'YOPIQ'}")
    except Exception:
        logger.exception("limit sozlamalari yuklanmadi — config'dagi qiymat ishlatiladi")
    # AI javobidagi emojilarni animatsiyali nusxasiga almashtiruvchi paket.
    # BIR MARTA o'qiladi — har xabarda so'rov qilib bo'lmaydi. Xato bo'lsa
    # ichida yutiladi va config'dagi eski ro'yxat qoladi, ya'ni bot
    # emoji tufayli ishga tushmay qolmaydi.
    try:
        await ai_service.load_text_emoji_pack()
    except Exception:
        logger.exception("emoji paketi yuklanmadi — oddiy emoji ishlatiladi")
    # Business'da egasiga ketadigan xabar/tugmalardagi emoji — shu paketdan.
    # Faqat `premium_biznes()` yoqilgan vazifada ishlaydi, boshqa hech narsaga tegmaydi.
    bot.session.middleware(biznes_module.PremiumEmojiMiddleware())
    await init_db()
    asyncio.create_task(start_cleanup_task())

    if not hasattr(dp, "guest_message"):
        logger.error(
            "⚠️ O'rnatilgan aiogram versiyasi Guest Mode (guest_message) ni "
            "qo'llab-quvvatlamaydi. Iltimos, `pip install -U aiogram` orqali "
            "kamida 3.29.0 versiyasiga yangilang, aks holda Guest Mode ishlamaydi."
        )
    else:
        logger.info("✅ Guest Mode (guest_message) aiogram tomonidan qo'llab-quvvatlanadi.")

    # Sandbox kutubxonalari joyidami — hujjat yaratish shularga tayanadi.
    # Yiqilsa bot baribir ishlaydi (tekshiruv hech narsani to'xtatmaydi),
    # lekin sabab logda ANIQ ko'rinadi. Ilgari python-pptx import
    # bo'lmay qolganda model jimgina PDF ga o'tib ketardi.
    # Tarmoq izolyatsiyasi — kutubxona tekshiruvidan OLDIN: u 1-qatlamni
    # o'chirishi mumkin, kutubxonalar esa yakuniy rejimda tekshirilsin.
    # Bot muhiti (token, kalitlar) sandbox kodidan yopiladi — birinchi sandbox
    # ishga tushishidan OLDIN. Natijani haqiqiy sandbox ichidan tekshiramiz.
    sandbox.ota_muhitini_yop()
    # Alohida foydalanuvchi — BIRINCHI: ishlamasa o'chadi, qolgan tekshiruvlar
    # esa yakuniy rejimda o'tsin (aks holda tarmoq sinovi uid nosozligini
    # «seccomp buzdi» deb o'qib, ishlayotgan filtrni o'chirib qo'yadi).
    try:
        hukm = await sandbox.foydalanuvchi_tekshir()
        (logger.info if hukm.startswith("alohida") else logger.warning)(
            f"🔒 [Sandbox] foydalanuvchi: {hukm}")
    except Exception as e:
        logger.warning(f"[Sandbox] foydalanuvchi tekshiruvi bajarilmadi: {e}")
    try:
        logger.info(f"🔒 [Sandbox] tarmoq:{await sandbox.tarmoq_tekshir()}")
    except Exception as e:
        logger.warning(f"[Sandbox] tarmoq tekshiruvi bajarilmadi: {e}")
    try:
        hukm = await sandbox.sirlar_tekshir()
        (logger.error if "OCHIQ" in hukm else logger.info)(f"🔒 [Sandbox] sirlar: {hukm}")
    except Exception as e:
        logger.warning(f"[Sandbox] sirlar tekshiruvi bajarilmadi: {e}")
    try:
        nosozliklar = await sandbox.check_libraries()
        if nosozliklar:
            for satr in nosozliklar:
                logger.error(f"⚠️ [Sandbox] kutubxona ishlamaydi — {satr}")
        else:
            logger.info(f"✅ Sandbox kutubxonalari joyida "
                        f"({len(sandbox.SANDBOX_LIBRARIES)} ta).")
    except Exception as e:
        logger.warning(f"[Sandbox] kutubxona tekshiruvi bajarilmadi: {e}")

    # ═══════════════════════════════════════════════════════════════
    #  ⏹ "TO'XTATISH" TUGMASI (Bot API 10.3)
    # ═══════════════════════════════════════════════════════════════
    # Foydalanuvchi streaming draft ustidagi tugmani bosganda Telegram
    # `stopped_message_generation` update'ini yuboradi.
    #
    # aiogram 3.31.0 bu update turini biladi, ya'ni oddiy observer
    # yetarli. Ro'yxatga olish TARTIBI bu yerda muhim emas — bu alohida
    # observer, `dp.message` zanjiriga umuman tegmaydi. Bundan tashqari
    # handler borligi `resolve_used_update_types()` ga update turini
    # o'zi topish imkonini beradi (pastdagi start_polling'ga qarang).
    @dp.stopped_message_generation()
    async def on_generation_stopped(event: MessageGenerationStopped):
        if not messages_module.request_stop(event.draft_id):
            logger.debug(f"[Stop] noma'lum draft_id={event.draft_id} — "
                         "javob allaqachon tugagan bo'lishi mumkin")

    # ═══════════════════════════════════════════════════════════════
    #  🧩 VIDJET SO'ROVI (Bot API 10.4)
    # ═══════════════════════════════════════════════════════════════
    # Outer middleware uni `event_type` o'qilishidan OLDIN ushlaydi
    # (handlers/profile.py). aiogram 3.31 bu turni bilmasdi; 3.32+ biladi,
    # lekin middleware ikkala holatni o'qiydi — observer'ga ko'chirish shart emas.
    dp.update.outer_middleware(vidjet_mw)

    # ═══════════════════════════════════════════════════════════════
    #  TO'LOV HANDLERLARI — dp.message'ga TO'G'RIDAN-TO'G'RI
    # ═══════════════════════════════════════════════════════════════
    # ⚠️ Bu qatorlarning JOYI JUDA MUHIM. dp.message'ga to'g'ridan-to'g'ri
    # yozilgan handler include_router() bilan qo'shilgan HAR QANDAY
    # routerdan OLDIN ishlaydi.
    #
    # NEGA SHART: handlers/messages.py'dagi busy_handler
    # (@router.message(GeneratingState.generating)) hech qanday kontent
    # filtriga ega emas. Foydalanuvchi savol berib, javob generatsiya
    # qilinayotgan paytda to'lovni yakunlasa, successful_payment xabari
    # o'sha handlerga tushib "Iltimos kuting..." javobini olardi va
    # YO'QOLIB KETARDI — ya'ni PUL OLINIB, PRO BERILMASDI.
    #
    # Xuddi shu sabab texnik ta'til darvozasiga ham tegishli: to'lov
    # ta'til yoqilgan paytda kelsa ham qabul qilinishi shart.
    dp.message.register(pro_module.handle_successful_payment, F.successful_payment)
    dp.pre_checkout_query.register(pro_module.handle_pre_checkout)
    # Oylik obuna o'chirildi / qayta yoqildi / yechish o'tmadi (Bot API 10.2).
    # Alohida update turi — tartib ahamiyatsiz; ro'yxatdan o'tgani
    # `resolve_used_update_types()` ga "subscription" ni qo'shadi.
    dp.subscription.register(pro_module.handle_obuna_ozgardi)

    # ⚠️ Admin handlerlari TO'LOVDAN KEYIN. Ular ham `dp.message` da va
    # ichida kontent filtrisiz FSM holati bor (report: ODDIY foydalanuvchi
    # «Adminga xabar» bosib, keyin to'lasa successful_payment o'sha yerga
    # tushib yo'qolardi — pul olinib, Pro berilmasdi).
    admin_module.register_admin_handlers(dp, bot)

    # Navbatchi ulash (/navbat_api, /navbat_ulash, /navbat_uzish, QR'dan keyingi
    # parol) — FAQAT superadmin (`navbatchi.egami` filtri). AI'dan OLDIN:
    # aks holda parol GPT'ga savol bo'lib ketardi. Begona uchun filtr o'tkazmaydi.
    from handlers import navbatchi as _navbatchi
    _navbatchi.royxatdan_otkaz(dp)

    # FSM holatlari ham oddiy AI handlerlaridan oldin turishi kerak, aks
    # holda "kimga sovg'a qilay?" javobi GPT'ga savol bo'lib ketardi.
    dp.message.register(pro_module.process_gift_recipient,
                        pro_module.GiftStates.waiting_for_recipient)
    dp.message.register(pro_module.process_promo_code,
                        pro_module.PromoStates.waiting_for_code)
    # Karta to'lovi cheki — faqat rasm/fayl: aks holda chek GPT'ga «rasm
    # tahlili» bo'lib ketardi. Matn bu holatda ham odatdagidek AI'ga.
    dp.message.register(pro_module.process_karta_chek, pro_module.KartaStates.chek,
                        F.photo | F.document)
    # Xuddi shu, lekin FSM deployda yo'qolgan bo'lsa: bazada kutayotgan so'rov.
    dp.message.register(pro_module.process_karta_chek_bazadan,
                        F.photo | F.document, F.chat.type == "private")
    dp.message.register(digest_module.process_digest_topics,
                        digest_module.DigestStates.waiting_for_topics)
    # Xuddi shu, lekin FSM deployda yo'qolgan bo'lsa: mavzu so'roviga reply.
    dp.message.register(digest_module.process_digest_topics, F.text,
                        digest_module.mavzu_javobimi)
    # /biznes: bilim matni va loyiha tahriri. Shu yerda bo'lmasa, egasi
    # yozgan narxlar ro'yxati GPT'ga savol bo'lib ketardi.
    dp.message.register(biznes_module.process_bilim,
                        biznes_module.BiznesStates.bilim)
    dp.message.register(biznes_uslub_module.process_uslub,
                        biznes_uslub_module.UslubStates.qoidalar)
    dp.message.register(biznes_module.process_tahrir,
                        biznes_module.BiznesStates.tahrir)
    dp.message.register(biznes_module.process_vaqt,
                        biznes_module.BiznesStates.vaqt)
    dp.message.register(biznes_module.process_profil,
                        biznes_module.BiznesStates.profil)

    async def non_admin_predicate(message: types.Message):
        try:
            return not await database.is_admin(message.from_user.id)
        except Exception:
            return False

    async def maintenance_gate(message: types.Message):
        try:
            notice = await database.get_maintenance_notice_for(message.from_user.id)
        except Exception:
            return False
        return {"maintenance_notice": notice} if notice else False

    async def handle_maintenance_notice(message: types.Message, maintenance_notice: str):
        # ⚠️ `parse_mode=None` — matnni admin panelda YOZADI, bot esa
        # standart HTML rejimida. «Bot < 1 soat ichida qaytadi» kabi matn
        # HTML sifatida rad etilardi va ta'til paytida HECH KIM javob
        # olmasdi. Panel ham buni aytadi: matn formatlashsiz yuboriladi.
        await message.answer(maintenance_notice, parse_mode=None)

    general_router.message.register(handle_start, CommandStart())
    general_router.message.register(handle_profile, Command("profile"))
    # /help — /profile bilan bir xil mantiq: faqat o'qiydi, hech narsa
    # sarflamaydi, shuning uchun texnik ta'til darvozasidan OLDIN turadi.
    # Ta'til paytida ham "bot nima qila oladi" savoliga javob bo'lgani
    # yaxshi.
    general_router.message.register(capabilities.handle_help, Command("help"))
    # Texnik ta'til yoqilganda AI javob handlerlaridan OLDIN ishga tushishi shart —
    # aks holda oddiy foydalanuvchi xabari baribir GPT'ga yuborilib ketadi.
    general_router.message.register(
        handle_maintenance_notice, F.text | F.photo | F.document | F.voice | F.video_note
        | F.audio | F.location, maintenance_gate
    )
    # /pro, /promo, /gift ATAYLAB maintenance darvozasidan KEYIN: texnik
    # ta'til paytida o'chirilgan botga obuna sotish — refund manbai.
    # (/profile esa yuqorida qoladi — profilni o'qish zararsiz.)
    # ⚠️ handle_text (F.text) dan OLDIN — u noma'lum /buyruqlarni ham
    # yutadi va /research GPT'ga oddiy savol bo'lib ketardi.
    general_router.message.register(handle_research, Command("research"))
    general_router.message.register(digest_module.handle_digest, Command("kunlik"))
    general_router.message.register(pro_module.handle_pro, Command("pro"))
    general_router.message.register(pro_module.handle_promo, Command("promo"))
    general_router.message.register(pro_module.handle_gift, Command("gift"))
    # /biznes — Pro sozlamasi, shuning uchun ta'til darvozasidan KEYIN
    # (/pro, /kunlik bilan bir qatorda).
    general_router.message.register(biznes_module.handle_biznes, Command("biznes"))
    general_router.message.register(biznes_module.handle_mijozlar, Command("mijozlar"))
    general_router.message.register(handle_text, F.text, non_admin_predicate)
    general_router.message.register(handle_photo, F.photo, non_admin_predicate)
    # ⚠️ handle_document dan OLDIN: Telegram GIF'ga `document` ni ham to'ldiradi.
    general_router.message.register(handle_gif, F.animation, non_admin_predicate)
    general_router.message.register(handle_document, F.document, non_admin_predicate)
    general_router.message.register(handle_voice, F.voice | F.video_note | F.audio,
                                    non_admin_predicate)
    # ⚠️ handle_unsupported (pastda) F.location ni ham ushlaydi, shuning
    # uchun bu QATOR UNDAN YUQORIDA turishi SHART — aks holda lokatsiya
    # yana «Joylashuv bilan ishlay olmayman» kartochkasiga tushib ketadi.
    general_router.message.register(handle_location, F.location, non_admin_predicate)
    # ⚠️ ENG OXIRIDA: bu handler qo'llab-quvvatlanmagan turlarni (video,
    # stiker, GIF...) ushlaydi va u YUQORIDAGILARDAN KEYIN turishi shart —
    # aks holda o'zi ushlaydigan turlar ro'yxati kengayib ketsa, oddiy
    # rasm/hujjat oqimini bosib qolishi mumkin.
    general_router.message.register(
        capabilities.handle_unsupported,
        F.video | F.sticker | F.contact | F.poll,
        non_admin_predicate,
    )
    dp.include_router(guest_router)
    # Telegram Business. TARTIB BU YERDA MUHIM EMAS: business update'lari
    # (`business_message`, `business_connection`) `dp.message` zanjiridan
    # umuman o'tmaydi — to'lov, FSM va maintenance tartibiga ta'siri yo'q.
    # Ta'til tekshiruvi handler ichida (handlers/biznes.py::_bajar).
    dp.include_router(biznes_router)
    # GeneratingState uchun spam-guard (busy_handler) ODDIY handlerlardan
    # OLDIN ro'yxatdan o'tishi SHART — aks holda javob kutilayotganda
    # kelgan yangi xabar to'g'ridan-to'g'ri handle_text/photo/... ga tushib,
    # parallel ikkinchi so'rov boshlab yuborardi.
    dp.include_router(generating_state_router)
    dp.include_router(general_router)

    dp.callback_query.register(handle_retry_callback, lambda q: q.data and q.data.startswith("retry:"))
    dp.callback_query.register(pro_module.handle_pro_callback,
                               lambda q: q.data and q.data.startswith("pro:"))
    dp.callback_query.register(digest_module.handle_digest_callback,
                               lambda q: q.data and q.data.startswith("dg:"))
    dp.callback_query.register(capabilities.handle_capabilities_callback,
                               lambda q: q.data and q.data.startswith("cap:"))
    dp.callback_query.register(biznes_module.handle_biznes_callback,
                               lambda q: q.data and q.data.startswith("bz:"))
    dp.callback_query.register(messages_module.handle_tinglash,
                               lambda q: q.data == messages_module.TINGLASH_CB)
    dp.callback_query.register(messages_module.handle_yangi_suhbat_callback,
                               lambda q: q.data == messages_module.YANGI_SUHBAT_CB)
    # Ulashish uchun inline rejim (@BotFather /setinline). Yoqilmagan bo'lsa
    # bu handlerga hech qachon update kelmaydi — zarari yo'q.
    dp.inline_query.register(pro_module.handle_inline_share)
    asyncio.create_task(notify_inactive_users())
    asyncio.create_task(premium_expiry_watcher())
    asyncio.create_task(reminder_watcher())
    asyncio.create_task(digest_module.daily_digest_watcher())
    # Admin paneli: kunlik hisobot va rejalashtirilgan tarqatma.
    asyncio.create_task(admin_daily.daily_report_watcher())
    asyncio.create_task(admin_daily.scheduled_broadcast_watcher())
    # Ogohlantirishlar: panel tortib olish rejimida, kunlik
    # hisobot esa ertalab keladi — bu ikkalasining orasidagi
    # oynani yopadi (xatolar to'lqini va «bot jim»).
    asyncio.create_task(admin_daily.alert_watcher())
    # Pul olingan, Pro berilmagan to'lovlar — Telegram'ning o'z ro'yxatidan.
    asyncio.create_task(pro_module.stars_solishtir_watcher())
    # Karta: chek yubormaganga eslatma, vaqti tugaganda «adminga yozing».
    asyncio.create_task(pro_module.karta_watcher())
    # Avtomatik texnik ta'til: o'zi yoqqanini tuzalgach o'zi o'chiradi.
    from services import avto_tatil
    asyncio.create_task(avto_tatil.kuzatuvchi())
    # Deploydan keyin: uzilgan javoblar egasiga «Qayta so'rash» + o'zini tekshirish.
    from handlers import tiklanish
    asyncio.create_task(tiklanish.ishga_tushganda())
    # Tug'ilgan kun tabrigi (profilda ochiq sana, yiliga bir marta). Faqat Railway.
    from handlers import tugilgan_kun
    asyncio.create_task(tugilgan_kun.kuzatuvchi())
    # Javob tezligi bazaga (panel → Tizim). Faqat Railway'da — lokal `.env`
    # production bazasiga qaraydi va lokal vaqtlar statistikani buzardi.
    if tiklanish.RAILWAYDA:
        from core import olchov
        olchov.saqlovchi(database.javob_vaqti_yoz)
    # Telegram Business (REJA.md 4.1): kunlik kartoteka va tozalash. «Javob
    # kutmoqda» ogohlantirishi 2026-10-06 da egasining so'rovi bilan o'chirildi.
    asyncio.create_task(biznes_module.biznes_hisobot_watcher())

    # Web admin panel (Mini App). Bot jarayonining ICHIDA — limit va
    # kuzatuv sozlamalari RAM keshida yashaydi, alohida jarayon ularni
    # yangilay olmasdi (REJA.md 3.1).
    # ⚠️ Panel ko'tarilmasa ham bot ishlashda davom etadi: port band
    # bo'lsa yoki fayl yetishmasa, bu yerda to'xtaydi.
    try:
        await start_web_server()
    except Exception:
        logger.exception("web panel ko'tarilmadi — bot panelsiz davom etadi")

    # Referal va sovg'a havolalari (t.me/<username>?start=ref_...) uchun
    # bot username'i kerak — Telegram'dan bir marta so'raymiz.
    try:
        me = await bot.get_me()
        pro_module.BOT_USERNAME = me.username or ""
        # Guest statusidagi aylanuvchi logo emoji — fonda, ishga tushishni
        # kutdirmaydi (birinchi marta to'plam yaratiladi, keyin faqat o'qiladi).
        from handlers import guest as guest_module
        asyncio.create_task(messages_module.logo_emojini_tayyorla(me.username or ""))
        # ⛔️ INLINE REJIM ATAYLAB O'CHIQ — YOQMANG.
        # Jonli sinov (2026-09-10): /setinline yoqilganda GUEST MODE
        # ISHLAMAY QOLADI. Telegram "@bot savol" ni inline so'rov deb
        # oladi, yuborish tugmasi yo'qoladi, ekran aylanib turib oxirida
        # "x" beradi va xabar botga UMUMAN yetib bormaydi.
        # Ilgari bu yerda "yoqing" degan ogohlantirish turardi va u
        # noto'g'ri edi — endi teskarisi: YOQILGAN bo'lsa ogohlantiramiz.
        # Ulashish tugmasi inline'siz ham ishlaydi (t.me/share/url
        # zaxirasi) — faqat xabar tugmasiz, tekis matn bo'ladi.
        # Bot API 10.5 (`setMySettings`) dan beri bot uni O'ZI o'chiradi —
        # ogohlantirish yetmasdi: odam logni o'qiguncha guest mode o'lik edi.
        pro_module.INLINE_ENABLED = bool(me.supports_inline_queries)
        if pro_module.INLINE_ENABLED:
            try:
                await bot.set_my_settings(supports_inline_queries=False)
                pro_module.INLINE_ENABLED = False
                logger.warning("⚠️ Inline rejim YOQILGAN edi — Guest Mode'ni buzadi, "
                               "o'chirildi (setMySettings).")
            except Exception as e:
                logger.error(f"⚠️ Inline rejim YOQILGAN va o'chirilmadi ({e}) — guest mode "
                             "ishlamaydi: @BotFather → /setinline o'chiring.")

        # ── MAVZU (topic) REJIMI ────────────────────────────────────
        # Bu @BotFather Mini App'dagi tugma, koddan yoqib bo'lmaydi —
        # bot uni faqat O'QIY oladi. Bayroq javob matnini tanlash uchun
        # kerak: mavzu ocholmaydigan odamga "yangi mavzu oching" deyish
        # bajarilmaydigan maslahat bo'lardi.
        #
        # ⚠️ INLINE DARSI SHU YERDA HAM AMAL QILADI: BotFather tugmasi
        # bir marta guest mode'ni o'ldirgan. Prod botda yoqishdan oldin
        # sinov botida to'liq sinang — ayniqsa sendRichMessageDraft
        # mavzu ichida ishlashini (butun jonli oqim shunga qurilgan).
        messages_module.TOPICS_ENABLED = bool(
            getattr(me, "has_topics_enabled", False))
        logger.info(
            f"Mavzu (topic) rejimi: "
            f"{'YOQILGAN' if messages_module.TOPICS_ENABLED else 'o‘chiq'}; "
            f"foydalanuvchi mavzu ocha oladimi: "
            f"{bool(getattr(me, 'allows_users_to_create_topics', False))}")
        # ── Mavzuni BOT ochadi, foydalanuvchi emas (Bot API 10.5) ─────────
        # ⚠️ Jonli (prod, 10-28..11-25): foydalanuvchi mavzudan tashqarida
        # yozgan HAR xabarga Telegram yangi mavzu ochardi — 64 kishida 608
        # ta, bittasida 127 ta; har biri xotirasiz «suhbat». Ochish yopilsa
        # (Tramplin'da sinaldi, 2026-11-25) xabar mavzusiz umumiy oqimga
        # tushadi, bot ochgan mavzularda yozish ishlaydi, «+» yo'qoladi.
        # Yangi suhbat — `/new` va «🆕 Yangi suhbat» tugmasi
        # (`messages.yangi_suhbat_och`). Yon panel — ChatGPT'dagi suhbatlar
        # ro'yxati. Faqat mavzu rejimi YOQILGAN botda: rejimni o'zi yoqmaydi.
        if messages_module.TOPICS_ENABLED:
            kerak = {}
            if getattr(me, "allows_users_to_create_topics", False):
                kerak["allows_users_to_create_topics"] = False
            if not getattr(me, "has_topic_sidebar", False):
                kerak["has_topic_sidebar"] = True
            if kerak:
                try:
                    await bot.set_my_settings(**kerak)
                    logger.info(f"Mavzu sozlamalari qo'yildi: {kerak}")
                except Exception as e:
                    logger.warning(f"Mavzu sozlamalari qo'yilmadi ({kerak}): {e}")
    except Exception as e:
        logger.warning(f"get_me() muvaffaqiyatsiz — referal havolalari ishlamaydi: {e}")

    # Bepul buyruqlar ro'yxati — HAMMA shaxsiy chat uchun standart. Pro
    # buyruqlari services/menu.py'da chat darajasida shu ro'yxat USTIDAN
    # yoziladi, chunki Telegram'da aniqroq qamrov ustun turadi. Shu sababli
    # /start uchun alohida bazaga murojaat qilish shart emas: yangi
    # foydalanuvchi birinchi soniyadanoq menyuni ko'radi.
    try:
        await bot.set_my_commands(menu_module.COMMON_COMMANDS,
                                  scope=BotCommandScopeAllPrivateChats())
    except Exception as e:
        logger.warning(f"Buyruqlar menyusi qo'yilmadi: {e}")

    # Eski bot (@uzchatgptaibot) — faqat yangi botga yo'naltiradi
    # (handlers/eski_bot.py). getMe'dan KEYIN: xabar yangi botning
    # username'ini o'qiydi.
    # ⛔️ Token bir xil bo'lsa ishga tushirilmaydi: bitta tokenda ikki polling
    # TelegramConflictError beradi va ASOSIY bot update'larni yo'qotadi.
    eski_token = os.getenv("ESKI_BOT_TOKEN", "").strip()
    if eski_token and eski_token != config.BOT_TOKEN:
        from handlers import eski_bot
        asyncio.create_task(eski_bot.ishga_tushir(eski_token))
    elif eski_token:
        logger.warning("ESKI_BOT_TOKEN = BOT_TOKEN — eski bot ishga tushirilmadi")

    # Navbatchi — egasining O'Z akkauntidan guruhda javob (handlers/navbatchi.py).
    # USERBOT_* sozlamasi bo'lmasa o'zi jim qaytadi.
    from handlers import navbatchi
    asyncio.create_task(navbatchi.ishga_tushir())

    # ⛔️ Kutib turgan update'lar TASHLANMAYDI. Ilgari bu yerda ularni o'chiradigan
    # bayroq turardi: bot o'chiq turgan (deploy, qulash, Railway qayta ishga
    # tushirishi) paytda kelgan HAMMA narsa yo'qolardi — jumladan
    # `successful_payment`: pul olingan, Pro berilmagan, odamga bir og'iz gap
    # yo'q; karta cheki va admin «Tasdiqlash»i ham. Telegram ularni 24 soat
    # saqlab, o'zi qayta beradi; to'lov takrori xavfsiz (`charge_id` UNIQUE),
    # eskirgan guest so'rovi va tugma o'z handlerida jim rad etiladi. Bot
    # tiklangach kutib qolgan savollarga kech bo'lsa ham javob beradi — jim
    # qolgandan yaxshi.
    await bot(DeleteWebhook(drop_pending_updates=False))

    # allowed_updates ro'yxatdan o'tgan handlerlardan chiqariladi.
    # `stopped_message_generation` uchun endi haqiqiy observer bor, ya'ni
    # u ro'yxatga o'zi tushadi — qo'lda qo'shish kerak emas.
    try:
        # `widget_query` — qo'lda: uni `dp.widget_query` handleri emas,
        # yuqoridagi middleware ushlaydi, shuning uchun resolve_used_update_types
        # uni ro'yxatga qo'shmaydi; ro'yxatda bo'lmasa Telegram uni yubormaydi.
        await dp.start_polling(bot, allowed_updates=[
            *dp.resolve_used_update_types(), "widget_query"])
    finally:
        await _yopish()


async def _yopish() -> None:
    """SIGTERM'dan keyin: ochiq qolgan sessiyalar va eski bot poller'i.

    Usiz har deployda logda «Unclosed client session» (2026-11-05 gacha 13
    marta) va eski bot jarayon o'lguncha polling qilardi. Har biri alohida
    va 5 s bilan cheklangan — bittasi osilsa ham boshqalari yopiladi, Railway
    esa konteynerni kutib turmaydi."""
    from handlers import eski_bot, guest, navbatchi
    # Biznes buferlari BIRINCHI: kutayotgan mijoz xabari faqat RAM'da — tarixga
    # yozilmasa deploy uni izsiz yo'qotadi (javob yo'q, «javob kutmoqda»da ham yo'q).
    for nom, fn in (("biznes buferlari", biznes_module.buferlarni_saqla),
                    ("eski bot", eski_bot.toxtat),
                    ("navbatchi", navbatchi.toxtat_hammasi),
                    ("matn sessiyasi", messages_module.close_http_session),
                    ("mehmon sessiyasi", getattr(guest, "close_http_session", None))):
        if fn is None:
            continue
        try:
            await asyncio.wait_for(fn(), timeout=5)
        except Exception as e:
            logger.warning(f"[To'xtash] {nom} yopilmadi: {e}")


if __name__ == "__main__":
    asyncio.run(main())
