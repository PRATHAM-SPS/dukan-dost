import { useEffect, useRef } from 'react'
import Icon from '../Icon'
import { rupees } from '../../lib/api'
import { useDues } from '../../store/dues'

export default function LedgerDialog() {
  const ref = useRef(null)
  const ledger = useDues((s) => s.ledger)
  const reminding = useDues((s) => s.reminding)
  const closeLedger = useDues((s) => s.closeLedger)
  const remindCustomer = useDues((s) => s.remindCustomer)
  const c = ledger.customer

  useEffect(() => {
    const d = ref.current
    if (!d) return
    if (ledger.open && !d.open) d.showModal()
    else if (!ledger.open && d.open) d.close()
  }, [ledger.open])

  const remind = c && c.balance > 0 ? (
    <button type="button" disabled={reminding} onClick={() => remindCustomer(c)}
      className="w-full min-h-[48px] mt-3 rounded-xl bg-primary-container text-on-primary font-label-lg text-label-lg inline-flex items-center justify-center gap-2">
      <Icon name="chat" className="text-[16px]" />{c.phone ? `Remind ${c.name} on WhatsApp` : 'Remind on WhatsApp (choose contact)'}
    </button>
  ) : null

  return (
    <dialog ref={ref} aria-labelledby="dlgTitle"
      onClose={() => { if (useDues.getState().ledger.open) closeLedger() }}
      onClick={(e) => { if (e.target === ref.current) closeLedger() }}
      className="border-0 p-0 bg-white text-ink-900 w-[min(520px,100vw)] max-h-[85vh] mt-auto mb-0 mx-auto rounded-t-[20px] rounded-b-none overflow-hidden open:flex open:flex-col backdrop:bg-[rgba(26,29,27,.45)] md:m-auto md:rounded-[20px] md:max-h-[80vh]">
      <div className="flex items-start justify-between gap-3 px-4 pt-4 pb-3 border-b border-hairline">
        <div className="min-w-0">
          <h3 id="dlgTitle" className="font-title-sm text-title-sm truncate">{c ? c.name : ''}</h3>
          <p className="font-label-md text-label-md text-ink-600">{c ? (c.balance > 0 ? `Owes ${rupees(c.balance)}` : 'Nothing owed') : ''}</p>
        </div>
        <button type="button" onClick={closeLedger} className="min-h-[44px] px-4 rounded-xl bg-sunken font-label-lg text-label-lg shrink-0">Close</button>
      </div>
      <div className="px-4 pb-4 overflow-auto">
        {ledger.loading ? (<><div className="skeleton h-12 mt-3" /><div className="skeleton h-12 mt-3" /></>)
          : ledger.error ? <p className="py-4 text-error" role="alert">{ledger.error}</p>
          : (<>
            {remind}
            {ledger.entries.length === 0 ? <p className="py-6 text-center text-ink-600">No entries yet.</p>
              : ledger.entries.map((e, i) => {
                const ud = e.kind === 'udhaar'
                return (
                  <div key={i} className="flex justify-between gap-3 py-3 border-b border-hairline">
                    <div className="min-w-0">
                      <div className="font-label-lg text-label-lg">{ud ? 'Udhaar given' : 'Payment received'}</div>
                      <div className="font-label-sm text-label-sm text-ink-600 break-words">{[e.date, e.note].filter(Boolean).join(' · ')}</div>
                    </div>
                    <div className={'font-label-lg text-label-lg tabular-nums shrink-0 ' + (ud ? 'text-error' : 'text-success')}>{(ud ? '+' : '−') + rupees(e.amount)}</div>
                  </div>
                )
              })}
          </>)}
      </div>
    </dialog>
  )
}
