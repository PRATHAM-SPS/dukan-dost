import { useEffect, useRef } from 'react'
import { useCounter, getAnalyser } from '../../store/counter'

/** Mic level bars. Heights are written straight to the DOM every 80 ms, so nothing re-renders. */
export default function Meter() {
  const on = useCounter((s) => s.meterOn)
  const box = useRef(null)
  useEffect(() => {
    if (!on) return
    const an = getAnalyser(); const el = box.current
    if (!an || !el) return
    const buf = new Uint8Array(an.fftSize), bars = [...el.children]
    const timer = setInterval(() => {
      an.getByteTimeDomainData(buf)
      let m = 0; for (const v of buf) m = Math.max(m, Math.abs(v - 128))
      const l = m / 128
      bars.forEach((b, i) => { b.style.transform = `scaleY(${(0.14 + Math.min(1, l * (2.2 - Math.abs(i - 3) * 0.3)) * 0.86).toFixed(2)})` })
    }, 80)
    return () => { clearInterval(timer); bars.forEach((b) => { b.style.transform = '' }) }
  }, [on])
  return (
    <div ref={box} className={`cnt-meter${on ? ' on' : ''} absolute bottom-3 right-3 flex items-end gap-[3px] h-5`} aria-hidden="true">
      <i /><i /><i /><i /><i /><i /><i />
    </div>
  )
}
