import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { useCounter } from '../../store/counter'
import { rupees } from '../../lib/api'

/** Counts smoothly from the previous value to the new one, so a change is noticed. */
function useTween(target) {
  const [v, setV] = useState(target), from = useRef(target)
  useEffect(() => {
    const a = from.current, t0 = performance.now()
    if (a === target) return
    let raf
    const step = (t) => {
      const k = Math.min(1, (t - t0) / 600), cur = Math.round(a + (target - a) * (1 - Math.pow(1 - k, 3)))
      setV(cur); from.current = cur
      if (k < 1) raf = requestAnimationFrame(step); else from.current = target
    }
    raf = requestAnimationFrame(step)
    return () => cancelAnimationFrame(raf)
  }, [target])
  return v
}

function Tile({ k, v, kCls, vCls }) {
  return (
    <Link to="/dues" className="bg-surface rounded-xl border border-hairline ambient-card p-3 flex flex-col justify-between hover:bg-tea-50 active:scale-95 transition-all duration-150 no-underline">
      <span className={`font-label-sm text-label-sm ${kCls}`}>{k}</span>
      <span className={`font-title-sm text-title-sm mt-1 ${vCls}`}>{v}</span>
    </Link>
  )
}

export default function SummaryTiles() {
  const mini = useCounter((s) => s.mini)
  const tTotal = useTween(mini?.total || 0), tOver = useTween(mini?.overdue || 0), tPend = useTween(mini?.pending || 0)
  return (
    <section aria-label="Dues summary" aria-live="polite" className="grid grid-cols-3 gap-2.5">
      {mini && (
        <>
          <Tile k="Total owed" v={rupees(tTotal)} kCls="text-ink-600" vCls="text-ink-900" />
          <Tile k="Overdue" v={rupees(tOver)} kCls="text-warning" vCls="text-warning" />
          <Tile k="Waiting for approval" v={String(tPend)} kCls="text-ink-600" vCls="text-primary" />
        </>
      )}
    </section>
  )
}
