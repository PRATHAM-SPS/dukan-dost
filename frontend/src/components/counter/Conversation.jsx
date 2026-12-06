import { useEffect, useRef } from 'react'
import Icon from '../Icon'
import { useCounter } from '../../store/counter'

const TOOL_LABEL = { see_customer_face: 'looked at the camera', save_customer_face: 'saved a customer face', forget_customer_face: 'deleted a face',
  record_udhaar: 'recorded udhaar', record_payment: 'recorded a payment', get_customer_balance: 'checked a balance',
  list_overdue_customers: 'listed overdue customers', get_credit_advice: 'checked credit', update_stock: 'updated stock',
  list_low_stock: 'checked stock', draft_reminder: 'drafted a reminder', draft_supplier_order: 'drafted an order',
  list_pending_actions: 'listed pending approvals', decide_pending_action: 'decided an approval',
  log_call_disposition: 'logged a call outcome', get_morning_briefing: 'built the briefing', end_conversation: 'went back to sleep',
  save_customer_phone: 'saved a phone number', list_dealers: 'looked up dealers', start_dealer_order: 'started a dealer order',
  confirm_dealer_order: 'placed the dealer call', cancel_dealer_order: 'cancelled the dealer order', recent_dealer_orders: 'checked recent orders' }

function Bubble({ m }) {
  const me = m.role === 'user'
  return (
    <div className={`flex ${me ? 'justify-end' : 'justify-start'}`}>
      <div className={`max-w-[85%] rounded-xl px-3.5 py-2.5 ${me ? 'bg-tea-100 text-ink-900 rounded-tr-sm' : 'bg-sunken text-ink-900 rounded-tl-sm'}`}>
        <p className={`font-label-sm text-label-sm mb-0.5 ${me ? 'text-primary' : 'text-ink-600'}`}>{me ? 'You' : 'DukaanDost'}</p>
        <p className="cnt-bubble font-body-md text-body-md">{m.text}</p>
      </div>
    </div>
  )
}

function ToolChip({ m }) {
  return (
    <div className="flex justify-start">
      <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full font-label-sm text-label-sm ${m.ok ? 'bg-success-bg text-success' : 'bg-error-bg text-error'}`}>
        {(m.ok ? '✓ ' : '✕ ') + (TOOL_LABEL[m.name] || m.name)}
      </span>
    </div>
  )
}

export default function Conversation() {
  const messages = useCounter((s) => s.messages)
  const replyLang = useCounter((s) => s.replyLang)
  const chat = useRef(null)
  useEffect(() => { const c = chat.current; if (c) c.scrollTop = c.scrollHeight }, [messages])
  return (
    <section aria-label="Conversation" className="bg-surface rounded-xl border border-hairline ambient-card p-4 space-y-3">
      <div className="flex items-center justify-between gap-2">
        <h2 className="font-title-sm text-title-sm text-ink-900">Conversation</h2>
        <span hidden={!replyLang} title="Language of the latest reply" className="inline-flex items-center gap-1 bg-tea-50 text-primary px-2.5 py-1 rounded-full font-label-sm text-label-sm">
          <Icon name="translate" className="text-[14px]" /><span>{replyLang}</span>
        </span>
      </div>
      <div ref={chat} aria-live="polite" className="space-y-2.5 h-[380px] overflow-y-auto flex flex-col [&>*]:shrink-0">
        {messages.length === 0 && <p className="text-ink-600 text-center m-auto font-label-md text-label-md">Start talking, and the conversation shows up here.</p>}
        {messages.map((m) => (m.kind === 'tool' ? <ToolChip key={m.id} m={m} /> : <Bubble key={m.id} m={m} />))}
      </div>
    </section>
  )
}
