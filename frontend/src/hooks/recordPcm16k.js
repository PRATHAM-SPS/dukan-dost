// Records the microphone for `ms` and returns 16 kHz mono 16-bit PCM (Int16Array).
// The live MediaStream is module-level so it can be released if the page unmounts mid-recording.
let activeStream = null

export function abortRecording() {
  if (activeStream) activeStream.getTracks().forEach((t) => t.stop())
  activeStream = null
}

export async function recordPcm16k(ms) {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false }, video: false })
  activeStream = stream
  const rec = new MediaRecorder(stream), chunks = []
  rec.ondataavailable = (e) => chunks.push(e.data)
  const done = new Promise((res) => (rec.onstop = res))
  rec.start()
  await new Promise((r) => setTimeout(r, ms))
  if (rec.state !== 'inactive') rec.stop()
  await done
  stream.getTracks().forEach((t) => t.stop())
  if (activeStream === stream) activeStream = null
  const buf = await new Blob(chunks).arrayBuffer()
  const ctx = new AudioContext()
  const dec = await ctx.decodeAudioData(buf)
  await ctx.close()
  const off = new OfflineAudioContext(1, Math.ceil(dec.duration * 16000), 16000)
  const src = off.createBufferSource()
  src.buffer = dec; src.connect(off.destination); src.start()
  const f32 = (await off.startRendering()).getChannelData(0), i16 = new Int16Array(f32.length)
  for (let i = 0; i < f32.length; i++) i16[i] = Math.max(-1, Math.min(1, f32[i])) * 32767
  return i16
}
