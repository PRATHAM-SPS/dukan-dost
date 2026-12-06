import { rupees } from '../../lib/api'
import { AGE } from './shared'

export default function AgingBar({ d }) {
  const ag = (d && d.aging) || {}
  const total = AGE.reduce((s, [k]) => s + Number(ag[k] || 0), 0)
  const label = total > 0 ? AGE.map(([k, l]) => `${l}: ${rupees(ag[k] || 0)}`).join(', ') : 'Nothing owed'
  return (
    <section className="bg-surface border border-hairline rounded-xl p-4 ambient-card" aria-labelledby="ageHead">
      <div className="flex items-baseline justify-between gap-2">
        <h2 id="ageHead" className="font-title-sm text-title-sm">Owed, by how long</h2>
        <span className="font-label-sm text-label-sm text-ink-600">{total > 0 ? rupees(total) + ' total' : ''}</span>
      </div>
      <div className="mt-3 flex h-3 rounded-full overflow-hidden bg-sunken" role="img" aria-label={label}>
        {total > 0 && AGE.filter(([k]) => Number(ag[k] || 0) > 0).map(([k, , col]) => (
          <div key={k} style={{ width: `${(Number(ag[k]) / total * 100).toFixed(2)}%`, background: col }} />
        ))}
      </div>
      <div className="mt-3 grid grid-cols-2 sm:grid-cols-4 gap-3">
        {AGE.map(([k, l, col]) => (
          <div key={k}>
            <div className="flex items-center gap-1.5 font-label-sm text-label-sm text-ink-600">
              <span className="w-2.5 h-2.5 rounded-full inline-block" style={{ background: col }} aria-hidden="true" />{l}
            </div>
            <div className="font-label-lg text-label-lg tabular-nums">{rupees(ag[k] || 0)}</div>
          </div>
        ))}
      </div>
      <p className="font-label-sm text-label-sm text-ink-400 mt-3">Amounts in rupees. Days are counted from the customer's last payment, or from their first udhaar if they have never paid.</p>
    </section>
  )
}
