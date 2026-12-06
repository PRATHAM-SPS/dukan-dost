import { useSettings, hasChanges } from '../../store/settings'

export default function SaveBar() {
  const dirty = useSettings(hasChanges), saving = useSettings((s) => s.saving)
  const save = useSettings((s) => s.save), discard = useSettings((s) => s.discard)
  return (
    <div hidden={!dirty} className="fixed z-50 inset-x-3 bottom-[76px] md:bottom-6 md:left-1/2 md:right-auto md:-translate-x-1/2 md:w-[560px] bg-ink-900 text-white rounded-2xl float-shadow px-4 py-3 flex items-center gap-2">
      <span className="flex-1 text-label-md font-semibold">You have unsaved changes</span>
      <button type="button" onClick={discard} disabled={saving} className="min-h-[44px] px-3 rounded-xl text-ink-400 font-label-lg text-label-lg hover:text-white">Discard</button>
      <button type="button" onClick={save} disabled={saving} className="min-h-[44px] px-4 rounded-xl bg-secondary-container text-on-secondary-fixed font-label-lg text-label-lg">{saving ? 'Saving…' : 'Save changes'}</button>
    </div>
  )
}
