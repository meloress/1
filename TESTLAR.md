# TESTLAR.md

What each `tests/test_*.py` guards and which check is its sharpest. Moved out of
`CLAUDE.md` «Commands» on 2026-10-28; how to run the suite, and the `tests/_manba.py` rule,
stayed there.

## Structural guards and their sharpest checks

Some are structural guards rather than feature tests, and they earn their keep on refactors:

- `test_takroriy_def.py` — no two `def`s with one name in a module or class. Python lets
  the second silently replace the first; `_mijoz_nomi` written twice in the 3 000-line
  `handlers/biznes.py` broke `/mijozlar` with every test green.
- Structural tests find tables by name with regex, so **never give a new column the name
  of an existing table** — the `biznes_chat` column made `test_biznes_owner.py` fire on a
  query that was fine.

- `test_capabilities.py` — `/help` and `open_capabilities` (one text, `capabilities.SECTIONS`)
  promise only what the bot does. 17 (2026-11-25): with widgets off (`VIDJET_YOQIQ`) no section
  promises a card or a tappable quiz — the model read «karta chiqadi» from it while users got
  plain text; the voice ~1-minute cap and guest mode's `/start` requirement are stated.
- `test_egasi.py` — the bot's owner is recognised **only by code** (2026-11-27):
  `_memory_context()` adds `EGASI_BLOKI` for a `superadmins` Telegram ID and for nobody
  else — not for a stranger with the same name (2), not on a database error (4). 5: the
  prompt's IDENTITY names the same `[EGASI TASDIQLANGAN]` tag as the only proof, so a
  "men egangman" message, Telegram name or remembered fact never counts. Live check:
  `eval_chat.py ega`.
- `test_yangi_suhbat.py` — the bot opens a new conversation (topic), the user cannot. 2:
  after compression a Pro chat is **not** reminded every 20 messages; 7: `/new` opens a
  topic and does **not** clear the old one; 12: startup closes user topic creation and
  never touches `has_topics_enabled`; 15-16: a topic is **not** wiped after 24 h idle, the
  topicless flow is.
- `test_flood.py` — `core.loader.FloodKutish`: a 429 on a send method waits and re-sends
  (live: 11 answer parts and 2 files lost in one second, 2026-11-20). Sharpest: 3-4 (an edit
  or `getUpdates` is **not** held) and 9 (a timeout is **not** re-sent: it may have arrived).
  10: the bot token is masked in every log line, traceback included (live 2026-12-10: an
  aiohttp error carried `…/bot<TOKEN>/answerGuestQuery` into the Railway log).
- `test_streaming.py` 12 — the reply draft is closed with empty markdown **after** the final
  message (live: a «Sal ✍️» ghost next to the real «Salom…» answer).
- `test_file_task_loop.py` 11 — the last assistant reply reaches the sandbox as
  `oldingi_javob.md`; 12 — after a search the «call `start_file_task`» rule is in the
  synthesis prompt only where the file tool exists (never in guest).
- `test_guest_reply.py` 19 — an expired guest query (placeholder refused «query is too old»)
  never reaches the model and refunds the points: nothing can be delivered through it.
- `test_inactive.py` — «Sog'indik»: 21 fixed texts, the model is never called (check 8), and
  check 11 stops it after the 21st and resets on return.
- `test_alifbo.py` — a Latin question never gets a mixed-script answer (`messages._alifbo`):
  the live `rahmat` reply is converted. The sharpest checks are 3 and 4: «kirillda yoz» and a
  Russian quote without ўғқҳ stay Cyrillic. Check 13 (2026-12-24): a word that slips into
  Cyrillic halfway («kamayса») is converted even without ўғқҳ, but not for a Cyrillic question.
- `test_ovoz_matni.py` — Uzbek text for edge-tts (numbers, units, dates, apostrophes as
  words). Sharpest checks: 2 and 4a (the exact phrases Madina misread live; 4a has the phone
  number that was read as a thousand), 6 (Gemini still gets the raw text, except a price:
  «$100» reaches both voices as «100 dollar», a formula's `$` reaches neither) and 7 (`[ ]`,
  bullets and a table's `|---|` row are never read by any voice; «→» becomes a comma).
- `test_tinglash.py` — the 🔊 icon under a reply. Sharpest checks: 3 (a received rich message:
  code, sources, footer, spoiler are not read), 5 (a double tap synthesises once, the voice
  goes to the same topic) and 7 (the button never reaches Gemini's quota or OpenAI).
- `test_reaksiya.py` — the ❤ reaction to a short thank-you or praise. Sharpest checks: 2
  («zo'rlik», «rahmatullayev», «zorro» get none) and 4 (private chat only, ≤ 60 characters,
  no «?»; the task reference is kept so the GC cannot drop it).
- `test_uzatilgan.py` — forwarded messages, audio files, round videos, stickers. Sharpest checks:
  2 (an author name cannot fake the end marker), 3 (the note never raises the points price), 5
  (an audio file is material: no voice reply, no «Siz:») and 7 (every sticker reaction is on
  Telegram's allowed list, read from aiogram's own docs).
- `test_stiker.py` — stickers, GIFs and premium emoji as text, in all three callers. Sharpest checks:
  7 (a GIF is not a document), 8 (the owner's sticker is not an «answer» to an open question), 10 (a
  sticker to someone else in a group never calls the model), 12 (`matnlar` keeps the raw text, or a
  reaction would read as an edit) and 15 (real ffmpeg, a broken file gives `b""`).
- `test_retry.py` — the «↻ Qayta so'rash» button: one `query.answer` per callback (a
  second one is rejected and the cooldown alert disappears), the retry charges points
  (the original request was refunded on failure, so a free retry would be a free channel),
  Pro gets `user_id`/`is_pro`/`images_out`, and history gets the question *and* the answer.
- `test_bot_api_104.py` — a reply to a button press in a group goes to the person who
  pressed it. Check 4 is the sharpest: `query.message.from_user` is the **bot**, so the old
  `ephemeral_params(query.message)` made the limit message ephemeral *to the bot*, Telegram
  rejected it, and `send_rich`'s plain round posted it to the whole group. Checks 6-9: the
  `/biznes` link to the «💼 Biznes» topic (`t.me/<bot>/<thread_id>`). It is not shown inside
  that topic, and the topic is never opened for an owner who is not connected. Checks
  10-12: in a group, «💎 Pro tarifga o'tish» does **not** draw the Pro screen (prices, an
  invoice and the gift/promo FSM would land in the group). It sends the person who pressed
  it an ephemeral `?start=pro` link instead, and `/start pro` opens the screen in the DM
  after the ban/admin checks.
