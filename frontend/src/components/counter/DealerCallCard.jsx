import { useEffect, useRef } from 'react'
import { Link } from 'react-router-dom'
import Icon from '../Icon'
import { useCounter, counterActions } from '../../store/counter'

function Talk() {
  const talk = useCounter((s) => s.dealerTalk)
  const shown = useCounter((s) => s.dealerTalkShown)
  const box = useRef(null)
  useEffect(() => { if (box.current) box.current.scrollTop = 1e6 }, [talk])
  return (
    <div ref={box} hidden={!shown} className="bg-sunken rounded-xl p-3 space-y-1.5 max-h-40 overflow-auto font-label-md text-label-md">
      {talk.map((t, i) => <p key={i}><b>{t.role === 'dealer' ? 'Dealer: ' : 'Assistant: '}</b>{t.text}</p>)}
    </div>
  )
}

export default function DealerCallCard() {
  const d = useCounter((s) => s.dealer)
  return (
    <section hidden={!d} aria-label="Dealer order" aria-live="polite" className="bg-surface rounded-xl border border-primary-container ambient-card p-4 space-y-3">
      <div className="flex items-center gap-3">
        <span className="w-10 h-10 rounded-xl bg-tea-100 text-primary flex items-center justify-center shrink-0"><Icon name={d?.icon || 'call'} /></span>
        <div className="min-w-0 flex-1">
          <div className="font-title-sm text-title-sm truncate">{d?.title}</div>
          <div className="font-label-md text-label-md text-ink-600">{d?.sub}</div>
        </div>
        {d?.closable && (
          <button type="button" aria-label="Dismiss" onClick={counterActions.dismissDealer} className="w-10 h-10 rounded-xl bg-sunken text-ink-600 flex items-center justify-center"><Icon name="close" /></button>
        )}
      </div>
      <div className="flex flex-wrap gap-1.5">
        {(d?.items || []).map((t, i) => <span key={i} className="inline-flex px-2.5 py-0.5 rounded-full bg-sunken font-label-sm text-label-sm">{t}</span>)}
      </div>
      <Talk />
      {d?.summary ? <p className="bg-tea-50 rounded-xl p-3 font-body-md text-body-md whitespace-pre-wrap break-words">{d.summary}</p> : null}
      <Link to="/orders" className="inline-block font-label-md text-label-md text-primary underline">See all orders</Link>
    </section>
  )
}
