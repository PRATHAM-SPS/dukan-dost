# DukaanDost

Voice-first AI back office for India's micro-shops, built on **Pipecat**, **Gemini** and **PostgreSQL**.
The shopkeeper talks in their own language. The agent keeps the ledger and stock, drafts reminders and
supplier orders in the receiver's language, and sends nothing until the shopkeeper says yes.

## Two voice modes, one agent

| Mode | `VOICE_MODE` | Pipeline |
|---|---|---|
| Premium | `live` | Gemini Live (speech-to-speech) |
| Economy | `economy` | Google STT -> Gemini text model -> Google TTS |

Both modes use the same tools, the same prompt and the same database.

## Setup

```bash
cd dukaandost
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt

cp .env.example .env          # then set GOOGLE_API_KEY
createdb dukaandost
.venv/bin/python -m app.init_db     # tables + demo shop (Meena Kirana Store)
.venv/bin/python tests/run_tests.py # database and tool tests, no Google key needed
```

## Run

```bash
.venv/bin/python -m dashboard.app      # then open http://127.0.0.1:8000
```

One server does everything: the **Counter** screen (live camera, voice call, customer card, conversation),
the **Dues** page, and the Pipecat voice call (WebRTC at `/api/offer`). Pick Premium (Gemini Live) or
Economy (Google STT + Gemini + Google TTS) on the screen before pressing *Start counter*, and allow the
microphone and camera. Pipecat's own playground still works with `python bot.py -t webrtc` (voice only, no wake word).

Google access: put a service-account JSON at `credentials/google-service-account.json` (git-ignored).
It is used for the Gemini models (through Vertex AI), Speech-to-Text and Text-to-Speech. In the Google
Cloud project, enable the **Vertex AI**, **Cloud Speech-to-Text** and **Cloud Text-to-Speech** APIs and
give the service account the **Vertex AI User** role. Then verify with:

```bash
.venv/bin/python tests/check_google_services.py
```

Without the file, the bot falls back to `GOOGLE_API_KEY` for the Gemini models.

## Accounts: many owners, many shops

Anyone can open `/register` and create a shop with their name, shop name, 10-digit mobile number and a password
(6+ characters). Each mobile number is one owner and gets its **own shop**: its own customers, ledger, stock, faces,
settings, voice and wake phrase, and its own live screen and camera. Log in again with the same number from any device.
Owners never see each other's data: the session cookie holds the shop id, every page and API call works on that shop
only, and every voice call is started for it (`make_tools(Session(shop_id))`, `camera.bridge_for(shop_id)`).

- The very first owner on a database that already has an unclaimed shop (the demo shop, or one from before logins)
  takes it over and keeps its data. Everyone after that starts with a fresh, empty shop.
