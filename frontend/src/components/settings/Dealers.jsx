import { useRef } from 'react'
import Panel, { INPUT, LABEL } from './Panel'
import Icon from '../Icon'
import { useSettings, aname, langLabel } from '../../store/settings'

export default function Dealers() {
  const s = useSettings()
  const { cfg, dealers, dForm: f, editingId, dMsg, dSaving, setDealerField: set } = s
  const refs = { name: useRef(null), phone: useRef(null) }
  const name = aname(cfg), calling = cfg.calling
  const langName = (code) => { const l = cfg.languages.find((x) => x.code === code); return l ? l.name : code }
  const input = (id, key, props) => <input id={id} autoComplete="off" className={INPUT} value={f[key]} onChange={(e) => set(key, e.target.value)} {...props} />

  const submit = async (e) => {
    e.preventDefault()
    const bad = await s.submitDealer()
    if (bad && refs[bad].current) refs[bad].current.focus()
  }

  return (
    <Panel id="sec-dealers" headingId="h-deal" icon="local_shipping" title="Dealers"
      subtitle={<>The people you buy stock from. Say “atta khatam ho gaya” and <span>{name}</span> phones the right dealer to order it, after you say the OTP.</>}>
      {calling && !calling.ready && (
        <div className="rounded-xl bg-warning-bg text-warning p-3 mb-4 text-label-md">Phone ordering is switched off in this version, so the assistant cannot call dealers yet. You can still save your dealers here.</div>
      )}
      <div className="divide-y divide-hairline border border-hairline rounded-xl overflow-hidden mb-4" aria-live="polite">
        {!dealers.length ? <p className="p-4 text-ink-600 text-label-md">No dealers yet. Add your first one below.</p> : dealers.map((d) => (
          <div key={d.id} className="px-4 py-3 flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-gold-100 text-warning flex items-center justify-center font-title-sm shrink-0" aria-hidden="true">{(d.name[0] || '?').toUpperCase()}</div>
            <div className="flex-1 min-w-0">
              <div className="font-label-lg text-label-lg truncate">{d.company ? `${d.name} · ${d.company}` : d.name}</div>
              <div className="text-label-sm text-ink-600 truncate">{[d.phone, langName(d.language), d.supplies].filter(Boolean).join(' · ')}</div>
            </div>
            <button type="button" aria-label={`Edit ${d.name}`} onClick={() => { s.editDealer(d); refs.name.current && refs.name.current.focus() }}
              className="min-h-[44px] px-3 rounded-xl border border-strong-border bg-surface text-label-md font-semibold">Edit</button>
            <button type="button" aria-label={`Delete ${d.name}`} onClick={() => s.deleteDealer(d)}
              className="min-h-[44px] px-3 rounded-xl border border-error/40 text-error bg-surface text-label-md font-semibold">Delete</button>
          </div>
        ))}
      </div>
      <form className="grid gap-3 sm:grid-cols-2" noValidate onSubmit={submit}>
        <div><label className={LABEL} htmlFor="dName">Dealer name</label>{input('dName', 'name', { type: 'text', maxLength: 80, placeholder: 'Ramesh Sharma', ref: refs.name })}</div>
        <div><label className={LABEL} htmlFor="dCompany">Company name <span className="font-normal text-ink-400">(optional)</span></label>{input('dCompany', 'company', { type: 'text', maxLength: 80, placeholder: 'Sharma Traders' })}</div>
        <div><label className={LABEL} htmlFor="dPhone">Mobile number</label>{input('dPhone', 'phone', { type: 'tel', inputMode: 'numeric', maxLength: 16, placeholder: '98765 43210', ref: refs.phone })}</div>
        <div><label className={LABEL} htmlFor="dLang">Language they speak</label>
          <select id="dLang" className={INPUT} value={f.language} onChange={(e) => set('language', e.target.value)}>
            {cfg.languages.filter((l) => !l.code.endsWith('-roman')).map((l) => <option key={l.code} value={l.code}>{langLabel(l, false)}</option>)}
          </select></div>
        <div><label className={LABEL} htmlFor="dSupplies">What they supply <span className="font-normal text-ink-400">(optional)</span></label>{input('dSupplies', 'supplies', { type: 'text', maxLength: 200, placeholder: 'atta, dal, rice' })}</div>
        <div className="sm:col-span-2 flex flex-wrap gap-2.5 items-center">
          <button type="submit" disabled={dSaving} className="min-h-[44px] px-4 rounded-xl bg-primary-container text-on-primary font-label-lg text-label-lg inline-flex items-center gap-2"><Icon name="add" className="text-[20px]" /><span>{editingId ? 'Save dealer' : 'Add dealer'}</span></button>
          {editingId && <button type="button" onClick={s.resetDealerForm} className="min-h-[44px] px-4 rounded-xl border border-strong-border bg-surface font-label-lg text-label-lg">Cancel</button>}
          <span role="status" className="text-label-md text-error">{dMsg}</span>
        </div>
      </form>
      <p className="text-label-sm text-ink-600 mt-3">Dealers are saved straight away. The assistant only orders what you say, and nothing is called until you say the OTP.</p>
    </Panel>
  )
}
