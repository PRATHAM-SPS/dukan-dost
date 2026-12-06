# DukaanDost: frontend developer handoff

A voice-first assistant for a small Indian shop (kirana). The shopkeeper talks to it; it keeps the udhaar
(credit) ledger, recognises customers by face, drafts reminders and supplier orders, and the shopkeeper
approves them on screen. This file explains what exists so you can redesign the UI without touching the backend.

**You only need to work in `dashboard/static/`.** The backend (Python) is finished and exposes everything
below over HTTP, Server-Sent Events and WebRTC.

---

## 1. What the product does

1. **Always-on counter.** A camera shows the counter like CCTV. The assistant (named *Pant*) sleeps until the
   owner says **"Hey Pant"**, then follows spoken orders, then sleeps again ("bas, dhanyavaad").
2. **Voice ledger.** "Ramesh ko 500 ka udhaar likho", "Sharma ji ka hisaab batao". Works in Hindi, Marathi,
   English and mixes. Every figure comes from the database, never from the model's memory.
3. **Camera + faces.**
   - "Ye dekho, isper kitna udhaar hai": takes a snapshot, recognises the customer, reads out the dues.
   - "Ye dekho, isper 500 udhaar hai" for a new customer: asks name and phone, reads them back, asks if the
     customer agreed to the photo, and only then saves.
4. **Approval before sending.** Reminders to customers and orders to suppliers are only *drafted* by voice.
   The owner approves or rejects them on the **Dues** page (nothing is actually sent to WhatsApp yet; approved
   messages are queued in an `outbox` table).
5. **Two voice stacks**, chosen on screen before starting:
   - **Premium**: Gemini Live (one speech-to-speech model).
   - **Economy**: Google Speech-to-Text, then a Gemini text model, then Google Text-to-Speech.

Who the users are: **one owner per shop**, no logins yet. The shop is fixed by `SHOP_ID` in `.env`.
Customers are database rows (name, phone, ledger, optional face); they never log in.

---

## 2. Running it

```bash
cd dukaandost
.venv/bin/python -m dashboard.app        # one server, http://127.0.0.1:8000
```

Needs PostgreSQL running with the `dukaandost` database (`.venv/bin/python -m app.init_db` creates the tables
and demo data: *Meena Kirana Store*, customers Ramesh / Sharma ji / Anita) and the Google service-account file
at `credentials/google-service-account.json` (git-ignored; ask the project owner). Full setup is in `README.md`.

Open the page in Chrome and **allow camera and microphone**. Microphone and camera only work on `localhost`
or HTTPS, so if you deploy it, serve it over HTTPS.

Everything is served by that one FastAPI process, so the frontend can call relative URLs (`/api/...`). No CORS
setup exists; if you run a separate dev server, add a proxy to `127.0.0.1:8000`.

---

## 3. Current pages (plain HTML + vanilla JS, no build step)

| Route | File | Purpose |
|---|---|---|
| `/` | `dashboard/static/index.html` | **Counter**: camera, voice, customer card, conversation |
| `/settings` | `dashboard/static/settings.html` | **Settings**: shop and owner name, primary language, voice picker with preview, owner photo |
| `/dues` | `dashboard/static/dues.html` | **Dues**: totals, ageing, customer table, ledger popup, approvals, outbox |

Both are single self-contained files (CSS and JS inline, light/dark via `prefers-color-scheme`, mobile-friendly).
You can keep them, restyle them, or rebuild them in React/Vue/etc. as long as the API contract below is honoured.
Page routes are defined in `dashboard/app.py` (`/` and `/dues`).

### Counter page (`/`) behaviour
- On load: asks for the camera, opens an `EventSource('/api/events')`, loads `/api/config` and `/api/dues`.
- **Start counter** → microphone permission → WebRTC call to `/api/offer` (see section 5). Status pill shows
  *Counter is off → Connecting → Standby · say "Hey Pant" → Listening…*.