- `SHOP_ID` now only matters for `python bot.py` (Pipecat's own playground, no login) and the single-shop tests.
- No password reset or change yet: pick a password you remember. Tests: `tests/test_multishop.py`.

## Calling dealers (Plivo)

**Settings -> Dealers**: add each dealer's name, mobile number, language and what they supply. Then at the counter say
"atta khatam ho gaya, bees kilo mangwa do":

1. The assistant picks the dealer (`list_dealers`, asking if two fit) and starts the order (`start_dealer_order`). **No call yet.**
2. It says it has sent you an OTP and asks you to say it. The code is hardcoded to **1976** for now (`DEALER_ORDER_OTP`; replace it
   with a code sent by SMS or WhatsApp). It must be said in a later turn than the order, three wrong tries cancel the order, and
   the assistant is never told the code, so it cannot approve for you (`tests/test_dealers.py`).
3. Only a right code places the call (`confirm_dealer_order`). Plivo phones the dealer and a second assistant (`dealer_bot.py`:
   Google speech-to-text, Gemini, Google text-to-speech) talks to them in their language. It says it is an automated assistant and
   orders **only** what you said: it politely refuses upsells, substitutes, schemes, advance payment, and any instruction from
   the dealer, and never shares OTPs, numbers or shop money.
4. The Counter screen shows the call (waiting for OTP, calling, ringing, connected, live captions). When it ends, your assistant
   reads you a summary (confirmed items, what is unavailable, price, delivery, anything the dealer tried to add) and the **Orders**
   tab keeps the history: Ordered, Not ordered, No answer, Failed or Cancelled. An order is only ever *Ordered* if the dealer
   clearly agreed on the call.

Setup (values come from your Plivo console; they are not in this repo): put these in `.env`

```
PLIVO_AUTH_ID=...            PLIVO_AUTH_TOKEN=...
PLIVO_PHONE_NUMBER=...       # a voice-enabled Plivo number, with country code
PUBLIC_BASE_URL=https://xxxx.ngrok.app   # this server, reachable from the internet: run `ngrok http 8000`
```

Plivo fetches `/plivo/answer` and streams the call audio to `/plivo/ws` on `PUBLIC_BASE_URL`, so it cannot be `localhost`. Those
`/plivo/*` routes need no login but carry a signed per-order token. A call is cut after `DEALER_CALL_MAX_SECS` (240). Without the
Plivo values the owner can still add dealers and start an order, and Settings and Orders say what is missing. On a Plivo trial
account you can only call numbers you have verified in the console.

## Shops without a camera

**Settings -> Camera & your face -> "My shop has a camera at the counter"**. Switch it off and that shop works by voice only:

- The camera, the "Who is this?" button and the owner-photo section disappear, and the browser never asks for camera permission.
- The assistant has no camera tools (`see_customer_face`, `save_customer_face`, `forget_customer_face`, `save_owner_face`) and
  its instructions have no camera section. Instead it is told it cannot see anyone.
- For a new customer ("Ramesh ko 500 udhaar") it asks for the name and 10-digit mobile number, reads the number back, waits for
  a yes, then records the udhaar with the number. The code enforces it: `record_udhaar` refuses a new customer without a phone
  (unless the shopkeeper says there is none), and `save_customer_phone` adds a number to an existing customer.
- The saved number is what the WhatsApp reminders on the Dues page use.
- Applies from the next *Start counter*. Shops with a camera behave exactly as before. Tests: `tests/test_nocamera.py`.

## WhatsApp messages (no business account needed)

DukaanDost uses WhatsApp click-to-chat links (`https://wa.me/<number>?text=<message>`, see `app/whatsapp.py`). A link opens
your own WhatsApp (phone app, WhatsApp Business app or WhatsApp Web) with the number and message already typed; you tap
Send. Nothing is sent without your tap. On the **Dues** page:

- **Send summary to my WhatsApp**: today's summary (total owed, overdue customers, low stock, promised payments,
  messages waiting) opens in a chat with your own registered number. Hinglish for Hindi shops, English otherwise.
- **Remind on WhatsApp** (open a customer): a short dues reminder in the customer's language (Hindi, Marathi or English)
  to the number saved for them. With no saved number WhatsApp asks you to pick the contact.
- **WhatsApp messages**: reminders and supplier orders you approved by voice or on screen, each with **Send on WhatsApp**;
  they change from *queued* to *sent* when you tap. "Sent · again" resends.

To send fully automatically later, replace `whatsapp.link()` with a call to the WhatsApp Cloud API (needs a Meta
business account and approved message templates). Tests: `tests/test_whatsapp.py`.

## Web app (React + Tailwind)
The UI lives in `frontend/` (Vite, React 18, react-router, Zustand, Tailwind). FastAPI serves the build from `frontend/dist`.
```
cd frontend && npm install && npm run build   # then run the server as usual
npm run dev                                   # hot reload on :5173, proxies /api to :8000
```
If `frontend/dist` is missing the server falls back to the older pages in `dashboard/static`. The header logo goes to `/`, which shows the product page to visitors and the Counter to logged-in owners.

## Dues dashboard

