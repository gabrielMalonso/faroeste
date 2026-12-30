/**
 * Regras do jogo, sem nada de tela, som ou teclado.
 *
 * O estado inteiro é um objeto simples e só muda em `avancar`, 60 vezes por segundo, a partir das
 * entradas de cada jogador (um número por quadro). É isso que o modo online vai precisar sincronizar.
 * Unidades: metros e segundos; y = 0 é a rua.
 */
import { FASE, PARADAS, PLATAFORMAS, type Chegada, type TipoBandido } from './fase.ts'

export const HZ = 60
const DT = 1 / HZ
export const LARGURA_TELA = 12.8
export const COMPRIMENTO = 64
export const ALTURA_VARANDA = 3.4
export const VIDAS = 3
const GRAVIDADE = 22

/** Botões de um jogador em um quadro, combinados por soma. */
export const B = { ESQ: 1, DIR: 2, CIMA: 4, BAIXO: 8, TIRO: 16, PULO: 32 } as const

type Lado = 1 | -1
type Plano = 0 | 1

interface Corpo {
  x: number
  y: number
  /** posição no quadro anterior, para a tela interpolar */
  ax: number
  ay: number
  vx: number
  vy: number
}

export interface Jogador extends Corpo {
  id: number
  olha: Lado
  plano: Plano
  chao: boolean
  subindo: boolean
  estado: 'normal' | 'desliza' | 'morto' | 'fora' | 'venceu'
  agachado: boolean
  andando: boolean
  passo: number
  mira: number
  t: number
  recarga: number
  invencivel: number
  vidas: number
  pontos: number
  duplo: boolean
  antes: number
}

export interface Bandido extends Corpo {
  id: number
  tipo: TipoBandido
  olha: Lado
  plano: Plano
  estado: 'anda' | 'mira' | 'espera' | 'arremessa' | 'morre' | 'cai'
  fixo: boolean
  distancia: number
  mira: number
  t: number
  passo: number
}

export interface Bala extends Corpo {
  id: number
  /** id do jogador que atirou, ou -1 para bandido */
  dono: number
  t: number
}

export interface Dinamite extends Corpo {
  id: number
  piso: number
  parada: boolean
  t: number
}

export interface Item extends Corpo {
  id: number
  tipo: 'estrela' | 'vida'
  piso: number
  t: number
}

export type Evento =
  | { tipo: 'tiro'; x: number; y: number; angulo: number; bandido: boolean }
  | { tipo: 'acerto' | 'explosao' | 'pulo' | 'morte' | 'item' | 'vitoria' | 'fim' | 'pavio' | 'pouso'; x: number; y: number }
  | { tipo: 'pontos'; x: number; y: number; valor: number }

export interface Estado {
  quadro: number
  sorte: number
  proximoId: number
  cam: number
  acam: number
  situacao: 'jogando' | 'perdeu' | 'venceu'
  t: number
  proximaChegada: number
  /** próxima parada da fase e a onda atual dela (-1: ainda não começou) */
  parada: number
  onda: number
  derrubados: number
  jogadores: Jogador[]
  bandidos: Bandido[]
  balas: Bala[]
  dinamites: Dinamite[]
  itens: Item[]
  /** o que aconteceu neste quadro, para som e efeitos */
  eventos: Evento[]
}

export function novoEstado(jogadores = 1, semente = 1891): Estado {
  const e: Estado = {
    quadro: 0, sorte: semente >>> 0, proximoId: 1, cam: 0, acam: 0, situacao: 'jogando', t: 0, proximaChegada: 0, parada: 0, onda: -1, derrubados: 0,
    jogadores: [], bandidos: [], balas: [], dinamites: [], itens: [], eventos: [],
  }
  for (let i = 0; i < jogadores; i++) entrar(e)
  return e
}

