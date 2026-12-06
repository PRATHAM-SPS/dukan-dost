import { create } from 'zustand'
import { get, post, postBlob, del } from '../lib/api'
import { toast } from './toast'

/* Non-serialisable things (peer connection, streams, timers...) live here, never in state. */
const M = {
  epoch: 0, active: false, iceServers: [],
  pc: null, pcId: null, mic: null, inCall: false, want: false, retries: 0, reconnecting: false, callGen: 0,
  camStream: null, camGen: 0, video: null, botAudio: null,
  es: null, miniTimer: null, retryTimer: null, scanTimer: null, audioCtx: null, analyser: null, msgId: 0,
}

const initial = () => ({
  phrase: 'Hey Pant', assistant: 'Pant', mode: 'live', languages: [], hasCamera: true,
  call: 'off',            // off | connecting | standby | listening | reconnecting
  banner: null,           // null | {kind:'reconnecting', n} | {kind:'stopped'}
  modeLocked: false, meterOn: false,
  camera: 'off',          // off | starting | on | blocked | missing
  blockedDismissed: false, scanning: false, flashKey: 0, scanBusy: false,
  face: { kind: 'idle' }, // idle | known | new | confirm | saved | owner | error
  messages: [], replyLang: null, mini: null,
  dealer: null, dealerTalk: [], dealerTalkShown: false,
  forgetCard: null, forgetBusy: false,
})

export const useCounter = create(() => initial())
const set = (p) => useCounter.setState(p)
const st = () => useCounter.getState()

/* ---------- registration of DOM elements ---------- */
export const registerVideo = (el) => { M.video = el }
export const registerBotAudio = (el) => { M.botAudio = el }
export const getCameraStream = () => M.camStream
export const getAnalyser = () => M.analyser

/* ---------- camera ---------- */
const stopStream = (s) => { try { s && s.getTracks().forEach((t) => t.stop()) } catch { /* ignore */ } }

async function startCamera() {
  const ep = M.epoch, cg = ++M.camGen
  set({ camera: 'starting' })
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ video: { width: { ideal: 960 }, height: { ideal: 540 }, frameRate: { ideal: 24, max: 30 }, facingMode: 'user' }, audio: false })
    if (ep !== M.epoch || cg !== M.camGen) { stopStream(stream); return }
    stopStream(M.camStream); M.camStream = stream
    set({ camera: 'on' })
  } catch (e) {
    if (ep !== M.epoch || cg !== M.camGen) return
    set({ camera: !e || e.name !== 'NotFoundError' ? 'blocked' : 'missing', blockedDismissed: false })
  }
}

function grabFrame() {
  const v = M.video
  if (st().camera !== 'on' || !v || !v.videoWidth) return null
  const scale = Math.min(1, 960 / v.videoWidth)  // the server shrinks to 960 anyway: a smaller frame means less work in the browser and on the wire
  const c = document.createElement('canvas'); c.width = Math.round(v.videoWidth * scale); c.height = Math.round(v.videoHeight * scale)
  c.getContext('2d').drawImage(v, 0, 0, c.width, c.height)
  return new Promise((res) => c.toBlob(res, 'image/jpeg', 0.85))
}

function scanEffect(on) {
  if (on) set({ scanning: true })
  else set((s) => ({ scanning: false, flashKey: s.flashKey + 1 }))
}

async function answerCapture(id) {
  const ep = M.epoch
  scanEffect(true)
  try {
    const blob = await grabFrame()
    if (!blob) await post(`/api/snapshot/${id}/fail`)
    else await postBlob(`/api/snapshot/${id}`, blob)
  } catch { /* the server times the request out by itself */ }
  finally {
    clearTimeout(M.scanTimer)
    M.scanTimer = setTimeout(() => { if (ep === M.epoch) scanEffect(false) }, 700)
  }
}

async function manualScan() {
  const ep = M.epoch
  set({ scanBusy: true }); scanEffect(true)
  try {
    const blob = await grabFrame()
    if (!blob) throw new Error('The camera is not on.')
    const d = await postBlob('/api/face/scan', blob)
    if (ep !== M.epoch) return
    renderFace(d.status === 'known' ? { status: 'known', card: d.card } : d)
  } catch (e) { if (ep === M.epoch) toast(e.message, true) }
  finally { if (ep === M.epoch) { scanEffect(false); set({ scanBusy: false }) } }
}

