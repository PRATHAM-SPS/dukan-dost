import Icon from '../Icon'
import { rupees } from '../../lib/api'
import { plural } from './shared'

function Tile({ icon, label, value, hint, wrap, iconWrap }) {
  return (
    <div className={'rounded-xl p-4 flex items-center gap-3 ' + wrap}>
      <div className={'w-10 h-10 rounded-xl flex items-center justify-center shrink-0 ' + iconWrap}>
        <Icon name={icon} className="text-[16px] !text-[22px]" />
      </div>
      <div className="flex-1 min-w-0 font-label-md text-label-md text-ink-600">{label}</div>
      <div className="text-right">
        <div className="font-headline-md text-headline-md text-ink-900 tabular-nums">{value}</div>
        <div className="font-label-sm text-label-sm text-ink-600">{hint}</div>
      </div>
    </div>
  )
}

export default function StatTiles({ d }) {
  return (
    <section className="grid grid-cols-1 md:grid-cols-3 gap-3" aria-label="Summary" aria-live="polite">
      {!d ? (<><div className="skeleton h-[76px]" /><div className="skeleton h-[76px]" /><div className="skeleton h-[76px]" /></>) : (<>
        <Tile icon="account_balance_wallet" label="Total owed" value={rupees(d.total_outstanding)} hint={plural(d.customers_owing, 'customer')} wrap="bg-surface border border-hairline ambient-card" iconWrap="bg-sunken text-ink-600" />
        <Tile icon="schedule" label="Overdue 7+ days" value={rupees(d.overdue_amount)} hint={plural(d.overdue_count, 'customer')} wrap="bg-gold-100" iconWrap="bg-surface text-warning" />
        <Tile icon="mark_chat_read" label="Waiting for approval" value={String(d.pending_approvals)} hint={d.pending_approvals > 0 ? 'Ready to send' : 'All caught up'} wrap="bg-tea-100" iconWrap="bg-surface text-primary" />
      </>)}
    </section>
  )
}
