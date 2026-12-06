import StatusPill from './StatusPill'
import Banner from './Banner'
import CameraView from './CameraView'
import BlockedCard from './BlockedCard'
import Controls from './Controls'
import { useCounter } from '../../store/counter'

export default function CameraSection() {
  const hasCamera = useCounter((s) => s.hasCamera)
  return (
    <section className="space-y-2" aria-label="Shop camera and counter controls">
      <div className="flex items-center justify-between">
        <StatusPill />
        <span className="font-label-sm text-label-sm text-ink-600">{hasCamera ? 'Shop camera' : 'Voice counter · no camera'}</span>
      </div>
      <Banner />
      <div className="bg-surface rounded-xl border border-hairline ambient-card p-3.5 space-y-3.5">
        {hasCamera && <CameraView />}
        {hasCamera && <BlockedCard />}
        <Controls />
      </div>
    </section>
  )
}
