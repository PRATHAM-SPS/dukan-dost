import Icon from '../Icon'
import { useCounter, counterActions } from '../../store/counter'

const CALL_BASE = 'w-full h-12 rounded-xl font-label-lg text-label-lg flex items-center justify-center gap-2 active:scale-95 transition-all duration-150 disabled:opacity-60 disabled:active:scale-100 '

function CallButton() {
  const call = useCounter((s) => s.call)
  const inCall = call === 'standby' || call === 'listening'
  const busy = call === 'connecting'
  return (
    <button type="button" disabled={busy} onClick={counterActions.toggleCall}
      className={CALL_BASE + (inCall ? 'bg-error text-on-error' : 'bg-primary-container text-on-primary')}>
      <Icon name={inCall ? 'stop_circle' : 'mic'} className="text-[20px]" />
      <span>{inCall ? 'Stop counter' : busy ? 'Connecting…' : 'Start counter'}</span>
    </button>
  )
}

function ModeSwitch() {
  const mode = useCounter((s) => s.mode)
  const locked = useCounter((s) => s.modeLocked)
  const opts = [['live', 'Premium', 'Faster & smarter'], ['economy', 'Economy', 'Saves data']]
  return (
    <div className="cnt-seg bg-sunken p-1 rounded-full grid grid-cols-2 gap-1" role="group" aria-label="Voice mode">
      {opts.map(([m, name, sub]) => (
        <button key={m} type="button" disabled={locked} aria-pressed={mode === m} onClick={() => counterActions.setMode(m)}
          className="rounded-full py-1.5 px-3 flex flex-col items-center justify-center text-ink-600 transition-all duration-150">
          <span className="font-label-md text-label-md">{name}</span>
          <span className="sub font-label-sm text-label-sm text-ink-400">{sub}</span>
        </button>
      ))}
    </div>
  )
}

export default function Controls() {
  const hasCamera = useCounter((s) => s.hasCamera)
  const call = useCounter((s) => s.call)
  const scanBusy = useCounter((s) => s.scanBusy)
  const phrase = useCounter((s) => s.phrase)
  const assistant = useCounter((s) => s.assistant)
  return (
    <>
      <div className="space-y-2.5">
        <CallButton />
        <div className={`grid ${hasCamera ? 'grid-cols-2' : 'grid-cols-1'} gap-2.5`}>
          <button type="button" disabled={call !== 'standby'} onClick={counterActions.wake}
            className="h-12 rounded-xl bg-tea-100 text-primary font-label-lg text-label-lg flex items-center justify-center gap-1.5 hover:bg-tea-50 active:scale-95 transition-all duration-150 disabled:opacity-50 disabled:active:scale-100">
            <Icon name="record_voice_over" className="text-[18px]" /><span>Wake now</span>
          </button>
          {hasCamera && (
            <button type="button" disabled={scanBusy} onClick={counterActions.scan}
              className="h-12 rounded-xl border border-strong-border bg-surface text-ink-900 font-label-lg text-label-lg flex items-center justify-center gap-1.5 hover:bg-tea-50 active:scale-95 transition-all duration-150 disabled:opacity-50">
              <Icon name="face" className="text-[18px]" /><span>Who is this?</span>
            </button>
          )}
        </div>
      </div>
      <ModeSwitch />
      <p className="font-label-sm text-label-sm text-ink-600 text-center px-1">
        Say <b className="text-ink-900 font-label-md">{`“${phrase}”`}</b>, then{' '}
        <span className="text-primary font-label-md">{hasCamera ? '“ye dekho, isper kitna udhaar hai”' : '“Ramesh ko 500 udhaar”'}</span>.{' '}
        <span>{assistant}</span> stays asleep until then. Say “bas, dhanyavaad” to finish.
      </p>
    </>
  )
}
