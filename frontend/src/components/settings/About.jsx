import Panel from './Panel'
import { useSettings } from '../../store/settings'

export default function About() {
  const wake = useSettings((s) => s.cfg.wake), secs = useSettings((s) => s.cfg.sleep_after_secs)
  return (
    <Panel id="sec-about" headingId="h-about" icon="info" title="About" subtitle="How your assistant is set up right now.">
      <dl className="divide-y divide-hairline text-body-md">
        <div className="flex justify-between gap-4 py-3"><dt className="text-ink-600">Wake phrase</dt><dd className="font-semibold text-right">{`“${wake.phrase}”`}</dd></div>
        <div className="flex justify-between gap-4 py-3"><dt className="text-ink-600">Goes back to sleep after</dt><dd className="font-semibold text-right">{`${secs} quiet seconds`}</dd></div>
      </dl>
      <p className="text-label-sm text-ink-600 mt-2">Changes to language, voice and wake phrase apply from the next Start counter.</p>
    </Panel>
  )
}