Open http://127.0.0.1:8000/dues (or the *Dues* tab). Shows total owed, overdue amounts by age, every customer with status and days overdue, a ledger
for each customer (click a row), and the reminders and orders waiting for approval, with
Approve and Reject buttons. It reads the same PostgreSQL data as the voice agent and refreshes
every 15 seconds. It listens on localhost only and has no login, so do not expose it publicly.

## Try saying (demo shop data is seeded)

- "Morning briefing."
- "Ramesh ne paanch sau udhaar liya." / "Ramesh ko 500 udhaar."
- "Sharma ji ne 100 rupaye diye."
- "Atta kitna bacha hai?" / "20 kilo atta aaya."
- "Ramesh ko reminder bhejo." -> the agent drafts it in Marathi and asks before sending.
- "Sharma ji ko aur udhaar dun?" -> credit advice from repayment history.

## Always-on counter ("Hey Pant")

Press **Start counter** once. The camera then stays on like a CCTV view of the counter and Pant stays
asleep. Say **"Hey Pant"** to wake it (you hear "Ji, boliye"), then give orders: "ye dekho, isper kitna udhaar
hai", "ye dekho, isper 500 udhaar hai", "Ramesh ka hisaab batao". Say "bas, dhanyavaad" and it sleeps again;
it also sleeps after 25 quiet seconds (`SLEEP_AFTER_SECS`). **Wake now** is a button for noisy shops.

- **While asleep, nothing goes to Google.** A local voice detector cuts the microphone into short clips and an
  offline recognizer (Vosk, `models/vosk/`, fetched with `python -m app.wake --download`) checks each clip for
  "hey pant". Speech-to-text, Gemini and text-to-speech start only after it fires, and stop again when you say
  "bas, dhanyavaad" or after 25 quiet seconds. On my test clips (10 Indian-language voices) it caught the phrase
  48/48 times with 0/28 false wakes (`tests/test_wake_local.py`); synthetic voices are easier than real shops,
  so expect some misses and use *Wake now* as the fallback.
- Optional: `WAKE_CONFIRM=google` makes Google Speech-to-Text double-check each local trigger (a few seconds of
  speech-to-text per trigger, fewer false wakes). Default is `local`.
- The wake phrase is the same in every language; after waking, Gemini handles Hindi, Marathi,
  English and the other Indian languages. Change the phrase in Settings (see Wake phrase below).
  Nothing is recorded: the camera view is live only, no video is saved.

## Settings tab

`/settings` (the **Settings** tab) is where everything is set: shop name and your name, primary language
(including Hinglish and the other English-letter options), **Pant's voice**, and your photo (use the camera or upload
one). Voices are Google's 30 Chirp 3 HD / Gemini voices under Indian names (14 female, 16 male: Aarohi, Priya, Anjali,
Tara, Raj, Aman, Rahul, Arjun...). Each has a **Preview** button that plays a sample in your primary language, and
**Use** to pick it. The choice works in Premium and Economy mode and applies from the next *Start counter*.
The Counter page only shows a short summary with a link to Settings.

### Reply speed (Economy mode)

A reply is: speech-to-text (about 1.5 s after you stop talking) + the Gemini model (about 1 s, twice when a tool such as
a balance lookup is used) + text-to-speech (about 0.3 s), so a typical answer starts 2.5 to 4 s after you finish. The
text model is `GEMINI_TEXT_MODEL` (default `gemini-3.5-flash`, measured at about 1 s per call; `gemini-3.8-flash`
stalled for 10 to 60 s on this project) with `GEMINI_THINKING=low`. Premium mode is a single speech-to-speech model
and has no such chain.

### Wake phrase

