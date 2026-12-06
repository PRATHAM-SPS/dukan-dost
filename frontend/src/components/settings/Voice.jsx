import { useRef } from 'react'
import Panel from './Panel'
import Icon from '../Icon'
import Avatar from './Avatar'
import { useSettings, aname } from '../../store/settings'

const FILTERS = [['all', 'All'], ['female', 'Female'], ['male', 'Male']]

export default function Voice() {
  const voices = useSettings((s) => s.cfg.voices), voice = useSettings((s) => s.draft.voice), filter = useSettings((s) => s.filter)
  const title = useSettings((s) => `${s.draft.wake_name.trim() || aname(s.cfg)}'s voice`)
  const previewId = useSettings((s) => s.previewId), loading = useSettings((s) => s.previewLoading)
  const setFilter = useSettings((s) => s.setFilter), pickVoice = useSettings((s) => s.pickVoice), preview = useSettings((s) => s.preview)
  const radios = useRef({})
  const list = voices.filter((v) => filter === 'all' || v.gender === filter)
  const selectedShown = list.some((x) => x.id === voice)

  const onKey = (e, v) => {
    const d = ['ArrowDown', 'ArrowRight'].includes(e.key) ? 1 : ['ArrowUp', 'ArrowLeft'].includes(e.key) ? -1 : 0
    if (!d) return
    e.preventDefault()
    const n = list[(list.indexOf(v) + d + list.length) % list.length]
    pickVoice(n.id)
    const rb = radios.current[n.id]; if (rb) rb.focus()
  }

  return (
    <Panel id="sec-voice" headingId="voiceTitle" icon="graphic_eq" title={title} subtitle="Pick a voice that sounds natural to you.">
      <div className="inline-flex bg-sunken rounded-full p-1 gap-1" role="group" aria-label="Filter voices">
        {FILTERS.map(([g, label]) => (
          <button key={g} type="button" aria-pressed={filter === g} onClick={() => setFilter(g)}
            className={`min-h-[40px] px-4 rounded-full text-label-md font-semibold ${filter === g ? 'bg-surface text-ink-900 ambient-card' : 'text-ink-600'}`}>{label}</button>
        ))}
      </div>
      <div role="radiogroup" aria-labelledby="voiceTitle" className="grid grid-cols-2 sm:grid-cols-3 gap-3 mt-4 h-[360px] overflow-y-auto content-start p-1 -m-1 pr-1.5">
        {list.map((v, i) => {
          const on = v.id === voice, mine = previewId === v.id
          const state = mine ? (loading ? 'load' : 'stop') : 'play'
          return (
            <div key={v.id} className={`relative rounded-2xl border-2 transition ${on ? 'border-tea-600 bg-tea-50' : 'border-hairline bg-surface hover:border-strong-border'}`}>
              <button type="button" role="radio" aria-checked={on} tabIndex={on || (!selectedShown && i === 0) ? 0 : -1}
                ref={(el) => { if (el) radios.current[v.id] = el; else delete radios.current[v.id] }}
                onClick={() => pickVoice(v.id)} onKeyDown={(e) => onKey(e, v)}
                className="w-full min-h-[44px] flex flex-col items-center text-center gap-1 px-2 pt-3 pb-3 rounded-2xl">
                <span className="block w-[76px] h-[76px]"><Avatar gender={v.gender} on={on} /></span>
                <span className="block font-label-lg text-label-lg mt-1">{v.name}</span>
                <span className="block text-label-sm text-ink-600">{`${v.gender === 'female' ? 'Female' : 'Male'} · ${v.style}`}</span>
                <Icon name={on ? 'check_circle' : 'radio_button_unchecked'} className={`text-[20px] ${on ? 'text-primary fill' : 'text-ink-400'}`} />
              </button>
              <button type="button" disabled={state === 'load'} onClick={(e) => { e.stopPropagation(); preview(v) }}
                aria-label={v.name + (state === 'stop' ? ': stop preview' : ': play preview')}
                className={`absolute top-2 right-2 w-10 h-10 rounded-full flex items-center justify-center ${on ? 'bg-primary-container text-on-primary' : 'bg-surface border border-hairline text-primary'}`}>
                <Icon name={state === 'stop' ? 'stop' : state === 'load' ? 'hourglass_empty' : 'play_arrow'} fill />
              </button>
            </div>
          )
        })}
        {!list.length && <p className="text-label-md text-ink-600">No voices in this filter.</p>}
      </div>
      <p className="text-label-sm text-ink-600 mt-3">Tap the play button to hear a voice in your primary language, and tap a card to pick it. Works in both Premium and Economy mode. Preview uses Google's text-to-speech and is close to, not identical to, the live Premium voice.</p>
    </Panel>
  )
}