- **Wake now** forces the wake-up (button for noisy shops). **Who is this?** does a face lookup without talking.
- Mode switch (Premium / Economy) is locked while the counter runs.
- Right side: customer card (photo thumbnail, name, phone, big balance, status badge, last 5 entries,
  "Forget this face") and the live conversation with small "tool activity" chips (e.g. "looked at the camera").
- Plays a short chime when the assistant wakes. Auto-reconnects up to 5 times if the call drops.

### Dues page (`/dues`) behaviour
- Tiles: total owed, overdue (7+ days), waiting for approval. Ageing strip (0-6, 7-14, 15-29, 30+ days).
- Customer table with filters (Owing / Overdue / Over limit / All) and search; click a row for the ledger.
- "Waiting for your approval" cards with **Approve and send** / **Reject**. "Recently sent" list below.
- Refreshes every 15 s.

---

## 4. HTTP API

Base URL `http://127.0.0.1:8000`. All JSON unless noted. Money is rupees as a number. Dates are `YYYY-MM-DD`.
State-changing calls must send the header `X-Requested-With: dashboard` (blocks cross-site form posts).
Errors are `{"error": "..."}` (400) or `{"detail": "..."}` (4xx).

### Read

| Method + path | Returns |
|---|---|
| `GET /api/config` | `{shop, owner, default_mode: "live"\|"economy", modes, language, languages: [{code, name, native, note}], owner_has_photo, wake_phrase, ice_servers}`. `language` is the shop's primary language code; `languages` fills the language select (`note` is non-empty for beta languages) |
| `GET /api/settings` | `{shop, owner, language, voice, wake: {prefix, name, sounds, phrase}, wake_prefixes, owner_has_photo, owner_photos, languages, voices: [{id, name, gender, style}], wake_phrase, sleep_after_secs}` |
| `GET /api/voices/preview?voice={id}&language={code}` | `audio/wav` sample of that voice (Google TTS, cached). `id` is Google's voice name (e.g. `Kore`), not the display name |
| `GET /api/owner/photo` | `image/jpeg` thumbnail of the shopkeeper's saved photo, 404 if none |
| `GET /api/dues` | `{shop, total_outstanding, customers_owing, overdue_count, overdue_amount, pending_approvals, aging: {"0-6":n,"7-14":n,"15-29":n,"30+":n}, customers: [Customer]}` |
| `GET /api/customers/{id}/ledger` | `{customer, entries: [{kind: "udhaar"\|"payment", amount, note, date}]}` newest first |
| `GET /api/pending` | `{pending: [{id, kind: "reminder"\|"supplier_order", target_name, language, message}], outbox: [{to, language, message, status, date}]}` |
| `GET /api/customers/{id}/photo` | `image/jpeg` thumbnail (160 px wide), 404 if none |

`Customer` (in `/api/dues`): `{id, name, language, phone, balance, credit_limit, over_limit, days, status, last_payment, last_reminder, last_outcome}`
where `status` is `clear | ok | overdue | critical` and `days` is days since last payment (null if nothing owed).

### Write (need `X-Requested-With: dashboard`)

| Method + path | Body | Effect |
|---|---|---|
| `POST /api/pending/{id}` | `{"approve": true\|false}` | Approve (queues the message in the outbox) or reject a draft |
| `POST /api/face/scan` | raw JPEG bytes, `Content-Type: image/jpeg` | Manual face lookup. Returns `{status: "known", confidence, card: Card}` \| `{status: "new"}` \| `{status: "error", message}` |
| `POST /api/wake/check` | `{prefix, name, sounds}` | Check a wake phrase without saving: `{phrase, known_words, unknown_words, hits, tested, strength: "good"\|"fair"\|"poor"\|null, message}`. 422 `{detail}` explains an unusable name |
| `POST /api/wake/test?prefix=&name=&sounds=` | raw 16 kHz mono 16-bit PCM, 0.5 to 10 s, `application/octet-stream` | Microphone test: `{heard, words}` |
| `PUT /api/settings` | any of `{shop, owner, language, voice, wake_prefix, wake_name, wake_sounds}` | Change shop name, owner name, primary language (`languages[].code`), voice (`voices[].id`) or wake phrase (greeting from `wake_prefixes`; an unusable name returns 400 `{error}`). Language and voice apply from the next Start counter. Returns the new settings |
| `POST /api/owner/face?replace=true` | raw JPEG | Save the shopkeeper's own face so the camera never treats them as a customer. Up to 5 photos; `replace=true` swaps the old ones. Returns `{owner_has_photo, photos_saved}` |
| `DELETE /api/owner/face` | none | Remove the shopkeeper's saved face and photo |
| `POST /api/wake` | none | Wake the assistant now (409 if the counter is not running) |
| `DELETE /api/customers/{id}/face` | none | Delete a customer's face data and photo (ledger stays) |
| `POST /api/snapshot/{id}` | raw JPEG | Answer a `capture_request` event (section 6). Internal to the counter page |
| `POST /api/snapshot/{id}/fail` | none | Tell the server the camera is unavailable |

