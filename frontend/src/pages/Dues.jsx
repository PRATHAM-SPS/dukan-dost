import { useEffect, useMemo, useRef } from 'react'
import AppShell from '../components/AppShell'
import Icon from '../components/Icon'
import StatTiles from '../components/dues/StatTiles'
import AgingBar from '../components/dues/AgingBar'
import ApprovalCard from '../components/dues/ApprovalCard'
import CustomerList from '../components/dues/CustomerList'
import OutboxList from '../components/dues/OutboxList'
import LedgerDialog from '../components/dues/LedgerDialog'
import usePolling from '../hooks/usePolling'
import { useDues, visibleCustomers } from '../store/dues'

const FILTERS = [['owing', 'Owing'], ['overdue', 'Overdue'], ['limit', 'Over limit'], ['all', 'All']]

export default function Dues() {
  const s = useDues()
  const { overview, pending, outbox, status, filter, search, refreshing, summarizing } = s
  const searchRef = useRef(null)

  const refresh = () => useDues.getState().load()
  useEffect(() => {
    const st = useDues.getState()
    st.loadLanguages().then(st.load)
    return () => st.reset()
  }, [])
  usePolling(refresh, 15000)

  const list = useMemo(() => visibleCustomers(overview && overview.customers, filter, search), [overview, filter, search])
  const loaded = !!overview
  const updated = status === 'error' ? 'Could not load'
    : loaded ? (s.refreshError ? "Couldn't refresh: " + s.refreshError
      : 'Updated ' + s.updatedAt.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }))
    : 'Loading…'

  return (
    <AppShell>
      <main className="max-w-6xl mx-auto px-margin md:px-margin-desktop pt-5 space-y-5">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h1 className="font-headline-md text-headline-md text-ink-900">Dues</h1>
            <p className="font-label-sm text-label-sm text-ink-600" aria-live="polite">{updated}</p>
          </div>
          <div className="flex items-center gap-2">
            <button type="button" disabled={summarizing} onClick={s.sendSummary}
              className="min-h-[44px] px-3 rounded-xl bg-primary-container text-on-primary font-label-lg text-label-lg inline-flex items-center gap-1.5">
              <Icon name="send" className="text-[20px]" /><span className="hidden sm:inline">Send summary to my WhatsApp</span><span className="sm:hidden">Summary</span>
            </button>
            <button type="button" aria-label="Refresh" disabled={refreshing} aria-busy={refreshing} onClick={refresh}
              className="w-11 h-11 rounded-xl bg-surface border border-hairline ambient-card flex items-center justify-center text-ink-900">
              <Icon name="refresh" className={refreshing ? 'animate-spin motion-reduce:animate-none' : ''} />
            </button>
          </div>
        </div>

        <section hidden={status !== 'error'} className="bg-error-bg border border-hairline rounded-xl p-5 text-center" role="alert">
          <Icon name="cloud_off" className="text-error text-[32px]" />
          <h2 className="font-title-sm text-title-sm text-ink-900 mt-1">Can't reach your shop</h2>
          <p className="font-body-md text-body-md text-ink-600 mt-1">{s.error || 'Check the connection and try again.'}</p>
          <button type="button" onClick={refresh} className="mt-3 min-h-[44px] px-5 rounded-xl bg-primary-container text-on-primary font-label-lg text-label-lg">Retry</button>
        </section>

        <div hidden={status === 'error'} className="space-y-5">
          <StatTiles d={overview} />

          <section hidden={!loaded || overview.customers_owing > 0} className="bg-success-bg rounded-xl p-5 flex items-center gap-3">
            <Icon name="check_circle" fill className="text-success text-[32px]" />
            <div>
              <h2 className="font-title-sm text-title-sm text-ink-900">Dues all clear</h2>
              <p className="font-body-md text-body-md text-ink-600">Nobody owes you anything right now.</p>
            </div>
          </section>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-5 items-start">
            <AgingBar d={overview} />
            <section hidden={pending.length === 0} aria-labelledby="apprHead">
              <h2 id="apprHead" className="font-title-sm text-title-sm mb-3">Waiting for your approval</h2>
              <div className="space-y-3" aria-live="polite">
                {pending.map((p) => <ApprovalCard key={p.id} p={p} />)}
              </div>
            </section>
          </div>

          <section aria-labelledby="custHead">
            <h2 id="custHead" className="font-title-sm text-title-sm mb-3">Customers</h2>
            <div className="relative">
              <Icon name="search" className="absolute left-3 top-1/2 -translate-y-1/2 text-ink-400 pointer-events-none" />
              <input ref={searchRef} type="search" placeholder="Search customer name" aria-label="Search customer" value={search}
                onChange={(e) => s.setSearch(e.target.value)}
                className="w-full min-h-[48px] pl-11 pr-3 rounded-xl bg-surface border border-hairline text-body-md" />
            </div>
            <div className="flex flex-wrap gap-2 mt-3" role="group" aria-label="Filter customers">
              {FILTERS.map(([k, label]) => {
                const on = filter === k
                return (
                  <button key={k} type="button" aria-pressed={on} onClick={() => s.setFilter(k)}
                    className={'chip min-h-[44px] px-4 rounded-full border font-label-md text-label-md ' + (on ? 'bg-tea-100 text-primary border-primary-container' : 'bg-surface text-ink-900 border-hairline')}>{label}</button>
                )
              })}
            </div>
            <CustomerList list={list} loading={!loaded} onOpen={s.openLedger}
              onClear={() => { s.setSearch(''); searchRef.current && searchRef.current.focus() }} />
          </section>

          <OutboxList outbox={outbox} loading={!loaded} />
        </div>
      </main>
      <LedgerDialog />
    </AppShell>
  )
}