/* ---------- customer card ---------- */
function renderFace(ev) {
  if (ev.status === 'error') return set({ face: { kind: 'error', message: ev.message } })
  if (ev.status === 'owner') return set({ face: { kind: 'owner', owner: ev.owner } })
  if (ev.status === 'confirm') return set({ face: { kind: 'confirm', details: ev.details || {} } })
  if (ev.status === 'new') return set({ face: { kind: 'new' } })
  const c = ev.card; if (!c) return
  set({ face: { kind: ev.status === 'saved' ? 'saved' : 'known', card: c } })
  if (ev.status === 'saved') toast(`Saved ${c.name}'s face`)
}

/* ---------- dealer call ---------- */
const D_STATE = {
  awaiting_otp: ['key', 'Waiting for your OTP', 'Say the OTP to place this order.'],
  otp_ok: ['check_circle', 'OTP matched', 'Placing the call…'],
  calling: ['call', 'Calling the dealer…', 'Dialling.'],
  ringing: ['ring_volume', 'Ringing…', 'Waiting for the dealer to pick up.'],
  connected: ['record_voice_over', 'Call going on', 'The assistant is talking to the dealer.'],
  cancelled: ['block', 'Order cancelled', ''],
}
const dItem = (i) => [i.quantity, i.unit, i.item].filter((x) => x !== '' && x != null).join(' ')

function showDealer(ev) {
  const o = ev.order || {}
  if (ev.state === 'transcript') { set((s) => ({ dealerTalk: [...s.dealerTalk, ev], dealerTalkShown: true })); return }
  const ended = ev.state === 'ended'
  const [icn, title, sub] = ended
    ? ['check_circle', o.status === 'ordered' ? `Ordered from ${o.dealer}` : `${o.dealer}: not ordered`, 'The call is over.']
    : (D_STATE[ev.state] || D_STATE.calling)
  const patch = {
    dealer: {
      icon: ended ? (o.status === 'ordered' ? 'check_circle' : 'info') : icn,
      title: ended ? title : `${title.replace('the dealer', o.dealer)}`.replace('Calling…', `Calling ${o.dealer}…`),
      sub, items: (o.items || []).map(dItem), summary: ended && o.summary ? o.summary : '',
      closable: ended || ev.state === 'cancelled',
    },
  }
  if (ev.state === 'awaiting_otp' || ev.state === 'calling') { patch.dealerTalk = []; patch.dealerTalkShown = false }
  set(patch)
  if (ended) toast(o.status === 'ordered' ? `Ordered from ${o.dealer}.` : `${o.dealer}: the order was not placed.`)
}

async function resumeDealer() {  // after a reload while an order or a call is going on
  const ep = M.epoch
  try {
    const d = await get('/api/orders'), o = (d.orders || []).find((x) => x.status === 'calling' || x.status === 'awaiting_otp')
    if (o && ep === M.epoch) showDealer({ state: o.status === 'calling' ? 'connected' : 'awaiting_otp', order: o })
  } catch { /* the card just stays hidden */ }
}

/* ---------- dues summary ---------- */
let miniBusy = false, miniAgain = false
/** Refresh now. Calls that arrive while a request is running collapse into one follow-up request. */
async function loadMini() {
  if (miniBusy) { miniAgain = true; return }
  miniBusy = true
  const ep = M.epoch
  try {
    const d = await get('/api/dues')
    if (ep === M.epoch) set({ mini: { total: d.total_outstanding, overdue: d.overdue_amount, pending: d.pending_approvals } })
  } catch { /* keep the old tiles */ }
  miniBusy = false
  if (miniAgain) { miniAgain = false; if (ep === M.epoch) loadMini() }
}

/* ---------- wake / sleep ---------- */
function chime() {
  try {
    const c = new AudioContext(), o = c.createOscillator(), g = c.createGain(); o.frequency.value = 880; o.connect(g); g.connect(c.destination)
    g.gain.setValueAtTime(0.0001, c.currentTime); g.gain.exponentialRampToValueAtTime(0.15, c.currentTime + 0.02); g.gain.exponentialRampToValueAtTime(0.0001, c.currentTime + 0.25)
    o.start(); o.stop(c.currentTime + 0.3); setTimeout(() => c.close(), 500)
  } catch { /* no audio */ }
}
const showSleep = () => set({ call: 'standby' })
const showAwake = () => { set({ call: 'listening' }); chime() }

