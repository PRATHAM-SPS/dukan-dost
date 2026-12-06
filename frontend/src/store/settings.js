import { create } from 'zustand'
import { get, put, post, del, postBlob, request, HDR } from '../lib/api'
import { toast } from './toast'
import { useAuth } from './auth'
import { recordPcm16k, abortRecording } from '../hooks/recordPcm16k'
import { goto } from '../hooks/useScrollSpy'

export const cap = (s) => (s || '').charAt(0).toUpperCase() + (s || '').slice(1)
export const aname = (cfg) => (cfg && cfg.wake && cfg.wake.name) || 'Pant'
/** Text of the wake phrase as typed right now (draft). */
export const phraseOf = (d) => `${cap(d.wake_prefix)} ${d.wake_name.trim() || '…'}`
export const langLabel = (l, beta) => (l.native === l.name ? l.name : `${l.name} · ${l.native}` + (beta && l.note ? ' (beta)' : ''))

const toDraft = (c) => ({
  shop: c.shop, owner: c.owner, language: c.language, voice: c.voice,
  wake_prefix: c.wake.prefix, wake_name: c.wake.name, wake_sounds: c.wake.sounds, has_camera: c.has_camera,
})

/** Only the keys that differ from what is saved (what PUT /api/settings gets). */
export function changesOf(cfg, d) {
  const o = {}
  if (!cfg || !d) return o
  if (d.shop !== cfg.shop) o.shop = d.shop
  if (d.owner !== cfg.owner) o.owner = d.owner
  if (d.language !== cfg.language) o.language = d.language
  if (d.voice !== cfg.voice) o.voice = d.voice
  if (d.wake_prefix !== cfg.wake.prefix) o.wake_prefix = d.wake_prefix
  if (d.wake_name.trim() !== cfg.wake.name) o.wake_name = d.wake_name.trim()
  if (d.wake_sounds.trim() !== cfg.wake.sounds) o.wake_sounds = d.wake_sounds.trim()
  if (d.has_camera !== cfg.has_camera) o.has_camera = d.has_camera
  return o
}
export const hasChanges = (s) => Object.keys(changesOf(s.cfg, s.draft)).length > 0
const wakeKeys = (o) => o.wake_prefix != null || o.wake_name != null || o.wake_sounds != null

/* Non-serialisable things live outside the store. */
let audio = null          // voice preview
let camStream = null      // owner photo camera
let gen = 0               // bumped on reset so late async results are dropped
export const getCamStream = () => camStream

function stopPreviewAudio() { if (audio) { audio.pause(); audio = null } }
function stopCamStream() { if (camStream) camStream.getTracks().forEach((t) => t.stop()); camStream = null }

const emptyDealer = (cfg) => ({ name: '', company: '', phone: '', language: ((cfg && cfg.language) || 'hi-IN').replace('-roman', ''), supplies: '' })

const initial = {
  cfg: null, draft: null, status: 'loading', loadError: '', saving: false,
  wake: { msg: '', tone: '' }, checkBusy: false, micBusy: false,
  filter: 'all', previewId: null, previewLoading: false,
  hasPhoto: false, photoTs: 0, camOn: false,
  dealers: [], editingId: null, dForm: emptyDealer(null), dMsg: '', dSaving: false,
}

