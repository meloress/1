# CHAT.md

The chat pipeline — `services/ai.py`, `handlers/messages.py`, `handlers/guest.py`,
`db/history.py`, `services/sandbox.py`, `services/places.py`, prompts, tools, voice. Moved
out of `CLAUDE.md` on 2026-10-28, when that file reached ~35 000 tokens loaded on every
session. `CLAUDE.md` keeps one line per section ("Where the long-form rules live"); the
reasons, the measurements and the bugs that paid for each rule are here, word for word.

### Token budget

The bot runs on OpenAI's free data-sharing grant. The dashboard lists two buckets — ~250k tokens/day for the big models (gpt-5.4, 5.2, 5.1, 5, 4.1, 4o, o1, o3) and ~2.5M/day for the mini/nano ones — but **the 5.6 family is not on that list, and the owner confirmed (2026-09-29) that `gpt-5.6-luna` is free up to 2.5M/day**. Do not "correct" this to 250k from the dashboard text; `TOKEN_KUNLIK_GRANT` is 2.5M for that reason. Before the September 2026 work the dashboard showed **20.307M input tokens over 8 days — 2.54M/day, i.e. 101% of the grant on an average day and 248% on the busiest one**; the excess is billed at standard rates, and nothing errors or falls back when the grant runs out.

⚠️ **Caching does not reduce that count.** OpenAI support confirmed (2026-09-09) the complimentary allowance is a *token quota*, not a discounted rate: cached and uncached input count the same. Caching only changes money, which matters once you exceed the grant. So the only lever is fewer tokens per round.

Nearly all of it is fixed overhead, not user text. Measured with `tiktoken` (`o200k_base`) — never estimate from character counts, that was 11% off:

| | free | Pro |
|---|---|---|
| `instructions` (prompt + concise + image note) | 5 891 | 5 891 |
| tool schemas (all doors closed) | 2 593 | 2 966 |
| capability manifest | 509 | 459 |
| **fixed total per round** | **8 993** | **9 316** |

(Re-measured 2026-12-17 by capturing the real request: +187 on both plans since the
last table, all prompt text — +151 the owner rules in IDENTITY (`6c5b2ba`), +31 the
quiz/flashcard wording while widgets are off (`f327737`). The 2026-12-17 audit fixes
changed no prompt or schema: 8 993 / 9 316 before and after. Also paid on every DM round
but not in this table: the time message (120) and the memory block (125-192).)

(+44 on 2026-11-05: the prompt now names the bot Vexon AI. +102 on 2026-11-10: the
`[test]` quiz rule — the first draft was +202 and was trimmed. +135 the same day: the
`ob_havo` tool schema, always attached — a weather question used to cost a whole search
round instead. Later that day: +40 the `[kartochka]` rule, +124 the `valyuta` schema (first
draft 206, trimmed), −34 `ob_havo` trimmed to 101, +4 manifest. Then +105 the
`namoz_vaqti` schema and +6 manifest. All measured with `tiktoken`; the per-row values
are the previous measurement plus these deltas.)
| history | 0 → ~8 200, then capped by the summary (~300) | |
| median user message | ~10 | |
| median reply | ~70 | |

Re-measured 2026-09-30 by capturing the real request (`_open_response_stream` faked, a
DM with `output_files` and `images_out`). Free has no `generate_image` but, since the
one-time reminder went free, it does carry `open_reminder`; its manifest is longer
because of the `PRO FEATURES` line.

That fixed total grew by 226 tokens on 2026-09-14/15 and both increases were deliberate,
paid for by a live bug: `internet_search` gained the `url` field (+136, reading a pasted
link instead of searching for it) and the capability manifest gained rules (4) and (5)
(+69/+86, after the whole manifest reached a user translated into Uzbek). Re-measure with
`tiktoken` after any schema or manifest edit — the table above is checked by nothing.

Those first three are what a round costs before the user has said anything. The Railway
log confirms it: sampled `[TOKEN]` lines run 7 697 (a free user, no `generate_image` or
`open_reminder`) to 16 304, and the whole spread is history — 3 of 10 sampled requests
carried ~8 000 tokens of it. **There is no hidden waste left.** History is the full reply
text, i.e. real context; trimming it is a quality decision, not a cleanup. Round 1
usually shows `keshdan 0 = 0%` and round 2 shows 90%+, which changes latency and money
but not the quota.

The input:output ratio is about 100:1, so `max_tokens` and stop sequences save nothing — output is already tiny. And a searched request runs **~1.7 rounds**, each re-sending the whole prefix, so every token removed from the prefix is saved that many times over.

`_log_token_usage()` in `services/ai.py` prints `[TOKEN] … kirish=… (keshdan … = NN%)` for every round and **also writes the round to `user_history`**, which is what the panel's token card reads — see `WEB_PANEL.md`. ⚠️ The card's day is the **grant day, UTC** (05:00 in Tashkent): OpenAI resets the grant at 00:00 UTC, and a Tashkent-midnight cut mixed two grant days and overstated the percentage — the owner caught it against the platform's own number (2026-10-31, `test_web_stats.py` 9f). The cached share is visible in both even though it does not reduce the quota.

Measure before optimising. The bot's own Postgres answers most questions — how many requests a day, how long replies are, how often a tool actually fires. Two guesses were wrong that way: model routing looked like a big win until `pick_reasoning_effort` turned out to classify only 3-4% of real messages as trivial (and length is a terrible proxy: "Manga Toshkent … kontrakt narxlarini ber" is 66 characters and needs a full web search), and trimming fetched page text looked worth 10% until a live search measured 1 877 tokens, not 4 000.

The cached prefix is **instructions + the tool schemas**, and OpenAI documents *changing the tools available mid-conversation* as a cache-miss cause. Two consequences. `prompt_cache_key` is set in `build_request_params()` per **plan**, never per user — the prefix is identical for everyone on a plan, and a per-user key would have ten active users each warming a private cache. And the tool loop rebuilds `active_tools` every round, dropping tools whose budget is spent, so rounds 2 and 3 of a searched request send a different prefix and start cold. Making the array stable would fix that, but the drop is also what forces the model to stop calling a spent tool, and one wasted round re-sends the whole context (~12k tokens) while the cache would only save part of it — so measure the `keshdan` percentage on multi-round requests before touching it.

`PROMPT_CACHE_RETENTION = "24h"` exists in `core/config.py` and is deliberately off: it fits a day-precision prefix perfectly, but cache **writes** cost more and OpenAI does not document how the complimentary daily grant counts them.

**Reasoning effort reads the conversation, not just the message (2026-11-03).** Until then
`none` was picked by *prefix* ("ha", "no", "hi", "ok"), so "hisobla 17*23", "noto'g'ri javob
berding" and the "ha" answering the bot's own «ishlanish yo'li bilan ko'rsataymi?» all ran with
no thinking — exactly the turns where the owner saw the bot "go crazy". Now `none` needs the
**whole** message to be greeting words, and `get_openai_reply` passes the earlier user turns of
`recent`: any message gets at least the level of the last 3 questions, a short one (≤120 chars)
one level more, capped at `medium` (Pro's `upgrade_effort_for_pro` lifts it to `high`). "Yes, do
it" and "that's wrong" are deliberately **not** told apart — a word list for that would be the
same brittle prefix trick in every language; both need more thought than their own text shows.
The quota cost (`message_cost`) still reads the text alone, so a "ha" costs a cheap message.

⛔️ **The "complex" keywords match at a word start, never inside a word (2026-12-17).** The old
`kw in lowered` found "bug" in «bugun», "api" in «kapital» / «terapiya» / "capital" and
"masala" in «masalan», so «bugun havo qanday» ran at `medium` (Pro: `high`) **and** was charged
the deep-message price — every question with "today" in it. `_COMPLEX_RE` anchors each keyword
to a word start (suffixed forms such as «kodni», «masalani», «bugni» still match) and
`_KALIT_ISTISNO` carves out the two everyday words that share a stem («bugun…», «masalan»);
«ehtimol» (colloquial "maybe") became «ehtimolli». Four `eval_chat` cases changed level
(`kurs`, `yangilik`, `ai_yangilik`, `ingliz`) and were re-run. A Business customer reply is
capped at `low` whatever this picks (`BIZNES_EFFORT_TAVAN`, `build_request_params(tavan=)`) —
see `BIZNES.md` «Javob sifati».

### The stop button needs two things aiogram won't do for you

`sendRichMessageDraft(can_stop=True)` makes Telegram send a `stopped_message_generation` update. aiogram 3.31.0 knows that type, so `main.py` registers a plain `@dp.stopped_message_generation()` observer that maps `event.draft_id` → `handlers.messages.request_stop()`. Registration order does not matter — the observer does not touch the `dp.message` chain.

`allowed_updates` therefore needs no manual patching: `dp.resolve_used_update_types()` finds the type from that handler. Both workarounds this used to need (an `outer_middleware` catching the update before `event_type` resolved it, and appending the type by hand) were removed with the 3.29 → 3.31 upgrade; `tests/test_bot_api_103.py` check 39 guards that the resolver really lists it.

⚠️ 3.31 turned the 10.3 fields `InlineKeyboardButton.disabled` and `InlineKeyboardMarkup.force_reply` into **real model fields** — they used to live in `model_extra`. Anything reading them must check both, `pro._downgrade_kb()` included: reading only `model_extra` there dropped `disabled` from the fallback keyboard, producing a typeless button that gets the whole message rejected.

Drafts are private-chat-only (API limit); `sendRichMessage` is not. `process_stream_draft` keeps those two as separate flags (`using_rich_draft` vs `can_send_rich`) — merging them again would strip tables, collapsed sources and images from every group answer.

### The tool loop (`services/ai.py`)

⛔️ **The final response comes from the terminal event, not `get_final_response()`
(2026-12-17).** The SDK (openai 2.44) returns it only after `response.completed`; a stream
ending in `response.incomplete` (the 16 000-token output cap, reasoning included) raised
`RuntimeError` there — the user watched the whole answer stream in and then saw it replaced
by «❌ Xatolik», and Retry hit the same cap. The loop now reads `event.response` from
`response.completed` / `response.incomplete`; an incomplete answer with text is delivered,
one with a half-written tool call and no text raises (Retry button, points back) instead of
opening a round with a broken call. `rounds_left` for the file tool is the smaller of the
file and the total budget, so the «last attempt» warning also fires when `MAX_TOTAL_ROUNDS`
ends first (/research: 5 searches + door). `test_javob_uzildi.py`.

`get_openai_reply()` streams from the Responses API and runs a tool loop with **per-tool round budgets** (`MAX_SEARCH_ROUNDS`, `MAX_FILE_ROUNDS`, `MAX_IMAGE_ROUNDS`, `MAX_MEMORY_ROUNDS`, `MAX_REMINDER_ROUNDS`, `MAX_NEARBY_ROUNDS`, plus `MAX_TOTAL_ROUNDS`). When a budget is spent the tool is dropped from `active_tools`, forcing the model to answer.

Tools: `internet_search`, `run_python_sandbox`, `generate_image`, `edit_image`, `update_memory`, `manage_reminder`, `find_nearby`. Three of them are reached through a cheap door (`start_file_task`, `open_memory`, `open_reminder`) — see below.

⚠️ **`open_capabilities` is a fourth door of a different kind**: it attaches nothing, it
*returns* the answer (the bot's feature list plus the reader's plan) and the model writes
from that. Same economics — 244 tokens every round, ~400-2 400 only when called — but it does
not turn a mode on, so it has no `_mode` flag and it caps itself at one call. See "What
the model may claim it can do".

**Three tools are attached in two steps, and that is a token decision.** A cheap
"door" is always attached; the expensive real schema arrives only on the round after the
model opens it. `start_file_task` 212 → `run_python_sandbox` 5 578; `open_memory` 248 →
`update_memory` 764; `open_reminder` 212 → `manage_reminder` 772. Measured with
`tiktoken`. The door costs one extra round on the small fraction of requests that use the
tool, and saves the difference on every round of every other request — memory was used in
13 of 1 210 measured requests and the reminder tool in **none**, while `update_memory`
was attached to every DM request and `manage_reminder` to every Pro one. Opening a door
does **not** consume that tool's round budget (`memory_rounds` increments only on the
real call), or opening it would eat the budget the actual write needs. Each door needs
its own `elif` above the bare `else`, and `_capability_manifest()` must name the *door*,
never the tool behind it.

**The file tool's own numbers.** `run_python_sandbox`'s description is the whole layout manual — **5 578 tokens** measured with `tiktoken` — and the model writes the code *inside* the call, so the manual cannot move out of the schema. But `file_task_enabled` is `output_files is not None`, i.e. every DM request, while the tool is actually called in 1.4% of them (17 of 1 210 measured). So a **212-token** `start_file_task` door is attached instead; when the model calls it, `file_mode` turns on and the full tool arrives on the next round. That saves **5 366 tokens per round** — and a round is re-sent in full each loop iteration, so the real saving is that times the round count. The cost is one extra round on the 1.4%. `file_mode` stays on for the rest of the request because the file loop retries up to four times. Two things must hold: `start_file_task` needs its own `elif` above the bare `else` (otherwise "make me a presentation" becomes a DuckDuckGo query), and `_capability_manifest()` must name the tool that is *actually attached* — naming `run_python_sandbox` there would have the model call a tool it does not have.

**Dispatch order matters**: the `else` branch routes any unknown tool name to web search, so every named tool must be an `elif` *above* it — otherwise "menga rasm chiz" silently becomes a DuckDuckGo query.

**A tool that quietly returns nothing is how the context explodes.** Images are searched once per request — re-running would shift catalogue numbers under a `[rasm:2]` the model has already written — but the repeat call still re-emits the same catalogue. Returning silence taught the model "no images found", so it searched again, and again; each round appends full page text, and by round three the request hit OpenAI's 200k TPM ceiling and the whole answer was lost after 50 seconds of work. Any budget that drops a tool must say so in the tool output.

`RateLimitError` arrives **mid-stream**, not when the stream opens: the SDK sends the request on the first iteration, so `_open_response_stream()`'s fallback ladder never sees a 429 and the answer died outright. The round is retried once after `RATE_LIMIT_RETRY_DELAY` — but only if no text has been yielded yet, otherwise the user would see the start of the answer twice.

**Pro gating is done by omission**: `image_enabled = ... and is_pro`. Free users never see the schema, so no tokens are spent advertising a tool they cannot use. Flipping a feature to free-with-upsell means removing `is_pro` from that condition; the task functions already validate independently.

⚠️ **Reminders are the one feature that did flip (2026-09-29):** `reminder_enabled = user_id is not None`, so a free user can set a **one-time** reminder. Recurring (`repeat != "once"`) and `task=true` stay Pro, and that gate is in `_run_reminder_task(is_pro=…)`, not in the schema — the model is told "Pro only" and the DB is never touched (`test_reminders.py` check 23). The cost is the `open_reminder` door (212 tokens) on every free round.

⚠️ **A reminder comes back to the topic it was set in.** `scheduled_tasks.thread_id` (0 = no topic, and always 0 from guest mode), passed only when `chat_id == user_id`. Delivery tries the topic first and falls back to the plain DM (`_mavzular()`), because a deleted topic must not swallow a reminder someone relies on; a task's result is written to the history of the topic it actually landed in (check 24).

Photos (DM and guest) go through `get_openai_reply(input_image=)` — the old single-round `get_vision_reply()` is deleted.

`[CLEAR_TEXT]` travels through the same chunk stream as content and is emitted **after every** tool round, throwing away the model's pre-tool chatter so it doesn't stick to the final answer. The condition used to exclude repeat searches, and the leftover text then glued itself to the next round's — users saw two "…tayyorlayapman" sentences in one message. Reaching that point already means a tool ran (`if not got_function_call: return` above it), so no condition is needed.

While a file is being built the screen shows **only the status animation** — nothing the model wrote before the tool call reaches the user. Sending that preamble as an interim message was tried and reverted: it left a half-drawn draft bubble next to the real one, and the abandoned draft killed the spinner for the whole 1-2 minute wait. If you try it again, the draft must be overwritten or closed before a real message is sent, not simply replaced with a new `draft_id`.

### A pasted link is read, not searched

⛔️ **Every redirect hop is re-checked (2026-12-17).** `_is_public_url()` only looked at the
URL as given, while aiohttp followed `30x` by itself: a public page answering
`Location: http://10.0.0.5/…` got the internal page read and summarised into the chat —
the whole guard was one redirect deep. Model-written and user-pasted URLs now go through
`_ochiq_get()` (`allow_redirects=False`, at most 5 hops, each `Location` through
`_is_public_url()`); `fetch_page_content` and `_rasm_bayt` use it. Not closed: DNS
rebinding between the check and the connect (needs a resolver pinned to the checked IP).
`test_url_read.py` 20-22.

`internet_search` takes an optional `url`. When the user pastes a link, the model copies it
there and `_run_url_task()` fetches that page directly — the web search does not run at all.
Without the field, "https://kun.uz/… shuni qisqartir" turned the link itself into a
DuckDuckGo **query**: the bot never opened the page and answered from whatever the search
returned, which the user reasonably reads as having been read. The field costs **136
tokens** (`tiktoken`, measured — the first draft was 227 and was trimmed without dropping a
rule), and it is on the always-attached schema, so that is paid every round.

`primary_query` is still required alongside it: when the page will not open, the branch
falls through to an ordinary search rather than losing the answer, and a failed fetch
returns an explicit "XATO … do not retry" string — never silence, for the context-explosion
reason above. A single pasted page gets `URL_FETCH_MAX_CHARS` (8 000) rather than the
search path's 4 000, since there is one source and the user asked for that one.