/* ---------- mic level meter (bars are driven by <Meter/> while meterOn) ---------- */
function startMeter(stream) {
  stopMeter()
  M.audioCtx = new AudioContext(); const an = M.audioCtx.createAnalyser(); an.fftSize = 512
  M.audioCtx.createMediaStreamSource(stream).connect(an); M.analyser = an
  set({ meterOn: true })
}
function stopMeter() {
  set({ meterOn: false }); M.analyser = null
  try { if (M.audioCtx) M.audioCtx.close() } catch { /* already closed */ }
  M.audioCtx = null
}

/* ---------- voice call (WebRTC to the Pipecat bot) ---------- */
async function startCall() {
  const ep = M.epoch, cg = ++M.callGen
  const stale = () => ep !== M.epoch || cg !== M.callGen
  set({ call: 'connecting' })
  try {
    const mic = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true }, video: false })
    if (stale()) { stopStream(mic); return }
    M.mic = mic
    const pc = new RTCPeerConnection({ iceServers: M.iceServers }); M.pc = pc
    mic.getTracks().forEach((t) => pc.addTrack(t, mic))
    pc.addTransceiver('video', { direction: 'recvonly' })
    pc.ontrack = (e) => { if (e.track.kind === 'audio' && M.botAudio) M.botAudio.srcObject = e.streams[0] || new MediaStream([e.track]) }
    pc.onconnectionstatechange = () => {
      if (M.pc !== pc) return
      if (pc.connectionState === 'connected') { M.inCall = true; M.retries = 0; M.reconnecting = false; set({ banner: null }); showSleep() }
      if (['failed', 'closed', 'disconnected'].includes(pc.connectionState) && M.inCall) endCall(true)
    }
    await pc.setLocalDescription(await pc.createOffer())
    await new Promise((res) => { if (pc.iceGatheringState === 'complete') return res(); pc.onicegatheringstatechange = () => pc.iceGatheringState === 'complete' && res(); setTimeout(res, 2500) })
    if (stale()) return
    const ans = await post('/api/offer', { sdp: pc.localDescription.sdp, type: pc.localDescription.type, request_data: { mode: st().mode, standby: true } })
    if (stale()) return
    M.pcId = ans.pc_id; await pc.setRemoteDescription({ sdp: ans.sdp, type: ans.type })
    if (stale()) return
    startMeter(mic); set({ modeLocked: true })
  } catch (e) {
    if (stale()) return
    const retrying = M.reconnecting && M.want
    if (!retrying) toast(e.name === 'NotAllowedError' ? 'Allow the microphone to talk to DukaanDost.' : e.message, true)
    endCall(retrying)
  }
}

function releaseCall() {
  M.callGen++; M.inCall = false; M.pcId = null
  try { if (M.pc) M.pc.close() } catch { /* ignore */ }
  M.pc = null
  stopStream(M.mic); M.mic = null
  clearTimeout(M.retryTimer); stopMeter()
}

function endCall(fromServer) {
  const ep = M.epoch
  releaseCall()
  set({ call: 'off', modeLocked: false })
  if (fromServer && M.want && M.retries < 5) {
    M.retries++; M.reconnecting = true
    set({ call: 'reconnecting', banner: { kind: 'reconnecting', n: M.retries } })
    M.retryTimer = setTimeout(() => { if (ep === M.epoch && M.want && !M.pc) startCall() }, 2000)
  } else if (fromServer) {
    M.want = false; M.reconnecting = false; set({ banner: { kind: 'stopped' } })
  } else if (!M.want) { M.reconnecting = false; set({ banner: null }) }
}