- `test_vidjet.py` — the quiz widget and the live `/profile` card (Bot API 10.4). The
  sharpest checks: 9-10 (the draft hides the `+` answer lines, even in an unclosed block),
  12 (a model-written `</script>` cannot close the script), 17 (a rejected widget sends the
  quiz as **text**: the block was already cut out of the answer, so silence would lose the
  questions), 24 (a database error still answers the query, or the widget shows `TIMEOUT`)
  and 29 (a real aiogram `Dispatcher` gets `widget_query` without "unknown update type"). Checks 31-42 are the weather
  tool and card: 37 keeps "place not found" apart from "service down", 38 pins the
  `ob_havo` dispatch above the bare `else`, 39 is the group case (`None`, numbers in the
  text) and 41 sends the numbers as text when the card is rejected. 43-44: LaTeX and
  markdown never reach a widget raw (live: «$7 \times 8$»), while «$5 va $10» stays a price.
  45-54 cover currency. The sharpest is 45, where `Nominal` (VND per 10 units) would
  otherwise be a 10x error. 55-59 cover flashcards, 60-62 quotes from a rich message (the
  quote's `text` is empty and the words are in `rich_texts`), and 63-64 cover `/kunlik`
  sending the card, with text when it is rejected. 65-70 are the reminder countdown card.
  65 picks the newest reminder at that time. 66 shows that a database error means no card
  and no failure. 68 shows that `"e:<id>"` reads the **asking** user's list, so another
  person's id answers `{x:1}`. 69 shows that a rejected card sends no extra text, because
  the reply already gave the time.
- `test_brend_kartalar.py` — the `/start`, `/pro`, `/kunlik`, `/research` and `/profile` cards.
  - Check 23: every non-brand card (weather, currency, prayer times, reminder, quiz,
    flashcards) still fits 4 KB and carries the logo signature.
  - Checks 25-27: the full profile state (expired Pro reads as free, join date in Tashkent
    time) and the `"y"` answer without a name.
  - Checks 28-40: the screens behind the buttons.
    - Check 30: Stars, card, back and subscription-off switch the card in place, and an
      old text message gets no write.
    - Checks 31-32: the card-payment card keeps the exact buttons and the receipt FSM;
      if it is rejected, the old text goes out.
    - Check 33: `"t:<id>"` answers only the asker's own payment.
    - Checks 36-37: purchase and gift celebration cards, with a text fallback when
      delivery fails.
    - Check 40: a `/kunlik` hour press pushes the new hours at once.
  - Checks 42-46 cover tappable cards (`vidjet_amali`). Only `pro:`/`dg:` in the DM
    original are accepted. A tap runs the same handler as the button, the FSM lands in
    `dp.storage` (so the next photo is the receipt), and a handler's `answer()` text comes
    back as a toast.
  - Checks 47-51 cover the karta gift, keyed by the recipient. A forged recipient is
    refused before a request opens. On approval Pro goes to the recipient (SQL in the same
    transaction) and the two cards go out. The SQL was also run on pgserver.
  - Check 52: every callback written in a template exists, and the Pro and celebration
    cards are sent with `allow_queries`.
  - Check 53: `/kunlik` has no `var()` inside an SVG attribute (iPhone).
  - Checks 34, 54-58 cover one live screen per chat (`ekran_almashtir`). A new screen
    deletes the old one; a payment card deletes the tariffs and its id is stored; cancel
    and `pro:qayta` delete the payment messages and resend the tariffs; the invoice has the
    pay button first plus «⬅️ Orqaga». Deletions go to a fake `msg.bot`. Without it they
    reach Telegram with the local token.
  - ⚠️ This file must fake `pro._karta` in every section. Unfaked, `database.karta_ol()`
    reached the production database through the local `.env` (2026-11-11, read only).
  - Check 2: no `opacity`/`filter` (the widget's heavy elements).
  - Check 4: the comparison numbers come from PLAN_LIMITS.
  - Check 6: the Pro card's buttons are exactly the normal screen's, so the payment path is
    unchanged.
  - Check 8: a rejected card sends the full text screen.
  - Check 10: the `/start` card returns False on any error, so the greeting is never lost.
  - Check 13: the `/kunlik` caption is fixed, because the state lives on the card.
  - Checks 15 and 19: `"k"` and `"r:<id>"` answer only the asking user.
  - Check 16: progress is the queries plus the count of unique links.
- `test_namoz.py` — prayer times.
  - Check 1 compares the calculation with the official Tashkent table on 24 dates of 2026
    and allows ±1 minute. The full year was checked once on 2026-11-10: all 2 190 times
    were within ±1.
  - Check 6 is the sharpest: a city in `UZ_FARQ` never reaches the geocoder, which put
    «Farg‘ona» at 68.3° longitude, a 14-minute error.
  - Check 10: Nukus is Tashkent + 39 minutes, which is how the official table works.
  - Checks 9 and 11: when namoz-vaqti.uz is down or returns a malformed table, the bot uses
    its own calculation, and the source line says so. A failed month is not retried on
    every request.
  - Check 12: the card's `"n:"` request comes from the device, so it is range-checked and
    the time-zone name is validated.
  - Check 16: suhoor (saharlik) is Fajr and iftar is Maghrib, stated to the model.
- `test_biznes_ekran.py` — the `/biznes` screens plus the owner-facing premium-emoji
  middleware (a request carrying `business_connection_id` is never touched by it), the
  customer send path `_mijozga()` and its fallback ladder, and the cancel flow (the
  «✖️ Bekor qilish» button, and pressing any *other* button clears a waiting FSM state).

- `test_karta_tolov.py` — the karta (so'm) Pro payment: a receipt never grants Pro by
  itself, only the superadmin's button does (a forged `pro:kt` from anyone else is refused
  before the database); a second press is "allaqachon hal qilingan"; the receipt handler
  sits before the AI handlers, photo/document only; a stale waiting state passes the photo
  on to the AI (`SkipHandler`, check 15 proves aiogram really propagates it); card prices
  keep the Stars ratio so the discount badges stay true; Stars buttons stay next to the
  card button; a database error reading the card does not break `/pro`. Checks 16-19 are
  the panel setting: an ordinary admin sees the card but gets 403 on write, a bad number
  is 400, the audit row holds only the last four digits, the superadmin is told in
  Telegram, both fields empty turns it off. Its SQL (unique amount, one pending request
  per user, retry after reject, Pro added once, the `bot_settings` columns) was run
  against pgserver, not just fakes. Check 21: the FSM lives in RAM and a deploy wipes it,
  so a receipt photo with no state is matched to a pending request **in the database**
  (`karta_chek_kutilmoqda`, also pgserver-checked) — otherwise a paid receipt went to the
  AI as "photo analysis" and never reached the superadmin.
- `test_qidiruv.py` — web search.
  - Every engine in `QIDIRUV_BACKEND` and `QIDIRUV_ZAXIRA` must be in ddgs's **own**
    `ENGINES["text"]`. Bing was not, and search ran on two engines for weeks.
  - No `auto`.
  - The 2-4 queries of one search run in parallel, and results keep query order.
  - An empty answer is retried once, without `site:`.
  - The Wikipedia fallback runs only when the engines failed, never on a plain
    "No results".
  - `site_siz()` is checked on the real logged queries.
- `test_tiklanish.py` — self-healing.
  - A stuck `GeneratingState` (older than `BAND_MAX`) is cleared, and the message reaches
    the **next** router. This runs through a real aiogram `Dispatcher` with `MemoryStorage`,
    because `SkipHandler` propagation is aiogram's behaviour and no fake would prove it.
  - A stuck request that finishes late does not clear its replacement's state.
  - A reply killed by a deploy:
    - one message per chat;
    - points refunded for every row;
    - the «Qayta so'rash» button goes through the existing `failed_requests` / `retry:<chat>`
      path, topic kept;
    - nothing at all happens off Railway.
  - The deploy self-check sends a ✅ with sound to the superadmin (silent until 2026-11-10), or a loud ❌ to the superadmin
    and the watch group.
  - Source guards: `GeneratingState` is set only in `_band()`, and the queue is woken only
    behind `_bosh()`.
  - The SQL was run on pgserver.
- `test_tugilgan_kun.py` — the birthday greeting. Sharpest check (4): a network error
  while reading a profile is **not** saved as "no birthday" — that would hide the person's
  greeting for 30 days. Also: 29 February people are greeted on 28 February in other years,
  nothing is sent outside 09:00-22:00, the once-a-year claim is `FOR UPDATE SKIP LOCKED`, a
  failed, empty or too long model text falls back to a template, and it runs on Railway only.
- `test_claude_yoli.py` — the Responses → Claude translator. Sharpest check: the bot writes
  one round's tool calls as call, result, call, result, and Claude must get them as one
  assistant message and one user message. Also: developer text goes to `system`, the model
  is always `CLAUDE_MODEL`, thinking is off, images and voice stay on the OpenAI client, and
  maintenance recognises Claude's credit and key errors.
- `test_avto_tatil.py` — maintenance that turns itself on. Its sharpest checks guard
  against the bot stopping itself:
  - a per-minute 429, 5xx, timeouts and dropped connections never count;
  - one serious error is not enough, and a success resets the count;
  - a control request that passes or is inconclusive switches nothing on;
  - only maintenance the bot switched on itself gets switched off, and a manual one is never
    touched.

  Business checks: during maintenance a customer gets **nothing** (run through the real
  `_avtojavob`, Telegram and Instagram), and the account owner is told once per maintenance. Source guards cover the hooks in
  `get_openai_reply` and the SQL that clears the flag on a manual switch.
- `test_karta_eslatma.py` — the karta payment after the request: `/pro` shows an open
  request's state on top (checking / rejected / open until HH:MM) so nobody opens a second
  one; one reminder after `KARTA_ESLATMA`, and when the window closes the request becomes
  `eskirdi` and the user is told "time is up — if you paid, write to the admin" **with the
  admin button**. A receipt that lands on a just-closed request is pointed to the admin too.
  `eskirdi` is not in `_KARTA_FAOL` (frees the amount, takes no receipt).
- `test_pro_obuna.py` — the monthly Stars subscription: someone else's `prosub:` link cannot
  be paid (pre_checkout) nor granted (successful_payment); a renewal is a short message, not
  🎉; a second concurrent subscription is cancelled; `grant_paid_pro(obuna=…)` lifts Pro to
  the next charge + `OBUNA_ZAXIRA_SOAT` and upserts `pro_obuna` (not for the second one); no
  «tugayapti» reminder for an active subscriber; the reminder tool asks for `DD.MM.YYYY
  HH:MM` so the answer's time becomes `<tg-time format="wDt">`.
- `test_reasoning_effort.py` — `none` (no thinking) only when the **whole** message is a
  greeting/thanks; "hisobla 17*23", "noto'g'ri javob berding", "ha" used to get `none` by
  prefix. A short message after earlier turns is one level above the previous questions
  (cap `medium`, Pro lifts it) — no word list decides "yes" vs "you're wrong". Check 11: a
  "complex" keyword matches at a word start only — «bugun», «masalan», «kapital» stay `low`
  while «bugni», «masalani», «apini» stay `medium`; check 12: `tavan=` only lowers.
- `test_stars_solishtir.py` — the daily Stars reconciliation reads **Telegram's own**
  transaction list (both bots), not our table: a payment missing from `star_payments` is
  sent to the superadmin. The window is stored in `bot_settings.stars_tekshirildi`, so
  deploys neither repeat alerts nor leave gaps; it does not advance while the old bot is
  still connecting (check 6), or its payments would be skipped forever.
- `test_pro_grant.py` check 6 — every `_EXTEND_PLAN_SQL` call passes days as `int(...)`.
  Five weeks of failed Stars/promo/referral grants hid behind fakes (`ADMIN.md`).
- `test_plan_limits.py` check 5 — the downgrade done inside the quota functions keeps
  `premium_until`, and `expire_premiums()` has no `plan_type <> 'free'` condition. Before
  2026-11-06 the inline downgrade cleared the date, so a buyer who kept using the bot
  never got the «Pro tugadi / Pro'ni qaytarish» message; only people who had stopped
  writing did.
- `test_admin_registry.py` — every admin handler still registered, in order, **and none of
  the 31 screens that moved to the web panel registered again**. A returning screen fails
  with the reason ("this was not deleted, it MOVED"), because the failure to avoid is two
  places editing one setting, not a missing handler.
- `test_activity_tracking.py` — every activity type the code writes is in `ACTIVITY_TYPES`. It **imports** that dict now (it used to read a handler by file path, which broke whenever code moved). Since 2026-11-05 `start` is no exception any more: it is in the dict, otherwise the panel dumped it into «Boshqa» and logged a warning every time. Check 4b keeps it out of the daily top-5 through `ACTIVITY_BUYRUQLAR`.
- `test_olchov.py` 10-14 — reply speed:
  - `ttft` records only the **first** word;
  - a flow that never called the model is not stored;
  - a failing store does not break the flow;
  - `boshlash()` keeps the user's typing time out;
  - the wrapped chat handlers keep the signature aiogram reads;
  - storing happens only on Railway.
- `test_image_pick.py` 34-38 — the picker gets Bing's thumbnail while the user gets the original. When OpenAI cannot download an image, we fetch the images ourselves, drop the one that will not load, and the indices map back correctly. Another error (429) does not trigger the download. An internal address is never fetched.
- `test_prompt_rules.py` — 63 individual prompt rules still present in the assembled `instructions`. Run it **before and after** any prompt edit; identical results are what make a prompt change safe to ship.
- `test_url_read.py` — the untrusted-boundary guard on `internet_search(url=…)`: a
  model-written URL must never reach an internal address, and a page that will not open
  must return an explicit error rather than silence. Runs offline (numeric IPs, no DNS).
- `test_history_summary.py` — the one that matters most if you touch `db/history.py`:
  it proves that when summarising fails (empty result, model error, exception) the raw
  messages are **not** deleted. Get that backwards and the repair silently destroys the
  conversations it exists to save. Runs with a fake pool, no DB and no network.
- `test_topics.py` — the two silent failures of per-topic conversations: a reply
  going to one topic while its history is written to another (the bot then cannot see
  its own answer, and nothing logs), and result files landing in the chat's main flow
  instead of the topic. Pins `_thread_key()` to aiogram's own `is_topic_message`
  condition. Runs offline. 26-30 (2026-11-25): every raw `bot.send_*` lands in the
  topic — the no-retry error (a Business error went to the main flow, not «💼 Biznes»),
  the four chat actions, the Stars invoice and the Navbatchi QR flow.
- `test_voice_status.py` — the TTS status indicator cleans up on every exit path
  (draft emptied, group message deleted, and both still done when the body raises). An
  abandoned draft hangs on screen and kills the next animation.
- `test_navbatchi.py` — the userbot shift in groups (2026-11-22). All the safety rules
  live in code: only the owner's own message is a command, and a stranger's «vexon to'xta»
  is conversation (check 3, the sharpest). Private chats are ignored. It allows one reply
  per 20 s, stops after 30 replies or 3 hours, and stops when the owner writes an ordinary
  message. Our own replies are not «the owner came back». Model check 13 keeps group text
  out of `instructions` and covers the repeat guard (re-ask once, then silence).
  Checks 14-22 cover connecting by QR. The commands exist only for the superadmin in a
  private chat. The session is encrypted, and another account that scans the code is
  logged out. The password and the api_hash message are deleted, with 3 tries in 5
  minutes. The QR has `protect_content` and is deleted at the end. Mutation-tested 14/14 +
  14/14. Checks 23-28 cover the acknowledgement line, the memory and its fact filter
  (and that saving really calls it), Premium emoji with the plain fallback,
  `/navbat_xotira`, the JSON reply, dash removal, and punctuation: the final full stop
  goes, commas inside the text and code names (`main.jsx`, `my_list`) stay. Checks 29-34 cover the behaviour
  that makes it read as a person (2026-11-22):
  - delays switched off (`KUTISH_YOQIQ`, at the owner's request), with the human ranges
    checked when it is switched on;
  - skipping some plain messages, but never a question or a message aimed at the owner;
  - every part is always a reply (`e.reply`, at the owner's request, 2026-11-23),
    including the command acknowledgement and reaction answers;
  - a message aimed at the owner that arrives during the wait becomes the target, with
    one reply only;
  - the window counts from the send;
  - a reaction instead of text;
  - two short messages, with the marker on the last one.

  Random behaviour is switched off for checks 1-28 (`OTKAZISH`/`REPLYSIZ` = 0,
  `_kut` faked). Mutation-tested 13/13. Checks 35-36 cover replying to a reaction on the
  owner's message:
  - the person is tagged (`tg://user?id=`), with an HTML entity never mistaken for a name;
  - no second reply to the same resent reaction list;
  - one reply per person per 10 minutes, set by the reply itself (the sharpest check);
  - silence for someone else's message, the owner's own reaction, an old reaction, a bot,
    another group, and while busy.

  Mutation-tested 10/10, plus one deliberately doubled `nishon` check. Check 38: the guide
  is sent once and never damages the stored session. Check 13 also guards the code filter
  (`ai._navbat_mumkinmas`): a denial of being a bot or a family/sexual swear is asked again,
  then dropped, while ordinary rude words pass. Check 39: an edited message gets one
  reply to the changed text; a reaction (same text), punctuation-only change, the owner's own
  edit, an unseen message and a second edit within 10 minutes get none (the sharpest check:
  editing cannot be used to make the account spam). Check 40: the style block holds only
  the owner's own messages in that group (never the userbot's replies, commands, or a
  message with a number or link), and every word of `NAVBAT_SOKISH` passes the filter while
  no family word is in it. Check 13 also guards «men kelguncha» being cut from the task and
  the third-person filter. Live counterparts:
  `eval_navbat.py` (rules) and
  `eval_navbat_tabiiy.py` (blind judge).
- `test_biznes_buyurtma.py` — orders (2026-12-25). Sharpest checks: an invented price or one
  that belongs to another product gives no total (3); an order whose write failed still reaches
  the owner through the old handoff (14); an owner with the feature off gets the old schema and
  prompt (16); a double tap sends one confirmation, and a failed send gives the state back (17, 19);
  a stale card cannot accept an order the customer changed (34); a «from 180 000», a range or a
  foreign currency gives no total (30); a question after a finished order reaches the owner (35).
- `test_status_matn.py` — the status frame (2026-11-19). Every line-1 text is ≤ 26
  characters, because on a phone a longer one jumps between one and two lines as the dots
  change. Stages move forward and stop on the last one instead of looping. Variable details
  (the query, the sites read, the city) go on line 2, stripped of `*_`[]<>|\`. Sharpest
  check (6) runs every name in `INTERNAL_TOOL_NAMES` through the real stream and fails if
  any tool other than `internet_search` shows «Qidiryapman». Weather, currency, prayer
  times, places and image editing all used to show «Internetdan qidirilmoqda». Check 8
  pins that a query containing «image» does not switch the status to image drawing. Checks
  11-13 (2026-12-25) cover the three languages: same keys and stage counts, detection of short
  questions, and two people streaming at once without mixing languages. Check 14: the
  stand-in request for a file with no caption is in the person's language, never hard-coded.
- `test_biznes.py` / `test_biznes_yordamchi.py` / `test_biznes_avtomat.py` /
  `test_biznes_hisobot.py` / `test_biznes_uslub.py` / `test_biznes_mavzu.py` /
  `test_biznes_tanlov.py` / `test_biznes_qaror.py` / `test_biznes_ishonch.py` /
  `test_biznes_pauza.py` / `test_biznes_kesh.py` / `test_biznes_owner.py` /
  `test_biznes_ekran.py` / `test_biznes_tejash.py` / `test_biznes_fakt.py` /
  `test_biznes_media.py` / `test_biznes_tozalash.py` — Telegram Business,
  all offline. The loop guard (`biznes_kimdan` order), the atomic draft claim, "nothing
  technical reaches the customer", "the customer path never gets the assistant prompt", and
  "a `[tanlov:]` marker never reaches the other side". `test_biznes_owner.py` walks every
  `biznes_*` SQL with `ast` and fails without an `owner_id` filter. `test_olchov.py` guards the
  business JSON measurement log (no message text in it). ⛔️ **`tests/eval_biznes.py` is not a
  unit test** — it calls the live model; run it before and after any Business prompt edit.
- ⛔️ **`tests/eval_chat.py`** — the same for the main chat (25 cases, live model + live
  search): which tool must / must not fire, and what the text must / must not contain.
  `test_prompt_rules.py` proves a rule is *in* the prompt; this proves the model *follows*
  it. Baseline 2026-09-29: **48/50 (96%)** with `--takror 2`; the two misses are random
  (`\(` once instead of `$`, one generic capabilities answer). Its first run found the free
  user never hearing "this needs Pro" for drawing and reminders — fixed by the separate
  `PRO FEATURES` manifest line (+44 tokens/round, free plan only). Model text uses `‘` for
  the Uzbek apostrophe; the harness normalises it before matching.
- `test_nearby.py` — the untrusted-boundary guard on `find_nearby`: a model-written category must never reach the Overpass query intact, and "the source failed" must never be reported as "nothing nearby". Runs offline.
- `test_image_edit.py` — `edit_image`'s three silent failure modes: the dispatch branch sitting above the bare `else`, the source bytes staying out of the tool schema, and the two API arguments (`size="auto"`, `input_fidelity="high"`) that only degrade the picture rather than raising. Runs offline.
- `test_file_intent.py` / `test_emoji_pack.py` / `test_image_pick.py` — the three places where a config number silently changes behaviour (which tool schema is attached, which emoji map is live, how many photos come back). `test_image_pick.py` also pins the picker model to a tile-based one; a patch-based model there costs 23x per image.
- `test_admin_extras.py` checks 12-13 — every admin callback handler still starts with `require_admin_or_deny_query`, and the user counts in `activity_stats()` still filter the same set (check 13 asserts the `_ODDIY_USER` constant is the single place that says so, so "one query excludes admins, the other doesn't" is structurally impossible). Both were written after the corresponding bug, and the guard check was verified by deleting the guard and watching it fail. (They were checks 19-20 until phase 7 cut the file from 20 checks to 13 — renumber this line if it moves again, or the next reader looks for a check that is not there.)

- `test_admin_kod.py` — the `/kod` sending flow, which after phase 7 is the only admin
  path the web tests do not cover. Runs offline. Its sharpest check is that a code whose
  uses are spent or which was revoked never reaches the picker: sending one means handing
  someone a gift that will not work.
- `test_web_auth.py` / `test_web_panel.py` / `test_web_stats.py` / `test_web_users.py` /
  `test_web_journal.py` / `test_web_settings.py` / `test_web_promo.py` /
  `test_web_xavfsizlik.py` / `test_bir_marta.py` — the web panel.
  All nine run offline (no DB, no network, no browser) by replacing `web.huquq_bormi`
  and the `database` calls. The ones that earn their keep: `test_web_users.py` check 9
  proves the refund does **not** touch the database when Telegram refuses,
  `test_web_stats.py` check 8 proves there is no raw SQL in `web/api.py` or `daily.py`
  (it used to compare the panel against the Telegram statistics screen, until that screen
  was deleted — same rule, one surviving consumer), `test_web_stats.py` check 9f pins the
  token card to the **grant day (UTC, 05:00 Tashkent)**, the business token share too,
  `test_web_journal.py` checks 1-2 compare the
  audit action names the code actually writes against `AUDIT_ACTIONS` in both directions,
  **`test_web_settings.py` check 2 is the one that proves the panel is worth having at
  all** — it changes a limit through the HTTP endpoint and then asserts
  `config.daily_limit()` returns the new number, i.e. that the bot's RAM cache was
  refreshed — and its check 11 proves the panel goes through the *same* admin-removal
  gate as the bot. `test_web_promo.py` check 6 pins `extend=True` on gifted Pro (without
  it a gift wipes the days the user already had).
- `test_web_ega.py` — the Biznes mini app API (`web/ega.py`), open to every user unlike the
  panel. Sharpest: every `/api/ega/*` route is walked (no signature 401, banned 403, no Pro
  402, a real **panel cookie** still 401) and, while `BIZNES_ILOVA_OCHIQ` is False, a Pro
  stranger gets 403 and no button; a foreign `chat_id` is 404 and sends nothing; two
  parallel answers to one question send **one** message; a rejected send gives the question
  back; a price edit changes only the number and a stale `versiya` writes nothing, nor does a
  second window saving at the same instant. A NUL, a lone surrogate or a huge `id` is 400
  **before** anything is sent. Check 10 allows exactly one `innerHTML` in `biznes.js`.
  It also computes the contrast of white text on every `--osmon-*` sky colour (4.5:1), the only
  place `biznes.css` may hold a hex; check 1 keeps «Kurs to'lovi 500 000 so'm» a product.
- `test_web_biznes.py` — Odamlar → **Biznes** and the «Biznes» block in the profile
  (2026-12-17). Offline. Check 1 is the state table: the panel may say «Ishlayapti» only
  when the bot would really answer (Pro, a live connection, `can_reply` outside `kuzatuv`,
  the global avtomat switch). Check 5 pins the naive `biznes_ulanish.yangilangan` being read
  as **UTC**, check 8 that neither the Instagram token nor a customer's text reaches the
  JSON, check 11a that **no `id` repeats in `panel.html`** — the list was first named
  `b-rows`, which is the broadcast list's id, so the broadcasts would have been drawn into
  the Biznes pane and nothing else noticed.
- `test_panel_raqamlar.py` — the one that exists because the numbers on a single screen
  disagreed with each other. It reads the **text of the SQL**, so it needs no database and
  still fails the moment a definition is written a second time: that "Pro" means one thing
  in all three queries, that every per-person count excludes admins, that the request-type
  bars sum to the request KPI, that a promo code expires at 23:59:59 **Tashkent** rather
  than at 05:00, and that `set_user_premium()` still defaults to `plan='pro'`. That last
  one is the sharpest: the default used to be `'premium'`, i.e. the panel's
  "Pro berish · 7 kun" button quietly handed out the unlimited tier.
- `test_ogohlantirish.py` — the two alerts (error surge, silent bot). Its sharpest
  checks are that one outage produces **one** message (a repeating alert is an
  ignored alert), that night-time silence is not reported, and that an empty
  `user_activity` table is not read as "silent forever". Runs offline.
- `test_bir_marta.py` — the idempotency decorator. Its sharpest check is **2**, which
  fires two requests with `asyncio.gather`: a real double-tap arrives while the first
  request is still running, so "store the result afterwards" buys nothing on its own —
  the per-key lock is the whole feature. Deleting the lock leaves check 1 passing and
  only check 2 fails, which is exactly the illusion the check exists to break. Check 7
  recomputes which endpoints need the decorator **from the source** rather than from a
  list, so a new endpoint forces a decision.
- `test_web_xavfsizlik.py` — the panel's security rules, all of which break silently:
  the client IP must not come from the **first** `X-Forwarded-For` entry (the client
  writes that one), `_urinishlar` must stay bounded, `X-Frame-Options` must stay
  **absent** (it would kill the Mini App inside Telegram Web's iframe), and `initData`
  must appear in no log line.
- `test_panel_korinish.py` — the panel's *appearance* rules. No browser is available here,
  so it checks the rule instead: no `<table>` and no horizontally scrolling list, content
  padded past the fixed bottom nav **plus** the device inset, every colour token defined in
  **both** themes (never only inside a media query), and the muted text colours run through
  an actual WCAG contrast calculation in each theme — the old `--ink-3` scored 3.7:1, which
  is every hint on every screen failing AA. It also pins that each `fetch` carries the
  Telegram signature.

- `test_panel_tuzatish.py` — guards for what the 2026-11-19 panel audit found by clicking
  through the real panel in a browser (real `web/`, local pgserver, fake bot). Every check
  maps to one defect, and each was verified by putting the old code back in memory and
  watching the check fail. Sharpest: **3** (`top_users()` groups by `user_id` alone — the
  per-row `user_activity.username` split one person into three rows), **5** (an admin can
  only be someone the bot knows: `0`, `-5` and an unknown ID used to become full admins)
  and **1** (`get_full_user_profile()` is a hand-built dict, so a new column does **not**
  arrive by itself — the panel never showed the name). Checks 9-16 are the second pass:
  **9** (21 gift recipients is a 400 that touches nothing), **10** (`tg` only with
  `initData`), **14** (no card nested in another — measured by `div` depth, because the
  original bug had a closing `</div>` *between* the two cards). It never calls
  `database.get_user_by_identifier()`: that would open a pool to the `.env` database, i.e.
  production — the range check is read from source instead. Checks 17-22 are the third
  pass; **21** carries the two overflow fixes the final width sweep found (a long name and
  an unbroken audit detail widened the page to 870 / 1210 px). Runs offline.
- `test_panel_iphone.py` — the panel's iPhone pass (`WEB_PANEL.md` «The iPhone pass»).
  The Telegram-only flows (Face ID, CloudStorage, haptics) were clicked through on the
  local stand with a fake `Telegram.WebApp` whose `initData` is really signed with the
  stand token; this file pins their rules, and every check was mutation-tested (the old or
  broken line put back, the check watched to fail). Sharpest: **5** — panel data loads
  only *after* the lock opens, and an enrolled lock (`faceid = "1"`) cannot be bypassed
  by switching Face ID off in the phone's settings; **1** computes the Display P3 tokens'
  luminance and fails if one drifts more than 2% from its hex (contrast must not change);
  **9** — on the phone the profile is a sheet and opening/closing it never scrolls the list
  back to the top; **10** — pull-to-refresh never runs on the form sections and never
  leaves a `transform` on `.wrap` (it would capture the fixed sheet). **13** fakes
  `faollik_xaritasi` raising and still expects `/api/stats` to answer 200 with
  `xarita: null`.
  It reuses `test_web_stats.py`'s fake database by importing it — do not copy it. Offline.
- `test_eski_bot.py` — the old `@uzchatgptaibot` redirect (`DEPLOY.md` «The bot moved to
  @vexonai»). Its sharpest check is **2**: an old-bot Business customer gets nothing and
  the owner is told once — "this bot has stopped" must never land in the owner's name.
  Check 7 pins `ESKI_BOT_TOKEN != BOT_TOKEN` in `main.py`, check 8 that the module never
  imports the database.
- `test_biznes_almashuv.py` — a new Business connection inherits the owner's settings.
  Check 3 is the one that matters: if the copy fails, the connection is **still saved**,
  so the owner is never left with no connection at all; checks 4-6 read the SQL (`ig:`
  untouched, only `kutmoqda` drafts move, one transaction).

## How `tests/_manba.py` works

Two things about `kod()` are load-bearing and both were paid for. It **preserves the
layout** — the first version rejoined tokens with `"\n"`, which turned `def admin_only(`
into three lines and broke *fifteen* test files at once, because nearly every guard
here works by finding a declaration and slicing to the next one. And it treats only a
**logical** line end (`NEWLINE`) as a statement boundary, never `NL`: counting `NL` made
it read the keys of a multi-line dict literal, and f-strings inside multi-line calls, as
docstrings and delete them. A docstring is replaced by `0`, not by nothing, so a class
whose whole body is a docstring still parses.

## 2026-12-17 audit

- `test_sandbox_sir.py` — sandbox code cannot get the bot's secrets: a symlink in `output/`
  is not read (check 1), the seccomp table is run through a small BPF emulator (2-4: a
  foreign architecture and every non-`AF_UNIX` socket are refused), and `main.py` closes the
  bot's environment before the first sandbox run (6). The Linux half cannot run here.
- `test_pro_chegara.py` — `/pro` in a group only links to the DM; maintenance closes the
  selling buttons but not a started card payment (3-4); check 7 pins
  `drop_pending_updates` away from `True`.
- `test_pro_grant.py` 7 — the three money paths create the `users` row before the UPDATE.
- `test_javob_uzildi.py` — a stream ending in `response.incomplete` delivers the text
  instead of raising; check 4 replays /research (5 searches + door + 2 sandbox rounds) and
  expects `rounds_left == [2, 1]`.
- `test_url_read.py` 20-22 — a redirect to an internal address is not followed (no request
  is even sent), an ordinary redirect still works, a loop stops.
- `test_hujjat_rasm.py` / `test_qoshimcha_fayl.py` — a picture sent as a file reaches the
  model as an image; a document remembered before a photo is still in the sandbox (check 5
  runs the real sandbox).
- `test_ovoz_yuborish.py` — a failed voice-note send is not a failed request (no error
  card, no refund).
- `test_reminders.py` 25-28 — monthly drift with a UTC `run_at`, blocked users skipped, a
  slow model does not hold a reminder, a timeout is not resent.
- `test_biznes_bufer.py` — the Business waiting buffer survives `cleanup_expired()`.
- `test_bolish_mayda.py` — the split point order and the 30 000-`[` timing (check 4).
- `test_code_blocks.py` 11-15, `test_rich_markdown.py` 24a, `test_voice_fallback.py` 18,
  `test_vidjet.py` 49a, `test_obhavo_matn.py`, `test_streaming.py` 13-14,
  `test_guest_reply.py` 14o, `test_panel_raqamlar.py` 6 and 13, `test_panel_mayda.py` — one
  check per small fix; each names the live symptom in its comment.
- `test_brend_kartalar.py` had a hard-coded `premium_until` of 2026-12-11 and started
  failing by itself on that date; it is relative now. The code was right.

## 2026-12-17 audit, second pass (owner approved every open item)

- `test_sandbox_uid.py` — the sandbox child runs under its own uid: each run gets a
  different one, never 0 (check 1); the work dir is chowned to it and a failed chown stops
  the run instead of silently running as root (3-4); `_apply_limits(uid)` drops groups, gid,
  uid in that order and a failed `setuid` raises (6-7); `foydalanuvchi_tekshir()` switches
  the feature off and says so when the probe fails or the child is still uid 0 (10-11).
  Everything Linux-only is faked — the live verdict is the startup log line.
- `test_reminders.py` 29-31 — «every 31st» comes back to the 31st after a short month
  (`oy_kuni`); the column is written on create and used on advance. Check 16 now pins the
  reminder text to `HISTORY_SUMMARY_MODEL` with a short instruction, no tools, no history.
- `test_rejali_tarqatma.py` — a scheduled broadcast is not marked sent when the recipient
  list cannot be loaded (1), is marked done after sending (2), and an interrupted one is
  reported to the admin once (4-5).
- `test_web_users.py` 9a — Telegram's «already refunded» finishes the database half; any
  other rejection still leaves the database untouched (9).
- `test_pro_obuna.py` 6 — a second parallel subscription that Telegram refuses to cancel is
  not reported as cancelled, and the superadmin is alerted.
- `test_stars_solishtir.py` 8-9 — a missing payment behind 6 400 old transactions is found
  in under 30 requests. Check 3 no longer pins «starts at offset 0» — that *was* the bug.
- `test_yangi_suhbat.py` 17-22 — after a restart the 24-hour wipe reads the last message
  time from the database, once per chat, on Railway only (22: never locally).
- `test_sanoq_qaytadi.py` — a daily counter charged for nothing comes back on Stop and on
  error, exactly once (1); a file finished before the failing round is still sent (4);
  check 7 counts the four handlers.
- `test_retry.py` 8-15 — a stopped retry does not restart; a failed file send after the
  text is not a new request; maintenance blocks the button; a document retry re-attaches
  the file and stores the short history line; a post-deploy record is not mistaken for one.
- `test_alifbo.py` 8-12 — quotes, code, bold and other Cyrillic languages are left alone.
- `test_rich_markdown.py` 28-34 — a link in a table cell, a URL with balanced parentheses,
  a date in code / in a button label / in a source title, an emoji in code and in a button,
  `$a<b$`.
- `test_capability_manifest.py` 0a-0c — a Pro user in a group is not told to buy Pro.
- `test_namoz.py` «chet» — the abroad note states the real gap.
- `test_hujjat_bomba.py` — an office file whose inner XML is over 50 MB is not opened in
  the bot process (1-2); a document with a large picture still is (4).
- `test_bir_marta.py` 9 — A → B → A on a toggle route runs all three.
- `test_panel_mayda.py` 4-6 — the «picked recipients» broadcast records `segment=pick`;
  a user report shows its text in the journal.
- `test_biznes_egasi_javobi.py` — the owner answering (by hand or `.javob`) closes the
  waiting buffer whatever `pauza_soat` is, and the question is in history before the answer;
  `is_from_offline` is not «the owner wrote» (5); `buferlarni_saqla()` saves pending buffers
  on shutdown and never raises (7-9).
- `test_biznes_holat_muddati.py` — a text-waiting Business FSM state expires after 10
  minutes: nothing is sent or saved. Check 9 counts `set_state` against
  `boshlandi=time.time()` and the `holat_eskirdimi` calls in both files.
- `test_biznes_topshiriq.py` 47-55 — several proposals in one model turn all run on one
  «ha», each reported; a later turn replaces; an identical repeat is sent once; a second
  Bilim change in a turn is refused. `test_biznes_avtomat.py` 34-35 — with a handoff card
  open, the Knowledge fact is still sent alone. `test_instagram.py` 26b-26c — a rejected
  send leaves no echo key. `test_biznes_media.py` 18-19 — Tashkent day, no `date.today()`.
  `test_biznes_tozalash.py` 10 — an empty clean-up is not logged at INFO.
- `eval_eslatma.py` — live, not a unit test: the mini model's reminder text (6/6 on
  2026-12-17).

## Business answer quality (2026-12-17, from six days of live logs)

- `test_biznes_avtomat.py` 6a — the customer path's time message names today's weekday;
  6b — a short follow-up there is capped at `low` while the same message in a DM is still
  `high` for Pro. 36-38 — the message a customer **replied to** reaches the model as one
  line (`javob_konteksti`), history keeps the customer's own text, a `quote` wins over the
  whole message, and two parts replying to the same message quote it once.
  `test_biznes_yordamchi.py` 26 — the same on the draft path: the stored draft row and
  history carry no quote.
- `test_biznes_tejash.py` 9 — the debounce is at least 10 s and shorter than the smallest
  non-zero «Kutish vaqti» value; at 3 s 44% of customer batches were fragments.
- `test_biznes_uslub.py` 25 — with a learned description only the newest 10 samples go
  into the prompt; without one, all 25.
- `eval_biznes.py` `davom_*` (elliptical follow-ups), `reply_narx`, `hafta_dam` /
  `hafta_ish` (Knowledge is built from the run date, so the right answers are opposite and
  fixed on any day) — live, not unit tests.
