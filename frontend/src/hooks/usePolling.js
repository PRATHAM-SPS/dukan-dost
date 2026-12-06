import { useEffect, useRef } from 'react'

/** Calls fn every `ms` while the tab is visible; calls it again when the tab becomes visible. Cleans up on unmount. */
export default function usePolling(fn, ms = 15000) {
  const ref = useRef(fn)
  useEffect(() => { ref.current = fn })
  useEffect(() => {
    const id = setInterval(() => { if (!document.hidden) ref.current() }, ms)
    const onVis = () => { if (!document.hidden) ref.current() }
    document.addEventListener('visibilitychange', onVis)
    return () => { clearInterval(id); document.removeEventListener('visibilitychange', onVis) }
  }, [ms])
}
