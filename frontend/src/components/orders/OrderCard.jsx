import Icon from '../Icon'
import { STATUS } from '../../store/orders'

export const chip = 'inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full font-label-sm text-label-sm whitespace-nowrap'
export const itemText = (i) => [i.quantity, i.unit, i.item].filter((x) => x !== '' && x != null).join(' ')
const when = (iso) => new Date(iso).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' })

export default function OrderCard({ o }) {
  const [label, cls, ic] = STATUS[o.status] || STATUS.failed
  return (
    <article className="bg-surface border border-hairline rounded-xl ambient-card p-4 space-y-3">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="font-label-lg text-label-lg truncate">{o.company ? `${o.dealer} · ${o.company}` : o.dealer}</div>
          <div className="font-label-sm text-label-sm text-ink-600">{when(o.created_at)}</div>
        </div>
        <span className={`${chip} ${cls}`}><Icon name={ic} className="text-[16px]" />{label}</span>
      </div>
      <ul className="flex flex-wrap gap-1.5">
        {o.items.map((i, k) => <li key={k} className={`${chip} bg-sunken text-ink-900`}>{itemText(i)}</li>)}
      </ul>
      {o.summary ? <p className="bg-tea-50 rounded-xl p-3 font-body-md text-body-md whitespace-pre-wrap break-words">{o.summary}</p> : null}
      {o.result && o.result.total_price
        ? <p className="font-label-md text-label-md text-ink-600">{`Quoted ₹${Number(o.result.total_price).toLocaleString('en-IN')}${o.result.delivery ? ' · Delivery: ' + o.result.delivery : ''}`}</p>
        : null}
    </article>
  )
}
