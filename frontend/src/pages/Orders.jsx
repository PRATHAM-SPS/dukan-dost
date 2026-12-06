import AppShell from '../components/AppShell'
import CallingNotReady from '../components/orders/CallingNotReady'
import LiveCall from '../components/orders/LiveCall'
import History from '../components/orders/History'
import useOrdersFeed from '../hooks/useOrdersFeed'
import { useOrders } from '../store/orders'

export default function Orders() {
  useOrdersFeed()
  const { orders, calling, loaded, talk } = useOrders()
  const live = orders.find((x) => x.status === 'calling' || x.status === 'awaiting_otp')
  return (
    <AppShell>
      <main className="max-w-3xl mx-auto px-margin md:px-margin-desktop pt-5 space-y-5">
        <div>
          <h1 className="font-headline-md text-headline-md text-ink-900">Orders</h1>
          <p className="font-label-md text-label-md text-ink-600">Stock your assistant ordered from dealers by phone, and what each dealer said.</p>
        </div>
        <CallingNotReady calling={calling} />
        <LiveCall order={live} talk={talk} />
        <History orders={orders} loaded={loaded} />
      </main>
    </AppShell>
  )
}
