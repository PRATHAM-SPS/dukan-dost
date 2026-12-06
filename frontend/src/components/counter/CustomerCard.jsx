import { useMemo, useState } from 'react'
import Icon from '../Icon'
import { useCounter, counterActions } from '../../store/counter'
import { rupees, initials } from '../../lib/api'

const CHIP = { clear: 'bg-success-bg text-success', ok: 'bg-tea-50 text-primary', overdue: 'bg-warning-bg text-warning', critical: 'bg-error-bg text-error', limit: 'bg-error-bg text-error' }

function statusOf(c) {
  if (c.balance <= 0) return ['clear', 'Nothing due', 'check_circle']
  if (c.over_limit) return ['limit', 'Over credit limit', 'error']
  if (c.days_since_last_payment >= 30) return ['critical', `Overdue · ${c.days_since_last_payment} days`, 'error']
  if (c.days_since_last_payment >= 7) return ['overdue', `Overdue · ${c.days_since_last_payment} days`, 'schedule']
  return ['ok', 'On time', 'check_circle']
}

function Callout({ cls, iconBg, icon, title, body }) {
  return (
    <div className={`rounded-xl p-3.5 flex items-start gap-3 ${cls}`}>
      <div className={`w-9 h-9 rounded-full flex items-center justify-center shrink-0 ${iconBg}`}><Icon name={icon} className="text-[20px]" /></div>
      <div className="min-w-0 space-y-0.5">
        {title && <p className="font-body-md-medium text-body-md-medium">{title}</p>}
        {body && <p className="font-label-md text-label-md opacity-90">{body}</p>}
      </div>
    </div>
  )
}

function Idle() {
  const hasCamera = useCounter((s) => s.hasCamera)
  const phrase = useCounter((s) => s.phrase)
  const assistant = useCounter((s) => s.assistant)
  return (
    <div className="text-center py-6 px-2 space-y-2">
      <div className="w-12 h-12 rounded-full bg-sunken text-ink-600 flex items-center justify-center mx-auto"><Icon name={hasCamera ? 'face' : 'record_voice_over'} /></div>
      <p className="font-label-md text-label-md text-ink-600">
        {hasCamera
          ? `Say “${phrase}”, then “ye dekho, isper kitna udhaar hai” (or press “Who is this?”).`
          : `Say “${phrase}”, then “Ramesh ko 500 udhaar”. For a new customer ${assistant} asks for the name and mobile number.`}
      </p>
    </div>
  )
}

const ErrorFace = ({ message }) => <Callout cls="bg-error-bg text-error" iconBg="bg-surface text-error" icon="no_photography" title="Couldn't scan" body={message} />
const OwnerFace = ({ owner }) => <Callout cls="bg-tea-50 border border-tea-100 text-primary" iconBg="bg-tea-100 text-primary" icon="verified_user" title={`That's you, ${owner}.`} body="Recognised as the shopkeeper, not a customer. No dues shown." />
const NewFace = () => <Callout cls="bg-tea-50 border border-tea-100 text-primary" iconBg="bg-tea-100 text-primary" icon="person_add" title="New face" body="Not saved yet. Tell DukaanDost the name and mobile number, and confirm the customer is fine with a photo being saved." />

function ConfirmFace({ details: d }) {
  const assistant = useCounter((s) => s.assistant)
  const Cell = ({ k, v }) => (
    <div className="min-w-0">
      <p className="font-label-sm text-label-sm text-ink-600">{k}</p>
      <p className="font-body-md-medium text-body-md-medium text-ink-900 break-words">{v || 'Not given'}</p>
    </div>
  )
  return (
    <div className="border border-hairline rounded-xl p-3.5 space-y-3.5 bg-surface">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="w-10 h-10 rounded-xl bg-tea-100 text-primary flex items-center justify-center shrink-0"><Icon name="photo_camera" /></div>
          <div>
            <h3 className="font-title-sm text-title-sm text-ink-900">Confirm before saving</h3>
            <p className="font-label-sm text-label-sm text-ink-600">{'New customer face' + (d.amount ? ' & udhaar entry' : '')}</p>
          </div>
        </div>
        {d.amount ? <span className="px-2.5 py-1 rounded-full bg-tea-50 text-primary font-label-sm text-label-sm">{rupees(d.amount)}</span> : null}
      </div>
      <div className="bg-sunken rounded-xl p-3.5 grid grid-cols-2 gap-3"><Cell k="Name" v={d.name} /><Cell k="Phone" v={d.phone} /></div>
      <p className="font-body-md-medium text-body-md-medium text-ink-900">Did the customer agree to save their photo?</p>
      <div className="bg-warning-bg rounded-xl p-3 flex items-center gap-2.5">
        <span className="relative flex h-3 w-3 shrink-0" aria-hidden="true">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-secondary-container opacity-75" />
          <span className="relative inline-flex rounded-full h-3 w-3 bg-warning" />
        </span>
        <p className="font-label-md text-label-md text-on-secondary-fixed">{`${assistant} is waiting for the owner's yes. Say yes if these details are right and the customer agrees.`}</p>
      </div>
    </div>
  )
}

