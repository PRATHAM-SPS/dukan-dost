import { Link } from 'react-router-dom'

/** Product overview page shown at "/" to visitors. */
export default function Landing() {
  return (
    <div className="bg-background text-ink-900">
{/* ================= top bar ================= */}
<header className="sticky top-0 z-50 bg-background/90 backdrop-blur border-b border-hairline">
  <div className="max-w-6xl mx-auto flex items-center gap-4 px-margin md:px-margin-desktop py-3">
    <Link to="/" aria-label="DukaanDost home" className="flex items-center gap-2.5 no-underline">
      <span className="w-9 h-9 rounded-xl bg-primary-container text-on-primary flex items-center justify-center font-devanagari font-bold text-[18px] leading-none">दु</span>
      <span className="font-title-sm text-title-sm font-extrabold tracking-tight">DukaanDost</span>
    </Link>
    <nav className="hidden lg:flex items-center gap-1 ml-6 font-label-md text-label-md text-ink-600" aria-label="Sections">
      <a href="#how" className="px-3 py-2 rounded-full hover:bg-sunken hover:text-ink-900">How it works</a>
      <a href="#features" className="px-3 py-2 rounded-full hover:bg-sunken hover:text-ink-900">Features</a>
      <a href="#languages" className="px-3 py-2 rounded-full hover:bg-sunken hover:text-ink-900">Languages</a>
      <a href="#privacy" className="px-3 py-2 rounded-full hover:bg-sunken hover:text-ink-900">Privacy</a>
      <a href="#faq" className="px-3 py-2 rounded-full hover:bg-sunken hover:text-ink-900">FAQ</a>
    </nav>
    <div className="flex-1"></div>
    <Link to="/login" className="h-11 px-4 md:px-5 rounded-[14px] border border-strong-border bg-surface font-label-lg text-label-lg inline-flex items-center hover:bg-sunken">Log in</Link>
    <Link to="/register" className="h-11 px-4 md:px-5 rounded-[14px] bg-primary-container text-on-primary font-label-lg text-label-lg inline-flex items-center hover:bg-primary">Register<span className="hidden sm:inline">&nbsp;your shop</span></Link>
  </div>
</header>

<main>
{/* ================= hero ================= */}
<section className="max-w-6xl mx-auto px-margin md:px-margin-desktop pt-12 md:pt-20 pb-14 md:pb-24 grid lg:grid-cols-[1.05fr_1fr] gap-12 items-center">
  <div>
    <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-tea-100 text-primary font-label-sm text-label-sm"><span className="material-symbols-outlined text-[16px]">mic</span>Voice-first back office for kirana shops</span>
    <h1 className="mt-5 font-display-lg text-[38px] leading-[1.08] md:text-[56px] md:leading-[1.04] tracking-tight font-extrabold">Just say it.<br /><span className="text-primary-container">Your ledger writes itself.</span></h1>
    <p className="mt-5 font-body-lg text-[17px] md:text-[19px] leading-relaxed text-ink-600 max-w-xl">DukaanDost is an AI assistant for your shop counter. Talk to it in Hindi, Marathi, English or your own language. It records udhaar, tracks stock, recognises regular customers and drafts reminders. <strong className="text-ink-900 font-semibold">Nothing is sent until you say yes.</strong></p>
    <div className="mt-8 flex flex-col sm:flex-row gap-3">
      <Link to="/register" className="h-[54px] px-7 rounded-[14px] bg-primary-container text-on-primary font-label-lg text-label-lg inline-flex items-center justify-center gap-2 hover:bg-primary ambient-card">Register your shop<span className="material-symbols-outlined text-[20px]">arrow_forward</span></Link>
      <Link to="/login" className="h-[54px] px-7 rounded-[14px] bg-surface border border-strong-border font-label-lg text-label-lg inline-flex items-center justify-center hover:bg-sunken">I already have an account</Link>
    </div>
    <ul className="mt-8 flex flex-wrap gap-x-6 gap-y-2 font-label-md text-label-md text-ink-600">
      <li className="flex items-center gap-1.5"><span className="material-symbols-outlined text-success text-[18px] fill">check_circle</span>Works on a phone, tablet or PC</li>
      <li className="flex items-center gap-1.5"><span className="material-symbols-outlined text-success text-[18px] fill">check_circle</span>11 Indian languages + Hinglish</li>
      <li className="flex items-center gap-1.5"><span className="material-symbols-outlined text-success text-[18px] fill">check_circle</span>You approve every message</li>
    </ul>
  </div>

  {/* product mock: the Counter screen */}
  <div className="relative mx-auto w-full max-w-[440px]" aria-hidden="true">
    <div className="absolute -inset-6 rounded-[40px] bg-tea-50"></div>
    <div className="relative bg-surface border border-hairline rounded-[28px] float-shadow p-4 space-y-3">
      <div className="flex items-center justify-between">
        <span className="inline-flex items-center gap-2 bg-success-bg text-success px-3 py-1 rounded-full font-label-sm text-label-sm"><span className="relative flex h-2.5 w-2.5"><span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-success opacity-75"></span><span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-success"></span></span>Listening…</span>
        <span className="font-label-sm text-label-sm text-ink-400">Counter</span>
      </div>
      <div className="bg-sunken rounded-[20px] p-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3"><span className="w-11 h-11 rounded-full bg-gold-100 text-warning flex items-center justify-center font-title-sm">R</span><div><p className="font-title-sm text-title-sm">Ramesh</p><p className="font-label-sm text-label-sm text-ink-600">+91 98230 11420</p></div></div>
          <span className="inline-flex items-center gap-1 bg-warning-bg text-warning px-2.5 py-1 rounded-full font-label-sm text-label-sm"><span className="material-symbols-outlined text-[14px]">schedule</span>Overdue · 9 days</span>
        </div>
        <div className="mt-4 flex items-end justify-between"><span className="font-label-md text-label-md text-ink-600">Udhaar balance</span><span className="font-display-lg text-[34px] leading-none tracking-tight">₹1,250</span></div>
        <div className="mt-3 h-2 rounded-full bg-surface overflow-hidden"><div className="h-full w-[62%] rounded-full bg-secondary-container"></div></div>
        <p className="mt-1.5 text-right font-label-sm text-label-sm text-ink-600">₹1,250 of ₹2,000 limit</p>
      </div>
      <div className="space-y-2">
        <div className="ml-10 bg-tea-100 rounded-[16px] rounded-br-md px-3.5 py-2.5 font-body-md text-body-md">“Ramesh ke khate mein 320 rupaye likh do, atta aur tel.”</div>
        <div className="mr-10 bg-sunken rounded-[16px] rounded-bl-md px-3.5 py-2.5 font-body-md text-body-md font-devanagari">रमेश जी के खाते में ₹320 जोड़ दिए हैं। अब कुल उधार ₹1,250 है।
          <span className="mt-1.5 flex items-center gap-1 text-success font-label-sm text-label-sm"><span className="material-symbols-outlined text-[14px]">check</span>recorded udhaar</span></div>
      </div>
    </div>
  </div>
</section>

{/* ================= problem strip ================= */}
<section className="bg-surface border-y border-hairline">
  <div className="max-w-6xl mx-auto px-margin md:px-margin-desktop py-12 md:py-16 grid md:grid-cols-3 gap-8">
    <div><p className="font-label-md text-label-md text-error uppercase tracking-wide">Today</p><h2 className="mt-2 font-headline-md text-headline-md">Paper khata, missed reminders, guesswork on stock.</h2></div>
    <p className="md:col-span-2 font-body-lg text-body-lg text-ink-600 leading-relaxed">A busy counter leaves no free hands for a notebook or a phone. Udhaar gets forgotten, customers are never reminded politely and you only notice the atta ran out when someone asks for it. DukaanDost is built for exactly that moment: your hands are full, so you just talk.</p>
  </div>
</section>

{/* ================= how it works ================= */}
<section id="how" className="max-w-6xl mx-auto px-margin md:px-margin-desktop py-16 md:py-24">
  <div className="max-w-2xl"><p className="font-label-md text-label-md text-tea-600 uppercase tracking-wide">How it works</p>
    <h2 className="mt-2 font-display-lg text-[30px] md:text-[40px] leading-tight tracking-tight">Three steps. No typing.</h2>
    <p className="mt-3 font-body-lg text-body-lg text-ink-600">Press <strong className="text-ink-900">Start counter</strong> once in the morning. The rest happens by voice.</p></div>
  <div className="mt-10 grid md:grid-cols-3 gap-5">
    <article className="bg-surface border border-hairline rounded-[28px] p-space-lg ambient-card"><span className="w-12 h-12 rounded-2xl bg-tea-100 text-primary flex items-center justify-center font-title-sm text-title-sm">1</span>
      <h3 className="mt-5 font-title-sm text-title-sm">Say “Hey Pant”</h3><p className="mt-2 font-body-md text-body-md text-ink-600">The counter camera stays on like a CCTV view and the assistant sleeps. Say the wake phrase (you can rename it) and it answers “Ji, boliye”. While it sleeps, your voice is checked only on your own machine.</p></article>
    <article className="bg-surface border border-hairline rounded-[28px] p-space-lg ambient-card"><span className="w-12 h-12 rounded-2xl bg-tea-100 text-primary flex items-center justify-center font-title-sm text-title-sm">2</span>
      <h3 className="mt-5 font-title-sm text-title-sm">Tell it what happened</h3><p className="mt-2 font-body-md text-body-md text-ink-600">“Sharma ji ne 100 rupaye diye.” “Atta kitna bacha hai?” “Ye dekho, isper kitna udhaar hai.” Mix languages freely. It understands the way you really talk.</p></article>
    <article className="bg-surface border border-hairline rounded-[28px] p-space-lg ambient-card"><span className="w-12 h-12 rounded-2xl bg-tea-100 text-primary flex items-center justify-center font-title-sm text-title-sm">3</span>
      <h3 className="mt-5 font-title-sm text-title-sm">Approve, then it’s done</h3><p className="mt-2 font-body-md text-body-md text-ink-600">Reminders and supplier orders are only <em>drafted</em>, in the receiver’s language. You read them on the Dues page and tap Approve or Reject. Say “bas, dhanyavaad” and it goes back to sleep.</p></article>
  </div>
</section>

{/* ================= features ================= */}
<section id="features" className="bg-tea-50 border-y border-hairline">
  <div className="max-w-6xl mx-auto px-margin md:px-margin-desktop py-16 md:py-24">
    <div className="max-w-2xl"><p className="font-label-md text-label-md text-tea-600 uppercase tracking-wide">Features</p>
      <h2 className="mt-2 font-display-lg text-[30px] md:text-[40px] leading-tight tracking-tight">Everything a counter needs, nothing it doesn’t.</h2></div>
    <div className="mt-10 grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
      <article className="bg-surface border border-hairline rounded-[20px] p-space-lg ambient-card"><span className="w-11 h-11 rounded-xl bg-tea-100 text-primary flex items-center justify-center"><span className="material-symbols-outlined">menu_book</span></span>
        <h3 className="mt-4 font-title-sm text-title-sm">Voice ledger (udhaar &amp; payments)</h3><p className="mt-1.5 font-body-md text-body-md text-ink-600">Record credit given and payments received by speaking. Every figure you hear comes from the database, never from the model’s memory.</p></article>
      <article className="bg-surface border border-hairline rounded-[20px] p-space-lg ambient-card"><span className="w-11 h-11 rounded-xl bg-tea-100 text-primary flex items-center justify-center"><span className="material-symbols-outlined">face</span></span>
        <h3 className="mt-4 font-title-sm text-title-sm">Recognises regular customers</h3><p className="mt-2 font-body-md text-body-md text-ink-600">Say “ye dekho, isper kitna udhaar hai” and the camera finds the customer and shows their dues. Faces are saved only with the customer’s consent.</p></article>
      <article className="bg-surface border border-hairline rounded-[20px] p-space-lg ambient-card"><span className="w-11 h-11 rounded-xl bg-tea-100 text-primary flex items-center justify-center"><span className="material-symbols-outlined">forum</span></span>
        <h3 className="mt-4 font-title-sm text-title-sm">Polite reminders, in their language</h3><p className="mt-1.5 font-body-md text-body-md text-ink-600">Drafts a reminder in the customer’s own language (Marathi for Ramesh, Hindi for Sharma ji). Credit advice comes from each person’s repayment history.</p></article>
      <article className="bg-surface border border-hairline rounded-[20px] p-space-lg ambient-card"><span className="w-11 h-11 rounded-xl bg-tea-100 text-primary flex items-center justify-center"><span className="material-symbols-outlined">inventory_2</span></span>
        <h3 className="mt-4 font-title-sm text-title-sm">Stock by voice</h3><p className="mt-1.5 font-body-md text-body-md text-ink-600">“20 kilo atta aaya.” “Atta kitna bacha hai?” It keeps quantities and tells you what is running low, then drafts the order for your supplier.</p></article>
      <article className="bg-surface border border-hairline rounded-[20px] p-space-lg ambient-card"><span className="w-11 h-11 rounded-xl bg-tea-100 text-primary flex items-center justify-center"><span className="material-symbols-outlined">receipt_long</span></span>
        <h3 className="mt-4 font-title-sm text-title-sm">Dues dashboard</h3><p className="mt-1.5 font-body-md text-body-md text-ink-600">Total owed, what is overdue, how old each rupee is, every customer’s ledger and everything waiting for your approval, on one calm screen.</p></article>
      <article className="bg-surface border border-hairline rounded-[20px] p-space-lg ambient-card"><span className="w-11 h-11 rounded-xl bg-tea-100 text-primary flex items-center justify-center"><span className="material-symbols-outlined">wb_twilight</span></span>
        <h3 className="mt-4 font-title-sm text-title-sm">Morning briefing</h3><p className="mt-1.5 font-body-md text-body-md text-ink-600">Ask for the briefing and hear who owes what, which promises are due and which items need restocking, before the first customer walks in.</p></article>
    </div>
  </div>
</section>

{/* ================= conversation example ================= */}
<section className="max-w-6xl mx-auto px-margin md:px-margin-desktop py-16 md:py-24 grid lg:grid-cols-2 gap-12 items-center">
  <div>
    <p className="font-label-md text-label-md text-tea-600 uppercase tracking-wide">See it in a sentence</p>
    <h2 className="mt-2 font-display-lg text-[30px] md:text-[40px] leading-tight tracking-tight">You talk like you always do.</h2>
    <p className="mt-4 font-body-lg text-body-lg text-ink-600 leading-relaxed">No menus, no forms, no commands to memorise. DukaanDost follows whichever Indian language you speak, even mid-sentence, and answers in the language you set as your primary. New customers are added after the assistant reads back the name, number and amount and you confirm.</p>
    <ul className="mt-6 space-y-3 font-body-md text-body-md text-ink-600">
      <li className="flex gap-3"><span className="material-symbols-outlined text-primary-container">graphic_eq</span><span>Premium mode: one speech-to-speech model for the most natural conversation.</span></li>
      <li className="flex gap-3"><span className="material-symbols-outlined text-primary-container">savings</span><span>Economy mode: speech-to-text, a text model and text-to-speech, to use less data.</span></li>
      <li className="flex gap-3"><span className="material-symbols-outlined text-primary-container">record_voice_over</span><span>Pick the assistant’s voice from 30 options and preview each one before you choose.</span></li>
    </ul>
  </div>
  <div className="bg-surface border border-hairline rounded-[28px] ambient-card p-5 space-y-3" aria-label="Example conversation">
    <div className="flex items-center justify-between"><h3 className="font-title-sm text-title-sm">Conversation</h3><span className="inline-flex items-center gap-1 bg-tea-50 text-primary px-2.5 py-1 rounded-full font-label-sm text-label-sm"><span className="material-symbols-outlined text-[14px]">translate</span>Replying in Hinglish</span></div>
    <div className="ml-12 bg-tea-100 rounded-[16px] rounded-br-md px-4 py-3 font-body-md text-body-md"><span className="block font-label-sm text-label-sm text-ink-600">You</span>Morning briefing.</div>
    <div className="mr-12 bg-sunken rounded-[16px] rounded-bl-md px-4 py-3 font-body-md text-body-md"><span className="block font-label-sm text-label-sm text-ink-600">DukaanDost</span>Good morning! Do customers par udhaar baaki hai. Ramesh ka payment ka wada aaj ka hai. Atta kam ho raha hai.</div>
    <div className="ml-12 bg-tea-100 rounded-[16px] rounded-br-md px-4 py-3 font-body-md text-body-md"><span className="block font-label-sm text-label-sm text-ink-600">You</span>Ramesh ko reminder bhejo.</div>
    <div className="mr-12 bg-sunken rounded-[16px] rounded-bl-md px-4 py-3 font-body-md text-body-md"><span className="block font-label-sm text-label-sm text-ink-600">DukaanDost</span>Maine Marathi mein reminder likha hai. Dues page par approve karne ke liye ready hai.
      <span className="mt-2 flex flex-wrap gap-1.5"><span className="inline-flex items-center gap-1 bg-success-bg text-success px-2 py-0.5 rounded-full font-label-sm text-label-sm"><span className="material-symbols-outlined text-[14px]">check</span>drafted a reminder</span><span className="inline-flex items-center gap-1 bg-gold-100 text-warning px-2 py-0.5 rounded-full font-label-sm text-label-sm"><span className="material-symbols-outlined text-[14px]">pending</span>waiting for your approval</span></span></div>
  </div>
</section>

{/* ================= languages ================= */}
<section id="languages" className="bg-surface border-y border-hairline">
  <div className="max-w-6xl mx-auto px-margin md:px-margin-desktop py-16 md:py-20 text-center">
    <p className="font-label-md text-label-md text-tea-600 uppercase tracking-wide">Languages</p>
    <h2 className="mt-2 font-display-lg text-[30px] md:text-[40px] leading-tight tracking-tight">Your language. Your accent.</h2>
    <p className="mt-3 mx-auto max-w-2xl font-body-lg text-body-lg text-ink-600">Choose a primary language in Settings and the assistant follows whichever of these you speak. Hinglish, Marathlish, Tanglish and similar options write replies in English letters.</p>
    <div className="mt-8 flex flex-wrap justify-center gap-2.5 font-devanagari">
      <span className="px-4 py-2 rounded-full bg-tea-50 border border-hairline font-label-lg text-label-lg">हिन्दी</span><span className="px-4 py-2 rounded-full bg-tea-50 border border-hairline font-label-lg text-label-lg">English</span>
      <span className="px-4 py-2 rounded-full bg-tea-50 border border-hairline font-label-lg text-label-lg">मराठी</span><span className="px-4 py-2 rounded-full bg-tea-50 border border-hairline font-label-lg text-label-lg">தமிழ்</span>
      <span className="px-4 py-2 rounded-full bg-tea-50 border border-hairline font-label-lg text-label-lg">తెలుగు</span><span className="px-4 py-2 rounded-full bg-tea-50 border border-hairline font-label-lg text-label-lg">বাংলা</span>
      <span className="px-4 py-2 rounded-full bg-tea-50 border border-hairline font-label-lg text-label-lg">ગુજરાતી</span><span className="px-4 py-2 rounded-full bg-tea-50 border border-hairline font-label-lg text-label-lg">ಕನ್ನಡ</span>
      <span className="px-4 py-2 rounded-full bg-tea-50 border border-hairline font-label-lg text-label-lg">മലയാളം</span>
      <span className="px-4 py-2 rounded-full bg-gold-100 border border-hairline font-label-lg text-label-lg">ਪੰਜਾਬੀ <span className="text-warning text-label-sm">beta</span></span>
      <span className="px-4 py-2 rounded-full bg-gold-100 border border-hairline font-label-lg text-label-lg">اردو <span className="text-warning text-label-sm">beta</span></span>
    </div>
  </div>
</section>

{/* ================= privacy ================= */}
<section id="privacy" className="max-w-6xl mx-auto px-margin md:px-margin-desktop py-16 md:py-24 grid lg:grid-cols-[1fr_1.1fr] gap-12 items-start">
  <div>
    <p className="font-label-md text-label-md text-tea-600 uppercase tracking-wide">Privacy &amp; consent</p>
    <h2 className="mt-2 font-display-lg text-[30px] md:text-[40px] leading-tight tracking-tight">Trust is part of the product.</h2>
    <p className="mt-4 font-body-lg text-body-lg text-ink-600 leading-relaxed">A face is personal data under India’s DPDP Act, so DukaanDost treats it that way. The camera is always visibly on or off, and saving a face is always a conscious, confirmed step.</p>
  </div>
  <div className="grid sm:grid-cols-2 gap-4">
    <div className="bg-surface border border-hairline rounded-[20px] p-space-md ambient-card"><span className="material-symbols-outlined text-primary-container">how_to_reg</span><h3 className="mt-2 font-label-lg text-label-lg">Faces are opt-in</h3><p className="mt-1 font-body-md text-body-md text-ink-600">A customer is saved only after the assistant reads back their details and you confirm that they agreed.</p></div>
    <div className="bg-surface border border-hairline rounded-[20px] p-space-md ambient-card"><span className="material-symbols-outlined text-primary-container">fingerprint</span><h3 className="mt-2 font-label-lg text-label-lg">No full photos kept</h3><p className="mt-1 font-body-md text-body-md text-ink-600">Only a numeric face fingerprint and a small thumbnail are stored. Matching runs on your shop’s own machine.</p></div>
    <div className="bg-surface border border-hairline rounded-[20px] p-space-md ambient-card"><span className="material-symbols-outlined text-primary-container">hearing_disabled</span><h3 className="mt-2 font-label-lg text-label-lg">Asleep means offline</h3><p className="mt-1 font-body-md text-body-md text-ink-600">Until it hears the wake phrase, nothing goes to Google. Speech services start only after it wakes.</p></div>
    <div className="bg-surface border border-hairline rounded-[20px] p-space-md ambient-card"><span className="material-symbols-outlined text-primary-container">delete</span><h3 className="mt-2 font-label-lg text-label-lg">Forget any face</h3><p className="mt-1 font-body-md text-body-md text-ink-600">Delete a customer’s face data with one tap. Their ledger stays so your accounts are never lost.</p></div>
  </div>
</section>

{/* ================= dues showcase ================= */}
<section className="bg-tea-50 border-y border-hairline">
  <div className="max-w-6xl mx-auto px-margin md:px-margin-desktop py-16 md:py-24 grid lg:grid-cols-2 gap-12 items-center">
    <div className="order-2 lg:order-1 bg-surface border border-hairline rounded-[28px] ambient-card p-5 space-y-4" aria-hidden="true">
      <div className="grid grid-cols-3 gap-2.5">
        <div className="bg-sunken rounded-2xl p-3"><p className="font-label-sm text-label-sm text-ink-600">Total owed</p><p className="font-title-sm text-title-sm mt-1">₹5,770</p></div>
        <div className="bg-warning-bg rounded-2xl p-3"><p className="font-label-sm text-label-sm text-warning">Overdue</p><p className="font-title-sm text-title-sm mt-1 text-warning">₹5,470</p></div>
        <div className="bg-tea-100 rounded-2xl p-3"><p className="font-label-sm text-label-sm text-primary">To approve</p><p className="font-title-sm text-title-sm mt-1 text-primary">2</p></div>
      </div>
      <div><div className="flex h-2.5 rounded-full overflow-hidden"><i className="block bg-success/70" style={{width:'6%'}}></i><i className="block bg-secondary-container" style={{width:'22%'}}></i><i className="block bg-tertiary-container" style={{width:'14%'}}></i><i className="block bg-error" style={{width:'58%'}}></i></div>
        <p className="mt-1.5 font-label-sm text-label-sm text-ink-600">Owed, by how long: 0–6 · 7–14 · 15–29 · 30+ days</p></div>
      <div className="border border-hairline rounded-2xl p-3.5"><span className="inline-flex bg-warning-bg text-warning px-2 py-0.5 rounded-full font-label-sm text-label-sm">Reminder</span><span className="ml-2 font-label-md text-label-md text-ink-600">to Ramesh · Marathi</span>
        <p className="mt-2 bg-sunken rounded-xl px-3 py-2 font-devanagari font-body-md text-body-md">नमस्कार रमेशजी, तुमच्या खात्यावर ₹१,२५० बाकी आहेत.</p>
        <div className="mt-3 grid grid-cols-2 gap-2"><span className="h-10 rounded-xl border border-strong-border flex items-center justify-center font-label-md text-label-md">Reject</span><span className="h-10 rounded-xl bg-primary-container text-on-primary flex items-center justify-center font-label-md text-label-md">Approve and send</span></div></div>
    </div>
    <div className="order-1 lg:order-2">
      <p className="font-label-md text-label-md text-tea-600 uppercase tracking-wide">You stay in control</p>
      <h2 className="mt-2 font-display-lg text-[30px] md:text-[40px] leading-tight tracking-tight">The assistant drafts. You decide.</h2>
      <p className="mt-4 font-body-lg text-body-lg text-ink-600 leading-relaxed">Anything that would reach another person waits on your Dues page first: payment reminders to customers and orders to suppliers. Read the message, in the language it will be received, and approve or reject it. Approved messages are queued in your outbox.</p>
      <p className="mt-3 font-label-md text-label-md text-ink-400">Automatic WhatsApp delivery is not switched on yet. Approved messages wait in the outbox.</p>
    </div>
  </div>
</section>

{/* ================= FAQ ================= */}
<section id="faq" className="max-w-3xl mx-auto px-margin md:px-margin-desktop py-16 md:py-24">
  <div className="text-center"><p className="font-label-md text-label-md text-tea-600 uppercase tracking-wide">FAQ</p>
    <h2 className="mt-2 font-display-lg text-[30px] md:text-[40px] leading-tight tracking-tight">Questions shopkeepers ask</h2></div>
  <div className="mt-10 space-y-3">
    <details className="group bg-surface border border-hairline rounded-[20px] ambient-card px-5 py-4"><summary className="flex items-center justify-between gap-4 font-title-sm text-title-sm">Do I need to type anything?<span className="material-symbols-outlined chev transition">expand_more</span></summary><p className="mt-3 font-body-md text-body-md text-ink-600">Day to day, no. You speak. You use the screen to read your dues, approve drafts and change settings.</p></details>
    <details className="group bg-surface border border-hairline rounded-[20px] ambient-card px-5 py-4"><summary className="flex items-center justify-between gap-4 font-title-sm text-title-sm">Will it message my customers on its own?<span className="material-symbols-outlined chev transition">expand_more</span></summary><p className="mt-3 font-body-md text-body-md text-ink-600">Never. It only writes drafts. You approve or reject each one on the Dues page.</p></details>
    <details className="group bg-surface border border-hairline rounded-[20px] ambient-card px-5 py-4"><summary className="flex items-center justify-between gap-4 font-title-sm text-title-sm">Is the camera recording me?<span className="material-symbols-outlined chev transition">expand_more</span></summary><p className="mt-3 font-body-md text-body-md text-ink-600">No video is recorded or uploaded. The camera shows your counter on screen, and a single frame is used only when you ask “ye dekho”. Full frames are not stored.</p></details>
    <details className="group bg-surface border border-hairline rounded-[20px] ambient-card px-5 py-4"><summary className="flex items-center justify-between gap-4 font-title-sm text-title-sm">What if the wake word is not picked up in a noisy shop?<span className="material-symbols-outlined chev transition">expand_more</span></summary><p className="mt-3 font-body-md text-body-md text-ink-600">Tap <strong>Wake now</strong> on the Counter screen. You can also rename the wake phrase and add sounds-like spellings to suit your accent, and test it with your microphone in Settings.</p></details>
    <details className="group bg-surface border border-hairline rounded-[20px] ambient-card px-5 py-4"><summary className="flex items-center justify-between gap-4 font-title-sm text-title-sm">What do I need to get started?<span className="material-symbols-outlined chev transition">expand_more</span></summary><p className="mt-3 font-body-md text-body-md text-ink-600">A device with a browser, a microphone and (optionally) a camera. Register with your name, shop name and mobile number, choose your language and voice, then press Start counter.</p></details>
  </div>
</section>

{/* ================= final CTA ================= */}
<section className="px-margin md:px-margin-desktop pb-16 md:pb-24">
  <div className="max-w-6xl mx-auto rounded-[28px] bg-primary-container text-on-primary px-6 py-12 md:py-16 text-center">
    <h2 className="font-display-lg text-[30px] md:text-[42px] leading-tight tracking-tight">Ready to give your hands a break?</h2>
    <p className="mt-3 mx-auto max-w-xl text-on-primary-container font-body-lg text-body-lg">Set up your shop in under a minute. Four details and you can start talking to your counter.</p>
    <div className="mt-8 flex flex-col sm:flex-row gap-3 justify-center">
      <Link to="/register" className="h-[54px] px-8 rounded-[14px] bg-surface text-primary font-label-lg text-label-lg inline-flex items-center justify-center hover:bg-tea-50">Register your shop</Link>
      <Link to="/login" className="h-[54px] px-8 rounded-[14px] border border-on-primary-container/50 text-on-primary font-label-lg text-label-lg inline-flex items-center justify-center hover:bg-primary">Log in</Link>
    </div>
  </div>
</section>
</main>

<footer className="border-t border-hairline bg-surface">
  <div className="max-w-6xl mx-auto px-margin md:px-margin-desktop py-8 flex flex-col sm:flex-row items-center justify-between gap-3 font-label-md text-label-md text-ink-600">
    <div className="flex items-center gap-2.5"><span className="w-8 h-8 rounded-lg bg-primary-container text-on-primary flex items-center justify-center font-devanagari font-bold">दु</span><span className="font-title-sm text-title-sm text-ink-900">DukaanDost</span></div>
    <p>Voice-first AI back office for India’s micro-shops.</p>
    <nav className="flex gap-4"><Link to="/login" className="hover:text-primary">Log in</Link><Link to="/register" className="hover:text-primary">Register</Link></nav>
  </div>
</footer>

    </div>
  )
}
