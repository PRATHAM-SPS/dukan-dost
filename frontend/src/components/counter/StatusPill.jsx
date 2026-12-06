import Icon from '../Icon'
import { useCounter } from '../../store/counter'

const BASE = 'inline-flex items-center gap-2 px-3 py-1 rounded-full font-label-sm text-label-sm '

function Ping({ color }) {
  return (
    <span className="relative flex h-2.5 w-2.5" aria-hidden="true">
      <span className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${color}`} />
      <span className={`relative inline-flex rounded-full h-2.5 w-2.5 ${color}`} />
    </span>
  )
}

export default function StatusPill() {
  const call = useCounter((s) => s.call)
  const phrase = useCounter((s) => s.phrase)
  let colors, lead, text
  if (call === 'standby') { colors = 'bg-gold-100 text-warning'; lead = <Icon name="dark_mode" className="text-[16px]" />; text = `Standby · say “${phrase}”` }
  else if (call === 'listening') { colors = 'bg-success-bg text-success'; lead = <Ping color="bg-success" />; text = 'Listening…' }
  else if (call === 'connecting' || call === 'reconnecting') {
    colors = 'bg-gold-100 text-warning'; lead = <span className="w-2 h-2 rounded-full bg-warning animate-pulse" aria-hidden="true" />
    text = call === 'connecting' ? 'Connecting…' : 'Reconnecting…'
  } else { colors = 'bg-sunken text-ink-600'; lead = <span className="w-2 h-2 rounded-full bg-ink-400" aria-hidden="true" />; text = 'Counter is off' }
  return (
    <span role="status" aria-live="polite" className={BASE + colors}>{lead}<span>{text}</span></span>
  )
}
