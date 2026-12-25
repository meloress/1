import time
import asyncio
import base64
from aiogram.types import CallbackQuery
from core.config import (MAX_MANUAL_RETRIES, MAX_AUTO_RETRIES, AUTO_BACKOFFS, USER_COOLDOWN,
                         message_cost, pick_reasoning_effort)
from core.loader import logger, bot
from core.memory import (
    failed_requests, user_last_action_ts,
    set_ongoing, is_ongoing, release_ongoing,
    clear_failed_request
)
from db import database
from services.ai import get_gpt_reply, safe_update_history, _to_jpeg
from handlers.helpers import make_retry_keyboard, mavzu_kwargs
from services.savol_tili import holat_tilini_qoy

from handlers.messages import (process_stream_draft, _check_quota, _is_pro, _refund_quota,
                               _vidjet_royxati, _get_pending_file, _sanoqni_qaytar,
                               _PHOTO_EXTENSIONS,
                               _send_limit_reached_message, _send_output_files)

# --------------------------------------------------
# 1. RETRY HANDLER (Qayta urinish)
# --------------------------------------------------
async def handle_retry_callback(query: CallbackQuery):
    # ⚠️ query.answer() — BIR MARTA. Ilgari boshida bo'sh answer() turardi,
    # keyingi ogohlantirishlar (kuting, urinish tugadi) esa ikkinchi javob
    # bo'lgani uchun Telegram rad etardi — foydalanuvchi hech narsa ko'rmasdi.
    data = query.data or ""
    try:
        chat_id = int(data.split(":", 1)[1])
    except (IndexError, ValueError):
        await query.answer("Noto'g'ri so'rov.", show_alert=True); return

    fr = failed_requests.get(chat_id)
    if not fr:
        await query.answer()
        try: await query.message.edit_text("⚠️ Qayta yuborish uchun ma'lumot topilmadi.")
        except Exception: pass
        return

    user_id = query.from_user.id
    if fr.get("user_id") != user_id:
        await query.answer("Faqat so'rovni yuborgan foydalanuvchi qayta so'rashi mumkin.", show_alert=True); return

    now = time.time()
    if now - user_last_action_ts.get(user_id, 0) < USER_COOLDOWN:
        await query.answer(f"Iltimos, {USER_COOLDOWN} soniya kuting.", show_alert=True); return
    user_last_action_ts[user_id] = now

    if fr["attempts_manual"] >= MAX_MANUAL_RETRIES:
        await query.answer("Maksimal urinish tugadi.", show_alert=True); return

    if is_ongoing(chat_id):
        await query.answer("Jarayon ketmoqda..."); return

    # ⚠️ TEXNIK TA'TIL. Darvoza (main.py) faqat xabarlarni to'sadi — tugma
    # esa undan o'tib, yopiq botda modelni chaqiraverardi; deploydan keyingi
    # o'zini tekshirish aynan shu tugmalarni tarqatadi.
    tatil = await database.get_maintenance_notice_for(user_id)
    if tatil:
        await query.answer(str(tatil)[:190], show_alert=True); return

    prompt = fr.get("prompt")
    # MAVZU (topic): so'rov qaysi mavzuda yiqilgan bo'lsa, o'sha yerda
    # qayta ishlanadi. Busiz javob ekranda mavzuda ko'rinib, TARIXGA
    # chatning asosiy oqimiga yozilardi — model keyingi savolda o'z
    # javobini ko'rmasdi va bu hech qayerda xato bermasdi.
    thread_id = fr.get("thread_id") or 0
    if not prompt:
        await query.answer()
        await bot.send_message(chat_id, "⚠️ So'rov topilmadi.",
                               **mavzu_kwargs(thread_id)); return

    # HUJJAT xatosidan keyingi urinish (`tarix` faqat o'sha yo'lda to'ladi). So'rov matni «fayl sandbox'da turibdi» / «rasm ko'rinib
    # turibdi» deydi — fayl biriktirilmasa model yo'q narsani ochishga urinadi
    # yoki taxmin qiladi. Fayl eslab qolinmagan bo'lsa (10 daqiqa o'tgan,
    # deploy) so'rov yuborilmaydi: odam faylni qayta tashlaydi, ball ketmaydi.
    tarix_savol = fr.get("tarix") or prompt
    fayl_kw: dict = {}
    if fr.get("tarix"):
        eslangan = _get_pending_file(chat_id, thread_id)
        if not eslangan or eslangan["name"] not in prompt:
            await query.answer("Fayl xotiradan chiqib ketgan — uni qayta yuboring.",
                               show_alert=True)
            clear_failed_request(chat_id)
            try: await query.message.edit_reply_markup(reply_markup=None)
            except Exception: pass
            return
        fayl_kw = {"input_file_bytes": eslangan["bytes"], "input_filename": eslangan["name"]}
        if eslangan["name"].lower().endswith(_PHOTO_EXTENSIONS):
            jpeg = await asyncio.to_thread(_to_jpeg, eslangan["bytes"])
            if jpeg:
                fayl_kw["input_image"] = [base64.b64encode(jpeg).decode("utf-8")]

    # Asl so'rovning bali xato bo'lganda QAYTARILGAN — qayta urinish ham
    # oddiy so'rovdek yechiladi, aks holda «Qayta so'rash» tekin kanal edi.
    cost = message_cost("text", pick_reasoning_effort(prompt))
    quota = await _check_quota(user_id, cost)
    if not quota["allowed"]:
        await query.answer()
        await _send_limit_reached_message(query.message, quota, feature="text", query=query)
        return

    await query.answer()
    set_ongoing(chat_id)
    fr["attempts_manual"] += 1
    fr["last_attempt_ts"] = now

    try: await query.message.edit_reply_markup(reply_markup=None)
    except Exception: pass

    # Faqat odamning oldingi tili: `prompt` ichida o'zbekcha izohlar bor.
    holat_tilini_qoy(user_id)
    success = False
    toxtatildi = False
    for attempt_idx in range(MAX_AUTO_RETRIES):
        if attempt_idx > 0:
            wait = AUTO_BACKOFFS[min(attempt_idx - 1, len(AUTO_BACKOFFS) - 1)]
            await asyncio.sleep(wait)

        try:
            fr["attempts_auto"] += 1
            # Oddiy matn yo'li bilan BIR XIL parametrlar: ilgari faqat
            # (chat_id, prompt) berilardi — Pro odam bepul model va
            # vositalarsiz javob olardi, rasm va fayl umuman yo'q edi.
            images: list = []
            output_files: list = []
            quota_box: list = []
            toxtadi: list = []
            vidjetlar = _vidjet_royxati(query.message)
            stream_gen = get_gpt_reply(chat_id, prompt, user_id=user_id,
                                       output_files=output_files,
                                       file_quota_out=quota_box,
                                       images_out=images, vidjet_out=vidjetlar, is_pro=_is_pro(quota),
                                       tg_name=query.from_user.full_name,
                                       thread_id=thread_id, **fayl_kw)

            try:
                reply = await process_stream_draft(query.message, stream_gen, images=images,
                                                   vidjetlar=vidjetlar, toxtadi=toxtadi)
            finally:
                # «To'xtatish» va xatoda ham: natija bermagan kunlik sanoq qaytadi.
                await _sanoqni_qaytar(quota_box)
            if output_files:
                # Javob matni ALLAQACHON ekranda: fayl yuborish yiqilsa butun
                # so'rovni qaytadan boshlash javobni ikki marta yozardi.
                try:
                    await _send_output_files(chat_id, output_files, thread_id)
                except Exception as e:
                    logger.warning(f"[Retry] fayl yuborilmadi: {e}")
                    if not reply:
                        raise

            if not reply and not output_files:
                if toxtadi:
                    # ⚠️ Bo'sh javob — XATO EMAS, odam «To'xtatish»ni bosdi.
                    # Ilgari bu ham «yiqildi» deb sanalib, to'xtatilgan so'rov
                    # yana ikki marta o'zi boshlanardi.
                    toxtatildi = True
                    break
                raise ValueError("Bosh javob qaytdi")

            if reply:
                # Savol HAM yoziladi: faqat javob yozilsa, model keyingi
                # xabarda savolsiz javobni ko'rardi. Hujjatda — qisqa qator:
                # to'liq so'rov faylning 15 000 belgili matnini olib yuradi.
                try:
                    await safe_update_history(chat_id, tarix_savol, role="user",
                                              thread_id=thread_id)
                    await safe_update_history(chat_id, reply, role="assistant",
                                              images=images, thread_id=thread_id)
                except Exception: pass

            success = True
            break
        except TimeoutError as e:
            # Uzoq kutishdan keyin o'zi yana ikki marta kutmaydi (3 × 180 s) —
            # odamda tugma bor, xohlasa qayta bosadi.
            logger.warning(f"Retry timeout: {e}")
            break
        except Exception as e:
            logger.exception(f"Retry failed: {e}")

    release_ongoing(chat_id)
    if success:
        clear_failed_request(chat_id)
    elif toxtatildi:
        # Hech narsa yetmadi — ball qaytadi, tugma joyiga qo'yiladi.
        await _refund_quota(user_id, cost, quota)
        try:
            await query.message.edit_reply_markup(
                reply_markup=make_retry_keyboard(chat_id, attempts=fr["attempts_manual"]))
        except Exception: pass
    else:
        await _refund_quota(user_id, cost, quota)
        fr["last_attempt_ts"] = time.time()
        try:
            kb = make_retry_keyboard(chat_id, attempts=fr["attempts_manual"])
            await query.message.edit_text("❌ Javob olinmadi.", reply_markup=kb)
        except Exception: pass