function KnownFace({ card: c }) {
  const [cls, label, icon] = statusOf(c)
  const [imgOk, setImgOk] = useState(true)
  const photo = useMemo(() => `/api/customers/${c.customer_id}/photo?t=${Date.now()}`, [c])
  const limit = Number(c.credit_limit) || 0, pct = limit > 0 ? Math.min(100, Math.max(0, (c.balance / limit) * 100)) : 0
  const rows = (c.recent_entries || []).slice(0, 2)
  return (
    <div className="space-y-3.5">
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          <div className="relative w-12 h-12 rounded-full bg-tea-100 text-primary flex items-center justify-center font-title-sm text-title-sm border border-hairline overflow-hidden shrink-0">
            {initials(c.name)}
            {c.has_photo && imgOk && <img className="absolute inset-0 w-full h-full object-cover" src={photo} alt="" onError={() => setImgOk(false)} />}
          </div>
          <div className="min-w-0">
            <h3 className="font-title-sm text-title-sm text-ink-900 truncate">{c.name}</h3>
            <p className="font-label-sm text-label-sm text-ink-600">{c.phone || 'No phone saved'}</p>
          </div>
        </div>
        <span className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full font-label-sm text-label-sm shrink-0 ${CHIP[cls]}`}><Icon name={icon} className="text-[14px]" /><span>{label}</span></span>
      </div>

      <div className="bg-sunken rounded-xl p-3.5 space-y-2.5">
        <div className="flex items-baseline justify-between gap-2">
          <span className="font-label-md text-label-md text-ink-600">Udhaar balance</span>
          <span className={`font-display-lg text-display-lg ${c.balance > 0 ? 'text-ink-900' : 'text-success'}`}>{c.balance > 0 ? rupees(c.balance) : '₹0'}</span>
        </div>
        {limit > 0 && (
          <div className="space-y-1">
            <div className="w-full h-2 bg-surface rounded-full overflow-hidden border border-hairline" role="progressbar" aria-label="Credit limit used" aria-valuemin="0" aria-valuemax="100" aria-valuenow={Math.round(pct)}>
              <div className={`h-full rounded-full ${c.over_limit ? 'bg-error' : 'bg-secondary-container'}`} style={{ width: `${pct}%` }} />
            </div>
            <div className="flex justify-between font-label-sm text-label-sm text-ink-600"><span>Credit limit used</span><span>{`${rupees(c.balance)} / ${rupees(limit)}`}</span></div>
          </div>
        )}
      </div>

      <div className="space-y-2">
        <h3 className="font-label-sm text-label-sm text-ink-600">{rows.length ? `Last ${rows.length} ledger ${rows.length === 1 ? 'entry' : 'entries'}` : 'Ledger'}</h3>
        {rows.length ? (
          <div className="divide-y divide-hairline">
            {rows.map((e, i) => {
              const pay = e.kind === 'payment'
              return (
                <div key={i} className="py-2 flex items-center justify-between gap-3">
                  <div className="min-w-0">
                    <p className="font-body-md-medium text-body-md-medium text-ink-900">{e.note || (pay ? 'Payment received' : 'Udhaar given')}</p>
                    <p className="font-label-sm text-label-sm text-ink-400">{[e.date, e.note ? (pay ? 'Payment received' : 'Udhaar given') : ''].filter(Boolean).join(' · ')}</p>
                  </div>
                  <span className={`font-label-lg text-label-lg shrink-0 ${pay ? 'text-success' : 'text-ink-900'}`}>{(pay ? '−' : '+') + rupees(e.amount)}</span>
                </div>
              )
            })}
          </div>
        ) : <p className="font-label-md text-label-md text-ink-400">No entries yet.</p>}
      </div>

      <div className="pt-1 flex justify-center">
        <button type="button" onClick={() => counterActions.openForget(c)}
          className="font-label-md text-label-md text-ink-600 hover:text-error px-3 py-2 rounded-lg active:scale-95 transition-all duration-150">Forget this face</button>
      </div>
    </div>
  )
}

const HINT = { owner: 'owner', confirm: 'waiting for your yes', new: 'not recognised', known: 'recognised', saved: 'face saved' }

export default function CustomerCard() {
  const face = useCounter((s) => s.face)
  let body
  switch (face.kind) {
    case 'error': body = <ErrorFace message={face.message} />; break
    case 'owner': body = <OwnerFace owner={face.owner} />; break
    case 'confirm': body = <ConfirmFace details={face.details} />; break
    case 'new': body = <NewFace />; break
    case 'known': case 'saved': body = <KnownFace card={face.card} />; break
    default: body = <Idle />
  }
  return (
    <section aria-label="Customer" className="bg-surface rounded-xl border border-hairline ambient-card p-4 space-y-3.5">
      <div className="flex items-center justify-between gap-2">
        <h2 className="font-title-sm text-title-sm text-ink-900">Customer</h2>
        <span className="font-label-sm text-label-sm text-ink-600">{HINT[face.kind] || ''}</span>
      </div>
      <div aria-live="polite">{body}</div>
    </section>
  )
}
