/** Traduz um controle de videogame para os botões do jogo. Sem Phaser, para dar para testar. */
import { B } from '../sim/sim.ts'

/** O que interessa de um Gamepad do navegador. */
export interface Aparelho {
  id: string
  mapping: string
  axes: readonly number[]
  buttons: readonly { pressed: boolean; value: number }[]
}

export interface Mapa {
  tiro: number[]
  pulo: number[]
  pausa: number[]
}

/** Numeração que o navegador usa quando reconhece o controle (Xbox, PlayStation...). */
const PADRAO: Mapa = { tiro: [2, 5, 7], pulo: [0, 1], pausa: [9] }
/** Controles genéricos (HID), como o GameSir Tarantula: A0 B1 X3 Y4 LB6 RB7 LT8 RT9 Select10 Start11. */
const GENERICO: Mapa = { tiro: [3, 7, 9], pulo: [0, 1], pausa: [11] }

export function mapaDe(p: Aparelho, salvos: Record<string, Mapa> = {}): Mapa {
  return salvos[p.id] ?? (p.mapping !== 'standard' && p.buttons.length >= 13 ? GENERICO : PADRAO)
}

export const apertado = (p: Aparelho, n: number): boolean => !!p.buttons[n] && (p.buttons[n].pressed || p.buttons[n].value > 0.4)

/** Direcional em cruz dos controles genéricos: o Linux manda dois eixos no fim; o Mac e o Windows, um só com 8 posições. */
function cruz(p: Aparelho): [number, number] {
  if (p.axes.length === 8) return [p.axes[6]!, p.axes[7]!]
  const h = p.axes[9]
  if (p.axes.length === 10 && h !== undefined && h >= -1.01 && h <= 1.01) {
    const a = (Math.round(((h + 1) * 7) / 2) * Math.PI) / 4 // 0 = cima, sentido horário
    return [Math.sin(a), -Math.cos(a)]
  }
  return [0, 0]
}

export function lerAparelho(p: Aparelho, mapa: Mapa): number {
  const padrao = p.mapping === 'standard'
  const seta = (n: number) => padrao && apertado(p, n)
  const [cx, cy] = padrao ? [0, 0] : cruz(p)
  let x = p.axes[0] ?? 0
  let y = p.axes[1] ?? 0
  // zona morta redonda; fora dela, cada direção ocupa uma fatia de 45 graus, para as diagonais saírem fáceis
  const forca = Math.hypot(x, y)
  if (forca < 0.35) x = y = 0
  else {
    x /= forca
    y /= forca
  }
  const algum = (l: number[]) => l.some((n) => apertado(p, n))
  return (
    (x < -0.383 || cx < -0.5 || seta(14) ? B.ESQ : 0) | (x > 0.383 || cx > 0.5 || seta(15) ? B.DIR : 0) |
    (y < -0.383 || cy < -0.5 || seta(12) ? B.CIMA : 0) | (y > 0.383 || cy > 0.5 || seta(13) ? B.BAIXO : 0) |
    (algum(mapa.tiro) ? B.TIRO : 0) | (algum(mapa.pulo) ? B.PULO : 0)
  )
}
