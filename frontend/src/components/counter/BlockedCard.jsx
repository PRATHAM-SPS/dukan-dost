import Icon from '../Icon'
import { useCounter, counterActions } from '../../store/counter'

const STEPS = ['Tap the lock icon in your browser bar', 'Set Camera permission to Allow', 'Reload this page']

export default function BlockedCard() {
  const camera = useCounter((s) => s.camera)
  const dismissed = useCounter((s) => s.blockedDismissed)
  if ((camera !== 'blocked' && camera !== 'missing') || dismissed) return null
  const denied = camera === 'blocked'
  return (
    <div className="bg-error-bg/50 border border-hairline rounded-xl p-3.5 space-y-3">
      <div className="flex items-center gap-3">
        <div className="w-11 h-11 rounded-xl bg-error-bg text-error flex items-center justify-center shrink-0"><Icon name="no_photography" /></div>
        <div>
          <h2 className="font-title-sm text-title-sm text-ink-900">{denied ? 'Camera is blocked' : 'No camera found'}</h2>
          <p className="font-label-md text-label-md text-ink-600">{denied ? 'Allow camera access to scan customers.' : 'Connect a camera, then reload this page to scan customers.'}</p>
        </div>
      </div>
      <ol className="bg-sunken rounded-xl p-3.5 space-y-2.5 font-label-md text-label-md text-ink-900">
        {STEPS.map((t, i) => (
          <li key={t} className="flex items-center gap-2.5">
            <span className="w-6 h-6 rounded-full bg-surface border border-hairline flex items-center justify-center shrink-0 font-label-sm text-label-sm">{i + 1}</span>
            <span>{t}</span>
          </li>
        ))}
      </ol>
      <div className="flex gap-2.5">
        <button type="button" onClick={() => location.reload()} className="flex-1 h-11 rounded-xl bg-primary-container text-on-primary font-label-lg text-label-lg active:scale-95 transition-all duration-150">Reload</button>
        <button type="button" onClick={counterActions.dismissBlocked} className="flex-1 h-11 rounded-xl border border-strong-border bg-surface text-ink-900 font-label-lg text-label-lg hover:bg-sunken active:scale-95 transition-all duration-150">Use without camera</button>
      </div>
    </div>
  )
}
