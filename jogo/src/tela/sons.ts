/** Sons curtos gerados na hora com Web Audio: nada para baixar. */
import type { Evento } from '../sim/sim.ts'

let ctx: AudioContext | undefined
let saida: GainNode | undefined
let chiado: AudioBuffer | undefined
let mudo = false

/** O navegador só libera áudio depois de uma tecla ou clique. */
export function ligarSom(): void {
  if (!ctx) {
    ctx = new AudioContext()
    saida = ctx.createGain()
    saida.gain.value = mudo ? 0 : 0.5
    const compressor = ctx.createDynamicsCompressor()
    saida.connect(compressor).connect(ctx.destination)
    chiado = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate)
    const d = chiado.getChannelData(0)
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1
  }
  void ctx.resume()
}

export function alternarMudo(): boolean {
  mudo = !mudo
  if (saida) saida.gain.value = mudo ? 0 : 0.5
  return mudo
}

function ruido(dur: number, vol: number, de: number, ate: number, atraso = 0): void {
  if (!ctx || !saida || !chiado) return
  const t = ctx.currentTime + atraso
  const f = ctx.createBufferSource()
  f.buffer = chiado
  const filtro = ctx.createBiquadFilter()
  filtro.type = 'lowpass'
  filtro.frequency.setValueAtTime(de, t)
  filtro.frequency.exponentialRampToValueAtTime(ate, t + dur)
  const g = ctx.createGain()
  g.gain.setValueAtTime(vol, t)
  g.gain.exponentialRampToValueAtTime(0.001, t + dur)
  f.connect(filtro).connect(g).connect(saida)
  f.start(t, Math.random() * 0.5, dur)
}

function nota(tipo: OscillatorType, de: number, ate: number, dur: number, vol: number, atraso = 0): void {
  if (!ctx || !saida) return
  const t = ctx.currentTime + atraso
  const o = ctx.createOscillator()
  o.type = tipo
  o.frequency.setValueAtTime(de, t)
  o.frequency.exponentialRampToValueAtTime(ate, t + dur)
  const g = ctx.createGain()
  g.gain.setValueAtTime(vol, t)
  g.gain.exponentialRampToValueAtTime(0.001, t + dur)
  o.connect(g).connect(saida)
  o.start(t)
  o.stop(t + dur)
}

export function tocar(ev: Evento): void {
  switch (ev.tipo) {
    case 'tiro':
      ruido(ev.bandido ? 0.2 : 0.11, ev.bandido ? 0.5 : 0.32, ev.bandido ? 2600 : 5200, 300)
      nota('square', ev.bandido ? 220 : 420, 60, 0.07, 0.12)
      break
    case 'acerto':
      nota('triangle', 300, 90, 0.16, 0.45)
      ruido(0.08, 0.25, 1400, 300)
      break
    case 'explosao':
      ruido(0.75, 1, 1800, 50)
      nota('sine', 130, 30, 0.6, 0.9)
      break
    case 'pulo':
      nota('sine', 260, 520, 0.12, 0.16)
      break
    case 'pouso':
      ruido(0.06, 0.14, 700, 120)
      break
    case 'pavio':
      ruido(0.5, 0.12, 7000, 5000)
      break
    case 'morte':
      ;[440, 370, 311, 220].forEach((f, i) => nota('sawtooth', f, f * 0.94, 0.16, 0.22, i * 0.12))
      break
    case 'item':
      ;[660, 880, 1320].forEach((f, i) => nota('triangle', f, f, 0.12, 0.35, i * 0.07))
      break
    case 'vitoria':
      ;[392, 523, 659, 784, 659, 784, 1047].forEach((f, i) => nota('square', f, f, 0.2, 0.16, i * 0.13))
      break
    case 'fim':
      ;[330, 294, 262, 196].forEach((f, i) => nota('triangle', f, f, 0.34, 0.4, i * 0.26))
      break
    case 'pontos':
      break
  }
}