/** Coloca mais um jogador na partida. */
export function entrar(e: Estado): void {
  const id = e.jogadores.length
  const x = e.cam + 2.4 - id * 0.9
  e.jogadores.push({
    id, x, y: 0, ax: x, ay: 0, vx: 0, vy: 0, olha: 1, plano: 0, chao: true, subindo: false, estado: 'normal', agachado: false, andando: false, passo: 0,
    mira: 0, t: 0, recarga: 0, invencivel: 120, vidas: VIDAS, pontos: 0, duplo: false, antes: 0,
  })
}

function sorteio(e: Estado): number {
  e.sorte = (e.sorte + 0x6d2b79f5) >>> 0
  let t = e.sorte
  t = Math.imul(t ^ (t >>> 15), t | 1)
  t ^= t + Math.imul(t ^ (t >>> 7), t | 61)
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296
}

const entre = (e: Estado, a: number, b: number) => a + (b - a) * sorteio(e)
const limita = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v))
const temVaranda = (x: number) => PLATAFORMAS.some(([a, b]) => x >= a && x <= b)
const vivo = (j: Jogador) => j.estado === 'normal' || j.estado === 'desliza'

/** Altura do corpo que as balas acertam. */
export function alturaJogador(j: Jogador): number {
  return j.estado === 'desliza' ? 0.7 : j.agachado ? 1.05 : 1.7
}

// ------------------------------------------------------------------ jogadores
function atualizarJogador(e: Estado, j: Jogador, botoes: number): void {
  const novo = botoes & ~j.antes
  j.antes = botoes
  j.t++
  if (j.recarga > 0) j.recarga--
  if (j.invencivel > 0) j.invencivel--

  if (j.estado === 'fora' || j.estado === 'venceu') return
  if (j.estado === 'morto') {
    j.vx *= 0.94
    cairNoPiso(e, j)
    if (j.t > 95) {
      if (j.vidas > 0) renascer(e, j)
      else {
        j.estado = 'fora'
        j.t = 0
      }
    }
    return
  }

  const lateral = (botoes & B.DIR ? 1 : 0) - (botoes & B.ESQ ? 1 : 0)
  const cima = !!(botoes & B.CIMA)
  const baixo = !!(botoes & B.BAIXO)

  if (j.estado === 'desliza') {
    j.vx = j.olha * (j.t < 16 ? 7 : 4.2)
    if (j.t > 27 || !j.chao) j.estado = 'normal'
  } else {
    if (lateral) j.olha = lateral as Lado
    j.agachado = j.chao && baixo
    j.andando = lateral !== 0 && !j.agachado
    j.vx = j.andando ? lateral * 3.7 : 0
    j.mira = cima ? (lateral ? 45 : 90) : baixo && !j.chao ? (lateral ? -45 : -90) : 0

    if (novo & B.PULO && j.chao) {
      if (baixo && j.plano === 1) {
        j.plano = 0
        j.chao = false
        j.vy = 2.5
        j.agachado = false
      } else if (baixo) {
        j.estado = 'desliza'
        j.agachado = false
        j.mira = 0
        j.t = 0
        j.vx = j.olha * 7
      } else {
        j.chao = false
        j.subindo = cima && j.plano === 0 && temVaranda(j.x)
        j.vy = j.subindo ? 13.1 : 8.7
      }
      e.eventos.push({ tipo: 'pulo', x: j.x, y: j.y })
    }
  }

  j.x = limita(j.x + j.vx * DT, e.cam + 0.45, e.cam + LARGURA_TELA - 0.45)
  if (j.chao && j.andando) j.passo += Math.abs(j.vx) * DT
  if (j.chao && j.plano === 1 && !temVaranda(j.x)) {
    j.plano = 0
    j.chao = false
    j.vy = 0
  }
  cairNoPiso(e, j)
  // no chão não se mira para baixo
  if (j.chao && j.mira < 0) j.mira = 0

  if (botoes & B.TIRO && j.recarga === 0) {
    j.recarga = 9
    const mira = j.agachado || j.estado === 'desliza' ? 0 : j.mira
    const altura = j.estado === 'desliza' ? 0.84 : j.agachado ? 1.02 : 1.42
    const rad = (mira * Math.PI) / 180
    const dx = Math.cos(rad) * j.olha
    const dy = Math.sin(rad)
    const bx = j.x + dx * 0.95 + (mira === 90 || mira === -90 ? 0.06 * j.olha : 0)
    const by = j.y + altura + dy * 0.95
    for (const lado of j.duplo ? [-0.13, 0.13] : [0]) {
      atirar(e, j.id, bx - dy * lado, by + dx * lado, dx * 15, dy * 15)
    }
    e.eventos.push({ tipo: 'tiro', x: bx, y: by, angulo: Math.atan2(dy, dx), bandido: false })
  }

  for (const i of e.itens) {
    if (i.t >= 0 && Math.abs(i.x - j.x) < 0.55 && i.y < j.y + 1.6 && i.y + 0.5 > j.y) {
      i.t = -1
      if (i.tipo === 'estrela') j.duplo = true
      else j.vidas++
      pontuar(e, j.id, 500, i.x, i.y + 0.8)
      e.eventos.push({ tipo: 'item', x: i.x, y: i.y })
    }
  }
}