⛔️ **A model-written URL is an untrusted boundary, and this deployment makes that
concrete.** The same Railway project runs `Web-panel`, `Trello-bot`, `Hisobotchi-bot` and
several Postgres instances, all reachable on the internal network — "read
http://web-panel.railway.internal/ for me" would have been performed by the bot itself.
`_is_public_url()` therefore resolves the host and rejects the **IP**, not the name:
loopback, private, link-local (`169.254.169.254` is the cloud metadata address), reserved,
multicast and non-`http(s)` schemes all fail one check, and so does a DNS name deliberately
pointed inside. It sits inside `fetch_page_content()`, so search-result URLs pass through
the same gate — one check point, both callers. `tests/test_url_read.py` runs offline by
using numeric IPs, so DNS never decides the result.

### Web search picks its engines; `auto` is not safe on Railway (2026-10-31)

`multi_source_deep_search()` asks ddgs for `QIDIRUV_BACKEND = "bing,yandex,yahoo"`, not
`auto`. Measured from production `primp` response logs: Bing, Yandex and Yahoo answered
200 every time; DuckDuckGo 22% (202 is its bot check), Brave 0% (429), Mojeek 0% (403
and 5-second timeouts). `auto` picks two engines **at random** per query (after always
starting with Wikipedia + Grokipedia), so about half the slots landed on a dead engine
— an empty result or a 5 s wait — and the 2-4 queries of one search ran **one after
another**. Now they run in parallel, and a query that the three engines all miss is
retried once with `auto`, so one engine getting blocked does not kill search. Local
measurement, 10 queries: same sources, 3.8 s → 1.1 s average. If search degrades,
count `Error in engine X` in the log before touching anything else. `tests/test_qidiruv.py`.

**Update 2026-11-05: Bing was never really there.** In ddgs 9.14 `bing` exists for images
and news but **not for text**. The production log shows 134 × "bing - backends do not
exist", so search had silently been running on two engines.

Current setup:
- `QIDIRUV_BACKEND = "yandex,yahoo"`.
- `tests/test_qidiruv.py` check 1 compares every listed engine with ddgs's own
  `ENGINES["text"]`, so a library upgrade that drops one fails the test.

`qidiruv_sync()` replaced the `auto` retry. That retry picked mojeek or duckduckgo at random
and got Railway timeouts from them (82 + 63 in the log). It works in three steps:
1. **Second try.** An empty answer is retried once, without the `site:` operators if the
   query had any (`site_siz()`). Most logged "No results" were `site:` queries, and engines
   also return empty at random (1 of 12 in a local run).
2. **Wikipedia fallback** (`QIDIRUV_ZAXIRA`), only when the engines **failed** (a connection
   error) and never on a plain "No results". On a narrow query an unrelated encyclopedia
   page would mislead the model.
3. **Logging.** "No results" is logged at INFO, not ERROR.

The deploy self-check (`handlers/tiklanish.py`) also runs one search, so engines blocked
from Railway's IP show up right after a deploy.

### Photos: two separate pipelines that must not be confused

⚠️ **A picture sent *as a file* is shown to the model too (2026-12-17).** Live: an iPhone
screenshot sent as a document (`IMG_1751.PNG`) went down the document path, which told the
model «just answer what is in the picture» while giving it no picture; two sandbox rounds
later the user re-sent it as a photo. `handle_document` now converts an image document with
`_to_jpeg` and passes it as `input_image` (the raw bytes still go to the sandbox); a file
Pillow cannot open stays on the old path. `test_hujjat_rasm.py`.

