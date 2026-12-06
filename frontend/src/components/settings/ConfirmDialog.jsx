import { useEffect, useRef } from 'react'
import Icon from '../Icon'

/** Modal confirm built on <dialog>. onYes / onNo both close it; Esc and backdrop-less close count as No. */
export default function ConfirmDialog({ open, title, body, yesLabel, noLabel, onYes, onNo }) {
  const ref = useRef(null)
  const noBtn = useRef(null)
  useEffect(() => {
    const d = ref.current
    if (!d) return
    if (open && !d.open) {
      if (d.showModal) { d.showModal(); noBtn.current && noBtn.current.focus() }
      else (window.confirm(`${title} ${body}`) ? onYes : onNo)()
    } else if (!open && d.open) d.close()
  }, [open]) // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <dialog ref={ref} onClose={() => { if (open) onNo() }} aria-labelledby="dlgTitle"
      className="rounded-2xl p-0 border-0 float-shadow w-[min(92vw,380px)] backdrop:bg-ink-900/50">
      <div className="p-5">
        <div className="w-11 h-11 rounded-xl bg-error-bg text-error flex items-center justify-center mb-3"><Icon name="delete" /></div>
        <h3 id="dlgTitle" className="font-title-sm text-title-sm">{title}</h3>
        <p className="text-body-md text-ink-600 mt-1">{body}</p>
        <div className="flex gap-2.5 mt-5 justify-end">
          <button ref={noBtn} type="button" onClick={onNo} className="min-h-[44px] px-4 rounded-xl border border-strong-border font-label-lg text-label-lg">{noLabel}</button>
          <button type="button" onClick={onYes} className="min-h-[44px] px-4 rounded-xl bg-error text-white font-label-lg text-label-lg">{yesLabel}</button>
        </div>
      </div>
    </dialog>
  )
}