function cairNoPiso(e: Estado, j: Jogador): void {
  if (j.chao) return
  const antes = j.y
  j.vy -= GRAVIDADE * DT
  j.y += j.vy * DT
  const naVaranda = j.vy <= 0 && (j.subindo || j.plano === 1) && antes >= ALTURA_VARANDA && j.y <= ALTURA_VARANDA && temVaranda(j.x)
  if (naVaranda || j.y <= 0) {
    j.y = naVaranda ? ALTURA_VARANDA : 0
    j.plano = naVaranda ? 1 : 0
    j.vy = 0
    j.chao = true
    j.subindo = false
    e.eventos.push({ tipo: 'pouso', x: j.x, y: j.y })
  }
}

function renascer(e: Estado, j: Jogador): void {
  Object.assign(j, { estado: 'normal', x: e.cam + 2.2 + j.id * 0.8, y: 5.6, vx: 0, vy: 0, plano: 0, chao: false, subindo: false, agachado: false, olha: 1, t: 0, invencivel: 170, duplo: false })
  j.ax = j.x
  j.ay = j.y
}

function matarJogador(e: Estado, j: Jogador, deX: number): void {
  if (!vivo(j) || j.invencivel > 0) return
  j.estado = 'morto'
  j.t = 0
  j.vidas--
  j.agachado = false
  j.olha = deX >= j.x ? 1 : -1
  j.vx = -j.olha * 2.2
  j.vy = 4
  j.chao = false
  e.eventos.push({ tipo: 'morte', x: j.x, y: j.y + 1 })
}

function pontuar(e: Estado, id: number, valor: number, x: number, y: number): void {
  const j = e.jogadores[id]
  if (!j) return
  j.pontos += valor
  e.eventos.push({ tipo: 'pontos', x, y, valor })
}

// ------------------------------------------------------------------ bandidos
function chegar(e: Estado, c: Chegada): void {
  const varanda = c.varanda !== undefined
  const x = c.varanda ?? (c.lado === 'esq' ? e.cam - 0.9 : e.cam + LARGURA_TELA + 0.9)
  e.bandidos.push({
    id: e.proximoId++, tipo: c.tipo, x, y: varanda ? ALTURA_VARANDA : 0, ax: x, ay: varanda ? ALTURA_VARANDA : 0, vx: 0, vy: 0, olha: c.lado === 'esq' ? 1 : -1,
    plano: varanda ? 1 : 0, estado: varanda ? 'espera' : 'anda', fixo: varanda, distancia: entre(e, 3.4, 6), mira: 0, t: varanda ? 25 : 0, passo: 0,
  })
}

function alvo(e: Estado, x: number): Jogador | undefined {
  let melhor: Jogador | undefined
  for (const j of e.jogadores) if (vivo(j) && (!melhor || Math.abs(j.x - x) < Math.abs(melhor.x - x))) melhor = j
  return melhor
}

