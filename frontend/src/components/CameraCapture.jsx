import { useEffect, useRef, useState } from 'react'
import Icon from './Icon'

/** Full-screen camera sheet. Calls onCapture(blob) with a JPEG, or onClose(reason) when it cannot open. */
export default function CameraCapture({ onCapture, onClose }) {
  const video = useRef(null)
  const [ready, setReady] = useState(false)

  useEffect(() => {
    let stream, dead = false
    ;(async () => {
      try {
        stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'user', width: { ideal: 1280 } }, audio: false })
        if (dead) { stream.getTracks().forEach((t) => t.stop()); return }
        video.current.srcObject = stream
        await video.current.play()
        setReady(true)
      } catch { if (!dead) onClose('blocked') }
    })()
    const esc = (e) => e.key === 'Escape' && onClose()
    addEventListener('keydown', esc)
    return () => { dead = true; removeEventListener('keydown', esc); stream?.getTracks().forEach((t) => t.stop()) }
  }, [])  // eslint-disable-line react-hooks/exhaustive-deps

  function snap() {
    const v = video.current
    const c = document.createElement('canvas')
    c.width = v.videoWidth; c.height = v.videoHeight
    c.getContext('2d').drawImage(v, 0, 0)
    c.toBlob((b) => b && onCapture(b), 'image/jpeg', 0.9)
  }

  return (
    <div role="dialog" aria-modal="true" aria-label="Take a photo" className="fixed inset-0 z-[80] bg-black/70 flex items-center justify-center p-4">
      <div className="bg-surface rounded-[20px] p-4 w-full max-w-[460px] float-shadow">
        <div className="relative rounded-[14px] overflow-hidden bg-ink-900 aspect-[4/3]">
          <video ref={video} playsInline muted className="w-full h-full object-cover -scale-x-100" />
          {!ready && <div className="absolute inset-0 flex items-center justify-center text-white/80 font-label-md text-label-md">Opening camera…</div>}
        </div>
        <p className="mt-2.5 text-center font-label-sm text-label-sm text-ink-600">Look at the camera, then tap Capture.</p>
        <div className="mt-3 flex gap-2.5">
          <button type="button" onClick={() => onClose()} className="flex-1 min-h-[48px] rounded-[14px] border border-strong-border font-label-md text-label-md hover:bg-sunken">Cancel</button>
          <button type="button" onClick={snap} disabled={!ready} className="flex-1 min-h-[48px] rounded-[14px] bg-primary-container text-on-primary font-label-md text-label-md inline-flex items-center justify-center gap-1.5 hover:bg-primary"><Icon name="photo_camera" className="text-[18px]" />Capture</button>
        </div>
      </div>
    </div>
  )
}
