import { useEffect, useRef } from 'react'
import Icon from '../Icon'
import { goto } from '../../hooks/useScrollSpy'

export const SECTIONS = [['sec-shop', 'Shop & profile', 'storefront'], ['sec-language', 'Language', 'translate'], ['sec-wake', 'Wake phrase', 'record_voice_over'],
  ['sec-voice', 'Voice', 'graphic_eq'], ['sec-dealers', 'Dealers', 'local_shipping'], ['sec-privacy', 'Camera & face', 'photo_camera'], ['sec-about', 'About', 'info']]
export const SECTION_IDS = SECTIONS.map((s) => s[0])

/** Phone: sticky pill bar under the header. */
export function PillBar({ current }) {
  const bar = useRef(null)
  useEffect(() => {
    const b = bar.current && bar.current.querySelector('[aria-current="true"]')
    if (!b) return
    const l = b.offsetLeft - 16, r = bar.current
    if (Math.abs(r.scrollLeft - l) > 40 && (b.offsetLeft < r.scrollLeft || b.offsetLeft + b.offsetWidth > r.scrollLeft + r.clientWidth)) r.scrollLeft = l
  }, [current])
  return (
    <div className="md:hidden sticky top-[61px] z-30 bg-background/95 backdrop-blur border-b border-hairline">
      <div ref={bar} className="flex gap-2 overflow-x-auto px-margin py-2.5 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden" role="navigation" aria-label="Settings sections">
        {SECTIONS.map(([id, label]) => {
          const on = id === current
          return (
            <button key={id} type="button" onClick={() => goto(id)} aria-current={on ? 'true' : undefined}
              className={`shrink-0 min-h-[40px] px-4 rounded-full border text-label-md font-semibold whitespace-nowrap ${on ? 'bg-primary-container text-on-primary border-primary-container' : 'bg-surface text-ink-600 border-hairline'}`}>{label}</button>
          )
        })}
      </div>
    </div>
  )
}

/** md+: sticky left nav. */
export function SideNav({ current }) {
  return (
    <nav className="hidden md:flex flex-col gap-1 w-56 shrink-0 sticky top-24" aria-label="Settings sections">
      {SECTIONS.map(([id, label, icon]) => {
        const on = id === current
        return (
          <button key={id} type="button" onClick={() => goto(id)} aria-current={on ? 'true' : undefined}
            className={`flex items-center gap-2.5 min-h-[44px] px-3 rounded-xl text-left text-label-lg font-semibold ${on ? 'bg-tea-100 text-primary' : 'text-ink-600 hover:bg-sunken'}`}>
            <Icon name={icon} className="text-[20px]" />{label}
          </button>
        )
      })}
    </nav>
  )
}
