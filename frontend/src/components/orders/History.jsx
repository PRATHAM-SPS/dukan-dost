import OrderCard from './OrderCard'

export default function History({ orders, loaded }) {
  const done = orders.filter((o) => o.status !== 'awaiting_otp' && o.status !== 'calling')
  return (
    <section aria-labelledby="histHead">
      <h2 id="histHead" className="font-title-sm text-title-sm mb-3">History</h2>
      <div className="space-y-3" aria-live="polite">
        {!loaded ? <div className="skeleton h-24" />
          : done.length ? done.map((o) => <OrderCard key={o.id} o={o} />)
          : <p className="bg-surface border border-hairline rounded-xl p-5 text-center text-ink-600">No orders yet. Say “atta khatam ho gaya” at the counter and your assistant will offer to order it from your dealer.</p>}
      </div>
    </section>
  )
}