export const useSettings = create((set, getState) => {
  const setWake = (msg, tone = '') => set({ wake: { msg: msg || '', tone } })
  const stopPreview = () => { stopPreviewAudio(); set({ previewId: null, previewLoading: false }) }
  const stopCam = () => { stopCamStream(); set({ camOn: false }) }
  const showPhoto = (has) => set((s) => ({ hasPhoto: has, photoTs: Date.now(), cfg: s.cfg && { ...s.cfg, owner_has_photo: has } }))
  const fillForm = () => { const c = getState().cfg; set({ draft: toDraft(c), wake: { msg: '', tone: '' } }); stopPreview() }
  const resetDealerForm = () => set((s) => ({ editingId: null, dForm: emptyDealer(s.cfg), dMsg: '' }))

  return {
    ...initial,

    load: async () => {
      const g = gen
      set({ status: 'loading', loadError: '' })
      try {
        const c = await get('/api/settings')
        if (g !== gen) return
        c.has_camera = c.has_camera !== false
        set({ cfg: c, draft: toDraft(c), status: 'ready', hasPhoto: !!c.owner_has_photo, photoTs: Date.now(), wake: { msg: '', tone: '' } })
        resetDealerForm(); getState().loadDealers()
      } catch (e) {
        if (g !== gen) return
        set({ status: 'error', loadError: e.message }); toast(e.message, true)
      }
    },

    /** Leave the page: release camera, microphone and audio, forget local state. */
    reset: () => { gen++; stopPreviewAudio(); stopCamStream(); abortRecording(); set({ ...initial, dForm: emptyDealer(null) }) },

    /** Edit one draft field. Wake fields clear the last wake result; language stops a preview; no camera stops the camera. */
    edit: (key, value) => {
      set((s) => ({ draft: { ...s.draft, [key]: value } }))
      if (key === 'wake_prefix' || key === 'wake_name' || key === 'wake_sounds') setWake('')
      if (key === 'language') stopPreview()
      if (key === 'has_camera' && !value) stopCam()
    },
    discard: () => { if (getState().cfg) fillForm() },

    save: async () => {
      const { cfg, draft, saving } = getState()
      const o = changesOf(cfg, draft)
      if (!Object.keys(o).length || saving) return
      const g = gen
      set({ saving: true })
      try {
        const c = await put('/api/settings', o)
        if (g !== gen) return
        const n = { ...getState().cfg, ...c }
        if (!('voice' in c) && o.voice != null) n.voice = o.voice
        if (wakeKeys(o)) n.wake = c.wake || { ...cfg.wake, prefix: o.wake_prefix ?? cfg.wake.prefix, name: o.wake_name ?? cfg.wake.name, sounds: o.wake_sounds ?? cfg.wake.sounds }
        if (o.shop != null) n.shop = o.shop
        if (o.owner != null && !('owner' in c)) n.owner = o.owner
        if (o.language != null) n.language = c.language || o.language
        n.has_camera = (c.has_camera != null ? c.has_camera : o.has_camera != null ? o.has_camera : cfg.has_camera) !== false
        set({ cfg: n })
        if (n.shop) useAuth.getState().patchMe({ shop: n.shop, owner: n.owner })
        fillForm()
        if (wakeKeys(o)) setWake(`Saved. Say “${n.wake.phrase}” after the next Start counter.`, 'ok')
        toast(['language', 'has_camera', 'voice', 'wake_name', 'wake_prefix', 'wake_sounds'].some((k) => k in o) ? 'Saved. It applies from the next Start counter.' : 'Saved.')
      } catch (e) {
        if (g !== gen) return
        if (wakeKeys(o)) { setWake(e.message, 'error'); goto('sec-wake') }
        toast(e.message, true)
      } finally { if (g === gen) set({ saving: false }) }
    },

    /* ---------- wake phrase ---------- */
    checkWake: async () => {
      const { draft: d } = getState(), g = gen
      set({ checkBusy: true }); setWake('Checking with four test voices…')
      try {
        const r = await post('/api/wake/check', { prefix: d.wake_prefix, name: d.wake_name.trim(), sounds: d.wake_sounds.trim() })
        if (g !== gen) return
        const words = r.unknown_words.length ? ` The offline listener does not know: ${r.unknown_words.join(', ')}.` : ''
        if (r.strength) setWake(`“${r.phrase}”: ${r.hits} of ${r.tested} test voices were recognised, so it is ${r.strength === 'good' ? 'a good choice' : r.strength === 'fair' ? 'usable but may miss sometimes. Try adding more sounds-like spellings' : 'unreliable. Try a different name or add sounds-like spellings'}.${words}`,
          r.strength === 'good' ? 'ok' : r.strength === 'fair' ? '' : 'error')
        else setWake(r.message || 'Could not check.', 'error')
      } catch (e) { if (g === gen) setWake(e.message, 'error') } finally { if (g === gen) set({ checkBusy: false }) }
    },
    testMic: async () => {
      const { draft: d } = getState(), g = gen, phrase = phraseOf(d)
      set({ micBusy: true })
      try {
        setWake(`Listening for 4 seconds. Say “${phrase}” now…`)
        const pcm = await recordPcm16k(4000)
        if (g !== gen) return
        setWake('Checking…')
        const q = new URLSearchParams({ prefix: d.wake_prefix, name: d.wake_name.trim(), sounds: d.wake_sounds.trim() })
        const r = await request(`/api/wake/test?${q}`, { method: 'POST', headers: { ...HDR, 'Content-Type': 'application/octet-stream' }, body: pcm.buffer })
        if (g !== gen) return
        if (r.heard) setWake(`Heard “${phrase}”. It will wake.`, 'ok')
        else setWake(`Did not catch “${phrase}”. The listener heard: ${r.words.length ? r.words.join(' ') : 'nothing'}. Say it again clearly, or add sounds-like spellings.`, 'error')
      } catch (e) {
        if (g === gen) setWake(e.name === 'NotAllowedError' ? 'Microphone access is blocked. Allow it in the address bar.' : e.message, 'error')
      } finally { if (g === gen) set({ micBusy: false }) }
    },

    /* ---------- voice ---------- */
    setFilter: (f) => { set({ filter: f }); stopPreview() },
    pickVoice: (id) => { set((s) => ({ draft: { ...s.draft, voice: id } })); stopPreview() },
    stopPreview,
    preview: async (v) => {
      if (getState().previewId === v.id) { stopPreview(); return }
      stopPreview()
      set({ previewId: v.id, previewLoading: true })
      const a = new Audio(`/api/voices/preview?voice=${encodeURIComponent(v.id)}&language=${encodeURIComponent(getState().draft.language)}`)
      audio = a
      const fail = () => { if (audio !== a) return; stopPreview(); toast('Could not play the preview.', true) }
      a.addEventListener('ended', () => { if (audio === a) stopPreview() })
      a.addEventListener('error', fail)
      a.addEventListener('playing', () => { if (audio === a) set({ previewLoading: false }) })
      try { await a.play() } catch { fail() }
    },

    /* ---------- owner photo ---------- */
    startCamera: async () => {
      const g = gen
      try {
        const s = await navigator.mediaDevices.getUserMedia({ video: { width: { ideal: 1280 }, facingMode: 'user' }, audio: false })
        if (g !== gen) { s.getTracks().forEach((t) => t.stop()); return }
        stopCamStream(); camStream = s; set({ camOn: true })
      } catch { toast('The camera is blocked or missing. Allow it in the address bar, or upload a photo instead.', true) }
    },
    stopCamera: stopCam,
    sendPhoto: async (blob) => {
      try { await postBlob('/api/owner/face?replace=true', blob, 'image/jpeg'); showPhoto(true); toast('Your photo is saved.') }
      catch (e) { toast(e.message, true) }
    },
    snap: (video) => {
      if (!video || !video.videoWidth) return toast('The camera is not ready yet.', true)
      const s = Math.min(1, 1280 / video.videoWidth), c = document.createElement('canvas')
      c.width = Math.round(video.videoWidth * s); c.height = Math.round(video.videoHeight * s)
      c.getContext('2d').drawImage(video, 0, 0, c.width, c.height)
      c.toBlob(async (b) => { await getState().sendPhoto(b); stopCam() }, 'image/jpeg', 0.9)
    },
    uploadFile: async (f) => {
      if (!f) return
      const bmp = await createImageBitmap(f).catch(() => null)
      if (!bmp) return toast('That file is not an image.', true)
      const s = Math.min(1, 1280 / bmp.width), c = document.createElement('canvas')
      c.width = Math.round(bmp.width * s); c.height = Math.round(bmp.height * s)
      c.getContext('2d').drawImage(bmp, 0, 0, c.width, c.height)
      c.toBlob((b) => getState().sendPhoto(b), 'image/jpeg', 0.9)
    },
    removePhoto: async () => {
      try { await del('/api/owner/face'); showPhoto(false); toast('Your photo was removed.') } catch (e) { toast(e.message, true) }
    },

    /* ---------- dealers (saved immediately, not part of the Save bar) ---------- */
    loadDealers: async () => {
      const g = gen
      try { const r = await get('/api/dealers'); if (g === gen) set({ dealers: r.dealers }) } catch (e) { if (g === gen) toast(e.message, true) }
    },
    setDealerField: (k, v) => set((s) => ({ dForm: { ...s.dForm, [k]: v } })),
    resetDealerForm,
    editDealer: (d) => set({
      editingId: d.id, dMsg: '',
      dForm: { name: d.name, company: d.company || '', phone: d.phone || '', language: d.language, supplies: d.supplies || '' },
    }),
    deleteDealer: async (d) => {
      if (!confirm(`Delete ${d.name}?`)) return
      try { await del(`/api/dealers/${d.id}`); toast('Dealer deleted.'); getState().loadDealers() } catch (e) { toast(e.message, true) }
    },
    /** Returns the field to focus when validation fails, else null. */
    submitDealer: async () => {
      const { dForm: f, editingId } = getState(), g = gen
      set({ dMsg: '' })
      const body = { name: f.name.trim(), company: f.company.trim(), phone: f.phone.trim(), language: f.language, supplies: f.supplies.trim() }
      if (!body.name) { set({ dMsg: "Enter the dealer's name." }); return 'name' }
      if (body.phone.replace(/\D/g, '').length < 10) { set({ dMsg: "Enter the dealer's 10-digit mobile number." }); return 'phone' }
      set({ dSaving: true })
      try {
        if (editingId) await put(`/api/dealers/${editingId}`, body); else await post('/api/dealers', body)
        if (g !== gen) return null
        toast(editingId ? 'Dealer saved.' : 'Dealer added.'); resetDealerForm(); getState().loadDealers()
      } catch (err) { if (g === gen) set({ dMsg: err.message }) } finally { if (g === gen) set({ dSaving: false }) }
      return null
    },
  }
})
