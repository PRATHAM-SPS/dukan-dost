# Stitch prompts for DukaanDost

How to use: open Google Stitch, pick **Mobile** (then regenerate each as **Desktop**). First paste the design system, then each screen prompt. `DESIGN.md` in this folder can also be uploaded as the design system file.

## 0. Design system (paste first)
```
App: DukaanDost, a voice-first AI back office for Indian kirana (corner shop) owners. Style: light, minimal, elegant,
warm and friendly. Phone first.
Background warm paper #FBFAF7, cards white #FFFFFF, borders #ECE9E1, text #1A1D1B (secondary #5B615D).
Primary colour deep tea green #0B5D4F (hover #0F7461, tint #E3F1ED). One sparing accent marigold #E9A23B.
Error #C0392B, success #1E8A4C.
Fonts: Plus Jakarta Sans for headings (700/800), Inter for body, Hind for Devanagari. Inputs 16px.
Shapes: inputs and buttons 14px radius, cards 20 to 28px radius, pills fully round. Very soft shadows. Generous whitespace.
Inputs 52px tall with leading icon and 1.5px border; primary buttons 54px tall, filled tea green, white text.
Logo: a rounded 36px tea-green square with the Devanagari letter "दु" in white, next to the wordmark "DukaanDost".
Do not use dark mode, gradients on buttons, or heavy borders.
```

## 1. Login
```
Login screen for a shop owner. Logo at top. Heading "Welcome back", subtext "Log in to open your shop counter."
Fields: Mobile number (with +91 prefix, numeric), Password (lock icon, show/hide eye, "Forgot?" link on the label row).
Checkbox "Keep me logged in on this device". Full-width primary button "Log in".
Bottom: "New to DukaanDost? Register your shop" with the link in tea green.
Desktop version: split screen. Left half is a soft tea-tint (#F1F8F6) brand panel with the headline "Your shop's ledger, now in your voice."
and a small floating customer card (Ramesh, ₹1,250 udhaar balance) with a tiny voice waveform card overlapping it. Right half is the form.
```

## 2. Register as shop owner
```
Register screen titled "Register your shop", subtext "Create your shop owner account."
Top: optional profile picture uploader in a dashed rounded box: 84px circular placeholder avatar, text "Add your photo",
helper "It helps the counter camera tell you apart from customers.", buttons "Upload", "Take photo" (and "Remove" once a photo exists).
Then fields: Owner name (user icon, placeholder "e.g. Meena Patil"), Shop name (shop icon, "e.g. Meena Kirana Store"),
Mobile number (+91 prefix, helper "This is your login ID."), Create password (show/hide).
Checkbox "I agree to the Terms and Privacy Policy". Full-width primary button "Create my shop".
Footer "Already registered? Log in".
Desktop version: split screen, left tea-tint panel with headline "Set up your shop in under a minute." and three benefits with icons:
"Speak in your language", "You approve everything", "Private by design". Show inline error states in red under invalid fields.
```

## 3a. Settings (redesign)
```
Settings screen, redesigned to be simple and friendly. Sticky header with logo and a pill nav (Counter, Dues, Settings active).
Phone: a horizontally scrolling row of section pills under the header (Shop & profile, Language, Wake phrase, Voice, Privacy, About), active pill filled tea green.
Desktop: sticky left vertical section nav, content column max 820px.
Content: a hero card (avatar, shop name "Meena Kirana Store", "Meena Patil · Hindi"). Then white rounded panels, each with a tea-tint icon tile, title and one-line description:
1. Shop & profile: Shop name, Your name, Mobile number (disabled, helper "Your login ID").
2. Language: a select for primary language (Hindi, Hinglish, Marathi, English, Tamil, Telugu, Bengali, Gujarati, Kannada, Malayalam, Punjabi beta, Urdu beta) and an info callout.
3. Wake phrase: a dark ink card showing "Hey Pant" with the name in marigold and a small waveform; Greeting select, Name input, "Also sounds like" input; buttons "Check phrase" and "Test with my mic"; a result strip with a 4-segment strength meter.
4. Pant's voice: segmented control All / Female / Male; a grid of voice cards (round play button, name, "Female · Calm and clear", radio); selected card has a tea border.
5. Privacy & your face: circular photo, "No photo saved", buttons Use camera / Upload / Remove, and three check-mark privacy facts.
6. About: key-value rows and a "Log out" outlined red button.
A floating dark save bar at the bottom reading "You have unsaved changes" with Discard and Save changes (marigold) appears when edited.
```

