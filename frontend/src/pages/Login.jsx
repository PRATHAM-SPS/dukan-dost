import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import Icon from '../components/Icon'
import Logo from '../components/Logo'
import { useAuth } from '../store/auth'

const BARS = [10, 22, 14, 28, 18, 30, 12, 24, 16, 26, 10]

export default function Login() {
  const login = useAuth((s) => s.login)
  const [params] = useSearchParams()
  const [phone, setPhone] = useState('')
  const [password, setPassword] = useState('')
  const [show, setShow] = useState(false)
  const [errs, setErrs] = useState({})
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const info = params.get('expired') ? "You've been logged out. Please log in again." : ''

  async function submit(e) {
    e.preventDefault(); setError('')
    const next = { phone: phone.length !== 10, password: !password }
    setErrs(next)
    if (next.phone || next.password) return
    setBusy(true)
    try { await login(phone, password) }          // the route guard then moves us on (to ?next= or the Counter)
    catch (err) { setError(err.message); setBusy(false) }
  }

  return (
    <main className="min-h-screen grid grid-cols-1 md:grid-cols-2 bg-background text-ink-900">
      <section className="hidden md:flex flex-col justify-between bg-tea-50 border-r border-hairline p-margin-desktop">
        <Logo />
        <div className="max-w-md my-auto py-space-xl">
          <div className="relative mb-space-xl h-60" aria-hidden="true">
            <div className="absolute left-0 top-2 w-72 bg-surface border border-hairline rounded-xl ambient-card p-4 -rotate-2">
              <div className="flex items-center gap-3"><div className="w-11 h-11 rounded-full bg-gold-100 text-warning flex items-center justify-center font-title-sm">र</div><div><div className="font-label-lg text-label-lg">Ramesh</div><div className="font-label-sm text-label-sm text-ink-400">Last paid 9 days ago</div></div></div>
              <div className="font-display-lg text-[34px] mt-3 tracking-tight">₹1,250</div><div className="font-label-sm text-label-sm text-ink-400">Udhaar balance</div>
            </div>
            <div className="absolute right-0 bottom-0 w-56 bg-surface border border-hairline rounded-xl float-shadow p-3.5 rotate-3">
              <div className="font-label-sm text-label-sm text-ink-400">Listening…</div>
              <div className="flex items-end gap-[3px] h-8 mt-2">
                {BARS.map((h, i) => <i key={i} className={`w-1 rounded animate-pulse ${i % 2 ? 'bg-secondary-container' : 'bg-tea-600'}`} style={{ height: h, animationDelay: `${i * 90}ms` }} />)}
              </div>
            </div>
          </div>
          <h2 className="font-headline-md text-headline-md mb-space-sm">Your shop counter, ready in one tap.</h2>
          <p className="font-body-md text-body-md text-ink-600 mb-space-lg">Speak bills in Hindi or English, track udhaar without paper slips, and keep every hisaab safe.</p>
          <div className="flex flex-wrap gap-3">
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-surface border border-hairline"><Icon name="verified_user" className="text-tea-600 text-[18px]" /><span className="font-label-sm text-label-sm">Private ledger</span></div>
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-surface border border-hairline"><Icon name="mic" className="text-tea-600 text-[18px]" /><span className="font-label-sm text-label-sm">Voice-first</span></div>
          </div>
        </div>
        <p className="font-label-sm text-label-sm text-ink-600">Built for neighbourhood kirana stores across India.</p>
      </section>

      <section className="flex flex-col justify-center items-center px-margin md:px-margin-desktop py-space-xl">
        <div className="w-full max-w-[420px]">
          <div className="mb-space-xl md:hidden"><Logo /></div>
          <div className="mb-space-lg">
            <h1 className="font-display-lg text-display-lg mb-space-xs">Welcome back</h1>
            <p className="font-body-lg text-body-lg text-ink-600">Log in to open your shop counter.</p>
          </div>
          {(error || info) && (
            <div role="alert" className={`mb-4 rounded-xl px-4 py-3 font-body-md text-body-md flex gap-2.5 items-start ${error ? 'bg-error-bg text-error' : 'bg-gold-100 text-warning'}`}>
              <Icon name={error ? 'error' : 'lock_clock'} className="text-[20px] mt-0.5" /><span>{error || info}</span>
            </div>
          )}
          <form onSubmit={submit} noValidate className="bg-surface border border-hairline rounded-[20px] p-space-lg ambient-card space-y-[18px]">
            <div>
              <label htmlFor="phone" className="block font-label-md text-label-md mb-1.5">Mobile number</label>
              <div className={`field-wrap ${errs.phone ? 'bad' : ''}`}>
                <span className="self-stretch inline-flex items-center px-3.5 bg-sunken border-r border-hairline text-ink-600 font-body-md-medium text-body-md-medium rounded-l-[12px]">+91</span>
                <input id="phone" type="tel" inputMode="numeric" maxLength={10} autoComplete="tel-national" placeholder="98765 43210" className="placeholder:text-ink-400"
                  value={phone} onChange={(e) => { setPhone(e.target.value.replace(/\D/g, '').slice(0, 10)); setErrs((x) => ({ ...x, phone: false })) }} />
              </div>
              {errs.phone && <p className="mt-1.5 font-label-sm text-label-sm text-error">Please enter a valid 10-digit mobile number.</p>}
            </div>
            <div>
              <label htmlFor="pass" className="block font-label-md text-label-md mb-1.5">Password</label>
              <div className={`field-wrap pl-3.5 ${errs.password ? 'bad' : ''}`}>
                <Icon name="lock" className="text-ink-400 text-[20px]" />
                <input id="pass" type={show ? 'text' : 'password'} autoComplete="current-password" placeholder="Enter your password" className="placeholder:text-ink-400"
                  value={password} onChange={(e) => { setPassword(e.target.value); setErrs((x) => ({ ...x, password: false })) }} />
                <button type="button" onClick={() => setShow((v) => !v)} aria-label={show ? 'Hide password' : 'Show password'}
                  className="mr-1.5 w-10 h-10 shrink-0 rounded-lg text-ink-600 hover:bg-tea-50 flex items-center justify-center"><Icon name={show ? 'visibility_off' : 'visibility'} className="text-[20px]" /></button>
              </div>
              {errs.password && <p className="mt-1.5 font-label-sm text-label-sm text-error">Please enter your password.</p>}
            </div>
            <button type="submit" disabled={busy} className="w-full h-[54px] rounded-[14px] bg-primary-container text-on-primary font-label-lg text-label-lg hover:bg-primary active:scale-[0.99] transition">
              {busy ? 'Opening counter…' : 'Log in'}
            </button>
          </form>
          <p className="mt-space-lg text-center font-body-md text-body-md text-ink-600">New to DukaanDost? <Link to="/register" className="font-label-lg text-label-lg text-tea-600 hover:text-primary ml-1">Register your shop</Link></p>
        </div>
      </section>
    </main>
  )
}
