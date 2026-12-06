import Panel, { INPUT, LABEL } from './Panel'
import Icon from '../Icon'
import { useSettings, cap } from '../../store/settings'

const TONE = { error: 'bg-error-bg text-error', ok: 'bg-success-bg text-success', '': 'bg-tea-50 text-ink-900' }
const BTN = 'min-h-[44px] px-4 rounded-xl bg-tea-100 text-primary font-label-lg text-label-lg inline-flex items-center gap-2'

export default function Wake() {
  const d = useSettings((s) => s.draft), prefixes = useSettings((s) => s.cfg.wake_prefixes), edit = useSettings((s) => s.edit)
  const wake = useSettings((s) => s.wake), checkBusy = useSettings((s) => s.checkBusy), micBusy = useSettings((s) => s.micBusy)
  const checkWake = useSettings((s) => s.checkWake), testMic = useSettings((s) => s.testMic)
  const name = d.wake_name.trim()
  return (
    <Panel id="sec-wake" headingId="h-wake" icon="record_voice_over" title="Wake phrase" subtitle="The counter stays asleep until it hears this phrase.">
      <div className="rounded-2xl bg-ink-900 text-white px-5 py-4 flex items-center justify-between gap-3">
        <div><div className="text-label-sm text-ink-400">Say this to start</div>
          <div className="font-headline-md text-headline-md mt-0.5">“<span aria-live="polite">{cap(d.wake_prefix) + ' '}<span className="text-secondary-container">{name || '…'}</span></span>”</div></div>
        <Icon name="graphic_eq" className="text-secondary-container text-[32px]" />
      </div>
      <div className="grid gap-4 sm:grid-cols-2 mt-4">
        <div><label className={LABEL} htmlFor="wakePrefix">Greeting</label>
          <select id="wakePrefix" className={INPUT} value={d.wake_prefix} onChange={(e) => edit('wake_prefix', e.target.value)}>
            {prefixes.map((p) => <option key={p} value={p}>{cap(p)}</option>)}
          </select></div>
        <div><label className={LABEL} htmlFor="wakeName">Name (English letters)</label>
          <input type="text" id="wakeName" maxLength={20} autoComplete="off" placeholder="Pant" className={INPUT} value={d.wake_name} onChange={(e) => edit('wake_name', e.target.value)} /></div>
        <div className="sm:col-span-2"><label className={LABEL} htmlFor="wakeSounds">Also sounds like (optional)</label>
          <input type="text" id="wakeSounds" maxLength={80} autoComplete="off" placeholder="paint, punt, point" className={INPUT} value={d.wake_sounds} onChange={(e) => edit('wake_sounds', e.target.value)} />
          <p className="text-label-sm text-ink-600 mt-1">Other ways the name can be heard in your accent, separated by commas. Needed if the name is not an English word (for Munim try: mooney, moony).</p></div>
      </div>
      <div className="flex flex-wrap gap-2.5 mt-4">
        <button type="button" className={BTN} onClick={checkWake} disabled={checkBusy}><Icon name="spellcheck" className="text-[20px]" />Check phrase</button>
        <button type="button" className={BTN} onClick={testMic} disabled={micBusy}><Icon name="mic" className="text-[20px]" />Test with my mic</button>
      </div>
      <div role="status" aria-live="polite" hidden={!wake.msg} className={`mt-3 rounded-xl px-3.5 py-3 text-label-md ${TONE[wake.tone]}`}>{wake.msg}</div>
      <p className="text-label-sm text-ink-600 mt-3">Short, clear names work best. Applies from the next Start counter.</p>
    </Panel>
  )
}