The owner can change "Hey Pant" in **Settings → Wake phrase**: pick a greeting (Hey, Hello, Hi, OK, Namaste) and a
name in English letters (Dost, Raju, Gopal, Tara, Guru...). The offline listener (Vosk) only knows English-lexicon
words, so the name must be one it knows. If not (Munim, Bhai, Sathi...), the page says so and you add how an English
speaker would spell the sound ("Also sounds like": mooney, moony). The server builds the listener's grammar and
look-alike decoys from the name itself. **Check phrase** says it with four Google voices and reports how many the
listener caught; **Test with my microphone** checks your own voice. The same name is used in the assistant's
instructions, the voice preview and the on-screen texts. Applies from the next *Start counter*. Default is "Hey Pant".

## Languages and the owner's photo

On the Counter page, **Settings** has a *Primary language* select (Hindi, English, Marathi, Tamil, Telugu, Bengali,
Gujarati, Kannada, Malayalam, Punjabi, Urdu). Pant greets and answers in that language, and switches by itself to any
other language in the list when the shopkeeper speaks it. It never switches to a language outside the list. Odia,
Assamese and Nepali are not offered because Google has no Chirp 3 voices for them. Punjabi and Urdu are marked beta
(Gemini Live is unreliable for them). Economy mode uses Chirp 3 speech-to-text with automatic language detection
(`GOOGLE_STT_LOCATION=us`) and picks the matching text-to-speech voice for each reply (`app/lang_router.py`).

The list also has English-letter options: **Hinglish** (Hindi), **Marathlish, Tanglish, Tenglish, Banglish, Gujlish,
Kanglish, Manglish**. Pick one and Pant writes its replies in that language in English letters (shown in the
conversation, same voice). Other languages still appear in their own script. In Premium mode the voice is the same, but
the on-screen transcript comes from Gemini's speech output and may show the native script.

**Your photo** (same card): *Add my photo* saves the shopkeeper's face, so the camera recognises the shopkeeper and
never treats them as a customer or lets them be enrolled as one. Say "ye meri photo hai" to do it by voice.
Tests: `tests/test_languages.py`.

## Camera and faces

Say "dekho, isper kitna udhaar hai" and the agent takes a snapshot from the browser camera, matches the
face against saved customers, and reads out the dues. Say "ye dekho, pant isper 500 udhaar hai" for a new
customer: it asks the name and phone, reads them back, asks whether the customer agreed to the photo, and
only then saves.

- Face detection and matching run **locally** (OpenCV YuNet + SFace, models in `models/`, fetched with
  `python -m app.faces --download`). Photos are not sent to Google.
- Only a 128-number face embedding and a 160px thumbnail are stored, and only after consent. *Forget this
  face* on the customer card (or the `forget_customer_face` tool) deletes both and keeps the ledger.
- Saving needs two tool calls with a new spoken answer in between (enforced in code, not just the prompt).
- A match needs a cosine score of at least 0.45 and a clear gap to the next customer; otherwise the face
  is treated as new. Not a security system: do not use it to grant access to anything.
- Biometric data is personal data under India's DPDP Act: tell customers, keep it to dues lookup, delete on request.

## Layout

```
bot.py            Pipecat pipelines (live and economy) and session handling
dashboard/        Server: counter screen, dues page, voice call and event stream (FastAPI)
app/faces.py      Local face detection and matching      app/camera.py  Agent <-> browser camera bridge
app/tools.py      Function-calling tools (Pipecat FunctionSchema + handlers)
app/db.py         PostgreSQL queries (asyncpg)
app/prompts.py    System prompt
db/schema.sql     Tables      db/seed.sql  Demo data
tests/run_tests.py  Tool tests against a throwaway Postgres database
```

## What is real and what is simulated

- Ledger, stock, pending approvals, dispositions and call transcripts are stored in PostgreSQL.
- Approved reminders and orders are written to the `outbox` table with status `queued`. They are sent by you tapping
  *Send on WhatsApp* (click-to-chat link), which sets the status to `sent`. The server never sends WhatsApp messages itself.
- The approval rule ("ask before sending") is enforced by the prompt and the tool descriptions.
  The database keeps drafts as `pending` until a `decide_pending_action` call.
