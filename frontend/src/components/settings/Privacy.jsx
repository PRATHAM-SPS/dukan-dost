import { useEffect, useRef, useState } from 'react'
import Panel from './Panel'
import Icon from '../Icon'
import ConfirmDialog from './ConfirmDialog'
import { useSettings, aname, getCamStream } from '../../store/settings'

const PRIMARY = 'min-h-[44px] px-4 rounded-xl bg-primary-container text-on-primary font-label-lg text-label-lg inline-flex items-center gap-2'
const POINTS = [
  "Only a face fingerprint and a small thumbnail are stored on this shop's server. The full photo is never kept.",
  "While asleep, the microphone is checked on the shop's own machine. Nothing goes to Google.",
  'Customers are saved only after they agree.',
]

export default function Privacy() {
  const hasCamera = useSettings((s) => s.draft.has_camera), name = useSettings((s) => aname(s.cfg)), edit = useSettings((s) => s.edit)
  const hasPhoto = useSettings((s) => s.hasPhoto), ts = useSettings((s) => s.photoTs), camOn = useSettings((s) => s.camOn)
  const { startCamera, snap, uploadFile, removePhoto } = useSettings.getState()
  const video = useRef(null)
  const [confirm, setConfirm] = useState(false)

  useEffect(() => { if (camOn && video.current) video.current.srcObject = getCamStream() }, [camOn])

  return (
    <Panel id="sec-privacy" headingId="h-priv" icon="verified_user" title="Camera & your face" subtitle="Tell us if your counter has a camera, and save your face so it never treats you as a customer.">
      <label className="flex items-start gap-3 rounded-2xl border border-hairline p-4 mb-4 cursor-pointer">
        <input type="checkbox" id="hasCamera" className="mt-1 w-5 h-5 accent-[#0B5F4B] shrink-0" checked={hasCamera} onChange={(e) => edit('has_camera', e.target.checked)} />
        <span><span className="block font-label-lg text-label-lg">My shop has a camera at the counter</span>
          <span className="block text-label-md text-ink-600">{hasCamera
            ? 'The camera can recognise customers and you. Say “ye dekho, isper kitna udhaar hai”.'
            : `No camera: you tell ${name} each customer's name and mobile number by voice, and it keeps the ledger. Camera features are hidden.`}</span></span>
      </label>
      {hasCamera && (
        <div className="rounded-2xl bg-background border border-dashed border-strong-border p-4">
          <div className="flex items-center gap-4">
            <div aria-hidden="true" className="w-24 h-24 rounded-2xl bg-tea-100 text-primary flex items-center justify-center overflow-hidden shrink-0 font-headline-md text-headline-md">
              {hasPhoto ? <img src={`/api/owner/photo?t=${ts}`} alt="Your saved photo" className="w-full h-full object-cover" /> : '?'}
            </div>
            <div className="min-w-0"><div className="font-label-lg text-label-lg">{hasPhoto ? 'Photo saved' : 'No photo saved'}</div>
              <p className="text-label-md text-ink-600">{hasPhoto ? 'The camera recognises you and will not treat you as a customer.' : 'Add one so the camera never treats you as a customer.'}</p></div>
          </div>
          {camOn && <div className="mt-4"><video ref={video} autoPlay playsInline muted className="w-full max-w-[420px] rounded-2xl bg-ink-900 block" style={{ transform: 'scaleX(-1)' }} /></div>}
          <div className="flex flex-wrap gap-2.5 mt-4">
            {!camOn && <button type="button" onClick={startCamera} className={PRIMARY}><Icon name="photo_camera" className="text-[20px]" />Use camera</button>}
            {camOn && <button type="button" onClick={() => snap(video.current)} className={PRIMARY}><Icon name="circle" className="text-[20px]" />Take photo</button>}
            <label className="min-h-[44px] px-4 rounded-xl border border-strong-border bg-surface font-label-lg text-label-lg inline-flex items-center gap-2 cursor-pointer focus-within:ring-4 focus-within:ring-tea-600/20">
              <Icon name="upload" className="text-[20px]" />Upload
              <input type="file" accept="image/*" className="sr-only" onChange={(e) => { const f = e.target.files[0]; e.target.value = ''; uploadFile(f) }} />
            </label>
            {hasPhoto && <button type="button" onClick={() => setConfirm(true)} className="min-h-[44px] px-4 rounded-xl border border-error/40 text-error bg-surface font-label-lg text-label-lg inline-flex items-center gap-2"><Icon name="delete" className="text-[20px]" />Remove</button>}
          </div>
          <p className="text-label-sm text-ink-600 mt-3">Stand alone in front of the camera and look straight at it. A new photo replaces the old one and is saved straight away.</p>
        </div>
      )}
      <ul className="mt-4 grid gap-2.5 text-label-md text-ink-600">
        {POINTS.map((t) => <li key={t} className="flex gap-2.5"><Icon name="check_circle" className="text-success text-[20px]" /><span>{t}</span></li>)}
      </ul>
      <ConfirmDialog open={confirm} title="Remove your saved photo?" body="The camera may then treat you as a new customer." yesLabel="Remove" noLabel="Keep photo"
        onYes={() => { setConfirm(false); removePhoto() }} onNo={() => setConfirm(false)} />
    </Panel>
  )
}
