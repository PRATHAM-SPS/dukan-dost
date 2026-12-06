// Thin fetch wrapper used by every store. Errors are always ApiError with a message that is safe to show.
import { useAuth } from '../store/auth'

export const HDR = { 'X-Requested-With': 'dashboard' }

export class ApiError extends Error {
  constructor(message, status) { super(message); this.status = status }
}

export async function request(url, opts) {
  let r
  try { r = await fetch(url, opts) } catch { throw new ApiError("Can't reach your shop. Check the connection and try again.", 0) }
  if (r.status === 401 && !url.startsWith('/api/auth/')) {
    useAuth.getState().expire()           // the route guard sends the user to /login
    throw new ApiError('Please log in again.', 401)
  }
  const d = await r.json().catch(() => ({}))
  if (!r.ok) throw new ApiError(d.error || d.detail || 'Something went wrong. Please try again.', r.status)
  return d
}

const withBody = (method) => (url, body) =>
  request(url, { method, headers: { ...HDR, 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) })

export const get = (url) => request(url)
export const post = withBody('POST')
export const put = withBody('PUT')
export const del = (url) => request(url, { method: 'DELETE', headers: HDR })
/** POST raw bytes (a JPEG or raw PCM audio). */
export const postBlob = (url, blob, type = 'image/jpeg') =>
  request(url, { method: 'POST', headers: { ...HDR, 'Content-Type': type }, body: blob })

export const rupees = (n) => '₹' + Number(n || 0).toLocaleString('en-IN')
export const initials = (s) => (String(s || '?').trim()[0] || '?').toUpperCase()
