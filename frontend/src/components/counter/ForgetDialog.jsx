import { useEffect, useRef } from 'react'
import { useCounter, counterActions } from '../../store/counter'

export default function ForgetDialog() {
  const card = useCounter((s) => s.forgetCard)
  const busy = useCounter((s) => s.forgetBusy)
  const dlg = useRef(null)
  const name = useRef('')
  if (card) name.current = card.name
  useEffect(() => {
    const d = dlg.current; if (!d) return
    if (card && !d.open) { if (d.showModal) d.showModal(); else d.setAttribute('open', '') }
    else if (!card && d.open) { if (d.close) d.close(); else d.removeAttribute('open') }
  }, [card])
  return (
    <dialog ref={dlg} onClose={counterActions.closeForget} className="cnt-dialog rounded-xl border border-hairline p-0 w-[min(92vw,420px)] bg-surface text-ink-900">
      <div className="p-space-lg space-y-4">
        <div className="space-y-1.5">
          <h2 className="font-title-sm text-title-sm text-ink-900">Forget this face?</h2>
          <p className="font-body-md text-body-md text-ink-600">
            {name.current ? `DukaanDost will remove ${name.current}'s saved photo. Their ledger and past bills will stay safe.` : "DukaanDost will remove this customer's saved photo. Their ledger and past bills will stay safe."}
          </p>
        </div>
        <div className="flex gap-2.5">
          <button type="button" disabled={busy} onClick={counterActions.confirmForget}
            className="flex-1 h-12 rounded-xl border border-error bg-surface text-error font-label-lg text-label-lg hover:bg-error-bg active:scale-95 transition-all duration-150 disabled:opacity-50">Forget face</button>
          <button type="button" onClick={counterActions.closeForget}
            className="flex-1 h-12 rounded-xl border border-strong-border bg-surface text-ink-900 font-label-lg text-label-lg hover:bg-sunken active:scale-95 transition-all duration-150">Cancel</button>
        </div>
      </div>
    </dialog>
  )
}