/* ---------- live events ---------- */
function connectEvents() {
  const es = new EventSource('/api/events'); M.es = es
  es.onmessage = (m) => {
    let ev; try { ev = JSON.parse(m.data) } catch { return }
    if (ev.session && M.pcId && ev.session !== M.pcId) return  // an event from some other (old) call
    if (ev.type === 'capture_request') answerCapture(ev.id)
    else if (ev.type === 'transcript') addMessage({ kind: 'msg', role: ev.role, text: ev.text })
    else if (ev.type === 'tool') { addMessage({ kind: 'tool', name: ev.name, ok: ev.ok }); loadMini() }
    else if (ev.type === 'face_result') renderFace(ev)
    else if (ev.type === 'dealer_call') { showDealer(ev); loadMini() }
    else if (ev.type === 'reply_language') {
      const l = st().languages.find((x) => x.code === ev.code)
      set({ replyLang: l ? `Replying in ${l.native}` : null })
    }
    else if (ev.type === 'wake') { if (ev.state === 'awake') showAwake(); else if (M.inCall) showSleep() }
    else if (ev.type === 'data_changed') loadMini()
    else if (ev.type === 'call' && ev.state === 'ended') { loadMini(); if (M.inCall) endCall(true) }
    else if (ev.type === 'call' && ev.state === 'error') { toast('The voice call stopped unexpectedly.', true); endCall(true) }
  }
}
const addMessage = (m) => set((s) => ({ messages: [...s.messages, { ...m, id: ++M.msgId }] }))

/* ---------- config ---------- */
function applyConfig(c) {
  set((s) => ({
    hasCamera: c.has_camera !== undefined ? !!c.has_camera : s.hasCamera,
    mode: c.default_mode || s.mode, phrase: c.wake_phrase || s.phrase, assistant: c.assistant || s.assistant,
    languages: c.languages || [],
  }))
  M.iceServers = c.ice_servers || []
}

/* ---------- public actions ---------- */
export const counterActions = {
  /** Idempotent: safe under React 18 StrictMode (init, dispose, init). */
  init() {
    if (M.active) return
    M.active = true; const ep = ++M.epoch
    set(initial())
    connectEvents(); loadMini(); resumeDealer()
    M.miniTimer = setInterval(() => { if (!document.hidden) loadMini() }, 5000)
    M.onVisible = () => { if (!document.hidden) loadMini() }
    document.addEventListener('visibilitychange', M.onVisible); addEventListener('focus', M.onVisible)
    // the camera starts only once we know this shop has one (a shop without a camera is never asked for permission)
    get('/api/config').then((c) => { if (ep !== M.epoch) return; applyConfig(c); if (st().hasCamera) startCamera() })
      .catch(() => { if (ep === M.epoch) startCamera() })
  },
  dispose() {
    if (!M.active) return
    M.active = false; M.epoch++
    releaseCall(); M.want = false; M.retries = 0; M.reconnecting = false
    M.camGen++; stopStream(M.camStream); M.camStream = null
    if (M.es) M.es.close(); M.es = null
    clearInterval(M.miniTimer); clearTimeout(M.scanTimer)
    if (M.onVisible) { document.removeEventListener('visibilitychange', M.onVisible); removeEventListener('focus', M.onVisible); M.onVisible = null }; clearTimeout(M.retryTimer)
    if (M.botAudio) M.botAudio.srcObject = null
    set(initial())
  },
  setMode(mode) { if (!st().modeLocked) set({ mode }) },
  toggleCall() {
    if (M.pc) { M.want = false; endCall(false) }
    else { M.want = true; M.retries = 0; set({ banner: null }); startCall() }
  },
  startAgain() { M.want = true; M.retries = 0; set({ banner: null }); startCall() },
  async wake() { try { await post('/api/wake') } catch (e) { toast(e.message, true) } },
  scan: manualScan,
  dismissBlocked() { set({ blockedDismissed: true }) },
  dismissDealer() { set({ dealer: null }) },
  openForget(card) { set({ forgetCard: card, forgetBusy: false }) },
  closeForget() { if (st().forgetCard) set({ forgetCard: null }) },
  async confirmForget() {
    const c = st().forgetCard; if (!c) return
    const ep = M.epoch
    set({ forgetBusy: true })
    try { await del(`/api/customers/${c.customer_id}/face`); toast('Face deleted'); if (ep === M.epoch) set({ face: { kind: 'idle' } }) }
    catch (e) { toast(e.message, true) }
    if (ep === M.epoch) set({ forgetCard: null })
  },
}