`Card` (customer at the counter): `{customer_id, name, phone, balance, credit_limit, over_limit, days_since_last_payment, has_photo, recent_entries: [{kind, amount, note, date}]}`

---

## 5. Voice call: WebRTC

The voice call is a plain WebRTC connection to the server (Pipecat "SmallWebRTC"). The current client code is
in `index.html` (`startCall()`); copy that flow if you rebuild it.

1. `getUserMedia({audio: ...})`, create `RTCPeerConnection({iceServers: []})`, add the mic track, and add a
   receive-only video transceiver (`pc.addTransceiver("video", {direction: "recvonly"})`).
2. `createOffer`, wait for ICE gathering to finish (or 2.5 s), then
   `POST /api/offer` with
   `{"sdp": "...", "type": "offer", "request_data": {"mode": "live"|"economy", "standby": true}}`.
3. Response `{sdp, type, pc_id}`: `setRemoteDescription` with it. Remember `pc_id`.
4. `pc.ontrack`: attach the audio track to an `<audio autoplay>` element. That is the assistant's voice.
5. To end: `pc.close()` and stop the mic tracks. The server notices the disconnect.

`standby: true` is what gives the "Hey Pant" behaviour. Without it the assistant greets immediately and listens
continuously (the old push-to-talk style). `PATCH /api/offer` (ICE candidates) exists but is not needed on localhost.

**The camera is never sent over WebRTC.** The browser shows it locally and uploads single JPEG frames on request
(next section). This keeps photos sharp and avoids streaming video.

---

## 6. Live events: Server-Sent Events

`GET /api/events` is an `EventSource` stream. Each message is `data: {json}`. Ignore events whose `session` is set
and differs from your `pc_id` (they belong to an older call). All event shapes:

| `type` | Fields | Meaning / what the UI should do |
|---|---|---|
| `capture_request` | `id` | **The assistant wants to look at someone.** Grab a frame from the camera as JPEG (about 1280 px wide, quality ~0.88) and `POST /api/snapshot/{id}` within 8 s, or `POST /api/snapshot/{id}/fail` if there is no camera. The current UI also plays a scanning animation and a flash. |
| `transcript` | `role: "user"\|"assistant"`, `text` | A finished spoken turn. Append to the conversation. |
| `tool` | `name`, `ok` | The assistant ran a tool (e.g. `see_customer_face`, `record_udhaar`). Show a small activity chip. Label map is in `index.html` (`TOOL_LABEL`). |
| `face_result` | `status`, plus below | Update the customer card. See next table. |
| `wake` | `state: "awake"\|"asleep"`, `session` | Assistant woke or went back to sleep. Update the status pill, play a chime on `awake`. |
| `call` | `state: "connected"\|"ended"\|"error"`, `session`, `mode` | Call lifecycle. On `ended`/`error` clean up and reconnect if the owner still wants the counter on. |
| `reply_language` | `code` (e.g. `ta-IN`) | Language of the assistant's latest reply (it switches by itself). Optional "Replying in Tamil" badge |
| `owner_saved` | none | The shopkeeper's face was saved by voice ("ye meri photo hai"). Refresh the owner photo |
| `data_changed` | none | Ledger, drafts or stock changed: refresh `/api/dues` (and `/api/pending` on the Dues page). |

