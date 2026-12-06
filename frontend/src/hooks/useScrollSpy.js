import { useEffect, useState, useCallback } from 'react'

export function goto(id) {
  const e = document.getElementById(id)
  if (e) e.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' })
}

/** Returns the id of the section currently under the sticky header. Re-measures when `ready` flips (content height changes). */
export function useScrollSpy(ids, ready) {
  const [cur, setCur] = useState(ids[0])
  const spy = useCallback(() => {
    let c = ids[0]
    for (const id of ids) { const e = document.getElementById(id); if (e && e.getBoundingClientRect().top <= 160) c = id }
    if (innerHeight + scrollY >= document.documentElement.scrollHeight - 4) c = ids[ids.length - 1]
    setCur(c)
  }, [ids])
  useEffect(() => {
    spy()
    addEventListener('scroll', spy, { passive: true }); addEventListener('resize', spy)
    return () => { removeEventListener('scroll', spy); removeEventListener('resize', spy) }
  }, [spy, ready])
  return cur
}