function atualizarBandido(e: Estado, b: Bandido): void {
  b.t++
  if (b.estado === 'morre' || b.estado === 'cai') {
    b.vx *= 0.95
    b.x += b.vx * DT
    if (b.y > 0 || b.vy > 0) {
      if (b.estado === 'cai' || b.y > (b.plano === 1 ? ALTURA_VARANDA : 0) || b.vy > 0) {
        b.vy -= GRAVIDADE * DT
        b.y += b.vy * DT
        if (b.y <= 0) {
          b.y = 0
          b.vy = 0
          if (b.estado === 'cai') {
            b.estado = 'morre'
            b.plano = 0
            b.t = 24
          }
        }
      }
    }
    return
  }
  const j = alvo(e, b.x)
  if (!j) {
    b.estado = 'espera'
    b.t = 0
    return
  }
  const dx = j.x - b.x
  if (b.estado !== 'arremessa') b.olha = dx >= 0 ? 1 : -1

  if (b.estado === 'anda') {
    const naTela = b.x > e.cam + 0.7 && b.x < e.cam + LARGURA_TELA - 0.7
    b.vx = b.olha * 2.3
    b.x += b.vx * DT
    b.passo += 2.3 * DT
    if ((naTela && (Math.abs(dx) < b.distancia || b.t > 230)) || Math.abs(dx) < 0.6) {
      b.estado = b.tipo === 'dinamiteiro' ? 'arremessa' : 'mira'
      b.t = 0
    }
  } else if (b.estado === 'espera') {
    if (b.t > (b.tipo === 'olheiro' ? 80 : 48)) {
      b.t = 0
      if (b.fixo || sorteio(e) < 0.55) b.estado = b.tipo === 'dinamiteiro' ? 'arremessa' : 'mira'
      else {
        b.estado = 'anda'
        b.distancia = Math.max(1.8, b.distancia - entre(e, 0.6, 1.8))
      }
    }
  } else if (b.estado === 'mira') {
    // o ângulo trava no começo da mira: dá tempo de desviar
    if (b.t === 1) b.mira = Math.atan2(j.y + alturaJogador(j) * 0.62 - (b.y + 1.4), Math.abs(dx)) * (180 / Math.PI)
    if (b.t === 38) {
      const rad = (limita(b.mira, -75, 75) * Math.PI) / 180
      const ux = Math.cos(rad) * b.olha
      const uy = Math.sin(rad)
      const x = b.x + ux * 0.92
      const y = b.y + 1.4 + uy * 0.92
      atirar(e, -1, x, y, ux * 5.4, uy * 5.4)
      e.eventos.push({ tipo: 'tiro', x, y, angulo: Math.atan2(uy, ux), bandido: true })
    }
    if (b.t > 58) {
      b.estado = 'espera'
      b.t = 0
    }
  } else if (b.estado === 'arremessa') {
    if (b.t === 34) {
      const voo = 1.0
      const x = b.x + b.olha * 0.5
      const y = b.y + 1.5
      const piso = j.plano === 1 ? ALTURA_VARANDA : 0
      e.dinamites.push({
        id: e.proximoId++, x, y, ax: x, ay: y, vx: (j.x - x) / voo, vy: (piso - y) / voo + (12 * voo) / 2, piso, parada: false, t: 0,
      })
      e.eventos.push({ tipo: 'pavio', x, y })
    }
    if (b.t > 52) {
      b.estado = 'espera'
      b.t = -70
    }
  }
}

function matarBandido(e: Estado, b: Bandido, dono: number, deX: number): void {
  if (b.estado === 'morre' || b.estado === 'cai') return
  const daVaranda = b.plano === 1
  b.estado = daVaranda ? 'cai' : 'morre'
  b.t = 0
  b.olha = daVaranda ? b.olha : deX >= b.x ? 1 : -1
  b.vx = daVaranda ? b.olha * 1.1 : -b.olha * 2.4
  b.vy = daVaranda ? 4.2 : 0
  e.derrubados++
  if (dono >= 0) pontuar(e, dono, b.tipo === 'pistoleiro' ? 100 : 200, b.x, b.y + 2)
  e.eventos.push({ tipo: 'acerto', x: b.x, y: b.y + 1.1 })
  if (e.derrubados % 7 === 0) {
    const y = b.y + 1
    e.itens.push({ id: e.proximoId++, tipo: e.derrubados % 21 === 0 ? 'vida' : 'estrela', x: b.x, y, ax: b.x, ay: y, vx: 0, vy: 4.5, piso: 0, t: 0 })
  }
}