## 3b. Counter (main screen)
```
Main "Counter" screen for a shopkeeper, with the shared app header (logo, pill nav Counter / Dues / Settings, small shop chip "Meena Kirana Store").
On phone use a bottom tab bar (Counter, Dues, Settings) instead of the pill nav.
Left column: a "Shop camera" card with a live camera view (dark, 4:3, corner scan guides, small tag "Counter camera · Live" with a red dot) and a status pill
above it that shows one of three unmistakable states: "Counter is off" (grey), "Standby · say Hey Pant" (marigold, moon icon), "Listening…" (green, pulsing dot).
Below the camera: big primary button "Start counter" (becomes "Stop counter"), secondary "Wake now" and "Who is this?", a segmented control Premium / Economy
with tiny captions, and a one-line hint: Say "Hey Pant", then "ye dekho, isper kitna udhaar hai".
Under it a small summary row of three numbers: Total owed ₹5,770, Overdue ₹5,470, Waiting for approval 2, linking to Dues.
Right column: a "Customer" card. Show these states as separate frames:
 1 Idle: "No one at the counter".
 2 Known customer: round photo, "Ramesh", phone, huge balance "₹1,250", status chip "Overdue · 9 days", credit-limit bar, last 3 ledger entries, a quiet text button "Forget this face".
 3 New face: marigold callout "New face, not saved yet. Tell Pant the name and mobile number."
 4 Confirm before saving (consent moment, most prominent): details Name, Phone, Amount ₹500, the question "Did the customer agree to save their photo?", primary "Customer agrees, save" and "Cancel".
 5 Saved: known card with a green "Face saved" banner.
 6 Owner: "That's you, Meena. Not a customer, no dues shown."
 7 Error: red callout "No face found. Move closer and look at the camera." with "Try again".
Below it a "Conversation" card: chat bubbles (You / DukaanDost), small check chips such as "✓ recorded udhaar", and a pill "Replying in हिन्दी".
Devanagari text must render well. Never show other customers' details here.
```

## 3c. Dues
```
"Dues" screen with the shared app header. Title "Dues", small text "Updated just now", and a Refresh button.
Three stat tiles: "Total owed ₹5,770 · 4 customers", "Overdue 7+ days ₹5,470 · 3 customers" (amber), "Waiting for your approval 2" (tea).
An "Owed, by how long" strip: one horizontal segmented bar split into 0-6 days, 7-14, 15-29, 30+ days, colours moving from soft green to amber to red,
with the rupee amount and label under each segment.
A "Waiting for your approval" section with 2 cards: a Reminder to Ramesh (Marathi message in a soft grey quote box) and a Supplier order to Gupta Traders (Hindi).
Each card has a type chip, "to <name> · <language>", and buttons "Reject" (ghost) and "Approve and send" (primary).
A "Customers" section: search field, filter chips Owing / Overdue / Over limit / All, then a list of rows (not a dense table, so it works on phone):
round initial avatar, name and phone, amount on the right in large type, status chip (Clear green, On time tea, Overdue amber, Critical red) and "9 days".
Rows: Ramesh ₹1,250 overdue; Sharma ji ₹3,400 critical and over limit; Pooja ₹820 overdue; Anita ₹300 on time; Suresh clear.
Tapping a row opens a bottom sheet (centered dialog on desktop) with the customer's ledger: udhaar entries in red with a minus feel, payments in green, date and note, and the balance at the top.
A "Recently sent" list at the bottom with WhatsApp, "Queued" chips.
```

## 3d. Error and fallback screens (generate each as its own frame)
```
Create these error, empty and fallback states in the same Chai style: friendly, calm, never blaming the user, one clear primary action each.
Full pages (centered, generous space, soft icon tile or a big "404" where the 0 is a marigold ₹ coin):
 1 404 "We can't find that page" with buttons "Back to Counter" and "Go to Dues".
 2 Server error "Something went wrong on our side. Your ledger is safe, nothing was lost." with "Try again" and a small grey reference "Ref DD-4F2A".
 3 Offline / can't reach the shop server: wifi-off icon, "Can't reach your shop", "Check that DukaanDost is running and you're online", "Retry".
 4 Session expired: lock icon, "You've been logged out", button "Log in again".
 5 Camera blocked and Microphone blocked: crossed-out icon, 3 numbered steps (tap the lock icon in the address bar, set Camera to Allow, reload), buttons "Reload" and "Use without camera".
 6 Browser not supported: "Please open DukaanDost in Chrome".
Empty and loading states:
 7 Dues all clear: green check, "No udhaar pending. Every customer is paid up."
 8 No approvals waiting, 9 No customers match your search (with "Clear search"), 10 No customers yet (first run, hint "Say: Ramesh ko 500 udhaar"), 11 No conversation yet.
 12 Loading skeletons (shimmer) for the Dues tiles and customer rows, and for the Counter customer card.
Counter and voice errors (inline banners and cards):
 13 Call dropped: amber banner "Connection lost. Reconnecting… attempt 2 of 5" with a progress dot, then a red state "Counter stopped" with "Start again".
 14 Face errors: "No face found", "Too far away, step closer", "Camera is busy in another tab".
 15 Wake not heard: "Didn't hear Hey Pant. Try again or tap Wake now."
Forms and dialogs:
 16 Login error banner "Mobile number or password is incorrect", and field-level errors in red under inputs.
 17 Confirm dialogs: "Remove your photo?" and "Forget this face?" with explanation, a danger button and Cancel.
 18 Unsaved changes prompt on leaving Settings (Stay / Leave without saving).
 19 Toasts: success (green check), error (red), info, and a "Couldn't save. Retry" toast.
```

## 4. Refinement prompts (optional, after generation)
- "Make the tap targets larger and the spacing more generous on mobile."
- "Show the Register screen's error state for an invalid phone number and an empty shop name."
- "Show the Settings voice card in the playing state with a stop icon."
- "Generate the same three screens in Hindi (Devanagari) to check type rendering."
