/** Jogadores de mentira. Olham o estado da partida e devolvem os botões, como uma pessoa faria. */
import { reproduzir, Gravador, type Replay } from '../src/sim/replay.ts'
import { avancar, B, continuar, novoEstado, type Estado } from '../src/sim/sim.ts'
import { regras, versao } from './versao.ts'

/** Avança atirando, mira na varanda, pula bala e foge de dinamite. */
export function decidir(e: Estado, id: number): number {
  const j = e.jogadores[id]!
  const vivos = e.bandidos.filter((b) => b.estado !== 'morre' && b.estado !== 'cai')
  const alvo = vivos.sort((a, b) => Math.abs(a.x - j.x) - Math.abs(b.x - j.x))[0]
  const perigo = e.balas.some((b) => b.dono < 0 && Math.abs(b.x - j.x) < 1.5 && (j.x - b.x) * b.vx > 0 && b.y < j.y + 1.9)
  const bomba = e.dinamites.find((d) => Math.abs(d.x - j.x) < 1.8)
  if (bomba) return (bomba.x > j.x ? B.ESQ : B.DIR) | (e.quadro % 40 === 0 ? B.PULO : 0)
  if (perigo && e.quadro % 3 === 0) return B.PULO | B.TIRO
  if (!alvo) return B.DIR | B.TIRO
  const dx = alvo.x - j.x
  const lado = dx > 0 ? B.DIR : B.ESQ
  if (alvo.y > j.y + 1) {
    const falta = Math.abs(dx) - (alvo.y - j.y)
    if (Math.abs(dx) < 0.3) return B.CIMA | B.TIRO
    return Math.abs(falta) < 0.8 ? lado | B.CIMA | B.TIRO : (falta > 0 ? lado : lado === B.DIR ? B.ESQ : B.DIR) | B.TIRO
  }
  if (Math.abs(dx) > 5) return lado | B.TIRO
  return (e.quadro % 24 === 0 ? lado : 0) | B.TIRO
}

/** `reacao`: de quantos em quantos quadros muda de ideia. `distrai`: chance de não fazer nada nessa hora. */
export const NIVEIS = {
  novato: { reacao: 22, distrai: 0.25 },
  mediano: { reacao: 13, distrai: 0.12 },
  craque: { reacao: 3, distrai: 0 },
} as const
export type Nivel = keyof typeof NIVEIS

export interface Morte {
  jogador: number
  quadro: number
  parada: number
  causa: 'bala' | 'dinamite'
}

/** Mortes do quadro que acabou de rodar. */
export function mortesDoQuadro(e: Estado): Morte[] {
  if (!e.eventos.some((v) => v.tipo === 'morte')) return []
  const causa = e.eventos.some((v) => v.tipo === 'explosao') ? 'dinamite' : 'bala'
  return e.jogadores.filter((j) => j.estado === 'morto' && j.t === 0).map((j) => ({ jogador: j.id, quadro: e.quadro, parada: e.parada, causa }))
}

export interface Partida {
  estado: Estado
  mortes: Morte[]
  continuou: number
  replay: Replay
}

const LIMITE = 60 * 60 * 8

export function jogarSozinho(nivel: Nivel, jogadores: number, semente: number): Partida {
  const { reacao, distrai } = NIVEIS[nivel]
  const e = novoEstado(jogadores, semente)
  const g = new Gravador(semente, jogadores, `robo-${nivel}-${jogadores}-${semente}`, versao(), regras())
  const mortes: Morte[] = []
  const botoes = e.jogadores.map(() => 0)
  let continuou = 0
  let r = semente * 7919 + 1
  while (e.situacao !== 'venceu' && e.quadro < LIMITE) {
    if (e.situacao === 'perdeu') {
      continuou++
      g.acao('continuar')
      continuar(e)
    }
    botoes.forEach((_, i) => {
      if ((e.quadro + i * 5) % reacao) return
      r = (Math.imul(r, 1103515245) + 12345) >>> 0
      botoes[i] = (r >>> 16) / 65536 < distrai ? 0 : decidir(e, i)
    })
    g.passo(botoes)
    avancar(e, botoes)
    mortes.push(...mortesDoQuadro(e))
  }
  return { estado: e, mortes, continuou, replay: g.fechar(e, e.situacao === 'venceu' ? 'venceu' : 'travou') }
}

/** Quadros que valem uma foto: começo de cada onda, pouco antes de cada morte e o fim. */
export function momentos(r: Replay): { quadro: number; nome: string }[] {
  const lista: { quadro: number; nome: string }[] = []
  let onda = ''
  const fim = reproduzir(r, Infinity, (e) => {
    const agora = `${e.parada}/${e.onda}`
    if (e.onda >= 0 && agora !== onda) lista.push({ quadro: e.quadro + 110, nome: `parada ${e.parada + 1}, onda ${e.onda + 1}` })
    onda = agora
    for (const m of mortesDoQuadro(e)) lista.push({ quadro: m.quadro - 4, nome: `jogador ${m.jogador + 1} morre (${m.causa})` })
  })
  lista.push({ quadro: fim.quadro, nome: `fim: ${fim.situacao}` })
  return lista.filter((m) => m.quadro <= fim.quadro).sort((a, b) => a.quadro - b.quadro)
}
