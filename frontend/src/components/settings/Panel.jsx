import Icon from '../Icon'

export const INPUT = 'w-full min-h-[48px] rounded-xl border border-strong-border bg-surface px-3.5'
export const LABEL = 'block text-label-md font-semibold mb-1.5'

/** A settings card: icon badge, title, subtitle, body. */
export default function Panel({ id, headingId, icon, title, subtitle, children }) {
  return (
    <section id={id} className="scroll-mt-32 md:scroll-mt-24 bg-surface border border-hairline rounded-2xl ambient-card p-5" aria-labelledby={headingId}>
      <div className="flex items-start gap-3 mb-4">
        <span className="w-11 h-11 rounded-xl bg-tea-100 text-primary flex items-center justify-center shrink-0"><Icon name={icon} /></span>
        <div><h2 id={headingId} className="font-title-sm text-title-sm">{title}</h2><p className="text-label-md text-ink-600">{subtitle}</p></div>
      </div>
      {children}
    </section>
  )
}
