import Icon from '../Icon'
import { useCounter, counterActions } from '../../store/counter'

/** Reconnecting / stopped banner. The live region stays mounted so changes are announced. */
export default function Banner() {
  const banner = useCounter((s) => s.banner)
  let cls = 'hidden', body = null
  if (banner?.kind === 'reconnecting') {
    cls = 'bg-warning-bg border border-secondary-container/40 rounded-xl p-3.5 flex items-center gap-3'
    body = (
      <>
        <span className="relative flex h-3 w-3 shrink-0" aria-hidden="true">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-secondary-container opacity-75" />
          <span className="relative inline-flex rounded-full h-3 w-3 bg-warning" />
        </span>
        <p className="font-body-md-medium text-body-md-medium text-on-secondary-fixed">{`Connection lost. Reconnecting… attempt ${banner.n} of 5`}</p>
      </>
    )
  } else if (banner?.kind === 'stopped') {
    cls = 'bg-surface border border-hairline rounded-xl p-3.5 ambient-card space-y-3'
    body = (
      <>
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-full bg-sunken text-ink-600 flex items-center justify-center shrink-0"><Icon name="wifi_off" /></div>
          <div>
            <h2 className="font-title-sm text-title-sm text-ink-900">Counter stopped</h2>
            <p className="font-label-md text-label-md text-ink-600">The connection could not be restored.</p>
          </div>
        </div>
        <button type="button" onClick={counterActions.startAgain}
          className="w-full h-11 rounded-xl bg-primary-container text-on-primary font-label-lg text-label-lg flex items-center justify-center gap-2 active:scale-95 transition-all duration-150">
          <Icon name="mic" className="text-[20px]" /><span>Start again</span>
        </button>
      </>
    )
  }
  return <div role="status" aria-live="polite" className={cls}>{body}</div>
}
