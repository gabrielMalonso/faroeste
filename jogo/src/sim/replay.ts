/**
 * Grava uma partida como a semente e os botões de cada quadro. Como as mesmas entradas dão sempre o mesmo jogo,
 * isso basta para rever a partida inteira em qualquer lugar, até sem tela.
 */
import { avancar, continuar, entrar, novoEstado, type Estado } from './sim.ts'

export interface Replay {
  formato: 1
  id: string
  /** versão do código e impressão digital das regras: com outras regras a partida sai diferente */
  versao: string
  regras: string
  semente: number
  jogadores: number
  /** [quantos quadros seguidos, botões do jogador 1, botões do jogador 2] */
  passos: number[][]
  /** o que não é botão de jogo, e antes de qual quadro aconteceu */
  acoes: { q: number; tipo: 'entrar' | 'continuar' }[]
  avisos: { q: number; motivo: string; detalhe?: string }[]
  /** como a partida estava no fim da gravação, para conferir a reprodução */
  resumo: string
}

export function resumir(e: Estado): string {
  const j = e.jogadores.map((q) => `${q.x.toFixed(4)},${q.y.toFixed(4)},${q.estado},${q.vidas},${q.pontos}`)
  return [e.quadro, e.situacao, e.cam.toFixed(4), e.parada, e.onda, e.sorte, e.bandidos.length, e.balas.length, ...j].join('|')
}

export class Gravador {
  readonly replay: Replay
  quadros = 0

  constructor(semente: number, jogadores: number, id: string, versao = '', regras = '') {
    this.replay = { formato: 1, id, versao, regras, semente, jogadores, passos: [], acoes: [], avisos: [], resumo: '' }
  }

  passo(entradas: readonly number[]): void {
    this.quadros++
    const u = this.replay.passos.at(-1)
    if (u && u.length === entradas.length + 1 && entradas.every((b, i) => u[i + 1] === b)) u[0]!++
    else this.replay.passos.push([1, ...entradas])
  }

  acao(tipo: 'entrar' | 'continuar'): void {
    this.replay.acoes.push({ q: this.quadros, tipo })
  }

  fechar(e: Estado, motivo: string, detalhe?: string): Replay {
    this.replay.avisos.push({ q: this.quadros, motivo, ...(detalhe ? { detalhe } : {}) })
    this.replay.resumo = resumir(e)
    return this.replay
  }
}

/** Refaz a partida até o quadro pedido (ou até o fim), chamando `aCada` depois de cada quadro. */
export function reproduzir(r: Replay, ate = Infinity, aCada?: (e: Estado) => void): Estado {
  const e = novoEstado(r.jogadores, r.semente)
  let q = 0
  let a = 0
  for (const [vezes, ...entradas] of r.passos) {
    for (let i = 0; i < vezes!; i++) {
      if (q >= ate) return e
      for (; r.acoes[a] && r.acoes[a]!.q <= q; a++) (r.acoes[a]!.tipo === 'entrar' ? entrar : continuar)(e)
      avancar(e, entradas)
      q++
      aCada?.(e)
    }
  }
  return e
}