⚠️ **A photo sent after a document keeps the document (2026-12-17).** Live: a .docx, then a
photo «add this to the document» — the photo replaced the remembered file and the sandbox
has one input slot, so the model looked for `input.docx`, found only `input.jpg` and asked
for the file again. `messages.qoshimcha_fayl()` hands the remembered non-image file (the
user's or one the bot produced) to the photo request as an extra sandbox file with a
one-line note; `get_gpt_reply(qoshimcha_fayllar=)`. `test_qoshimcha_fayl.py`.

A photo in a **chat reply** and a photo **inside a document** share nothing but the search call, and mixing them up is the failure mode users actually hit.

- **In chat**: `internet_search(want_images=true)` searches, validates each URL is live, and stores the hits in `images_out`. `images_only=true` is the same path with the web search skipped entirely — it exists because a picture used to be possible only when the model happened to search, so any answer written from the model's own knowledge arrived with no image at all. It still spends a `search_rounds` slot (otherwise the model can ask for pictures forever), it implies `want_images` in code because the model forgets one of the two, and it never injects `_SYNTHESIS_SYSTEM` — that prompt demands a sources list, and an images-only call has no sources. The URL is deliberately **never shown to the model** — it costs 30-60 tokens each and the model rewrites them into dead links. The model only sees `[rasm:1]` / `[rasmlar]` tokens (~25 tokens total); `embed_images()` swaps them for real media blocks just before sending — one image as a bare block, 2 to `SEARCH_IMAGE_COLLAGE_MAX` (4) as a `<tg-collage>` (all on one screen), 5 to `SEARCH_IMAGE_MAX` (10) as a `<tg-slideshow>` — how many are fetched comes from the model's `image_count`, so "10 ta rasm topib ber" works and the slideshow branch is finally reachable. A collage carries a single caption, so its inner blocks are built without one and every source goes into one `<figcaption>`: the photo is someone else's and the credit is not optional, and `strip_image_tokens()` scrubs them from every fallback path and from the streaming draft. Telegram fetches the URL itself — nothing is downloaded.
- **In a document**: see the Sandbox section. Bytes, not URLs.

The routing between them is prompt-level and fragile: adding the word "rasm" to the file tool's description was enough to make *every* request ("olma haqida ma'lumot ber") turn into a file task. Both tool descriptions now carry an explicit ⛔️ pointing at the other one, and `IMAGE_CAPABILITY_NOTE` in the system prompt exists because the model would otherwise answer "I can't send pictures" without calling any tool at all.

**The model picks the photos by looking at them.** `search_images()` gathers ~20 candidates, checks they are live, and then hands the thumbnails to `SEARCH_IMAGE_PICK_MODEL` (`gpt-4.1`, `detail: "low"` = 82 tokens each) in **one** call together with the user's actual request; the picker returns the indices it wants plus a short Uzbek description of each. That description is what makes "what colour is the car in the first photo" answerable, and it is deliberately written from the image, not from the request. The picker runs on a **different model from the main answer**; if it fails for any reason the first N candidates are used, i.e. the old behaviour, so a picture is never lost. An empty pick is a valid answer — an unrelated photo is worse than none.

⚠️ **The picker is shown Bing's thumbnail, not the original (2026-11-05).** OpenAI often cannot download the original site's file (hotlink protection, slow servers). One such image failed the **whole** call with 400 "Error while downloading file" (6 times in the log), and each time the unseen first-N went out.
- `_kor_manba()` passes `thumbnail` (Bing's CDN) when the result has one. `detail: low` scales the image to 512 px anyway.
- If OpenAI still cannot download, `_rasm_bayt()` fetches the images itself. It uses `_is_public_url()`, resizes to 512 px JPEG and resends them as `data:` URLs.
  - An image that cannot be downloaded is dropped; it would not have reached the user either.
  - The picker's numbers then refer to the new list.
- The user is still sent the original `url`. `tests/test_image_pick.py` 34-38.

⛔️ **The picker model must be tile-based, and that is a 23x decision.** `detail: "low"`
is honoured only by tile-based models (gpt-4o, gpt-4.1, gpt-5, gpt-5.1), where it means
~85 tokens regardless of image size. Patch-based models (gpt-4.1-mini, -nano, o4-mini)
**ignore `detail` entirely** and bill 32×32 patches times a multiplier. This was live:
with `gpt-4.1-mini` a single image request logged **47 843 input tokens** (22 candidates,
~2 175 each) and a 34-candidate request blew through `SEARCH_IMAGE_PICK_TIMEOUT` and fell
back to the unseen first-N. Measured on one live URL at `detail: "low"` (2026-09-10):

| model | tokens/image |
|---|---|
| gpt-4.1 | **82** |
| gpt-5-mini / gpt-5.4-mini | 1 390 |
| gpt-4.1-mini | 1 878 |
| gpt-4o-mini | 2 830 |

`tests/test_image_pick.py` checks 31-33 guard the model choice, its presence in the free
list, and the candidate count times the per-image cost. Note also that
`asyncio.TimeoutError` has an **empty** `str()`, so the failure log used to end in a
colon and say nothing; it now falls back to the exception class name and prints the
candidate count.

**Commons and `ddgs` are both queried and merged**, Commons first. It used to be Commons with `ddgs` as a fallback, and that is what produced the worst live bug: Commons is a free-licence encyclopedia archive with no tuning photos, so "BMW 540i tuning body kit" returned nothing, `_images_sync()` shortened the query until Commons *did* answer, and the user got the plain "BMW 540i" shots back — the same four, every time, however they refined the request. The fallback never ran because Commons always answered something. On the server DuckDuckGo's image endpoint answers `403` (datacenter IP) and `ddgs` silently switches to Bing, whose results can be unrelated ("Hongqi H5 Classic" once returned Roblox avatars) — that is now the picker's job to reject, not a filter's.

Query shortening is the **last resort**, not the first: only when *both* sources come back empty does `_images_sync()` walk the query down to 3 words, then to 2. Both steps are needed — "Hongqi H5 new model" trimmed to 3 is still "Hongqi H5 new", which also returns nothing. `_title_stem()` collapses "BMW 540i (G30) China", "… (2)", "… (3)" into one candidate: they are frames of a single shoot with different URLs, so URL dedupe alone handed the user one picture four times. URLs already sent in this chat (`core/memory.py::recent_sent_images`, cleared by `/new`) are dropped too — a repeat request must return something new or say so honestly. And `upload.wikimedia.org` is in `_TRUSTED_IMAGE_HOSTS`, so its URLs skip the liveness probe entirely: the API already guarantees they exist, while ten parallel probes earn a `429` that made live images look dead (10 candidates collapsed to 1).

The query itself is separated too. A web query is written for articles (`site:`, long phrases, figures) and is useless against an image index, so `internet_search` takes an optional short English `image_query`, and `image_query()` strips operators and bare numbers from the fallback — but **not four-digit years**: "Hongqi H5 2025" and "Hongqi H5" are different cars, and dropping the year is how a request for the new model kept returning the same old photo. `_image_relevant()` then requires one meaningful query word in the title/URL/source — when nothing matches, **no image is sent at all**, because an unrelated photo on a slide is worse than an empty one.

`[rasm:N]` is valid **only inside the reply that produced the catalogue**, so `safe_update_history()` rewrites it through `image_tokens_to_history()` before anything reaches `chat_messages` — the token becomes `[yuborilgan rasm: <description>]`. A raw token left in history reads to the model as still-live: on "rasm yubor" it would re-emit `[rasm:1]` instead of calling the tool, `embed_images()` would silently drop it, and the user got an empty answer. Deleting it outright was the other extreme — the model then had no idea what it had sent. Keeping the description costs ~15 tokens per image and is what lets it answer questions about a photo it already sent. Both the catalogue text and `IMAGE_CAPABILITY_NOTE` say outright that a link never substitutes for a picture and that every repeat request needs its own search.

Image search runs with `safesearch="on"` (`SEARCH_IMAGE_SAFESEARCH`); the library default `moderate` was not enough for a bot with no age gate.

### A failed send is not the same as a rejected send

⚠️ **The background senders follow this rule too (2026-12-17).** Reminders, scheduled tasks,
«Sog'indik» and the digest retried on any `None` — a timeout included — so a task result
whose pictures Telegram was still fetching went out again without pictures, and then a
third time as a model-written reminder. `helpers._rich_yetdi()` treats `OUTCOME_UNKNOWN` as
delivered; the digest does the same inline. `test_reminders.py` 28.

⚠️ **The last «plain» rung must say `parse_mode=None`.** The bot default is HTML, so
`message.answer(text)` is *not* plain: a reply with a bare `<` failed Markdown, then failed
HTML, and vanished. `_answer_plain` / `_edit_message_fallback`, `test_streaming.py` 13-14.

`_telegram_api_request` reports *why* a call failed through an `outcome` out-param: `OUTCOME_REJECTED` (Telegram answered `ok:false`) versus `OUTCOME_UNKNOWN` (timeout, connection reset). The rich-message fallback ladder retries in a plainer form **only** on REJECTED. On UNKNOWN it gives up silently, because the message may well have arrived.

This exists because the shared aiohttp session caps every call at 10s — right for the 0.6s draft pings it was tuned for, wrong for a rich message carrying image URLs, since Telegram fetches each image from the source site before it creates the message. The client timed out, the ladder concluded "rejected", re-sent without images, and Telegram delivered both: users saw the same answer twice, once with photos and once without. Media sends now get `RICH_MEDIA_TIMEOUT` instead.

A 429 is neither: the message was refused *for now*. `core.loader.FloodKutish`, a request middleware on the bot's own session, waits `retry_after` (≤ 30 s, two retries) and sends again — but only for **send** methods (`_YUBORISH`). On 2026-11-20 one chat had 11 answer parts and 2 files refused in one second with «retry in 12» and they were simply lost: `_answer_plain()` and the file sender caught the 429 like any other error. Drafts, edits and chat actions are left out on purpose (waiting would stall the stream, and the next ping comes anyway), as are callback/guest answers (their deadline would pass) and `getUpdates` (aiogram retries it). The same middleware re-sends on `ClientConnectorError` (the request never reached Telegram, so no duplicate is possible: a Business customer went unanswered four times in five days). ⚠️ It never re-sends on a **timeout**, for the reason above. It does not cover `_telegram_api_request` (raw HTTP); that path has its own ladder. `test_flood.py`.

### Splitting a long answer must not cut a construct in half

The cut point is chosen **in order** — blank line, then newline, then space — not as the
last whitespace of any kind (`max()` did that and cut mid-sentence with a paragraph break
available). `_MD_LINK_RE` bounds the label (`{0,300}`): unbounded, one line of unclosed
`[` ran quadratically — 10 s at 30 000 characters, inside the event loop, i.e. the bot
frozen for everyone. `test_bolish_mayda.py`.

`_split_for_telegram()` breaks answers at a limit that depends on the send path — `MAX_RICH_CHARS` (30000, rich messages cap at 32768) or `MAX_PLAIN_CHARS` (4000, `sendMessage` caps at 4096) — and the cut point lands wherever the last newline or space happens to be. Three constructs cannot survive that cut and are handled explicitly: an open code fence is closed and reopened with its language on the next part, and `_safe_cut()` moves the boundary *before* a markdown link and *before* a footnote pair. Splitting `[OLX Uzbekistan](https://…)` in the middle leaves both halves as literal text — that is how a sources list once reached a user as `• [OLX` followed by `Uzbekistan](https://…)`. A footnote is the same shape with its halves far apart — `[^1]` sits in the text, `[^1]: …` at the very end — so `_safe_cut()` takes the whole remaining text, not `rest[:limit]`, or the definition beyond the limit would be invisible to it. Anything else added to answers with paired syntax needs the same treatment. `==marked==`, `<sub>`/`<sup>` and `- [ ]` need no code at all: Telegram renders them and `build_rich_markdown()` passes them through untouched — they are prompt rules only.

A collapsible section is the one construct the model does not write itself: it writes `[batafsil: Title] … [/batafsil]` and `build_rich_markdown()` turns the pair into `<details>`, inside `_protect_spans()` so a marker in a code block stays text. Same reason as `[rasm:N]` — a malformed marker is dropped, malformed HTML gets the whole message rejected. An unpaired marker is therefore discarded, and a nested one is flattened. A pull quote works the same way: `[iqtibos: the words | who said them]` becomes `<aside>…<cite>…</cite></aside>`, the author half optional. Markdown is not parsed inside `<aside>` (only `<details>`, `<tg-collage>` and `<tg-slideshow>` parse it), so both halves are html-escaped there — unlike a `<details>` body, which stays markdown. The draft and the plain fallback are not rich, so `strip_rich_tokens()` renders both markers as plain text there (bold heading, «quoted» line); it sits beside `strip_image_tokens()` at the same two call sites.

A part cut to the rich size cannot be handed to the plain fallback as-is: when a rich message is rejected, the part is re-split with `MAX_PLAIN_CHARS` before `_answer_plain()`. Skipping that loses the whole answer — worse than the small limit it replaced. `push_update()` likewise trims the draft (rich) and the plain waiting message to different limits, since the draft can degrade to the latter mid-stream.

### A code fence in the `markdown` field breaks Telegram Web

⚠️ **A fence may be indented (2026-12-17).** The model puts code under a numbered step with
three spaces. The four fence regexes required the closing ``` at column 0, so an indented
block never closed and paired with the *opening* fence of the next block: the step text
landed in `<pre>`, the real code became plain text, and with 30+ lines in between the
answer body left the chat as `kod_1.sh`. They now allow `[ \t]*` before the closing fence,
trailing spaces after the language and `c#`. `test_code_blocks.py` 11-15.

Telegram turns ` ``` ` in a rich message's `markdown` field into the new **copyable code block** content type, which Web-K reports as `messageMediaUnsupported` — the reader sees "This message is not supported on Telegram Web" *instead of the whole answer*. Mobile and desktop render it fine, so this only shows up on the web client. `code_fences_to_html()` (`services/ai.py`) rewrites every fence to `<pre><code class="language-…">`, which is plain text plus `MessageEntityPre` and renders everywhere. It is called from `_protect_spans()` (so the later table/date/emoji passes never see the code), from the streaming draft, and from the two guest rich payloads — but **not** on the plain `text` fallback, which goes out with `parse_mode="Markdown"` and needs the fence intact.

Code longer than `LONG_CODE_LINES` (30) leaves the message entirely: `_extract_long_code()` pulls it out, `_send_output_files()` sends it as `kod_1.py`, and the text keeps a one-line note. The **original** text with the code still goes to history (`history_text`), otherwise "now change that code" would have nothing to work with.

### One request per user, and messages queue instead of vanishing

Telegram splits a message over 4096 chars into several updates, so every incoming text goes through the debounce buffer in `core/memory.py` (`text_merge_buffers`, per-chat `asyncio.Lock`) and is merged after `TEXT_MERGE_WAIT` (1.5s) — joined with `"\n"`, since the parts may equally be separate messages. The old "short first message goes through instantly" shortcut was removed: it turned three quick messages into three independent requests, the first of which then locked out the other two.

While a reply is generating, `busy_handler` (`GeneratingState.generating`) **appends to that same buffer** and `_navbatni_uygot()` starts it once the state is cleared — order matters, or the queued message re-enters the busy state and loops. ⚠️ **Every** path that sets `GeneratingState` (text, photo, document, voice, `/research`) must call it in its `finally`: `busy_handler` says "Navbatga oldim" regardless of what is running, and until 2026-09-29 only the text path woke the queue — a message typed during a photo answer silently vanished (`test_topics.py` check 22). Commands and media keep the old "please wait" behaviour: a queued `/pro` would be sent to GPT as a question. `TEXT_MERGE_BUFFER_TTL` is 600s because the buffer now has to survive a whole generation, not just a 1.5s timer.

`_next_or_stop()` enforces `STREAM_IDLE_TIMEOUT` (180s) — an **idle** limit, not a total one. A file task or a deep research legitimately goes minutes without emitting a chunk, and a total budget would kill exactly the work that needs it. On timeout a partial answer is still delivered (with a note); with nothing at all it raises, and the caller's existing `except` gives the user a clean error plus the retry button and refunds the points.

**Self-healing (2026-11-05)**

Every path sets the state through `_band()` and clears it through `_bosh()`.
`tests/test_tiklanish.py` 12-13 fail on a bare `set_state` / `state.clear()` pair.

- **A stuck state clears itself.**
  - `_band()` writes `band_vaqt` and a per-request `band_kalit` into the FSM data.
  - When `busy_handler` sees a state older than `BAND_MAX` (15 min), it clears the state and
    raises `SkipHandler`. The message then falls through to `general_router`, the next
    router. Before this, a reply that hung without raising locked the user into "Iltimos
    kuting" until the next deploy.
  - `BAND_MAX` is deliberately far above any real reply: there is no total budget, only
    the idle one.
  - `_bosh()` clears only its **own** state. A stuck request that finishes late must not
    switch off the guard of the request that replaced it, or that request would get a
    parallel twin.
- **A reply killed by a deploy is not lost.** `_band()` also writes the request to
  `jarayondagi_javob`, and `_bosh()` deletes the row. A new process waits `KECHIKISH` (120 s)
  before acting, because old and new containers overlap for a few seconds. It then takes
  every row left by other processes (one `DELETE … RETURNING`) and acts on the rows newer
  than 30 min:
  - it refunds the points (`narx`, 0 for unlimited plans);
  - it tells each chat once that the reply was cut off;
  - for text, it puts the question into `failed_requests`, so the ordinary «↻ Qayta so'rash»
    button works unchanged.
  - The research counter is not refunded (`ponytail:` in the code).
  - ⛔️ This runs **only on Railway** (`RAILWAY_GIT_COMMIT_SHA`): a local run reads the
    production database and would message production users from the wrong bot.
- **After every deploy, the bot checks itself** (`ozini_tekshir()` in `handlers/tiklanish.py`).
  - It checks the database, OpenAI (`avto_tatil.sinov()`), Telegram, the sandbox and the
    panel, retrying each once.
  - It sends one message to the superadmin: a silent ✅, or a ❌ that also goes to the
    watch group and names what broke.
- **Shutdown closes what it opened.** `main.py` wraps polling in `finally: _yopish()`, which:
  - stops the old bot's poller (`eski_bot.toxtat()`). It runs with `handle_signals=False`,
    so SIGTERM never reached it;
  - closes the shared HTTP sessions of the text and guest paths.

  Before this, every deploy left "Unclosed client session" in the log. Each step is capped at
  5 s, and one hanging step does not block the rest.

**Reply speed is measured, not guessed (2026-11-05)**

Each of the five chat paths is one `@olchov.oqim` (`matn`, `rasm`, `ovoz`, `hujjat`,
`tadqiqot`), the same instrument Business already used.

What is recorded:
- **First word.** `process_stream_draft()` calls `olchov.ttft()` on the first real text, the
  moment the user sees something. Only the first call counts.
- **Total time and rounds.** Model rounds and tokens come from `_log_token_usage`.
- **What is left out:**
  - The document path calls `olchov.boshlash()` after waiting for the user's instruction, so
    the user's typing is not counted as bot time.
  - The text path's 1.5 s merge wait is excluded on purpose: it is a constant.

Where it goes:
- On Railway only, every flow that called the model goes into `javob_vaqti`. It holds numbers
  only: no text, no user id. Rows older than 14 days are cleaned up on about 1 in 200 writes.
- The panel's «Tizim» card shows the last 24 h for each flow: median and 90th percentile of
  first word and total.
- The criterion is "the user saw an answer" (`ttft_ms` present), not `natija`. A chat error is
  caught inside `send_error_with_retry`, so the flow still ends as `tugadi`.
- `tests/test_olchov.py` 10-14; the SQL was run on pgserver.

### Live streaming: what a rejected draft means

`push_update()` writes the accumulating answer to a `sendRichMessageDraft`, throttled to `PUSH_INTERVAL` (1.0s) **and** `PUSH_MIN_CHARS` (100) — with the first chunk forced through, because the wait is felt at the start. Editing per chunk earns a 429 and freezes the stream.

A failed draft ping is **not** proof the draft is unusable. `rich_draft_ok` records whether any draft (animation frame or content push) ever succeeded: if one has, a rejection is treated as a temporary flood-wait and retried (`RICH_DRAFT_FAILURE_LIMIT`); if none ever has, the path is abandoned immediately so the user gets the plain waiting message without delay. `_edit_message_fallback()` handles `TelegramRetryAfter` itself instead of swallowing it with every other exception.

⛔️ **The draft is closed after the final message (2026-12-11).** `_draftni_yop()` overwrites it
with empty markdown once the answer is sent (and before the "stream went silent" raise) — the
same live-verified close `_status_indicator()` does. Without it a short reply left a ghost: «salom»
got a «Sal ✍️» bubble *and* the real answer, because the forced first push and the final send
land a few hundred ms apart and a draft update arriving after the message is not dropped by the
client. `test_streaming.py` 12.

The status animation is **restarted** when a `[STATUS]` chunk arrives after text has already streamed — the model often writes "let me search…" first, which stops the animator, and the screen then sat frozen on stale text for the 20-60s the tool ran. `/research` has its own eight-stage status list; `[STATUS]search` from inside it must not overwrite it.

### The model must not name its own tools

The system prompt has a `CONFIDENTIAL` section, but a prompt rule is not a guarantee — in a live test the bot correctly refused to print the system prompt and then listed `internet_search`, `run_python_sandbox`, … anyway. `strip_internal_names()` (`services/ai.py`) is the second layer: it replaces the real names from `INTERNAL_TOOL_NAMES` (`core/config.py`, the single list) with neutral Uzbek descriptions, on the final text, on the streaming draft, and in the guest path. It deliberately scrubs code blocks too — "list your tools as a python list" is exactly the way around it. `tests/test_no_tool_leak.py` asserts the list matches the actual tool schemas, so a new tool fails the test until it is added.

The prompt also carries a phishing/social-engineering section that fixes the *shape* of the answer (fake placeholders, a visible simulation label, red flags instead of a ready-to-send message) while explicitly forbidding over-refusal of ordinary security questions. `tests/test_safety_prompt.py` only guards that the section still exists — the wording is not asserted.

### A Latin question gets a Latin answer — enforced in code (2026-11-05)

The LANGUAGE section says "lotin yozuvida", and the model still switched to Cyrillic in short
courtesy lines: `eval_chat` `rahmat` 2/2 — «Arzimaydi, xursandman. Кейин яна керак бўлса,
ёзаверинг». `messages._alifbo()` runs on the final text in `process_stream_draft()` (so the send
and the history both get it) and reuses Business's `alifboga_mosla()`. Two extra conditions keep
it narrow:
- It acts only when the answer has an Uzbek-only letter (ўғқҳ), so a Russian quote or song
  title is left alone.
- It acts only when the answer also has Latin letters. A fully Cyrillic answer was chosen on
  purpose.
- It never acts when the question or the answer names the script, in any spelling
  (`_KIRILL_SORALDI`: kirill, krill, kiril, кирил, «eski alifbo»).

⛔️ Live regression, 2026-11-05: the first version matched only «kirill». A user wrote «krillcha
yozib ber», and the code turned the model's correct Cyrillic into Latin four times in a row. The
converted text went into history, so each time the model apologised and wrote Cyrillic again.
`test_alifbo.py` 6-7. A user who writes in Cyrillic is never touched. Known gap: voice, a photo
without a caption, and the retry button have no question text, so a Cyrillic-Uzbek user there
gets Latin. The streaming draft is not converted; the final message replaces it.

### The prompt is sent whole on every round, so duplication is expensive

The free daily grant counts tokens, not requests, and caching does not reduce that count (OpenAI support, 2026-09-09) — so anything in `instructions` is paid for on **every round of every request**, and a searched request runs ~1.7 rounds. Measured with `tiktoken` (`o200k_base`), not estimated — see the table in "Token budget" (8 280 free / 8 603 Pro per round; +33 from `open_capabilities(bolim)`, 2026-10-06).

`STRICT_MATH_RULES` used to be appended after the whole prompt and was a near-verbatim copy of the template's own `MATH, PHYSICS & CHEMISTRY` section — nine rules stated twice, side by side in one string, 274 tokens per round. It is gone; the two phrases that were unique to it ("This is a hard requirement", "There are no other acceptable delimiters") were folded into the section that remains. `CONCISE_INSTRUCTION` likewise lost the three sentences that repeated `OUTPUT CONTRACT` rule 4.

`tests/test_prompt_rules.py` is the guard: it asserts 60 individual rules are still present in the assembled `instructions`, whichever section they live in. Run it before and after any prompt edit — it was written *before* the deduplication and passed identically after, which is what made the change safe to ship. A mechanical cross-block similarity scan found no other duplication above 60%, so there is no more fat of this kind; further shrinking means rewriting prose, which is a quality decision, not a cleanup.

⚠️ The scan cannot see across languages: the tool descriptions are Uzbek and the prompt is English, so `IMAGE_CAPABILITY_NOTE` overlaps `internet_search`'s `want_images` / `images_only` descriptions without any lexical match. That overlap is deliberate and bug-paid (the model used to answer "I can't send pictures" without calling anything) — do not "deduplicate" it.

### Prompt caching constrains where text goes

`build_system_prompt()` is written to day precision so the prefix is identical all day and prompt caching works. Anything per-user (long-term memory, the user's name) goes into `messages` as a `developer` message, **never** into `instructions`. Putting user-specific text in the system prompt silently destroys the cache for everyone.

### Model list is a billing guard

`INTERNAL_TOOL_NAMES` (`core/config.py`) must list **every** tool name, doors included —
`strip_internal_names()` scrubs exactly those strings, so a name missing from it leaks.
`tests/test_no_tool_leak.py` used to compare against a hand-written tuple of schemas and
silently rotted: `start_file_task`, `find_nearby`, `open_memory` and `open_reminder` were
all missing from the list and the test still passed. It now walks the `services.ai`
module for every `{"type": "function"}` dict, so a new tool fails it until it is added.

`GPT_MODEL` and `MODEL_FALLBACKS` must stay inside OpenAI's free data-sharing list. A model outside it bills at full price and nothing warns you — the bill arrives at month end. `tests/test_free_models.py` guards this.

### Quotas: two independent systems

- **Points** (`check_and_consume_quota`) — the daily budget; cost varies by message kind and reasoning effort (`message_cost()`).
- **Daily counters** (`DAILY_COUNTERS` → `check_and_consume_daily`) — separate counts for `files`, `images`, `research`. These are the expensive operations; billing them to the points budget meant three files exhausted a user's whole day and read as "the bot broke".

`services/file_task_quota.py::DailyQuota` charges **once** per user request no matter how many times the model calls the tool, and refunds if nothing was produced.

`unlimited=True` means "nothing was deducted, do not refund" (admin/premium). Returning it for Pro would break every refund guard — `tests/test_plan_limits.py` asserts this.

Adding a new counter = one row in `DAILY_COUNTERS` + two DB columns. Nothing else.

`daily_limit()` in `core/config.py` is the **single read point** for every limit — quota code, the file/image/research counters and the admin screen all go through it. That is why the admin-editable limits sit there as an in-memory `_LIMIT_OVERRIDES` dict rather than a DB read: `daily_limit()` runs on every message. `bot_settings.limit_overrides` (JSONB) is loaded once at startup via `apply_limit_overrides()` and refreshed when an admin changes a value; `NULL`/missing means "use `PLAN_LIMITS`", so an unconfigured bot behaves exactly as before and needs no migration. Anything that reads `PLAN_LIMITS` directly bypasses the override and will silently disagree with the panel.

### Model output is an untrusted boundary

Whatever the model writes into a tool call reaches the database. Validation lives in `db/database.py`, never in the tool `description` — an instruction is not a guarantee:

- `clean_memory()` strips newlines (a multi-line memory renders as fake instructions in the developer message) and rejects card/passport/account number patterns.
- `parse_run_at()` rejects past times, unparseable strings and dates beyond `REMINDER_MAX_AHEAD_DAYS`.
- Every `UPDATE`/`DELETE` driven by a model-supplied index carries `AND user_id = $N`; the index is bounds-checked against the list actually shown to the model *before* touching the DB (note `isinstance(idx, bool)` — `True` is an `int` in Python).

### A reminder can do the work, not just announce it

Four rules from the 2026-12-17 audit (`test_reminders.py` 25-28):
- Month arithmetic runs on the **Tashkent** calendar: asyncpg returns `run_at` in UTC, and
  «the 1st at 03:00» is the previous month's last day there — it drifted to the 29th.
  ⚠️ Still open: «the 31st» is clamped permanently after the first short month (the
  original day is not stored).
- `due_scheduled_tasks()` skips users who blocked the bot or are banned; before, every day
  cost a model call for a message nobody could receive. The row stays for their return.
- The reminder text has `ESLATMA_MATN_KUTISH` (25 s) and the plain reminder is spawned like
  the other two kinds: one slow model call no longer delays everyone behind it.
- A timeout is not a rejection (see «A failed send…»).

`manage_reminder(task=true)` (2026-09-29) stores `scheduled_tasks.vazifa = TRUE`; at fire
time `helpers._vazifani_bajar()` runs the text through the **full loop** (search, internet
images) and sends the answer — "har kuni 9 da dollar kursini yubor" used to deliver the
words "dollar kursi" every morning. Three rules, `tests/test_reminders.py` checks 18-22:
the run uses `chat_id=0` (the user's history is not re-sent each morning) but the **result
is written to the user's history**, so "tell me more" works; a lapsed Pro gets the cheap
plain reminder, not a paid search; and any failure falls back to the plain reminder —
someone relying on it must never get nothing. It runs as a background task so one slow
search does not delay everyone else's 09:00. Live-tested: the model sets `task` for
"yuborib tur" and leaves it off for "qo'ng'iroq qilishni eslat".

⚠️ **`/kunlik` is capped at `digest._MAX_HOURS` (4) hours a day.** Each digest is a full
searched answer (~15k tokens); the old «Barcha soatlar» button gave one user 24 a day —
~15% of the whole grant, and the same news 24 times. Stored rows above the cap are trimmed
by the migration in `ensure_profile_columns()`.

⛔️ **`/kunlik` delivered nothing for at least a week (2026-09-25 → 10-02: zero `[Daydjest]`
lines in the Railway log) while users complained.** Every link was correct on its own; the
chain was not. The topics prompt waits in a **RAM** FSM state and every deploy (20+ on a busy
day) wipes it, so the typed topics became an ordinary AI question, `digest_topics` stayed
NULL, the screen still said «✅ Faol», and `take_due_digests()` required `digest_topics IS NOT
NULL` — silently skipping that user forever. ⛔️ Sending a default topic instead
(`_STANDART_MAVZU`, 2026-10-02) was **reverted on 10-06**: a user who never wrote a topic
got news every day and complained. Now the answer is caught as a **reply** to the
`force_reply` prompt (`digest.mavzu_javobimi`, registered right after the FSM handler,
before the AI handlers), the SQL keeps `digest_topics IS NOT NULL`, and the screen says
"mavzu yozilmagan — daydjest kelmaydi". Separately, the model once wrote its tool call
into the digest **as text** (`to=functions.internet_search code: {…}` ×3, plus an
unassigned code point); `strip_internal_names()` — the gate every reply path already
uses — now strips those before renaming tools (`test_no_tool_leak.py` 11-12).
Also: `get_full_user_profile()` never returned `digest_hours` (the test's fake profile did,
which is why it stayed green — check 15 reads the real return keys), the screen gated on
`plan_type` alone while delivery also checks expiry (`_pro_faol`), one user's exception
stopped the whole due batch after every row was already marked sent (`_bitta_daydjest`,
3 in parallel), and the digest now goes to the topic `/kunlik` was set in
(`digest_thread_id`, `_mavzular` fallback). Verified end-to-end on a local Postgres
(`pip install pgserver`; copy `tzdata`'s `zoneinfo` into
`pgserver/pginstall/share/postgresql/timezone` or `Asia/Tashkent` is unknown).
`tests/test_digest.py` checks 15-22.

### Two kinds of memory

- **Conversation history** (`db/history.py`, `chat_messages` table + RAM cache) — context. Keyed on `(chat_id, thread_id)`, see the Topics section. Stored to `CONTEXT_WINDOW_PRO` for everyone; the tariff only changes how many are *read* (free 30, Pro 80 — they were 50/150 and were cut for token cost), so switching plans needs no migration. `/new` clears this.

  ⚠️ **The RAM cache is an LRU of `_KESH_MAX` (500) conversations**, `_summary_cache` too
  (2026-10-28). It used to be a plain dict that nothing ever trimmed: every chat since the
  last deploy — Business customer chats included — sat in RAM with up to 80 full replies,
  and the bot became the largest RAM consumer in the Railway project. An evicted
  conversation is not lost; the next message reloads it with one query. Write to the cache
  through `_keshga()` and `move_to_end()` on a hit — a plain `_cache[key] = …` skips the
  limit. `test_history_summary.py` check 20 (verified by removing the limit).
- **Compressed tail** (`chat_summaries`, one row per chat) — what fell out of the 80-message window. It used to be plain `DELETE`: a long conversation lost its beginning permanently and the bot never said so, which reads as "the bot forgot me". Now the rows are summarised before they go.

  ⛔️ **Order is the safety property.** `_compress_old()` fetches the summary, saves it, and deletes the raw rows **only after** that succeeded. `summarize_history_chunk()` returns an empty string on any failure — never raises — and an empty string means *keep the rows and retry on the next message*. Written the other way round, the fix would reproduce the very bug it repairs. `HISTORY_HARD_LIMIT` (200) is the backstop: if summarising stays broken the table would grow forever, so past that point the old unsummarised trim returns.

  Compression runs in a background task (the user's reply must not wait on it), batched at `HISTORY_SUMMARY_BATCH` (20) so the model is called once per 20 messages rather than on every message past 80, and guarded by a per-chat `asyncio.Lock` — two quick messages would otherwise both summarise the same rows.

  ⚠️ `HISTORY_SUMMARY_MODEL` is deliberately a **mini** model. OpenAI's free allowance is two separate buckets: big models ~250k tokens/day, mini ~2.5M — ten times larger (`tests/test_free_models.py` holds both lists). Summarising is mechanical work; taking it from the big bucket would eat the room the actual answers need. `tests/test_history_summary.py` check 14 pins this.

  The summary reaches the model as a `developer` message placed **before** the raw history — it is the older part, and appended after it the model read it as the latest thing said. It must stay out of `instructions` for the usual reason: per-user content there poisons the prompt cache for everyone. The wrapper text tells the model the block is compressed and not to quote it; without that it said "you told me…" and quoted a summary line as if verbatim.

  `clear_history()` deletes the summary too. Without that `/new` would be a lie — the user is told the history is cleared while the bot keeps using the compressed version.

  `chat_summaries.covered` counts how many messages have ever been compressed away. It
  only grows, while the raw row count falls back after every compression — which is why
  the "this conversation is long" hint (`HISTORY_LONG_WARN_AT`) is measured against
  `covered` and not against `COUNT(*)`, a number that never reaches the threshold.
  `_compress_old()` sets a RAM flag when it crosses, and `take_long_warning()` takes it
  once; the reply path must not pay a DB query for a hint.

  On token cost, be honest about the shape: measured on a live call, 7 short messages summarised to 91 tokens against 88 raw — i.e. **no saving at all on short exchanges**. The win is that raw history grows without bound (the Railway log shows 0 → ~8 200) while the summary is capped at `HISTORY_SUMMARY_MAX_CHARS` (1 200 chars ≈ 300 tokens). It is a ceiling, not a discount, and the primary reason to have it is that the conversation stops being lost.
- **Long-term memory** (`user_memories`) — facts the model chose to keep, category-prefixed (`ism:`, `kasb:`, …). Survives `/new`. Available on every tariff.

History used to live in SQLite; Railway wipes the container filesystem on every deploy, so each deploy reset every user's context. It is Postgres now — do not move it back to a file.

### Topics: one chat, several conversations

Telegram allows forum topics **inside a private chat** (Bot API 9.4), and each topic is
a separate conversation. So the history layer is keyed on `(chat_id, thread_id)`, not on
`chat_id` — `thread_id = 0` means "no topic", which is exactly what a bot with topic
mode off produces, so nothing changed for existing chats and existing rows migrated to
`0`.

`thread_id` is a **default argument** on every history function and on
`get_openai_reply` / `get_gpt_reply`. That is what kept the change
small: only the five reply paths in `handlers/messages.py` pass it, everything else
(guest, digest, helpers) keeps working untouched.

⚠️ **`_thread_key()` must match aiogram's own condition, exactly.** aiogram fills
`message.answer*()` with `message_thread_id if is_topic_message else None`, so the helper
uses the same test. Two different conditions and the reply lands in one topic while its
history is written to another — the bot then cannot see its own last answer, nothing
raises, nothing logs, and the user reads it as "the bot isn't listening". A forum
group's General thread is the case that separates them: it carries a
`message_thread_id` but `is_topic_message` is `False`.

`message.answer()`, `answer_voice()` and `answer_document()` therefore need **no code at
all** — aiogram routes them. The raw `bot.send_*` calls do not, and
`_send_output_files()` is the one that matters: without the explicit
`message_thread_id`, a generated PPTX arrives in the chat's main flow while the
conversation that asked for it sits in a topic.

`/new`'s fallback (topic could not be opened) clears **only the topic it was typed in**. `clear_history(thread_id=None)` is the
"all topics" form and is deliberately reserved for wiping a user completely —
`check_and_clear_session()` does not use it, because expiring one quiet topic must not
take the others with it. `chat_last_interaction` is keyed by the pair for the same
reason.

**Every per-conversation RAM record is keyed by the pair too**, and that was not free.
`core/memory.py` held all of it under `chat_id` alone, which produced three separate
silent failures: two messages typed in two topics inside the 1.5s debounce window merged
into **one** request whose answer went to whichever topic sent last (the other got
nothing, and the histories crossed); `/new` said "this topic's memory is cleared" while
deleting the neighbouring topic's sent-image list and location; and the "Qayta so'rash"
retry button read `thread_id` from nowhere, so the re-run answer appeared in the topic on
screen but was written to history at `thread_id = 0`. So `text_merge_buffers`,
`text_merge_locks`, `sent_image_urls` and `last_locations` are keyed `(chat_id,
thread_id)`, and `store_failed_request()` carries `thread_id` **inside the record** —
`failed_requests` stays keyed by chat because one pending failure per chat was always the
semantic.

The queue is the one place where the pair is deliberately *not* the whole story.
`GeneratingState` is aiogram's FSM key (chat + user, no thread), so one answer at a time
per user still holds; `_process_merged_text`'s `finally` therefore wakes **one** waiting
buffer from any topic of that chat and lets its own `finally` wake the next. Waking them
all would start parallel generations under a single-flight guard.

⚠️ A raw `bot.send_*` in the reply path needs `mavzu_kwargs(thread_id)`
(`handlers/helpers.py`) — aiogram fills the topic in for `message.answer()` and not for
anything else, so the error message with the retry button and the "matn juda uzun"
warning both used to land in the chat's main flow. `tests/test_topics.py` checks 21-27
pin all of the above.

⛔️ **Turning it on is a @BotFather Mini App toggle, not code.** `getMe` exposes
`has_topics_enabled` and `allows_users_to_create_topics`; `main.py` reads the first into
`messages.TOPICS_ENABLED`, which only picks the wording of the "this conversation is
long" hint — telling someone to open a topic they cannot open is worse than saying
nothing. Test on a **second bot** before flipping it on the live one: the section below
is what happens when a BotFather toggle is trusted without a live test. The specific
thing to verify is that `sendRichMessageDraft` works inside a topic, since the whole
streaming animation and the stop button are built on it.

**The bot opens topics, the user does not** (2026-11-25). With
`allows_users_to_create_topics` on, Telegram opened a **new topic for every message**
typed outside a topic: in prod 64 users had 608 topics (one had 127), each a fresh
conversation with no memory of the last message. `main.py` now sets, at startup and only
when topic mode is already on, `allows_users_to_create_topics=False` and
`has_topic_sidebar=True` (`setMySettings`, Bot API 10.5). Tested live on Tramplin before
prod: a message typed outside a topic lands in the topicless main flow (`thread_id` 0,
no new topic), writing inside a bot-opened topic works, and the user's «+» disappears.
A new conversation is therefore only `/new` or the «🆕 Yangi suhbat» button, both
through `messages.yangi_suhbat_och()` (`createForumTopic` + one line inside it). It
never deletes the old conversation, which stays in the sidebar like a ChatGPT chat
list. If the topic cannot be opened, `/new` falls back to clearing the current one.
Deletion stays with Telegram's UI: there is no `forum_topic_deleted` update and none
is needed, because nobody can send into a deleted topic. The sidebar's side (right in
the owner's client) is the client's choice; the Bot API has no parameter for it.

**A topic is never wiped after 24 h idle; the topicless flow is** (2026-11-25).
`check_and_clear_session()` returns early for `thread_id > 0`: a topic sits in the
sidebar under its name, and someone coming back to it two days later found a bot that
had forgotten everything. Size stays bounded anyway (compression at 100 rows), and the
old wipe never freed abandoned topics either, since it only runs when the user writes
again. The main flow (`thread_id` 0) keeps `SESSION_TIMEOUT`: it is the quick-question
place, and yesterday's recipe should not leak into today's maths, nor cost tokens.
`tests/test_yangi_suhbat.py` 15-16.

**«Xotira to'ldi» comes when the window fills**, not at ~200 messages. The model sees
the last `CONTEXT_WINDOW` (30) / `CONTEXT_WINDOW_PRO` (80) rows, but compression starts at
`_STORE_LIMIT + HISTORY_SUMMARY_BATCH` (100). A free user's conversation start was
therefore invisible from row 31 while the old hint (compressed `covered` ≥ 120) waited for
~200. `safe_update_history()` returns the row count it already had, and
`xotira_toldimi(jami, oyna)` fires on the reply that crosses the window. After a
compression the rows fall back to 80 and the next pair lands on 82, so a Pro user is not
reminded every 20 messages. `_XOTIRA_ESLATILGAN` (RAM) is the second guard. The old
compression flag still fires once, for a very long conversation. The «🆕 Yangi suhbat»
button appears only in a private chat with topic mode on; elsewhere the hint says
`/new`. `tests/test_yangi_suhbat.py`.

**The bot does name a topic, once.** `editForumTopic` is allowed in a private chat (the
Bot API says so explicitly), so after the first exchange `safe_update_history()` fires a
background task that asks `HISTORY_SUMMARY_MODEL` for a 2-4 word title and renames the
topic. It costs one mini-model call per topic lifetime — the mini bucket, not the big one.

⛔️ **It must stay "once", and the reason is that the bot cannot read the name it is
overwriting.** There is no `getForumTopic` in the Bot API: `editForumTopic` is write-only.
Rename on every message and the title the *user* typed is destroyed on their next
question. `nomlash_kerakmi()` is the whole guard — private chat, real topic, the
assistant's own write, and at most 3 rows in the conversation. A bot reply always lands on
an even row (question 1, answer 2), so `<= 3` fires exactly once; the 3 is there for the
case where two messages arrive before the debounce window closes. `update_chat_history()`
returns that row count, which it was computing anyway for the trim limits, so the check
costs no extra query. `tests/test_topic_nom.py` check 3 is the one holding the line: it
runs two full exchanges and asserts Telegram was called once.

**The icon comes in the same call** (2026-09-29). Telegram only accepts icons from its own
set (`getForumTopicIconStickers`, 112 emoji, fetched once into `_IKONKALAR`), so the
naming prompt lists them (+269 tokens, once per topic, mini bucket) and the model answers
`EMOJI | Sarlavha`. `_ikonka_ajrat()` matches ignoring U+FE0F; an emoji outside the set
(live: 🐙) means no icon, never no name, and a rejected icon retries with the name alone.
Same once-only rule as the name — the bot cannot see an icon the user picked.
`tests/test_topic_nom.py` checks 20-25. ⚠️ Not yet live-tested inside a real private-chat
topic; the fallback is what makes that safe.

One consequence is deliberate: `/new` empties the topic's history, so the next exchange
starts from row 1 and the topic is renamed again. That is the right behaviour — the
conversation genuinely changed — but it does mean a hand-typed name does not survive
`/new`.

### Inline mode must stay OFF — it breaks guest mode

⛔️ Do not enable `/setinline` in @BotFather, and do not "helpfully" suggest it.
A live test (2026-09-10) settled this: with inline on, Telegram treats
`@bot savol` in a chat as an **inline query**, the send button disappears, the
client spins and ends with an "x", and the message never arrives as
`guest_message` at all. Guest mode simply stops working.

`handle_inline_share` used to carry the opposite claim — that the two update
types "live side by side and neither replaces the other" — and its trick of
answering a non-empty query with an empty result list does **not** rescue it:
no results means the text cannot be sent as an ordinary message either. The
handler stays registered, but only for a future in which this changes.

So the choice is a prettier share button *or* guest mode, and guest mode wins by
a wide margin. With inline off, `_share_button()` falls back to a
`t.me/share/url` link — the message goes as flat text without a button, which is
a cosmetic loss, not a broken feature. The startup check is now inverted: it
warns when inline is **enabled**, since that is the broken state.

### Guest mode

⚠️ **The final answer goes through `build_rich_markdown()`, the status animation does
not.** `_edit_guest_inline_message(..., rich=True)` is the switch. It used to call only
`code_fences_to_html()`, so a group answer lost tables, `<details>`, pull quotes, maps,
buttons, collapsed sources and premium emoji — and, worse, the markers the model writes
anyway (`[batafsil: …]`, `[xarita:…]`) reached the reader as raw text. The plain-`text`
fallback rung takes `strip_rich_tokens()` for the same reason: the marker disappears, the
information stays.

⚠️ **In production `caller_chat_id` is always `None`** (every `[Guest]` log line), so the
draft path never runs and the inline message IS the whole UX. Since 2026-09-29 it mimics
the DM: the placeholder and every status frame carry the DM's animated premium emoji
(`_guest_status_md`, markdown `![ ](tg://emoji?id=…)`) — ⛔️ **not** `<tg-thinking>`: Telegram
rejects that block outside a private-chat draft with `RICH_MESSAGE_BLOCK_UNSUPPORTED`
(live, 2026-09-29). The emoji is the bot's own logo, animated per status kind — spin (text), magnifier (search/research),
page being written (document/file_task), viewfinder (photo), pencil (image), clock arc (reminder),
dots flying in (memory), sound bars (voice/tts). It lives in `handlers/messages.py`
(`status_emoji_id()`), so the **DM `<tg-thinking>` status uses the same set**; `EMOJI_ID_BY_TYPE`
is only the fallback when the set is missing
(`assets/status_*.webm`, each ≤ 64 KB — 207 KB was rejected live as "file is too big"; one
custom-emoji set `holat4_by_<bot>` (plus a `kichik` logo drawn at ~46% of the frame for the Business «ᵃᵛᵗᵒʲᵃᵛᵒᵇ» mark — custom emoji cannot be scaled) created once at startup by `logo_emojini_tayyorla()`, owned by
the superadmin, sticker order = `_LOGO_TURLAR`). ⛔️ **Never bump `_LOGO_TOPLAM`**: owners
have added `holat4` to their own emoji, and a new name is a new set they would have to find
and add again. A **changed** animation gets a new emoji in `_LOGO_BELGI` instead — at
startup any sticker whose emoji differs (ignoring U+FE0F) is `replace_sticker_in_set`-ed in
place (`text` went 🤖 → 💭 on 2026-10-16: the old one was clipped at the frame edge and the
neon tube's half-transparent middle left stray lines; the mask is now solid, logo at 70%
with a spinner arc). A **new** type is appended to the end of
`_LOGO_TURLAR` instead: at startup the missing ones are `add_sticker_to_set`-ed onto the
**same** set, in order, stopping at the first failure — the owner has that set in their
emoji, a bump would hand them a new one to re-add. Since 2026-10-16 the set also replaces
the `/start`, `/help` and Pro emoji: `pro.pe()` and `btn(icon=)` go through
`config.emoji_id()` (`LOGO_ORNIGA` maps each `CUSTOM_EMOJI` key to a logo type; Instagram
stays its own mark). `[STATUS]search` switches the wording, and
once ≥`_JONLI_MIN_BELGI` characters exist the answer streams into the message (" ✍️"),
falling back to status on the next tool round. Two budget rules hold it together: a
rejected premium frame sets `rad` and the rest of the request goes plain (never two
requests per frame), and **every** edit — status, stream, restart — waits
`_INLINE_PING_INTERVAL` after the last one (`inline["oxirgi"]`); a 429 stops both and
leaves the budget to the final answer. There is still no stop button: that is a draft
feature, and drafts need a private chat id Telegram does not give guest mode.

⚠️ **`MAX_GUEST_REPLY_LEN` (3800) is for the plain `text` rung only.** The rich payload
carries up to `MAX_RICH_CHARS`; every plain fallback goes through `_oddiyga_qisqa()`, which
cuts, closes an open fence and **says** it cut. It used to apply to every path, so a long
group answer silently lost its end.

Guest also uses `speech_to_text_smart` / `text_to_speech_smart`, so a Pro user gets the
natural voice in a group instead of the free edge-tts one.

**Photos work in guest too.** `images_out` used to be `None` there, and that was not a
missing feature but a silent bug: `IMAGE_CAPABILITY_NOTE` is added unconditionally in
`get_openai_reply`, so the prompt promised pictures, the model called
`internet_search(want_images=true)`, and the tool answered with **silence** — which the
model reads as "no images found" and retries, the exact context-explosion path described
above. `handle_guest_message` now owns one `images: list` and passes it to all three
`get_gpt_reply` calls, photos included.

⚠️ **A media send needs its own timeout, and a timeout is not a rejection.** The shared
guest session is capped at 10s, tuned for 0.6s draft pings, while Telegram fetches every
image URL from the source site *before* it creates the message. `_edit_guest_inline_message`
therefore passes `RICH_MEDIA_TIMEOUT` on the image-bearing payload only, and `_attempt`
now returns a third value, `noaniq` — on a timeout or connection reset the ladder stops
instead of falling through to the plain payload, because the message may already have
arrived. Without that, the user sees the same answer twice, once with photos and once
without: the identical bug the DM path already paid for (`OUTCOME_UNKNOWN`).

`safe_update_history(..., images=images)` matters here as much as in the DM path — a raw
`[rasm:1]` left in history makes the model re-emit the token instead of searching, and
the user gets an empty answer.

Still missing in guest, deliberately: files (`output_files=None`) — the group has nowhere
to put one, and the caller's DM is only reachable if they have started the bot.

`handlers/guest.py` handles chats outside DMs via `guest_message`. It passes `caller_user_id` as **both** `chat_id` and `user_id`, so a person has one identity and one memory whether they write in a group or in the DM. Quota is charged to that user. Reminders are delivered to the DM regardless of where they were created.

### Premium emoji in the answer text

`build_rich_markdown()`'s last step swaps the emoji the model wrote for their animated form, `![ ](tg://emoji?id=…)`. The map is **loaded from an emoji pack at startup** (`TEXT_EMOJI_PACK`, currently `RestrictedEmoji` — 995 animated standard emoji) by `load_text_emoji_pack()`, because every sticker in a pack states which plain emoji it stands for, so Telegram builds the mapping. The previous hand-written `TEXT_CUSTOM_EMOJI` list was wrong in five of six entries — 🤖 pointed at a 🌟 from an unrelated pack, 🧠 at 🙂, 📄 at 📝, ⏰ at 📆, 🧹 at 🗑 — so the reader saw a different emoji than the model wrote. That list survives only as the fallback when the pack cannot be fetched. `apply_emoji_pack()` rebuilds three globals together (lookup, reverse lookup, regex); rebuilding only some would leave raw `![ ](tg://emoji?id=…)` on screen after a rejected send. This is post-processing on the bot side: **it costs no model tokens**, and the pack is fetched once at startup, never per message. ⚠️ It does change the failure profile: with 995 emoji mapped nearly every answer now carries custom emoji, so if the owner's Premium lapses the whole-message rejection stops being rare and hits every reply — the downgrade rung below is what keeps answers alive. The hand-placed `CUSTOM_EMOJI` ids used in buttons and system messages are untouched by any of this. The space in the alt text is required — `![](…)` can be read as a media block. It runs last because it must see the HTML the earlier steps produced: markdown is not parsed inside a table cell or an `<aside>`, so `_MD_DEAD_ZONE_RE` skips those regions and the plain emoji stays there (code blocks are already out via `_protect_spans()`). `TEXT_CUSTOM_EMOJI_MAX` caps the count. It was 12 and that was visible: an emoji-heavy reply (a "fun facts about octopuses" answer carries 30+) had its first twelve animated and the rest flat, so the *same* emoji appeared animated near the top and static further down — which reads as a bug. It is 50 now, one above the largest count in the whole stored history, so in practice the cap never fires; each swap costs ~36 characters against the 30000 rich limit, so 50 is ~1 800 characters. Note that emoji inside a table cell, an `<aside>` or a code block are deliberately left plain (`_outside_dead_zones`) — markdown is not parsed there, and `<tg-emoji>` is only valid in the `html` field, which this send path does not use. That mixed appearance is a platform limit, not the cap.

Custom emoji in text requires the bot owner to hold Telegram Premium, and a lapsed subscription makes Telegram reject the **whole message**. So the downgrade rung strips them: `plain_md` now goes through `strip_custom_emoji()` as well as `strip_image_tokens()`, and the flag deciding whether to retry is `bezakli` ("has media *or* premium emoji"), not `has_media`.

### A map is drawn from a marker the model writes

`[xarita:41.3111,69.2797,13]` becomes `<tg-map lat=… long=… zoom=…/>`. Coordinates come from the model — no geocoding, which would add a network call, a rate limit and a failure point. The code validates only the *ranges* (lat −90…90, long −180…180, zoom 1…20) and drops the marker when they fail; it cannot validate the *place*, since 41.9/12.5 is Rome and 41.3/69.3 is Tashkent and both look fine, so accuracy is the prompt's job. `<tg-map/>` is self-closing — written as `<tg-map></tg-map>` it gets the whole message rejected, which is exactly why the tag is emitted by code and not by the model. Like premium emoji, it is skipped inside table cells and `<aside>` via `_outside_dead_zones()`.

### Widgets: a quiz from a marker, a live card on /profile (Bot API 10.4, 2026-11-10)

A widget is HTML that runs **inside the message**: QuickJS in a sandbox, no network at
all, no keyboard (inputs are removed), at most 32 KB of HTML and **4 KB after zlib level
9**, state written only by the bot (`chat_data` / `public_data`, 1 KB each). Full rules:
https://core.telegram.org/bots/widgets. ⚠️ In production a widget works **only in the
private chat with the bot** and cannot be forwarded; groups, inline and forwards are
test-server only. An app without widget support shows only the caption.

⛔️ **The model never writes widget HTML** — the map/button rule again. It writes
`[test] ? savol / + to'g'ri / - xato / ! izoh [/test]`; `services/vidjet.py` parses it and
fills a fixed template. Model text enters the script as JSON with `<` escaped to `<`
(so `</script>` in a question cannot close the script) and reaches the screen only through
`textContent`. A malformed question is dropped and the answers are shuffled in code (the
model almost always writes the correct one first).

- **DM:** `process_stream_draft()` pulls the block out like `_extract_long_code()` and
  `_testni_yubor()` sends `sendWidget` after the text. The block is no longer in the text,
  so a rejected widget must fall back to the **text** quiz, or the questions are lost. A
  timeout gets no retry (`OUTCOME_UNKNOWN`, same as rich sends). A quiz that does not fit
  4 KB goes as text whole, never silently cut. History keeps the original block.
- **Everywhere else** (groups, guest, the plain fallback) `test_matnga()` runs first in
  `build_rich_markdown()` / `strip_rich_tokens()` and turns the block into a text quiz,
  answers in `[batafsil: Javoblar]`. ⚠️ The **draft** uses `qoralama=True` and shows only
  «tayyorlanmoqda»: the `+` lines would otherwise reveal every answer while streaming.
  `clean_text_for_speech()` runs it too.
- The quiz sends **no** queries: answers live in the message's `localStorage`.
- ⛔️ **Every quiz string goes through `vidjet.oddiy_matn()`.** Live, 2026-11-10: the card
  showed «$7 \times 8$ nechaga teng?». The prompt makes maths LaTeX, and a normal reply
  turns it into `<tg-math>`, but inside a widget text reaches the screen only via
  `textContent`, so nothing draws it. A prompt rule is not a guarantee, so code converts
  it: `\times` → ×, `\frac{a+b}{2}` → (a+b)/2, `x^2` → x², `H_2O` → H₂O, `30^{\circ}` →
  30°. It also strips markdown/HTML (`**`, `==`, `*kursiv*`, `<b>`, `&amp;`). `$` is also
  a currency sign, so a span counts as maths only by Pandoc's rule (no space after the
  opening `$`, none before the closing one, no digit after it), and «$5 va $10» stays a
  price. `2*3*4` stays a product. `test_vidjet.py` checks 43-44.

**/profile** in a DM is one widget message, and since 2026-11-10 the **whole profile is
the card** (`profile.profil_holati()`): the brand header with the user's first name,
`@username`, ID and a FREE/PRO pill; a points ring with what the rest still buys
(`_FEATURE_COSTS`); bars for files, images and research; message count, join date and
model. The caption is compact (title, plan, points) for apps without widgets, and the Pro
keyboard sits under it. The first name is not in the database: it is taken from the
message only when its sender **is** that user (from a button, `from_user` is the bot), and
the `"y"` answer has no name, so the card keeps the one it had. If `sendWidget` is rejected the old text profile goes out
unchanged. The card asks the bot `"y"` when it appears on screen and every 15 s while
visible (background requests: private chat only, at most one per 5 s), and
`profile.vidjet_sorovi()` answers with **that user's** counters (`from` is authenticated
by Telegram). So nothing that charges points has to "refresh the card".
`karta_raqamlari()` reads the same profile as the text and the same expiry rule
(`_amaldagi_tarif()`). Every query is answered, even when the database fails, or the
widget shows `TIMEOUT`.

**Weather** is a tool, not a marker: the model does not know the weather, so a marker
alone would mean invented numbers in the text and nothing at all in a group. `ob_havo`
(`services/obhavo.py`, Open-Meteo, free, no key) returns the real numbers to the model. In
a DM it also queues a card through `vidjet_out` (the `images_out` pattern) and tells the
model to write 1-2 sentences. In a group `_vidjet_royxati()` returns `None`, so the tool
asks for the numbers in the text instead. ⚠️ The `messages.py` handlers also run in groups
the bot is a member of, which is why that list is `None` there, not `[]`. A rejected card
is sent as `obhavo.matn()`: the model's reply was told the numbers are on the card. "Place
not found" and "service down" are different answers (`find_nearby`'s rule). The card asks
`"w:lat,lon"` when it appears with data older than 15 minutes and keeps the newer copy in
`localStorage`. The coordinates in that request come from the user's device and are
range-checked. The schema costs 101 tokens on every round; it replaces a search round
(~2 000 tokens) on every weather question.

**Currency** (`valyuta`, `services/valyuta.py`, cbu.uz) is the same pattern, with three
rules of its own:
- **Code does the conversion.** "100 dollar necha so'm" is computed by `valyuta.hisobla()`
  and handed to the model as a finished line. Model arithmetic is not a guarantee.
- **`Nominal`.** IDR, IRR and VND are quoted per 10 units; ignoring it is a 10x error.
- **The tool says this is the official rate.** A bank's buy/sell rate differs, and without
  that sentence the model would tell someone they can buy dollars at that price.

`son()` and the card's JS `f()` are deliberately the same format (two decimals, four below
1, no trailing zeros, space thousands, comma decimal), so the reply and the card cannot
print one amount two ways. Rates are cached in RAM for 30 minutes. The card refreshes with
`"v:USD,EUR"` after an hour, and those codes come from the device, so they go through
`toza_kodlar()`.