`face_result.status` values:

| `status` | Extra fields | Show |
|---|---|---|
| `known` | `card: Card` | Customer card with name, phone, dues, recent entries |
| `new` | none | "New face, not saved yet. Tell Pant the name and mobile number" |
| `confirm` | `details: {name, phone, amount}` | "Confirm before saving": the assistant is reading these back and waiting for the owner's yes |
| `saved` | `card: Card` | Card plus a "face saved" confirmation |
| `owner` | `owner` (name) | "That's you": the shopkeeper's own face, not a customer. Do not show dues |
| `error` | `message` | Friendly error ("No face found", "too far away", camera blocked) |

The stream sends a keep-alive comment every 15 s; `EventSource` reconnects by itself.

---

## 7. Design notes for the new UI

- **The owner is a shopkeeper, often in a hurry, often on a phone or a cheap tablet at the counter.** Large
  type, big amounts, big buttons, very little text. Hindi/Marathi names and Devanagari text must render well.
- Amounts in rupees with Indian digit grouping (`₹1,50,000`; the code uses `toLocaleString("en-IN")`).
- Status colours already mean something: **red** = owed / overdue, **green** = clear / paid, **amber** = overdue
  7+ days, **blue** = brand / on time.
- The counter must make three states unmistakable: **Standby** (asleep, camera live), **Listening** (awake),
  **Counter off**. Also show clearly when the camera is blocked.
- The "Confirm before saving" state is a **consent moment**. Keep it prominent. A hard on-screen
  "Customer agrees, save" button would be a good addition, but it needs a new backend endpoint (ask).
- Never show other customers' details on the counter screen unless they are the person in front of the camera.
- Accessibility: status changes use `aria-live`; keep visible focus rings; do not rely on colour alone.
- Keep it working with no build step if possible (the app serves static files from `dashboard/static/`).

---

## 8. Privacy and data you must respect in the UI

- Faces are **opt-in**. Only a 128-number face fingerprint and a 160 px thumbnail are stored, never the full photo,
  and only after consent. Matching runs on the server machine, not in Google's cloud.
- Keep the **"Forget this face"** control reachable from the customer card.
- Biometric data is personal data under India's DPDP Act. The UI should make it obvious when the camera is on
  and when a face is being saved. Do not add video recording or uploading of full frames anywhere.
- While asleep, the microphone audio is checked for "Hey Pant" on the server machine itself (offline). Nothing is
  sent to Google until the assistant wakes. Say so in your onboarding copy.
- There is **no authentication**. The server listens on `127.0.0.1` only. Do not expose it publicly without
  adding login first.

---

## 9. Project map (backend, for reference)

```
bot.py                    Voice pipelines (Premium and Economy), session handling, event publishing
dashboard/app.py          FastAPI app: page routes, dues/pending endpoints
dashboard/live.py         Voice-call, events, snapshot, face-scan, wake endpoints
dashboard/static/         index.html (Counter), dues.html (Dues)   <- frontend lives here
app/tools.py              The 17 voice tools (ledger, stock, drafts, camera, end_conversation)
app/db.py                 PostgreSQL queries
app/camera.py             Event bus + camera snapshot bridge
app/faces.py              Local face detection/matching (OpenCV YuNet + SFace, models in models/)
app/wake.py               "Hey Pant" wake-word gate
app/prompts.py            The assistant's instructions
app/config.py             Settings from .env
db/schema.sql, seed.sql   Tables and demo data
tests/                    run_tests.py, test_pipeline_tools.py, test_faces.py, test_wake.py, check_google_services.py
```

Run the tests with `.venv/bin/python tests/<name>.py` (they use throwaway databases and do not touch real data;
`check_google_services.py` calls real Google services).

---

## 10. Known limits (so you do not chase them as UI bugs)

- Not implemented: sending WhatsApp messages (approved drafts only sit in the `outbox` table), user login,
  multiple shops in the UI, stock screen (stock exists in the database and via voice only).
- Languages: the select also contains `<lang>-roman` codes (Hinglish, Tanglish, ...: replies in English letters; same
  voice). `reply_language.code` is always the plain language code.