// ------------------------------------------------------------------ projéteis
function atirar(e: Estado, dono: number, x: number, y: number, vx: number, vy: number): void {
  e.balas.push({ id: e.proximoId++, dono, x, y, ax: x, ay: y, vx, vy, t: 0 })
}

function explodir(e: Estado, x: number, y: number, dono: number): void {
  e.eventos.push({ tipo: 'explosao', x, y: y + 0.4 })
  const perto = (c: Corpo, meio: number) => Math.hypot(c.x - x, c.y + meio - (y + 0.4)) < 1.35
  for (const j of e.jogadores) if (perto(j, alturaJogador(j) / 2)) matarJogador(e, j, x)
  for (const b of e.bandidos) if (perto(b, 0.85)) matarBandido(e, b, dono, x)
}

function atualizarProjeteis(e: Estado): void {
  for (const b of e.balas) {
    // a bala nasce na ponta do cano; no primeiro quadro vale também o trecho até o corpo, para acertar quem está colado
    const v = Math.hypot(b.vx, b.vy)
    const trechos = b.t === 0 ? [0.9, 0.6, 0.3, 0] : [0]
    const passa = (dentro: (x: number, y: number) => boolean) => trechos.some((r) => dentro(b.x - (b.vx / v) * r, b.y - (b.vy / v) * r))
    b.x += b.vx * DT
    b.y += b.vy * DT
    b.t++
    if (b.dono >= 0) {
      const alvoB = e.bandidos.find((q) => q.estado !== 'morre' && q.estado !== 'cai' && passa((x, y) => Math.abs(q.x - x) < 0.36 && y > q.y && y < q.y + 1.85))
      if (alvoB) {
        b.t = -1
        matarBandido(e, alvoB, b.dono, b.x - b.vx)
        continue
      }
      const d = e.dinamites.find((q) => q.t >= 0 && Math.hypot(q.x - b.x, q.y + 0.1 - b.y) < 0.38)
      if (d) {
        b.t = -1
        d.t = -1
        explodir(e, d.x, d.y, b.dono)
      }
    } else {
      const j = e.jogadores.find((q) => vivo(q) && q.invencivel === 0 && passa((x, y) => Math.abs(q.x - x) < 0.24 && y > q.y + (q.chao ? 0.05 : 0.35) && y < q.y + alturaJogador(q)))
      if (j) {
        b.t = -1
        matarJogador(e, j, b.x - b.vx)
      }
    }
    // por último: na borda da tela, a bala pode nascer do lado de fora e ainda assim acertar quem está colado
    if (b.x < e.cam - 0.3 || b.x > e.cam + LARGURA_TELA + 0.3 || b.y > 6.6 || b.y < -0.05) b.t = -1
  }
  for (const d of e.dinamites) {
    if (d.t < 0) continue
    d.t++
    if (!d.parada) {
      d.vy -= 12 * DT
      d.x += d.vx * DT
      d.y += d.vy * DT
      if (d.vy < 0 && d.y <= d.piso) {
        d.y = d.piso
        d.parada = true
        d.t = 0
      }
    } else if (d.t > 46) {
      d.t = -1
      explodir(e, d.x, d.y, -1)
    }
  }
  for (const i of e.itens) {
    if (i.t < 0) continue
    i.t++
    if (i.y > i.piso || i.vy > 0) {
      i.vy -= 14 * DT
      i.y = Math.max(i.piso, i.y + i.vy * DT)
    }
    if (i.t > 720) i.t = -1
  }
}