`karta_yubor(chat_id, v, thread_id)` is the one sender for both cards. It returns `None`
when the card is delivered (or on a timeout, which may have delivered it), otherwise the
fallback text, which the caller must send. `/kunlik` uses the same function:
`_build_digest(topics, vidjet_out)` passes the list to the tool loop, so a digest whose
topics mention weather or currency gets real numbers and the card. Nobody is asked for a
city: the card shows whatever the topics name.

**Prayer times** (`namoz_vaqti`, `services/namoz.py`) follow the weather pattern, but
accuracy decides the design, because a wrong minute here is a missed prayer.
- ⛔️ **Official Uzbek times are not computed per city.** They are the Tashkent table plus
  a fixed number of minutes per city: Nukus +39, Andijon −12 (namoz-vaqti.uz
  `offset_min`). Nukus computed from its own coordinates was 2-4 minutes off the official
  table. So a city in `UZ_FARQ` (47 places) gets Tashkent + its offset.
- ⚠️ **A city in `UZ_FARQ` never reaches the geocoder.** Open-Meteo put «Farg‘ona» at
  68.3° longitude (a 14-minute error), and «Yangiyo‘l» and «Zarafshon» in the wrong place
  too.
- **A place in Uzbekistan that is not in the table** gets Tashkent + (69.24° − longitude)
  × 4 minutes. Most of the 47 official offsets follow that rule, but not all
  (Ohangaron, Xiva), so it is labelled "taxminiy".