- Languages: primary language is chosen in Settings; the assistant then follows whichever of these Indian languages the
  shopkeeper speaks: Hindi, English (India), Marathi, Tamil, Telugu, Bengali, Gujarati, Kannada, Malayalam, Punjabi (beta),
  Urdu (beta). Google offers no voices for Odia, Assamese or Nepali, so they are not listed. Premium (Gemini Live) is weak
  on Punjabi and answers Urdu in Hindi. Economy transcripts of Tamil and some others arrive in English letters; Gemini still
  understands them.
- Wake word accuracy depends on voice, accent and noise; "Wake now" is the fallback.
- Premium-mode transcripts can show a tool chip slightly before or after the matching spoken line (display order only).
- The assistant sometimes mishears Hindi words in Economy mode, but tool calls still usually work.
- Gemini occasionally takes several seconds to answer.
- Chrome-based browsers are what was tested. Safari and Firefox have not been checked for the camera and WebRTC flow.

## 11. Questions to ask the backend owner before you start

- Do you want an on-screen consent button, an owner login, a stock page or a WhatsApp send screen? Each needs a
  small new endpoint.
- Which languages should the UI text itself support (English only now)?
- Is the target device a phone, a tablet at the counter, or a PC?


## Accounts and multiple shops (added after the redesign)

- `POST /api/auth/register {owner, shop, phone, password}` creates a NEW shop and logs in. Errors (400, `{"error"}`): short
  password, bad mobile number, `This mobile number is already registered. Please log in.`
- `POST /api/auth/login {phone, password}`; `POST /api/auth/logout`; `GET /api/auth/me`. All POSTs need `X-Requested-With: dashboard`.
- `/login` and `/register` are always reachable by a logged-out visitor (login links to register and back); a logged-in
  visitor is redirected to `/`.
- Everything else (`/api/*`, `/dues`, `/settings`, `/api/events`, `/api/offer`) belongs to the logged-in shop only. The event
  stream and camera requests are per shop, so two shops can use the counter at the same time.

## WhatsApp (click-to-chat)

- `GET /api/pending` outbox items now carry `id`, `status` (`queued` | `sent`), `has_number`, `whatsapp_url`. Open the URL
  (`window.open`) and then `POST /api/outbox/{id}/sent`.
- `GET /api/summary` -> `{text, whatsapp_url, has_number}`: today's summary addressed to the owner's own number.
- `POST /api/customers/{id}/reminder` -> `{id, to, message, has_number, whatsapp_url}`: queues a reminder in the customer's
  language (400 if they owe nothing). Open the URL, then mark it sent. Call `window.open("about:blank")` first inside the
  click handler and set its location afterwards, otherwise popup blockers stop it.

## Shops without a camera

- `GET /api/config` and `GET/PUT /api/settings` carry `has_camera` (boolean, default true). `PUT {"has_camera": false}` to change it.
- When false: do not call `getUserMedia({video})`, hide the camera, "Who is this?", the face card hints and the owner photo
  section. `POST /api/face/scan` and `POST /api/owner/face` answer 409. The agent then asks for name + phone by voice and
  `record_udhaar` can set the customer's phone.

## Dealers and phone orders

- Pages: `/orders` (history + live call), Settings -> Dealers section, Counter dealer-call card. Nav has an Orders item.
- `GET/POST /api/dealers`, `PUT/DELETE /api/dealers/{id}`: `{name, phone, language, supplies}` (`language` is a base code like `hi-IN`).
- `GET /api/orders` -> `{orders: [{id, dealer, items:[{item,quantity,unit}], status, summary, result, created_at, ended_at}], calling:{ready, missing}}`.
  status: `awaiting_otp | calling | ordered | not_ordered | no_answer | failed | cancelled`.
- SSE `{"type":"dealer_call","state": awaiting_otp | otp_ok | calling | ringing | connected | transcript | ended | cancelled, order, ...}`;
  `transcript` events carry `{role: "dealer"|"assistant", text}`. `GET /api/settings` has `calling:{ready, missing}`.
