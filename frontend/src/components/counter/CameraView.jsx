import { useEffect, useRef } from 'react'
import Icon from '../Icon'
import Meter from './Meter'
import { useCounter, registerVideo, getCameraStream } from '../../store/counter'

const OFF_TEXT = { blocked: 'Camera is blocked', missing: 'No camera found' }

export default function CameraView() {
  const camera = useCounter((s) => s.camera)
  const scanning = useCounter((s) => s.scanning)
  const flashKey = useCounter((s) => s.flashKey)
  const video = useRef(null)
  const box = useRef(null)
  const on = camera === 'on'

  useEffect(() => {
    const v = video.current; registerVideo(v)
    return () => { registerVideo(null); if (v) v.srcObject = null }
  }, [])
  useEffect(() => {  // add ?debug=1 to the address to see the real video frame rate and dropped frames
    if (!new URLSearchParams(location.search).has('debug')) return
    const v = video.current, out = document.createElement('div')
    out.style.cssText = 'position:absolute;left:8px;bottom:8px;z-index:5;background:#000c;color:#7ee2a0;font:12px monospace;padding:3px 6px;border-radius:6px'
    box.current.appendChild(out)
    let n = 0, t0 = performance.now(), maxGap = 0, last = t0, stop = false
    const cb = (now) => { if (stop) return; n++; maxGap = Math.max(maxGap, now - last); last = now; v.requestVideoFrameCallback(cb) }
    v.requestVideoFrameCallback(cb)
    const id = setInterval(() => {
      const q = v.getVideoPlaybackQuality?.() || {}, secs = (performance.now() - t0) / 1000
      out.textContent = `${(n / secs).toFixed(0)} fps · max gap ${Math.round(maxGap)} ms · dropped ${q.droppedVideoFrames ?? '?'}/${q.totalVideoFrames ?? '?'}`
      n = 0; maxGap = 0; t0 = performance.now()
    }, 2000)
    return () => { stop = true; clearInterval(id); out.remove() }
  }, [])
  useEffect(() => {  // the scan line travels the camera's height using transform only
    const el = box.current; if (!el) return
    const set = () => el.style.setProperty('--cnt-h', `${Math.max(0, el.clientHeight - 3)}px`)
    set(); const ro = new ResizeObserver(set); ro.observe(el); return () => ro.disconnect()
  }, [])
  useEffect(() => {
    const v = video.current
    if (v && on) { v.srcObject = getCameraStream(); v.play?.().catch(() => {}) }
  }, [on])

  return (
    <div ref={box} className={`cnt-cam${scanning ? ' scanning' : ''} relative aspect-[4/3] w-full bg-ink-900 rounded-xl overflow-hidden`}>
      <video ref={video} className="cnt-video w-full h-full object-cover" autoPlay playsInline muted />
      {!on && (
        <div className="absolute inset-0 flex flex-col items-center justify-center gap-2 text-center px-6 text-white/80">
          <Icon name="videocam" className="text-[32px]" />
          <span className="font-label-md text-label-md">{OFF_TEXT[camera] || 'Starting the camera…'}</span>
        </div>
      )}
      <div className="cnt-guide pointer-events-none absolute inset-4" aria-hidden="true">
        <b className="absolute top-0 left-0 w-5 h-5 border-t-2 border-l-2 rounded-tl-sm" />
        <b className="absolute top-0 right-0 w-5 h-5 border-t-2 border-r-2 rounded-tr-sm" />
        <b className="absolute bottom-0 left-0 w-5 h-5 border-b-2 border-l-2 rounded-bl-sm" />
        <b className="absolute bottom-0 right-0 w-5 h-5 border-b-2 border-r-2 rounded-br-sm" />
        <div className="cnt-scanline absolute left-0 right-0 top-0 h-[3px] rounded" />
      </div>
      <div className="absolute top-3 left-3 inline-flex items-center gap-1.5 bg-ink-900/90 text-white px-2.5 py-1 rounded-full">
        <span className={`w-2 h-2 rounded-full ${on ? 'bg-error animate-pulse' : 'bg-ink-400'}`} />
        <span className="font-label-sm text-label-sm">{on ? 'Counter camera · Live' : 'Camera off'}</span>
      </div>
      <Meter />
      <div key={flashKey} className={`cnt-flash${flashKey ? ' go' : ''} absolute inset-0 bg-white pointer-events-none`} />
    </div>
  )
}