- **Abroad**, the times are computed from the place's own coordinates.
- **The Tashkent table** is namoz-vaqti.uz's JSON (Din ishlari qo'mitasi). It costs one
  request per month, kept in RAM. When the site fails, the bot uses its own calculation:
  PrayTimes, Fajr/Isha at 15.5°, Asr Hanafi, Maghrib = sunset + 3.5 min. That method was
  fitted against all 2 190 times of the official 2026 table, and every one is within ±1
  minute. No method reproduced the table exactly; a grid search over angles, offsets and
  coordinates was tried. The source line tells the model which case applied.
- **There is no "service down" for the times themselves.** Only geocoding (for a place not
  in the table) can fail.
- **The card** counts down to the next prayer in the **city's** clock (`u`, UTC offset),
  not the phone's. When the city's date changes, it asks for `"n:"` + `q`; that string
  comes from the device and goes through `sorov_oqi()`.

**Reminder card**: in a DM, a reminder that was just created is queued as a countdown card
(`ai._eslatma_kartasi`). `create_scheduled_task` returns text, so the id is taken from the
list as the newest row at that time; if that fails, there is no card and nothing breaks.
The card asks `"e:<id>"`, and `vidjet_sorovi` answers from the **asking** user's list:
`{at}` (the next time, so a repeating reminder rolls over) or `{x:1}` (sent or
cancelled). The fallback text is empty, because the reply already gave the time.

**Brand cards: `/start`, `/pro`, `/kunlik`, `/research`, `/profile`.** These are DM-only widgets.
- **Every other card is signed.** Weather, currency, prayer times, reminder, quiz and
  flashcards carry a small V and «VEXON AI» under the content (`vidjet._imzoli()`,
  `_MINI_LOGO` with its own gradient ids `va`/`vb` and a fallback colour). It costs about
  400 compressed bytes, which a quiz near 4 KB now loses to the text fallback. A header
  whose title is not the brand (`/kunlik`, `/research`, `/profile`) gets a small
  «VEXON AI» line above it (`.vk`).
- **The logo is a vector drawing** (`vidjet._LOGO`). A widget cannot load an image (no
  network), and a PNG does not fit in 4 KB compressed. The drawing contains no
  `opacity`/`filter`, which the widget counts as heavy elements; transparency comes only
  from `fill-opacity` and the gradient.
- **Every card falls back to the old screen.** If a card is rejected or raises, the
  screen is sent as before, with its own downgrade ladder. A card is decoration and never
  stops a greeting or a sale.
- **`/start`.** The card is the logo plus feature slides, and the greeting is its caption.
  Every slide repeats a promise from `_greeting_text()`. Drawing images is Pro, so no slide
  mentions it.
- **`/pro`.** It goes through one function, `pro_ekranini_yubor()`, for `/pro`, «💎 Pro'ga
  o'tish» and `/start pro`.
  - The buttons are exactly those of the normal screen, so the payment path does not
    change.
  - The comparison numbers come from the same PLAN_LIMITS as `_perks_block()`
    (`pro_qatorlari()`).
  - The caption is compact: perks are folded into an expandable quote, and the table is on
    the card.
  - ⚠️ **The ring's final value is in the attribute.** The animation is a `from` keyframe
    only. The first version started at "empty" and filled the ring with `setTimeout`; in
    headless Chrome the ring sometimes stayed empty, and a slow webview would do the same.
- **`/kunlik`.** Pressing an hour changes the keyboard, not the message text. So the caption
  is fixed, and the state (dial, topics, countdown to the next digest) lives on the card.
  Since 2026-11-11 the hour button also pushes the new state at once
  (`digest._kartani_yangila()` → `editMessageWidgetData`); the card still asks `"k"`
  every 6 s while visible, because saving topics happens in another message.
- **Screens behind the buttons (2026-11-11).** A card changes in place: the button swaps
  the keyboard as before, then `messages.vidjet_holatini_yoz()` sends the new
  `chat_data` with `editMessageWidgetData`, and the card redraws on `chatDataChanged`.
  The message is a card only if `messages.vidjet_xabari()` finds `widget`, which aiogram
  3.31 keeps in `model_extra`. An old text screen gets no write.
  - **Pro card and gift card, two templates.** `"e"` is the screen. In
    `vidjet.pro_html()`, `""` is the main screen and `"s"`/`"k"` are the Stars/card plan
    tiles. `vidjet.sovga_html()` holds the same tiles plus `"gf"`/`"rid"` (the recipient)
    and `"g"`, the «kimga?» prompt. One template did not fit in 4 KB compressed. A gift
    message never shows the main screen, and a Pro message never shows the gift prompt.
    The subscription-off confirmation is on the buttons only, and the card stays on its
    main screen. The tiles come from `pro.tarif_plitkalari()`, the same
    `PRO_PLANS`/`KARTA_NARX` and "cheapest per day" rule as the buttons. `"kb"` means a
    card number is set, so the card shows «💳».
  - **Card payment** (`pro:karta:<days>`) is a bank-card picture with 📋 copy buttons
    (`TelegramWidget.copyText`), the sum with its marker digits, steps and a 3-hour
    timer. The caption still has the card number and sum for apps without widgets.
    The status changes in the database (receipt, superadmin decision, watcher), so the
    card asks `"t:<id>"` every 15 s while it is `k`/`t`/`r`. The asking user's own row
    only, through `karta_sorov_ol(lid, user_id)`. «Bekor qilish» writes `h: "b"`
    itself, because `edit_text` fails on a card. The state is rebuilt **from the
    database** (`_tolov_holati_bazadan()`): a tap from inside the card has no
    `chat_data` at hand. A gift payment carries `"gf"` (see ADMIN.md «A karta payment
    can be a gift»).
  - **Celebration card** (`pro.tabrik_kartasi()`): purchase, the first subscription
    payment, card payment approved, gift received and gift sent. The receipt id stays in
    the caption, since the admin needs it. The confetti plays once per message
    (localStorage).
  - ⚠️ Everything after the payment is granted is wrapped. `_tabrik_yubor()` never
    raises, and `_shaxsiy()` reads the chat type without raising: a fake without
    `chat.type` crashed `_notify_obuna` and lost the confirmation. The receipt FSM in
    `pro:karta` runs in a `finally`, whatever happens to the card.
