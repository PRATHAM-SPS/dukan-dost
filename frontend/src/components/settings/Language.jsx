import Panel, { INPUT, LABEL } from './Panel'
import Icon from '../Icon'
import { useSettings, aname, langLabel } from '../../store/settings'

export default function Language() {
  const languages = useSettings((s) => s.cfg.languages), name = useSettings((s) => aname(s.cfg))
  const language = useSettings((s) => s.draft.language), edit = useSettings((s) => s.edit)
  const l = languages.find((x) => x.code === language), note = l && l.note ? l.note : ''
  return (
    <Panel id="sec-language" headingId="h-lang" icon="translate" title="Language" subtitle="Choose the language you speak most at the counter.">
      <label className={LABEL} htmlFor="lang">Primary language</label>
      <select id="lang" className={INPUT} value={language} onChange={(e) => edit('language', e.target.value)}>
        {languages.map((x) => <option key={x.code} value={x.code}>{langLabel(x, true)}</option>)}
      </select>
      <div className="mt-3 flex gap-2 rounded-xl bg-tea-50 text-ink-600 p-3 text-label-md"><Icon name="info" className="text-primary text-[20px]" /><span>{`${name} speaks ${l ? l.name : 'this language'} by default.`}</span></div>
      {note && <div className="mt-2 rounded-xl bg-gold-100 text-warning px-3 py-2 text-label-md">{note}</div>}
      <p className="text-label-sm text-ink-600 mt-3">Options ending in "-lish" (Hinglish, Tanglish…) write replies in English letters. Your assistant switches by itself to any other Indian language you speak.</p>
    </Panel>
  )
}
