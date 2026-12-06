export default function CallingNotReady({ calling }) {
  if (!calling || calling.ready) return null
  return (
    <div className="rounded-xl bg-warning-bg text-warning p-3.5 font-label-md text-label-md">
      Phone ordering is switched off in this version, so the assistant cannot call dealers yet. Everything else works as usual.
    </div>
  )
}
