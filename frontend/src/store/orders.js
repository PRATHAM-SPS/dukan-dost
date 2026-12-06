import { create } from 'zustand'
import { get } from '../lib/api'
import { toast } from './toast'

export const STATUS = {
  awaiting_otp: ['Waiting for your OTP', 'bg-warning-bg text-warning', 'key'],
  calling: ['Calling dealer', 'bg-tea-100 text-primary', 'call'],
  ordered: ['Ordered', 'bg-success-bg text-success', 'check_circle'],
  not_ordered: ['Not ordered', 'bg-error-bg text-error', 'cancel'],
  no_answer: ['No answer', 'bg-warning-bg text-warning', 'phone_missed'],
  failed: ['Failed', 'bg-error-bg text-error', 'error'],
  cancelled: ['Cancelled', 'bg-sunken text-ink-600', 'block'],
}

export const useOrders = create((set, getState) => ({
  orders: [], calling: null, loaded: false, error: '',
  liveId: null, talk: [],

  async load() {
    try {
      const data = await get('/api/orders')
      const orders = data.orders
      const live = orders.find((x) => x.status === 'calling' || x.status === 'awaiting_otp')
      const s = getState()
      const reset = live ? s.liveId !== live.id : false
      set({
        orders, calling: data.calling || null, loaded: true, error: '',
        liveId: live ? live.id : null,
        talk: !live || reset ? [] : s.talk,
      })
    } catch (e) {
      set({ error: e.message })
      toast(e.message, true)
    }
  },

  handleEvent(ev) {
    if (!ev || ev.type !== 'dealer_call') return
    if (ev.state === 'transcript') {
      set((s) => ({ talk: [...s.talk, { role: ev.role, text: ev.text }] }))
      return
    }
    if (ev.state === 'ended') {
      toast(ev.order.status === 'ordered' ? `Ordered from ${ev.order.dealer}.` : `${ev.order.dealer}: ${(STATUS[ev.order.status] || [''])[0]}.`)
    }
    getState().load()
  },
}))

// Module-level EventSource, ref-counted so StrictMode mount/unmount/mount is safe.
let es = null, users = 0
export function openEvents() {
  users++
  if (es) return
  es = new EventSource('/api/events')
  es.onmessage = (m) => {
    let ev
    try { ev = JSON.parse(m.data) } catch { return }
    useOrders.getState().handleEvent(ev)
  }
}
export function closeEvents() {
  users = Math.max(0, users - 1)
  if (users === 0 && es) { es.close(); es = null }
}
