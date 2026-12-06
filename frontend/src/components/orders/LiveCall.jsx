import { useEffect, useRef } from 'react'
import Icon from '../Icon'
import { itemText } from './OrderCard'

export default function LiveCall({ order: o, talk }) {
  const box = useRef(null)
  useEffect(() => { if (box.current) box.current.scrollTop = box.current.scrollHeight }, [talk.length])
  if (!o) return null
  const calling = o.status === 'calling'
  return (
    <section aria-live="polite" className="bg-surface border border-primary-container rounded-xl ambient-card p-4 space-y-3">
      <style>{'.pulse{animation:ddpulse 1.4s ease-in-out infinite}@keyframes ddpulse{50%{opacity:.35}}@media (prefers-reduced-motion:reduce){.pulse{animation:none}}'}</style>
      <div className="flex items-center gap-3">
        <span className="w-11 h-11 rounded-xl bg-tea-100 text-primary flex items-center justify-center shrink-0">
          <Icon name={calling ? 'call' : 'key'} className="pulse" />
        </span>
        <div className="min-w-0 flex-1">
          <div className="font-title-sm text-title-sm truncate">{calling ? `Calling ${o.dealer}…` : `Order for ${o.dealer} is waiting`}</div>
          <div className="font-label-md text-label-md text-ink-600">{calling ? 'Call in progress. The assistant will tell you what they say.' : 'Say the OTP to your assistant to place the call.'}</div>
        </div>
      </div>
      <div className="font-label-md text-label-md text-ink-900">{o.items.map(itemText).join(', ')}</div>
      <div ref={box} hidden={!talk.length} className="bg-sunken rounded-xl p-3 space-y-1.5 max-h-48 overflow-auto font-label-md text-label-md">
        {talk.map((t, i) => <p key={i}><b>{t.role === 'dealer' ? 'Dealer: ' : 'Assistant: '}</b>{t.text}</p>)}
      </div>
    </section>
  )
}
