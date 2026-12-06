import { create } from 'zustand'
import { get, post } from '../lib/api'
import { toast } from './toast'
import { useAuth } from './auth'

const initial = {
  overview: null, pending: [], outbox: [], languages: {},
  filter: 'owing', search: '',
  status: 'idle', error: '', updatedAt: null, refreshError: '', refreshing: false,
  ledger: { open: false, customer: null, entries: [], loading: false, error: '' },
  deciding: {},            // pending id -> { action: 'approve'|'reject', error: '' }
  summarizing: false, reminding: false,
}

let loading = false
let langsLoaded = false
let ledgerToken = 0

/** WhatsApp click-to-chat: open the prepared window (or a new one) at the wa.me link. */
function openWhatsApp(url, popup) {
  if (popup) popup.location.href = url; else window.open(url, '_blank')
}

export function visibleCustomers(customers, filter, search) {
  const q = search.trim().toLowerCase()
  return (customers || []).filter((c) => {
    if (q && !c.name.toLowerCase().includes(q)) return false
    if (filter === 'owing') return c.balance > 0
    if (filter === 'overdue') return c.status === 'overdue' || c.status === 'critical'
    if (filter === 'limit') return c.over_limit
    return true
  })
}

export const useDues = create((set, getState) => ({
  ...initial,

  reset: () => { loading = false; ledgerToken++; set({ ...initial, ledger: { ...initial.ledger }, deciding: {} }) },

  loadLanguages: async () => {
    if (langsLoaded) return
    try {
      const c = await get('/api/config')
      const m = {}
      for (const l of c.languages || []) m[l.code] = l.name
      langsLoaded = true
      set({ languages: m })
    } catch { /* fall back to the code */ }
  },

  load: async () => {
    if (loading) return
    loading = true
    set((s) => ({ refreshing: true, status: s.status === 'idle' ? 'loading' : s.status }))
    try {
      const [dues, pend] = await Promise.all([get('/api/dues'), get('/api/pending')])
      if (dues.shop) useAuth.getState().patchMe({ shop: dues.shop })
      set((s) => {
        const busy = Object.keys(s.deciding).length > 0   // keep approval cards stable while approve/reject is in flight
        return {
          overview: dues, status: 'ready', error: '', refreshError: '', updatedAt: new Date(),
          pending: busy ? s.pending : pend.pending, outbox: pend.outbox,
        }
      })
    } catch (err) {
      if (getState().overview) set({ refreshError: err.message })
      else set({ status: 'error', error: err.message })
    } finally {
      loading = false
      set({ refreshing: false })
    }
  },

  setFilter: (filter) => set({ filter }),
  setSearch: (search) => set({ search }),

  openLedger: async (c) => {
    const token = ++ledgerToken
    set({ ledger: { open: true, customer: c, entries: [], loading: true, error: '' } })
    try {
      const d = await get(`/api/customers/${c.id}/ledger`)
      if (token === ledgerToken) set((s) => ({ ledger: { ...s.ledger, entries: d.entries || [], loading: false } }))
    } catch (err) {
      if (token === ledgerToken) set((s) => ({ ledger: { ...s.ledger, loading: false, error: err.message } }))
    }
  },
  closeLedger: () => { ledgerToken++; set((s) => ({ ledger: { ...s.ledger, open: false } })) },

  decide: async (id, approve) => {
    set((s) => ({ deciding: { ...s.deciding, [id]: { action: approve ? 'approve' : 'reject', error: '' } } }))
    const done = () => set((s) => { const d = { ...s.deciding }; delete d[id]; return { deciding: d } })
    try {
      await post(`/api/pending/${id}`, { approve })
      toast(approve ? 'Approved. Tap Send on WhatsApp under Messages below.' : 'Rejected')
      set((s) => ({ pending: s.pending.filter((p) => p.id !== id) }))
      done()
      getState().load()
    } catch (e) {
      set((s) => ({ deciding: { ...s.deciding, [id]: { action: null, error: e.message } } }))
    }
  },

  markSent: async (id) => {
    try { await post(`/api/outbox/${id}/sent`) } catch { /* the message was still opened */ }
    getState().load()
  },

  /** Send an outbox item through WhatsApp; marks queued ones as sent. */
  sendOutbox: (o) => {
    openWhatsApp(o.whatsapp_url)
    if (o.status !== 'sent') getState().markSent(o.id)
  },

  sendSummary: async () => {
    const w = window.open('about:blank', '_blank')   // opened now so the browser does not block it after the request
    set({ summarizing: true })
    try {
      const d = await get('/api/summary')
      openWhatsApp(d.whatsapp_url, w)
      toast('WhatsApp opened with your summary. Tap Send there.')
    } catch (e) { if (w) w.close(); toast(e.message, true) }
    set({ summarizing: false })
  },

  remindCustomer: async (c) => {
    const w = window.open('about:blank', '_blank')
    set({ reminding: true })
    try {
      const r = await post(`/api/customers/${c.id}/reminder`)
      openWhatsApp(r.whatsapp_url, w)
      toast(r.has_number ? 'WhatsApp opened. Tap Send there.' : 'No number saved: pick the contact in WhatsApp, then tap Send.')
      getState().markSent(r.id)
    } catch (e) { if (w) w.close(); toast(e.message, true) }
    set({ reminding: false })
  },
}))