- **Cards are tappable (2026-11-11).** A tile or in-card button calls
  `TelegramWidget.request("c:<callback_data>")`, synchronously inside the tap; Telegram does
  not count a timer or promise as a tap. `profile.vidjet_amali()` then runs **the same
  handler as the button under the message** (`handle_pro_callback` /
  `handle_digest_callback`). It builds a real aiogram `Message` for that message, marked as
  a widget so screen writes reach it, a `CallbackQuery`-shaped object whose `answer()` text
  comes back to the card as a toast, and the FSM context from `dp.storage`, so a receipt or
  a topic typed next lands where it should.
  - Only `pro:`/`dg:` are accepted, only the original message in the private chat with the
    bot (`chat.id == from.id`), and at most 60 characters. Everything else is `{x:1}`.
  - Trust is the same as callback_data, because the handlers check days, recipient,
    superadmin and ban themselves.
  - The handler gets 10 s, then the card is answered and the work continues; the query
    limit is 15 s.
  - Every tappable card is sent with `allow_queries`. Without it the request is refused.
  - Taps: Pro (Stars/Karta/Gift on the main screen, every tile, Back/switch), gift
    (tiles, «💳 Karta bilan»), card payment (receipt, cancel, new payment, profile),
    celebration (profile, gift), `/kunlik` (an hour on the dial, topics, off; free → Pro),
    `/profile` (the FREE/PRO pill, «💎 Pro», «🎁 Sovg'a»).
  - ⚠️ `/kunlik` polls `"k"` in the background, and only one request may be in flight
    (`BUSY`). A tap holds the poll off for 4 s.
- **One live screen per chat (2026-11-11).** Every tap that opened a new screen added a
  message, so the chat filled up (owner's complaint). `messages.ekran_almashtir(chat_id,
  sent)` remembers the current menu screen of a private chat (Pro, gift, profile,
  `/kunlik`, the Stars invoice, «Daydjest sozlandi») and deletes the previous one when a
  new one goes out. `vidjet_yubor` and the card senders return the message id for this.
  - **Never registered:** AI answers, the limit message, celebration cards, a rejected
    payment's reason, the "payment window expired" text. They are records, not menus.
  - RAM only (`_EKRAN`). After a deploy the old screen simply stays.
  - Private chats only (`chat_id > 0`). In a group the "screen" may be someone else's.
  - Moving forward deletes the screen it came from: a Stars tile → invoice (with
    «⬅️ Orqaga» = `pro:orqa[:<id>]`; the pay button must stay **first**); a card tile → the
    payment card; the gift recipient's answer → the gift tariffs (the user's own @username
    message is deleted too); `/kunlik` topics → the prompt and the answer go.
  - The card payment's own messages (payment card, «chek qabul qilindi», reminder) are
    stored in `karta_tolov.xabarlar`, because approval can come hours and deploys later.
    They are deleted on approval (after the celebration card has gone out), on cancel and
    when the window expires. A rejection keeps them: the user resends the receipt.
  - Cancel and «💳 Yangi to'lov» (`pro:qayta:<id>`) send the card tariffs again as a new
    screen (the gift one for a gift). ⚠️ The expired card used to call `pro:kartalar`, which
    wrote a Pro state **into the payment card** and broke it.
  - «📎 Chek yuborish» is an alert, not a message.
- **`/research`.** Progress reaches the card through the `ai.TADQIQOT` ContextVar, not a
  parameter. Fakes in the tests copy the `get_gpt_reply` signature, and a new parameter
  would silently make them stale.
  - `_tadqiqot_qayd()` runs after every tool result. It records the search query and the
    number of unique links, and switches the stage to "summary" after the PDF.
  - The card asks `"r:<id>"`, which reads only the asking user's own job.
  - The jobs live in RAM. After a deploy the card says "uzildi" (interrupted).

**Flashcards** (`[kartochka] front — back [/kartochka]`) go through the same block
mechanism as the quiz. `BLOK_TURLARI` holds one row per type and `_BLOK_RE` holds the tag
names; extraction, the draft placeholder, the text fallback and the sender
(`_blokni_yubor`) are shared. The parser accepts `—`, `–`, ` - `, `=` and `: ` (with a
space after it, so "10:30" is not split), and a hyphen inside a word ("well-known") is not
a separator. Every string goes through `oddiy_matn()`.

**Quotes from a rich message** (10.4): a bot reply is a rich message, and a quote taken
from one has an **empty** `quote.text`; the text is in `rich_texts`, which aiogram 3.31
puts in `model_extra`. `helpers.iqtibos_matni()` reads both and flattens the RichText tree
(maths as `$…$`, custom emoji as their plain alternative). Guest mode uses it in
`_quoted_context`. In a DM, `_iqtibosli()` prepends the selected part, so "shuni
tushuntir" knows which part was meant. Without a quote the request is unchanged (0 tokens).

⚠️ **aiogram 3.31 does not know `widget_query`.** The field lands in `Update.model_extra`
and `update.event_type` raises "unknown update type", so `profile.vidjet_mw` is a
`dp.update` **outer** middleware: it runs before `_listen_update` reads `event_type`. And
`"widget_query"` is appended to `allowed_updates` by hand, because
`resolve_used_update_types()` cannot find a type that has no observer; without it Telegram
never sends the update and the card silently stays on its first numbers. When aiogram
learns 10.4 the field becomes real, so the middleware reads both, like the
`disabled`/`model_extra` rule. `tests/test_vidjet.py` checks 29-30 run a real `Dispatcher`.

### Editing a photo the user already sent

`edit_image` is the same `_run_image_task()` as `generate_image` with a `source`
argument — one function, because the quota, the error text, the output-list contract and
the instruction handed back to the model are identical; only the endpoint differs. It
shares the `images` daily counter and the `MAX_IMAGE_ROUNDS` budget: to the user a drawing
and an edit are both "one picture", and a separate budget would just hand the model a
second attempt.

**The source bytes are never a tool parameter**, the same discipline as the map marker and
the location coordinate. The schema carries `prompt` and nothing else; the bytes come from
the chat through the existing `input_file_bytes` plumbing, which already carried the last
file. `handle_photo` now calls `_remember_file()` — before that the bot forgot a photo the
moment it had described it, so "now change the background" had no source at all.
`_is_image_bytes()` checks the **magic bytes, not the extension**: a PDF named `rasm.png`
would otherwise reach OpenAI and come back as an unreadable error. The schema is **386
tokens** (`tiktoken`, `o200k_base`) and is attached only while a picture is actually in the
chat, so ordinary traffic pays nothing for it — the same rule as `find_nearby`.

Two API arguments are load-bearing and neither one fails loudly if removed — the picture
just comes back wrong. `size="auto"` takes the output shape from the input, or a vertical
selfie is cropped square. `input_fidelity="high"` is what keeps the person's face, a logo
or text recognisably *the same*; below it the model redraws something similar, which
defeats the whole feature. `tests/test_image_edit.py` checks 18-19 pin both.

**A DM photo takes the full loop** (2026-09-29): `handle_photo` calls `get_gpt_reply(...,
input_image=<base64>, input_file_bytes=<bytes>)`, so a photo with a caption gets search,
internet images, files, `edit_image` and memory exactly like text. The single-round
`get_vision_reply` had no search tool, so "how much is this phone?" was answered by
guessing; live-tested after the switch, the model read the label, searched uzum/texnomart and
cited them. The image goes **only into this request's user message** — history gets the text
`[Rasm yuborildi]: …`, or every later request would re-pay the image tokens.
Guest photos take the same path (`images_out`, no `output_files`); `get_vision_reply` is deleted.
`tests/test_rasm_qidiruv.py` pins it. **An album is one request** (`_albomlar`, keyed
`(chat_id, media_group_id)`): the first photo waits `ALBOM_KUTISH` (1.2 s), the rest append and
return, and all go as a list in `input_image` — one charge, capped at `ALBOM_MAX` (5) images.
Before, three photos were three requests, three charges, and "compare these" could not work.

⚠️ `pending_file_note()` needed a picture branch. The generic note says "use
run_python_sandbox to edit this file", and for a photo that sends "change the background"
into Python. Both routes are real — the sandbox still converts and resizes — so the note
names both, with `edit_image` first for anything that changes how the picture *looks*, and
says outright that a question about the photo's content needs no tool at all.

Still missing: groups. `edit_image` inherits `image_enabled`, which requires
`output_files is not None`, and `handlers/guest.py` passes `None` — so neither drawing nor
editing works outside a DM even for a Pro user.

### Finding real places near the user

A location message is stored (`core/memory.py::remember_location`, 30 min TTL) and the
`find_nearby` tool is attached **only while that record exists**. Same discipline as the
file tool: the schema is 548 tokens, and outside this flow it is never sent, so the
feature costs nothing on ordinary traffic. The short TTL is deliberate — someone driving
is somewhere else half an hour later, and answering "nearest fuel" from a stale
coordinate is a confident wrong answer.

**The model supplies the OSM tag, the code builds the query.** `categories` arrives as
`amenity=fuel`, `shop=supermarket` and is validated by `_TURKUM_RE` before it goes
anywhere near Overpass — model output is an untrusted boundary, and a category pasted
straight into the query string could restructure it. That split is also why there is no
hardcoded category list: the model knows OSM tagging, so "shinamontaj" and "bolalar
maydonchasi" work with no extra code. The coordinate is *never* a tool parameter — it
comes from the chat. A model-written coordinate would be invented, exactly like the map
marker problem.

**Mirror order is measured, not guessed** (`services/places.py`, 2026-09-10). The three
well-known Overpass instances answered in 22-40s or failed outright — 4 of 11 test
queries succeeded. `maps.mail.ru` answered the same queries in 1.6-4.9s, and holds full
planet data: verified in Tashkent, Samarkand (14 fuel stations), Namangan (nearest
pharmacy 247 m) and Nukus. It is first, the others are backup, and all are raced in
parallel.

⚠️ **An empty answer does not win that race.** `overpass.osm.ch` replies in 0.8s with
zero results because it only holds a Switzerland extract — first-success-wins would have
let it beat the slow-but-correct mirrors and the bot would say "nothing nearby" in a city
full of pharmacies. It is deliberately not in the list, and an empty result is now only
accepted once every mirror has answered. Test any new mirror on an *Uzbek* coordinate.

**The route link is built in code, never by the model.** `format_places()` appends a
ready `https://yandex.uz/maps/?rtext=~lat,lon&rtt=auto` to the nearest `ROUTE_LINKS_FOR`
(3) places and the tool description tells the model to copy it verbatim into
`[tugma: Yo'nalish | …]`. Same lesson as image URLs: a URL handed to the model comes back
rewritten and dead. Only the top three get one — a link is ~25 tokens and the model only
ever buttons the nearest.

**"Nothing found" and "the source did not answer" are different answers.** `find_nearby`
raises `PlacesUnavailable` rather than returning `[]`, and `_run_nearby_task` turns that
into an explicit instruction to tell the user it is a technical fault — because
"there is nothing near you" would be an unverified claim presented as fact.

**A location enters the conversation as a message, not as a canned card.** The first
version answered a location with a fixed "what should I find nearby?" card and no AI
call — cheap, and broken. That card never reaches `chat_messages`, so the model could not
see it: on screen the user sent a location and typed "Zapravka", while the model saw only
its own earlier "send me your location" followed by "Zapravka", and asked for the
location again. A loop the user cannot escape. `handle_location` now stores the
coordinate and pushes `_LOCATION_NOTE` through `_queue_for_ai()` — the same debounce
buffer `handle_text` uses, so quota, the busy queue, streaming and history all behave
identically. The 1.5s merge window is a bonus: a location followed immediately by
"zapravka" becomes one request and one round. The note carries **no coordinate** — a
coordinate written into history would still be there tomorrow, and "nearest" would be
answered from a stale position; the real one lives only in the 30-minute RAM record.

**Speech in a round video or an audio file** (2026-12-24, `handle_voice`). `F.voice |
F.video_note | F.audio` share one handler; two meanings are kept apart. A voice message or a
round video is the user's **own** speech: a question, answered in voice too. An audio file or a
**forwarded** voice is material (`begona`): the transcript goes to the model inside
`_begona_matn()`, the echo says «Yozuvdagi gap», the answer is text only. Audio is capped at
`AUDIO_MAX_SONIYA` (300 s) and 20 MB (Telegram's own download limit for bots), checked before
points are taken. Measured: the free Google STT read a 191 s Uzbek recording almost completely in
27 s, so the status indicator runs meanwhile. A song gives no speech → an honest line and a refund.
An ordinary video still goes to `handle_unsupported`: the user means the picture, which nobody sees.

**A forwarded message is not the user's words** (`_uzatilgan`, `_kimdan_uzatilgan`). Text, photo
and document captions get a header with the author, an end marker and a short instruction (answer
a question, summarise a long post, warn about a scam). Without it a channel post read as the
user's own order. ⚠️ The instruction must contain no `_COMPLEX_KEYWORDS` word, or every forward
costs the expensive level (`test_uzatilgan.py` 3). The author's name is stripped of brackets, so
it cannot fake the end marker. A message the user forwards from themselves stays plain.

**A sticker gets a reaction, not a sentence** (`capabilities.stiker_reaksiyasi`): the sticker's
own emoji when Telegram allows it as a reaction, else a mood match, else 👍. If the reaction is
refused, the old card still answers. What the sticker showed goes to history in the background, so
«bu nima edi?» has an answer.

**Stickers, GIFs and premium emoji become one short line** (`services/stiker.py`, 2026-12-24), used
by the private chat, Business and Navbatchi: `[stiker 😂: qotib kulish]`, `[GIF: …]`,
`[premium emoji 👍: …]`. The mini model writes it (`ai.rasm_tavsifi` with its own `yoriq`): ~200
tokens for a sticker, ~450 for a GIF, 1-3 s, then cached by `file_unique_id`, so a repeat is free.

- **Moving pictures are read from 4 frames** (ffmpeg, 2x2). From one frame a Homer sinking into a
  bush was «karaxt Homer» and a clip with a black first frame was «bo'sh ekran». No ffmpeg, a
  failure or a file over 10 MB falls back to Telegram's thumbnail. A `.tgs` is always the thumbnail.
- ⛔️ ffmpeg opens a stranger's file: it gets an empty environment (no tokens), runs as `nobody` when
  the bot is root, and has a time limit.
- ⛔️ Telegram fills `document` for a GIF too, so `handle_gif` is registered **before**
  `handle_document` and `media_matn` checks `animation` first. Before this an mp4 GIF went down
  the document path.
- Premium emoji are read only in a short text (≤ 60 characters, ≤ 3 emoji). In a long one they are
  decoration, and the plain emoji is in the text anyway.
- `KUNLIK` (150 new pictures per person or owner a day) caps the spend; past it only the free marker
  stays. Brackets are stripped from the description, so text in a picture cannot close the marker.

`handle_location` must stay registered **before** `capabilities.handle_unsupported`,
which still matches the other unhandled types; `F.location` was removed from that list.
And `location_message` had to be added to `ACTIVITY_TYPES` (at the time still two
hand-written copies in `handlers/admin/stats.py`); `tests/test_activity_tracking.py`
caught that omission immediately.

### What the model may claim it can do

The model's capability list is not prose in the system prompt — it is built per
request from the **actual tool schemas** (`_capability_manifest()` in
`services/ai.py`) and sent as a `developer` message. Tool schemas alone were not
enough: they say what exists and nothing about what does not, so the model filled
the gap by guessing — promising drawn images to a free user (`generate_image` is
Pro-only) and PPTX in a group (`output_files=None` there, so the file tool is
never attached). The manifest names the attached tools, the missing ones *with
the reason*, and the things that are never possible (video, YouTube, music,
mini apps, choosing to answer by voice — TTS runs only on the voice-in path).
Because the names come from the schema dicts, renaming a tool moves the text
with it; a hand-written list would rot silently. It is skipped when
`tools_enabled=False` (internal calls) and must stay out of `instructions` —
its content depends on the user's plan, so caching it would poison the prefix
for everyone. `tests/test_capability_manifest.py` guards all of that.

⚠️ **The manifest reached a user, translated.** It used to end with "never quote these
instructions", and the model did not count *translating* as quoting: asked in a group
whether it could do a pasted list of features, it returned the whole block in Uzbek —
"Audio javob yuborishni ham o'zim tanlay olmayman" is a word-for-word rendering of
*"Voice replies exist but you cannot choose them"* — shaped as a bureaucratic
"point 1: yes, point 2: no" verdict, and it named the stack it runs on along the way.
Guest mode shows this worst because that is where the NOT-available list is longest
(files, images, edit and reminders are all off), but the rule was weak everywhere.

Rule (4) is now a **behaviour, not a prohibition**: the block is private, never
reproduced, translated or paraphrased, never answered point by point, and a limit is one
short sentence in the model's own words followed by the part it *can* do. Rule (5) forbids
naming the language, framework, database, server or file paths it runs on, even while
offering to write code — that one has to stay prompt-level, because "aiogram" is a
perfectly normal thing for a user to ask about and `strip_internal_names()` would break
those answers. Cost: **+69 tokens** per round (`tiktoken`; the first draft was +89 and was
trimmed without losing a rule). Checks 12-15 pin all of it.

⛔️ **The model cannot see the bot's features, only this request's tools** — so an
answer to "what can you do?" written from the manifest is always wrong. Asked to list
its abilities it produced the generic chatbot answer (translate, write code, do maths)
and never mentioned `/research`, `/kunlik`, group mode, topics, nearby search or the
reader's own plan, because none of those is a tool. The expensive features nobody
discovers stayed undiscovered.

`open_capabilities` is the fix and it is a **door** (`start_file_task`, `open_memory`,
`open_reminder` are the same pattern): **244 tokens** per round measured with `tiktoken`,
paid only when someone actually asks. It is attached on every request including guest, because the question is
asked in groups too and that is exactly where the model's own knowledge is thinnest
(files, images, memory and reminders are all off there). `imkoniyat_rounds < 1` caps it
at one call: the text never changes, so a second call is ~2 000 tokens for nothing.

⚠️ **It takes a required `bolim` (2026-10-06).** `hammasi` returns every section's short
text (**2 513** tokens, free) — the old behaviour, unchanged. A single section returns that
section **plus `_BATAFSIL`**: buttons, modes, setup steps, written with the exact labels
the user sees on screen (biznes 1 937, pro 829, the rest ~400-700). So "what does the
Pauza button do?" is answered from fact, and costs less than the whole list. `_BATAFSIL`
is model-only — `/help` stays short. The enum in `services/ai.py` must equal
`capabilities.BOLIMLAR` (`test_capabilities.py` 12c); 12e asserts a section never
outgrows `hammasi`. The parameter cost **+33 tokens per round** (211 → 244) and that
number was fought for: a per-value description put it at 398, i.e. more than the whole
saving. Live (`eval_chat.py` `biznes_free` / `biznes_tugma` / `kunlik_qanday`): the right
section every time; without the "biznesni qanday ulayman" example in the description the
model once web-searched Telegram Business instead. `[Imkoniyat] bolim=…` in the log is the
only measure of how often the door opens — read it before re-weighing this.

⚠️ **The text comes from `handlers/capabilities.py::SECTIONS`, the same dict `/help`
renders** — `model_uchun(is_pro)` strips the HTML and adds the reader's plan. A second
hand-written list is the mistake this repo has made five times (see `ADMIN.md` "Five label maps");
here it would also mean the screen and the model describing the same bot differently.

A first attempt intercepted the question in `handle_text` with a phrase list and opened
`/help` directly. It cost no tokens and was **the wrong shape**: it answered "list
everything" and nothing else, so "lokatsiya yuborsam nima bo'ladi?" still reached a model
that did not know the answer, and no follow-up question worked. The door makes the model
*knowledgeable* instead of routing around it. `/help` stays as the command and the
`/start` button — it has buttons and copyable examples, which a chat reply does not.

⚠️ **The screen states the reader's own plan.** It used to say "3 on free, 20 on Pro"
everywhere, which a free user reads as *their* number, and the Pro section listed image
generation and reminders with no indication they were locked — so people asked for them
and were refused. `body` and `note` may now be a callable taking `is_pro`, and
`database.pro_tarifmi()` supplies it: display only, never a gate, and its condition is
copied from `check_and_consume_quota()` (plan ≠ free **and** not expired) because a
screen that says "open" while the bot says "no" is the worst kind of complaint.
`tests/test_capabilities.py` checks 12-14 hold all of it, including that the door sits
above the bare `else` (below it, "nima qila olasan" becomes a DuckDuckGo query) and that
every section renders under **both** plans — a forgotten callable would otherwise raise
only in a live chat.

### The model can draw a real button, not describe one

`[tugma: Label | https://…]` becomes `<tg-button type="url">` inside a
`<tg-button-row>`. Before this the only path to a Telegram button was code, so
"show me what it looks like" could only ever be answered with words. Same
discipline as the other markers: only `http(s)`, a malformed marker is dropped,
code blocks are untouched, and `strip_rich_tokens()` degrades it to `Label: url`
for the draft and the plain fallback. `callback_data` is deliberately not
offered — a model-invented callback has no handler and would be a dead button.

⚠️ `_RICH_PROTECT_RE` matches `https?://[^\s\]]+`, not `\S+`: the old pattern
swallowed the `]` that closes the marker, so the button never formed. A literal
`]` does not occur in a real URL (it is `%5D`).

Tables are **allowed** and the prompt says so. `_compact_tables()` turns GFM
into a real `<table compact>` (2-20 columns, separator row required). The prompt
used to forbid tables outright, which is what produced space-aligned
pseudo-tables that look fine on screen and lose all structure when copied.

⚠️ **`compact` is not a layout control** — aiogram's own field doc for
`is_compact` reads *"True, if table cells have smaller indents"*, nothing more.
It does not wrap, scroll or size columns, so reach for the prompt, not this
attribute, when a table reads badly. A live complaint ("compare two cars")
produced a tall unreadable strip because the model wrote whole sentences into
cells and the old rule said only "2 to 20 columns" — which reads as permission
for 20. The prompt now caps it at 2-4 for a phone and states that a cell is a
value, not a sentence.

A second live test ("tabulate 5 BMW models") exposed three more things the first
pass got wrong or missed. **Orientation is not fixed**: "one row per property,
one column per item" was shipped and is wrong whenever there are many items —
5 cars x 3 specs is 5 rows and 4 columns, and the rule as written asked for 6.
The rule is now "whichever side has FEWER members goes on the columns".
**Units belong in the header**, not repeated in every cell: "290 km/soat" wrapped
onto three lines where "290" under a "Tezlik (km/h)" header would not.
**Headers must be 1-2 short words** — "Maksimal tezlik" was broken *mid-word* into
"Maksi/mal/tezlik" on a phone. Total cost of the table rules: +186 tokens per
round, measured, against the ~1M/day the door tools saved the same day. `is_bordered`,
`is_striped` and `caption` also exist on the API type and are **unused**; the
HTML attribute spellings are not documented (`_EXPANDABLE_ATTR` is the standing
warning that field name ≠ attribute name), so adding them needs a live send
test before shipping — a wrong attribute gets the whole message rejected.

### `$` means two things, and the bot talks about prices

A `$` touching a digit on the outside is a price: `(?<![\\\d])\$…\$(?![\$\d])`. Without it
two prices on one line (`$5-$10`, `100$/200$`, `($5) va ($7)`) turned the text between them
into italic maths and ate both signs. `test_rich_markdown.py` 24a.

The prompt makes LaTeX mandatory and allows **only** `$…$` and `$$…$$` as delimiters, so
the math pass cannot simply stop honouring `$`. But this bot quotes prices constantly, and
a live answer (a CS2 agent price table, 2026-09-13) arrived with raw `</td></tr><tr><td>`
rendered in serif italic *inside a table cell*: `$85` opened a math span, the next cell's
`$72` closed it, and everything between — the table HTML `_compact_tables()` had just
produced — became `<tg-math>`.

Two independent defects, both now guarded by `tests/test_rich_markdown.py` checks 23-26:

- `_RICH_MATH_INLINE_RE` carried `re.S`, so an unclosed `$` ran across the whole answer;
  three bullet points of a price list were swallowed into one span. Inline math never
  spans a line — the flag is gone, and it must stay gone.
- `_looks_like_math()` accepted anything with a digit and a letter, which is every price
  sentence *and* every HTML fragment (`<`, `>`, `/` were in its `math_chars`). It now
  rejects an expression containing an HTML tag, and rejects prose — a 3+ letter word
  after LaTeX commands (`\frac`) and `{…}` groups are stripped out, so `v_{max}` and
  `\sin(x)` still count as maths while "85 dan 72 gacha" does not.

⚠️ Do not "fix" this by reordering the pipeline. `_compact_tables()` runs **before** the
math pass deliberately, and the comment above it says why: `_cell_html()` html-escapes cell
text, so a `<tg-math>` built earlier would reach the reader as literal text.

### The wait after the answer needed its own indicator

A voice question produces the text answer first, then 5-10 seconds of TTS synthesis. That
window was **completely silent**: the user read the reply, the bot went quiet, and the
voice note landed unannounced. `handle_voice` did call
`send_chat_action(chat_id, "record_voice")` — and it worked; it simply isn't enough,
because Telegram shows a chat action for **5 seconds** and the synthesis outlasts it.
Reach for `_status_indicator()` rather than a second `send_chat_action` for anything
slower than that.

`_status_indicator(message, kind)` is an async context manager that runs the same
animation `process_stream_draft()` shows, but *after* the answer has been sent: a rich
draft with `<tg-thinking>` in private chats, a plain edited message in groups (drafts are
private-chat-only), keyed by `STATUS_TEXTS_BY_TYPE["tts"]`.

⛔️ **Both rungs are cleaned up on exit and that is the whole risk of this feature.** The
draft is overwritten with empty markdown, the plain message is deleted (and, if the delete
is refused, edited to "✅" so no false "preparing…" line survives). An abandoned draft has
already cost this project once — it hung on screen and killed the next animation
(`BOT_API_103.md`). Cleanup runs from `finally`, so a synthesis failure cleans up too, and
the `await task` there catches `CancelledError` explicitly — it is a `BaseException` and
`except Exception` would let it escape and swallow the finished audio.

Clearing the draft by overwriting it with empty markdown **is verified live**
(2026-09-14): the indicator disappears when the voice note arrives, leaving no ghost
bubble. If one is ever reported after a voice answer, that call is still the place to
look.

`_thinking_html_for()` / `_thinking_plain_for()` / `_status_texts_for()` and the four
timing constants were lifted out of `process_stream_draft()` to module level for this;
they must stay shared. A second copy would drift and the bot would animate two different
ways in two places.

**Status texts were rewritten on 2026-11-19.** `holat_kadri()` is now the single place
that builds a status frame. The DM draft, the group message and guest mode all render it,
and guest's own copies are gone. The rules:

- **Stages, not a loop.** Each list moves forward once and stays on its last entry. The
  old four phrases looped every 2.4 s, so «Javob shakllantirilmoqda» could appear before
  the model had started. After ten seconds the list began again and the bot looked frozen.
  When the type changes, its stages start from the beginning (`tur_t0` in each animator).
  `/research` steps every 15 s (`_BOSQICH_SONIYA`); its real progress is on the separate
  card.
- **Line 1 ≤ 26 characters** (`STATUS_QATOR_MAX`). A phone fits about 30. With the
  changing dots, a longer line jumped between one and two lines.
- **Variable details go on line 2.** `[STATUS]tur|tafsilot` carries them: the query
  («dollar kursi»), then the sites read (`manbalar|kun.uz, gazeta.uz`), the city, or the
  currency codes. `services/ai.py::_holat_tafsiloti()` sends them just before the tool
  runs.
- **Line 2 detail is cleaned, not escaped.** The detail comes from the model and lands in
  HTML, legacy Markdown and rich markdown, so `_tafsilot()` strips `*_`[]<>|\`. One `_`
  in a query would otherwise fail the group status with «can't parse».
- **Parse signals with `holat_signali()`, never with `"image" in chunk`.** The old
  substring match switched a search for «image editor» to the image-drawing status.
- **Every tool name needs its status.** It goes in its own `elif` or in
  `ai._TOOL_HOLATI`. Without one, the tool falls into the bare `elif` and shows
  «Qidiryapman». Weather, currency, prayer times, places and image editing all did, until
  `test_status_matn.py` 6 started checking every `INTERNAL_TOOL_NAMES` entry.

**Status language follows the question (2026-12-25).** Texts are short and exist in Uzbek,
Russian and English (`STATUS_TARJIMA`); all three must have the same keys and stage counts.
- `services/savol_tili.py` detects the language in code, with no model call. It is separate
  from `ai.detect_speech_lang()`, which is tuned for long answers: that one read «hello» as
  Uzbek and «Салом, яхшимисиз» as Russian.
- It may answer `None` («ok», a photo without a caption, a voice not yet transcribed). Then
  the person's previous language is used, else Uzbek. Other languages get Uzbek.
- `holat_tilini_qoy(user_id, text)` sets a `ContextVar` before `process_stream_draft()`; every
  status frame reads it, so no signature changed. A new generation path must call it, or its
  statuses are Uzbek. Pass the person's **own** text (`_oz_matni()`), never the prompt: the
  prompt carries Uzbek notes, and a forwarded post is not the person's language.
- A file with no caption gets a stand-in request (`standart_sorov()`), and the model answers
  in the language of **that** sentence. It was always Uzbek, so «hello» + a photo got an
  English status and an Uzbek answer. It now follows the status language. Call it after
  `holat_tilini_qoy()`; live check: `eval_chat.py izohsiz`.

And `handle_voice` now says something when synthesis fails. There was no `else` on
`if generated_audio …`: the bot promised a voice reply and went silent forever, with the
user still waiting. Silence is the worst failure mode — the text answer is already
delivered, so one line saying so is enough.

### A voice reply is about one minute

`clean_text_for_speech()` ends in `_ovozga_qisqart()`: past `OVOZ_MAX_BELGI` (1 000) the
spoken text stops at the last full sentence and says «Qolgani — matnli javobda.» (ru/en in
their own words). Measured live (29 voice replies, 2026-11-19..23): synthesis time grows with
length, 20-30 s for an average answer, and a long one ran ~60 s in Gemini, failed, and went to
edge-tts for **100-140 s** in total. The text answer is always sent in full, so the voice note
is a convenience. ⛔️ Parallel chunked synthesis was rejected: Gemini's free quota is per model
(below), so multiplying requests would end Uzbek voice for everyone. Cutting changes nothing
about the request count. `test_voice_fallback.py` 16-17.

### Two free TTS engines, two ways to go silent

Uzbek speech goes to Gemini (`GEMINI_TTS_MODEL`, `gemini-3.1-flash-tts-preview`) and falls
back to edge-tts; Russian/English go straight to edge-tts. Both fail without raising
anything a user would see as an error — the voice note just never arrives.

- ⛔️ **Uzbek never goes to OpenAI TTS, Pro included** (2026-11-06). `gpt-4o-mini-tts` does
  not know Uzbek and reads it with an English accent — the owner: "worse than the free voice,
  impossible to understand". `text_to_speech_smart()` sends Pro to OpenAI only for ru/en;
  Uzbek takes the free path (Gemini → edge-tts `uz-UZ-MadinaNeural`) for everyone.
  Gemini load was checked first: 22 Uzbek replies, 0 quota errors in 25 deploys
  (2026-10-28 … 11-06). `test_voice_fallback.py` 5b.
- ⛔️ **Never call the bot's Gemini TTS model for anything else** (tests, ads, experiments).
  The free tier is a **per-model** quota (on `gemini-2.5-flash-preview-tts`: 3 requests/min,
  10/day), so ten side calls on the bot's model end Uzbek voice replies for every user until
  the next day. Use a different model for side work; its quota is separate.
- **Madina gets words, not digits** (2026-12-24, `services/ovoz_matni.py`). Synthesised and
  transcribed back, she read «3,5 mln» as «uch, besh ming», dropped «%», «-» and «°C», turned
  «1-oyda» into «bir oyda», and slurred words with an ASCII apostrophe («ko'p» → «qop»; U+02BB
  is clean). `madina_uchun()` rewrites numbers, units, dates and apostrophes: letter match
  94.3 → 99.6 on 5 texts. Rates 0 / -5 / -10 % were compared; -10 % stayed best. ⛔️ Only on
  the edge-tts path: Gemini gets the raw text. `test_ovoz_matni.py` 6.
- **Madina, second pass** (same day, 29 phrase types + spelling variants, each transcribed
  back). Raw «USB» came out «usflash», «VPN» / «CV» / «BMT» unrecognisable, «AI» as «ayol»,
  «IT» as «it», «XXI asr» as «fasl», «1/2» as «bir ikki», «+» vanished, and «+998 90 123…»
  was read as the thousand «90 123». Now: phone numbers in groups, Roman numerals before
  «asr / bob / jahon…» as ordinals, small fractions («ikkidan bir»), «B2» / «4K» / «5G» with
  letter names, `_TALAFFUZ` for English-read acronyms, and vowel-less capitals spelled in
  Uzbek letter names («be-em-te»). ⚠️ The spelling itself is measured: «ay ti» is clean while
  «ay-ti» comes out «aytish»; nothing clean was found for «MDH» and «GPT». Do not add a
  `_TALAFFUZ` entry without synthesising it. English UI words («Save», «Dark mode») are
  still garbled; there is no general fix.
- **Currency and arrows are for every voice.** `clean_text_for_speech()` used to delete every
  `$`, so «$100» was spoken as a bare «yuz» by Gemini too. It now strips only formula
  dollars (the same `_RICH_MATH_*` regexes the screen uses) and `valyuta_soz()` turns the
  price into «100 dollar» for both Uzbek voices. «→» becomes a comma (a pause) instead of
  vanishing with the emoji. `test_ovoz_matni.py` 6, 7.
- **🔊 under a reply** (2026-12-24, `messages.handle_tinglash`). An icon-only rich button in
  the same row as 📋: private chat, reply not already spoken, ≥ 200 characters without code. A
  press sends a voice message as a reply. The text is not stored: the callback's
  `message.rich_message.blocks` carries it, so the button survives a deploy, and
  `ovoz_matni.rich_ovozga()` skips by block **type** — code, photos, maps, buttons, footers,
  block formulas, collapsed parts (sources, «batafsil»), tables over 5 rows. ⛔️ edge-tts only,
  never Gemini (quota) or OpenAI (money), hence free and without points. Pieces of 500
  characters are synthesised in parallel and their mp3 bytes joined: 3.4 min of audio in 7.4 s
  instead of 22.6. A second press resends the `file_id`. `test_tinglash.py`.
  - ⛔️ **Tried the same day and rejected by the owner, do not re-propose:** a `voice_note`
    block edited into the reply (a player that still needs its own tap), and a mini app that
    reads aloud by itself. A bot cannot start playback in a chat (nothing in Bot API up to 10.5).
- The markdown path (voice replies) no longer reads code blocks or a table's header either.
- Multilingual edge-tts voices were tried for Uzbek (5 texts): Brian 96.7, Ava 89.8, Emma
  86.6, Andrew returned no audio. Less accurate than Madina with the rewritten text (99.6).
- ⚠️ **edge-tts breaks when Microsoft rejects an old client.** `7.2.8` started returning
  `WSServerHandshakeError 403` for every voice (found 2026-10-15) and was bumped to `7.3.1`.
  If `TTS xatosi (ovoz=…)` lines appear for all languages at once, test the newest edge-tts
  in a scratch venv before touching code — the API has not changed between these versions.

### A URL must never be spoken

Neither are the internal markers: `[rasm:N]`, `[rasmlar]`, `[xarita:…]` and `[tugma: …]` are
removed in `clean_text_for_speech()` (a quote keeps its text). They used to be read aloud on
every voice answer with a map — «eng yaqin dorixona». `test_voice_fallback.py` 18.

⚠️ **Sending the voice note can fail after the answer is delivered** (a Premium user who
forbids voice messages, an upload timeout). That is not a request failure: no error card,
no refund, just «🔇 … matnli javobni o'qing». The transcript echo is cut to fit one message
and is allowed to fail. `test_ovoz_yuborish.py`.

`clean_text_for_speech()` is the single gate every voice reply passes — free (edge-tts /
Gemini) and Pro (OpenAI TTS) both call it, so the fix for anything audible belongs there
and never in a caller. It used to strip only `*_#>` via `_MD_MARKERS_RE`, which leaves
square and round brackets alone: a live complaint (2026-09-14) had the bot reading
`[kun.uz](https://kun.uz/news/2026/09/14/…)` aloud, URL and all, at the end of every
searched answer.

Three steps now enforce one rule — a link is something you tap on screen and pure noise in
speech: the trailing sources block is dropped entirely, `[name](url)` collapses to `name`
so the meaning survives, and any bare URL left in the body is removed. Footnote markers
(`[^1]`) go too, for the same reason.

`_sources_tail()` is the shared detector behind both consumers — `_collapse_sources()`
wraps the block in a collapsible quote for the screen, the speech cleaner deletes it. Its
`min_items` differs by design: the screen keeps a single source visible (hiding one link
only makes it harder to find) while speech drops even one, since one URL read character by
character is already the whole complaint. Keeping one detector matters because the model
decides how it formats sources; two regexes would drift and one would rot silently.
`tests/test_voice_fallback.py` checks 10-15 cover both sides, including that the screen
output is unchanged.

### Inline button styles

Telegram accepts only `primary` / `success` / `danger` on a real `InlineKeyboardButton`. Any other value is rejected and **the whole message fails to send**. Use `pro_module.btn()` and the `BTN_*` constants. Where delivery matters, build a plain fallback keyboard too — `pro.send_rich()` degrades progressively, and the broadcast sender switches the entire run to plain on the first rejection.

`BTN_LINK` ("link") is the exception: it exists only for `<tg-button>` **inside a rich message** and only on callback buttons. `btn()` deliberately does not accept it.

`btn(disabled=True)` (Bot API 10.3) renders a visible but dead button. `disabled` **is** the button's type field, so `callback_data`/`url` must not be sent with it — and `_downgrade_kb()` has to carry it through, otherwise the fallback keyboard produces a typeless button and the whole message is rejected.

Buttons can also live inside the message body via `pro_module.rich_button()` / `rich_button_row()` (`<tg-button-row>`, 1-8 per row). These are HTML in the `markdown` field, so their text must be escaped — the builders do it. Escaping quotes is not enough: `html.escape()` leaves newlines alone, and a raw newline inside an attribute makes Telegram's parser cut the tag off there and print the rest as literal text. `_attr_value()` turns them into `&#10;`, which the client resolves back to a real newline when the value is used — that is what makes "copy" work on a multi-line snippet.

### The command menu is decoration, not a gate

`services/menu.py` sets the `/` list per chat (`BotCommandScopeChat`), so Pro
commands appear on purchase and vanish when the plan lapses. The free list is
set once at startup for all private chats; the per-chat scope overrides it,
which is why `/start` needs no extra DB read.

The menu can always be stale — a user can type `/kunlik` without opening it, and
expiry is only detected on the user's next message. The real check stays in the
handler. Adding a Pro command = one row in `PRO_COMMANDS`; `tests/test_menu.py`
asserts every listed command is actually registered.

`sync_menu_button()` in the same file is the blue Mini App button, set per chat the
same way and for the same reason — and it is decoration too (see `WEB_PANEL.md`).
It is called on `/start` for **everyone**, not just admins, so a demotion that happened
while the bot was down still removes the button on the next `/start`. With `WEB_APP_URL`
empty it does nothing at all, so a deployment without a domain behaves exactly as before.

### Telegram limits worth knowing here

- Bot API cannot download files larger than 20 MB — that is why `DOCUMENT_MAX_SIZE_PRO` is 20 MB and not higher.
- `XTR` invoice amounts are the star count directly, **not** multiplied by 100. `tests/test_pro_payload.py` locks this.

### Sandbox

⛔️ **Three ways out were closed on 2026-12-17** (`tests/test_sandbox_sir.py`):
- `_collect_output_files()` skips symlinks and anything resolving outside `output/`. The
  *bot* reads those files, with the bot's rights — a link to `/proc/self/environ` would
  have been sent to the chat as an «output file», scrubbed child env or not.
- `ota_muhitini_yop()` (`prctl(PR_SET_DUMPABLE, 0)`, called once in `main.py`) — the child
  runs as the bot's uid, and the kernel lets the same uid read `/proc/<bot>/environ`.
  `sirlar_tekshir()` probes it from inside a real sandbox run at startup (log line
  `🔒 [Sandbox] sirlar: …`) and the post-deploy self-check fails on «OCHIQ».
  ⚠️ Linux-only, so **never run locally** — read that log line after the first deploy.
- **Per-run uid** (`_ALOHIDA_UID`, `tests/test_sandbox_uid.py`). With the bot's uid the child
  could `kill` the bot, read other runs' `/tmp/filetask_*` and write outside its work dir.
  When the bot is root (the Railway container), each run gets its own uid from
  `_keyingi_uid()` (20000-59999), the work dir is chowned to it, and `_apply_limits(uid)`
  drops groups → gid → uid before the seccomp filter. A failed drop **raises** — it must
  never fall back to root quietly. `foydalanuvchi_tekshir()` runs first at startup (with
  seccomp off, so a broken filter is not blamed on the uid) and switches the feature off if
  the probe fails; the log line `🔒 [Sandbox] foydalanuvchi: …` must start with «alohida».
  `/app` stays world-readable on purpose: the secrets are in the environment, not there.
- seccomp: a foreign architecture is rejected (it used to be *allowed*, so a 32-bit syscall
  path skipped the filter), and `socket()` is an allow-list of `AF_UNIX` instead of a
  deny-list of INET/INET6 (`AF_PACKET` was open).

`services/sandbox.py` runs model-written Python with a scrubbed environment (no `BOT_TOKEN`, `OPENAI_API_KEY`, `DATABASE_URL`), a fresh temp cwd, a 60s timeout and RLIMITs on Linux. **Network is closed (2026-09-29)** — the same Railway project runs Postgres, `Web-panel` and other bots on the internal network, so model-written code could reach them. Two layers: a **seccomp** filter in `preexec_fn` (kernel rejects `socket(AF_INET/AF_INET6)` and `io_uring_setup`, inherited by subprocesses and ctypes — a network namespace was tried first and **Railway refuses `unshare`**), and `_qoriqchi.py`, which patches `socket`/DNS for a readable error and then `runpy`s `script.py` (line numbers unchanged). The second layer alone is bypassable via `_socket`/subprocess; the startup log line `🔒 [Sandbox] tarmoq: …` says which layers are live — read it after a deploy. `tarmoq_tekshir()` turns layer 1 off if it breaks file writes. Tracebacks keep the **tail** (`[-3000:]`): the head-cut used to drop the actual error line. `tests/test_sandbox_tarmoq.py`.

`services/sandbox_helpers/` must stay next to `sandbox.py`; it is located via `Path(__file__).parent` and copied into each run.

**Long text → PDF (2026-12-11).** Live: «write an article as PDF» → the model searched, then the
synthesis prompt («QAT'IY BUYRUQ — JAVOB YOZ») made it write the article into chat and add
«PDF is not available here» while `start_file_task` was attached. Then «make exactly this a
file» failed three rounds: the model retyped 4 600 tokens inside code (`“ ” ‘` broke the
literal → `SyntaxError`), hand-built a `SimpleDocTemplate` (negative frame → `LayoutError`),
and gave up. Three fixes, one each:
- `_SYNTHESIS_FAYL` is appended to the synthesis prompt **only where the file tool exists**
  (guest has none) and not once `file_mode` is on.
- The chat's last assistant reply goes into the work dir as `oldingi_javob.md`, so «shuni
  fayl qil, o'zgartirma» is two lines and the text does not change by a letter.
- `docgen.matn_pdf()` — markdown → multi-page A4 with DejaVu (Sans or `serif=True`), so the
  model never paginates by hand. Its self-test (`python services/sandbox_helpers/docgen.py`)
  checks drawn fonts with `get_text("dict")`, not `get_fonts()`: reportlab lists an unused
  Helvetica on every page.
The tool description used to say Helvetica supports Uzbek Latin while the guide said never use
it; the Helvetica sentence is gone. `test_file_task_loop.py` 11-12.

**Two limits in `_apply_limits()`/`_build_child_env()` are load-bearing and only bite on Linux** (`_HAS_RESOURCE` is `False` on Windows, so local runs never see either). Memory is capped with `RLIMIT_DATA`, never `RLIMIT_AS`: `AS` counts *reserved address space*, and numpy/pandas/matplotlib/pptx reserve gigabytes they never touch — a 2 GB `AS` cap made `import pandas` itself raise `MemoryError`, and a different library failed each run. Separately, `OPENBLAS_NUM_THREADS=1` (with the `OMP_`/`MKL_`/`NUMEXPR_` twins) is required because `nproc` inside a container reports *host* cores; OpenBLAS then sizes a buffer per thread and dies with "Memory allocation still failed". These are not `PYTHON*` vars, so `-E` leaves them alone. `sandbox.check_libraries()` runs at startup and logs any library that will not import — without it, a broken import is invisible: the model just falls back to PDF and the user silently gets the wrong format.

Both helpers there exist for the same reason: the model composes documents by hardcoding coordinates and never measures what it placed. `docgen` owns text metrics for PDF; `deck` owns slide geometry for PPTX (safe margins, aspect-preserving image fit, a reserved footer band, a reserved caption line for image credit). Before `deck`, the three failures were always the same — picture over text, credit over picture, page number over picture. The tool description makes `deck` mandatory for PPTX and explicitly scopes the older manual-layout rules to PDF/DOCX/XLSX, because two sets of layout instructions produce worse output than one. `tests/test_deck_layout.py` asserts no two content shapes intersect — it already caught a 0.1" clash between the section number and its heading.

`deck` also owns image *placement*, not just geometry: `Deck(images=[...])` is a pool and every layout's `image` defaults to the `AUTO` sentinel, so photos spread across the whole deck. This exists because the model reads "put a picture on the first slide" literally and leaves every other slide bare. `image=None` is the explicit opt-out — that is why `AUTO` cannot simply be `None`. Side-by-side layouts put text and picture in frames of identical size and top, the picture cover-cropped to fill its frame exactly, so image scale never wanders between slides. `image_slide` is the opposite case — cropping a map or a chart destroys it — so there the picture is fitted whole and the card is then shrunk to hug it with fixed padding; the box it is given is only a bound, never the drawn frame. Caption and credit are positioned off the returned rect, not off that bound.

⚠️ **Every layout accepts the same arguments (2026-11-05).** The model carries an argument it saw on one layout over to another. In the live log, each of these was a `TypeError` that cost a whole round:
- `table(image=)`, `table(credit=)`, `stats(image=)`, `closing(footer=)`.
- Our own prompt caused the first one: it says to write `image=None` on table and stats slides, and those two methods did not accept `image`.

Now:
- `credit` works on every layout. On `table`/`stats` it is the data source, under the note.
- `closing` takes `footer` the same way `cover` does.
- `table`/`stats` accept `image` and ignore it. `None` is silent; a file path leaves a note.
- Any unknown argument goes into `**ortiqcha`. It is listed as `[ESLATMA]` in `report()`, which the model reads, and the slide is still built.
- `ISSUE_MARKER` is deliberately **not** set for these notes: the file is correct, so a fix-up round is not worth its tokens.

The `deck.py` self-test check 6 replays the exact calls from the log.

The tool description promises the model there is **no internet** inside the sandbox, and that promise is what makes generated code deterministic — a model asked to fetch a photo invents a URL, and invented URLs are dead. So photos for documents arrive the other way round: the model lists what it needs in `image_queries`, `_run_file_task` downloads and converts them **before** the run, and `run_in_sandbox(extra_files=...)` drops them in the work dir as `rasm1.jpg`, `rasm2.jpg` — positional, one per query, a missing one still burns its number so the rest don't shift. They are cached per user request, because the file loop reruns up to 4 times and a second download would hand the model *different* photos than the caption it already wrote. Everything is re-encoded to JPEG via Pillow: most DuckDuckGo image results are WEBP and python-pptx rejects WEBP.

### 2026-12-17 audit, second pass

One line per rule; each has a test named in `TESTLAR.md`.

- **A reminder's text is written by the mini model** (`ai.eslatma_matni`,
  `HISTORY_SUMMARY_MODEL`, a 170-token instruction). Through `get_gpt_reply` a plain reminder
  cost ~6 190 input tokens at effort `high` for 400 characters. `eval_eslatma.py` 6/6.
- **A monthly reminder keeps its original day** (`scheduled_tasks.oy_kuni`): the clamp to a
  short month is computed from it each time, so the 31st does not become the 28th forever.
- **The 24-hour wipe survives a restart.** `chat_last_interaction` is RAM; an absent key used
  to mean «now», so on any day with a deploy nobody's old conversation was cleared.
  `oxirgi_xabar_vaqti()` seeds it — on Railway only (`tiklanish.RAILWAYDA`), because the
  local `.env` points at production.
- **A daily counter charged for nothing is returned on Stop and on error**
  (`_sanoqni_qaytar`, `refund_if_unused` is idempotent). `ai.py` only refunds on the normal
  return; Stop closes the generator before that line.
- **A file finished before the failing round is still sent** (`_xatoda_tayyorini_yubor`, all
  four handlers): no error card, no points refund, no second charge on Retry.
- **«Qayta so'rash»**: `process_stream_draft(toxtadi=[])` tells Stop from an empty answer, so
  a stopped retry does not restart; a timeout does not auto-repeat; maintenance blocks it;
  a document retry (`failed_requests[...]["tarix"]`) re-attaches the remembered file and
  writes the short history line, or refuses when the file is gone.
- **`_alifbo`** splits on `_ALIFBO_HIMOYA` (code, «quotes», **bold**) and converts only the
  rest; it does nothing when the question names another language or the unprotected text
  has a letter Uzbek Cyrillic lacks (`_BEGONA_KIRILL`).
- **URL protection stops before `|` and an unbalanced `)`**, so `[text](url)` in a table
  cell becomes a link and a table written without spaces is still a table.
- **Dates and emoji skip code, button labels and maths** (`_SANA_TEGILMAS_RE`,
  `_EMOJI_DEAD_ZONE_RE`); the sources tail is cut **before** those passes and re-attached
  before `_collapse_sources`, so a dated title is not escaped into a literal tag and an
  emoji heading is still recognised.
- **The manifest takes `is_pro`**: in a group or guest mode a Pro user's missing
  `generate_image` is «not available in this chat type», not «needs Pro».
- **Prayer times abroad** are still computed the Uzbek way; `_MANBA["a"]` now states the
  measured gap (Asr up to an hour) and sends the user to the local timetable for saharlik.
- **An office file is a zip**: `_ofis_xml_hajmi()` sums the declared size of its XML parts
  and anything over 50 MB is not opened in the bot process (`[BINARY]` → the sandbox, which
  has a memory cap, handles it). Text extraction runs in the bot, not in the sandbox.

Found and left alone, with the reason:
- The DM time message and the `internet_search` description still name weather and currency
  (and a 2025 example). The model picks `ob_havo` / `valyuta` anyway (`eval_chat` `kurs`,
  `obhavo`, `bat` 6/6); rewording a schema needs the full eval, which costs more than the
  stale sentence does.
- The DM time message sits before history, so history is never a cache hit (the Business
  path was moved; the DM path was not). Position changes weight — full eval first.
- A draft is not closed when the stream raises mid-answer (a possible ghost bubble). Not
  seen on a client.
