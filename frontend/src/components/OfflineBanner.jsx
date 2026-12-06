import { useEffect, useState } from 'react'

export default function OfflineBanner() {
  const [online, setOnline] = useState(navigator.onLine)
  useEffect(() => {
    const on = () => setOnline(true), off = () => setOnline(false)
    addEventListener('online', on); addEventListener('offline', off)
    return () => { removeEventListener('online', on); removeEventListener('offline', off) }
  }, [])
  if (online) return null
  return <div role="alert" className="sticky top-0 z-[60] bg-gold-100 text-warning text-center font-label-lg text-[13.5px] px-4 py-2">You're offline. Changes will not save until the connection is back.</div>
}