// ------------------------------------------------------------------ andamento da fase
function atualizarFase(e: Estado): void {
  const ativos = e.jogadores.filter(vivo)
  const parada = PARADAS[e.parada]
  const limite = parada?.cam ?? COMPRIMENTO - LARGURA_TELA
  if (ativos.length) {
    // anda com o grupo, sem deixar ninguém para trás
    const meio = ativos.reduce((s, j) => s + j.x, 0) / ativos.length
    const ultimo = Math.min(...ativos.map((j) => j.x))
    const quer = Math.min(meio - LARGURA_TELA * 0.42, ultimo - 0.5, limite)
    e.cam = Math.max(e.cam, Math.min(quer, e.cam + 4.2 * DT))
  }
  while (e.proximaChegada < FASE.length && FASE[e.proximaChegada]!.cam <= e.cam) {
    const c = FASE[e.proximaChegada++]!
    chegar(e, c)
    if (e.jogadores.length > 1 && c.varanda === undefined && e.proximaChegada % 2 === 0) chegar(e, { ...c, lado: c.lado === 'esq' ? 'dir' : 'esq' })
  }
  const inimigos = e.bandidos.some((b) => b.estado !== 'morre' && b.estado !== 'cai')
  if (parada && e.cam >= limite - 0.01 && !inimigos) {
    e.t++
    if (e.t > 50) {
      e.t = 0
      e.onda++
      const onda = parada.ondas[e.onda]
      if (onda) {
        onda.forEach((c, i) => {
          chegar(e, c)
          if (e.jogadores.length > 1 && i === 0) chegar(e, { ...c, lado: c.lado === 'esq' ? 'dir' : 'esq' })
        })
      } else if (e.parada < PARADAS.length - 1) {
        e.parada++
        e.onda = -1
      } else if (ativos.length) {
        e.situacao = 'venceu'
        for (const j of ativos) Object.assign(j, { estado: 'venceu', t: 0, vx: 0, andando: false, agachado: false })
        for (const b of e.balas) b.t = -1
        e.eventos.push({ tipo: 'vitoria', x: e.cam, y: 0 })
      } else e.onda--
    }
  }
  if (e.jogadores.length && e.jogadores.every((j) => j.estado === 'fora')) {
    e.situacao = 'perdeu'
    e.t = 0
    e.eventos.push({ tipo: 'fim', x: e.cam, y: 0 })
  }
}

/** Volta do mesmo ponto da rua, com vidas novas e metade dos pontos. */
export function continuar(e: Estado): void {
  e.situacao = 'jogando'
  e.t = 0
  e.balas = []
  e.dinamites = []
  for (const j of e.jogadores) {
    j.vidas = VIDAS
    j.pontos = Math.floor(j.pontos / 200) * 100
    renascer(e, j)
  }
}

/** Avança 1/60 de segundo. `entradas[i]` são os botões do jogador i. */
export function avancar(e: Estado, entradas: readonly number[]): void {
  e.eventos = []
  e.acam = e.cam
  for (const c of [...e.jogadores, ...e.bandidos, ...e.balas, ...e.dinamites, ...e.itens]) {
    c.ax = c.x
    c.ay = c.y
  }
  e.quadro++
  if (e.situacao === 'perdeu') {
    e.t++
    return
  }
  e.jogadores.forEach((j, i) => atualizarJogador(e, j, entradas[i] ?? 0))
  for (const j of e.jogadores) {
    if (j.estado !== 'desliza') continue
    for (const b of e.bandidos) if (Math.abs(b.x - j.x) < 0.7 && Math.abs(b.y - j.y) < 0.5) matarBandido(e, b, j.id, j.x)
  }
  for (const b of e.bandidos) atualizarBandido(e, b)
  atualizarProjeteis(e)
  if (e.situacao === 'jogando') atualizarFase(e)
  else e.t++
  e.balas = e.balas.filter((b) => b.t >= 0)
  e.dinamites = e.dinamites.filter((d) => d.t >= 0)
  e.itens = e.itens.filter((i) => i.t >= 0 && i.x > e.cam - 1)
  e.bandidos = e.bandidos.filter((b) => !(b.estado === 'morre' && b.t > 85) && b.x > e.cam - (b.fixo ? 0.1 : 2.5))
}
