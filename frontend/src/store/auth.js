import { create } from 'zustand'
import { get, post } from '../lib/api'

/** Who is logged in. status: 'loading' (first check running) | 'authed' | 'guest'. */
export const useAuth = create((set, getState) => ({
  status: 'loading', me: null, expired: false,

  /** Run once at start: is there a valid session? */
  init: async () => {
    try { set({ me: await get('/api/auth/me'), status: 'authed' }) } catch { set({ me: null, status: 'guest' }) }
  },
  login: async (phone, password) => {
    await post('/api/auth/login', { phone, password })
    set({ me: await get('/api/auth/me'), status: 'authed', expired: false })
  },
  /** afterCreate runs once the account (and its cookie) exist but before the app switches to the logged-in view. */
  register: async (payload, afterCreate) => {
    await post('/api/auth/register', payload)
    if (afterCreate) { try { await afterCreate() } catch { /* a side step (e.g. the photo) must not undo the registration */ } }
    set({ me: await get('/api/auth/me'), status: 'authed', expired: false })
  },
  logout: async () => {
    try { await post('/api/auth/logout') } catch { /* the cookie is cleared server side; ignore network errors */ }
    set({ me: null, status: 'guest' })
  },
  /** The server answered 401: the session ended. */
  expire: () => { if (getState().status === 'authed') set({ me: null, status: 'guest', expired: true }) },
  /** After Settings changes the shop or owner name. */
  patchMe: (patch) => set((s) => ({ me: s.me ? { ...s.me, ...patch } : s.me })),
}))
