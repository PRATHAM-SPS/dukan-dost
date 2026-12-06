import { useEffect } from 'react'
import { useOrders, openEvents, closeEvents } from '../store/orders'

/** Loads orders, opens the live event stream and polls every 8s while the tab is visible. */
export default function useOrdersFeed() {
  useEffect(() => {
    const { load } = useOrders.getState()
    load()
    openEvents()
    const t = setInterval(() => { if (!document.hidden) load() }, 8000)
    return () => { clearInterval(t); closeEvents() }
  }, [])
}
