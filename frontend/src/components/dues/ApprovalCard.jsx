import { chipBase } from './shared'
import { useDues } from '../../store/dues'

export default function ApprovalCard({ p }) {
  const lang = useDues((s) => s.languages[p.language]) || p.language
  const st = useDues((s) => s.deciding[p.id])
  const decide = useDues((s) => s.decide)
  const busy = !!(st && st.action)
  const isRem = p.kind === 'reminder'
  return (
    <div className="bg-surface border border-hairline rounded-xl p-4 ambient-card">
      <div className="flex flex-wrap items-center gap-2">
        <span className={chipBase + ' ' + (isRem ? 'bg-tea-100 text-primary' : 'bg-gold-100 text-warning')}>{isRem ? 'Reminder' : 'Supplier order'}</span>
        <span className="font-label-md text-label-md text-ink-600">{`to ${p.target_name} · ${lang}`}</span>
      </div>
      <div className="mt-3 bg-sunken rounded-xl p-3 whitespace-pre-wrap break-words font-body-md text-body-md">{p.message}</div>
      <div className="flex gap-2 mt-3">
        <button type="button" disabled={busy} onClick={() => decide(p.id, false)}
          className="flex-1 min-h-[48px] rounded-xl font-label-lg text-label-lg bg-surface border border-strong-border text-ink-900">
          {st && st.action === 'reject' ? 'Rejecting…' : 'Reject'}
        </button>
        <button type="button" disabled={busy} onClick={() => decide(p.id, true)}
          className="flex-1 min-h-[48px] rounded-xl font-label-lg text-label-lg bg-primary-container text-on-primary">
          {st && st.action === 'approve' ? 'Sending…' : 'Approve and send'}
        </button>
      </div>
      <p className="text-error font-label-md text-label-md mt-2" role="alert" hidden={!(st && st.error)}>{st ? st.error : ''}</p>
    </div>
  )
}
