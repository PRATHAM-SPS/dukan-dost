import { memo } from 'react'
import Icon from '../Icon'
import { rupees, initials } from '../../lib/api'
import { STATUS, chipBase, plural } from './shared'

const Row = memo(function Row({ c, onOpen }) {
  const st = STATUS[c.status] || STATUS.ok
  let stText = st.label
  if (c.days != null && c.status !== 'clear') stText += ` · ${plural(c.days, 'day')}`
  return (
    <button type="button" aria-label={`Open ledger for ${c.name}`} onClick={() => onOpen(c)}
      className="w-full min-h-[64px] px-4 py-3 flex items-center gap-3 text-left bg-surface hover:bg-tea-50">
      <div className="w-10 h-10 rounded-full bg-gold-100 text-warning flex items-center justify-center font-title-sm text-title-sm shrink-0" aria-hidden="true">{initials(c.name)}</div>
      <div className="flex-1 min-w-0">
        <div className="font-label-lg text-label-lg truncate">{c.name}</div>
        <div className="font-label-sm text-label-sm text-ink-600 truncate">{c.phone || ''}</div>
      </div>
      <div className="text-right shrink-0">
        <div className="font-title-sm text-title-sm tabular-nums">{rupees(c.balance)}</div>
        <div className="flex flex-wrap justify-end gap-1.5 mt-1">
          <span className={chipBase + ' ' + st.cls}><Icon name={st.icon} className="text-[16px]" />{stText}</span>
          {c.over_limit && <span className={chipBase + ' bg-error-bg text-error'}><Icon name="block" className="text-[16px]" />Over limit</span>}
        </div>
      </div>
    </button>
  )
})

/** Rows card (or skeletons while loading) plus the "No customers match" state. */
export default function CustomerList({ list, loading, onOpen, onClear }) {
  const empty = !loading && list.length === 0
  return (
    <>
      <div hidden={empty} className="mt-3 bg-surface border border-hairline rounded-xl ambient-card divide-y divide-hairline overflow-hidden" aria-live="polite">
        {loading
          ? [0, 1, 2].map((i) => <div key={i} className="p-4"><div className="skeleton h-12" /></div>)
          : list.map((c) => <Row key={c.id} c={c} onOpen={onOpen} />)}
      </div>
      <div hidden={!empty} className="mt-3 bg-surface border border-hairline rounded-xl p-5 text-center">
        <Icon name="search_off" className="text-ink-400 text-[32px]" />
        <h3 className="font-title-sm text-title-sm mt-1">No customers match</h3>
        <p className="text-ink-600 font-body-md text-body-md">Try a different name or filter.</p>
        <button type="button" onClick={onClear} className="mt-3 min-h-[44px] px-5 rounded-xl bg-surface border border-strong-border font-label-lg text-label-lg">Clear search</button>
      </div>
    </>
  )
}
