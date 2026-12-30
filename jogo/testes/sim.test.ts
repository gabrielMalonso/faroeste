import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { ALTURA_VARANDA, avancar, B, continuar, entrar, novoEstado, type Estado } from '../src/sim/sim.ts'
import { poseBandido, poseJogador } from '../src/tela/poses.ts'

const anda = (e: Estado, n: number, ...b: number[]) => {
  for (let i = 0; i < n; i++) avancar(e, b)
}
/** Sem bandidos, para testar só o movimento. */
const vazio = (x = 2) => {
  const e = novoEstado(1)
  e.proximaChegada = 9999
  e.jogadores[0]!.x = x
  return e
}

/** Robô simples: avança atirando, desvia de bala e foge de dinamite. */
function robo(e: Estado, id: number): number {
  const j = e.jogadores[id]!
  const vivos = e.bandidos.filter((b) => b.estado !== 'morre' && b.estado !== 'cai')
  const alvo = vivos.sort((a, b) => Math.abs(a.x - j.x) - Math.abs(b.x - j.x))[0]
  const perigo = e.balas.some((b) => b.dono < 0 && Math.abs(b.x - j.x) < 1.5 && (j.x - b.x) * b.vx > 0 && b.y < j.y + 1.9)
  const bomba = e.dinamites.find((d) => Math.abs(d.x - j.x) < 1.8)
  if (bomba) return (bomba.x > j.x ? B.ESQ : B.DIR) | (e.quadro % 40 === 0 ? B.PULO : 0)
  if (perigo && e.quadro % 3 === 0) return B.PULO | B.TIRO
  if (!alvo) return B.DIR | B.TIRO
  const dx = alvo.x - j.x
  if (alvo.y > j.y + 1) {
    const falta = Math.abs(dx) - (alvo.y - j.y)
    const lado = dx > 0 ? B.DIR : B.ESQ
    if (Math.abs(dx) < 0.3) return B.CIMA | B.TIRO
    return Math.abs(falta) < 0.8 ? lado | B.CIMA | B.TIRO : (falta > 0 ? lado : lado === B.DIR ? B.ESQ : B.DIR) | B.TIRO
  }
  if (Math.abs(dx) > 5) return (dx > 0 ? B.DIR : B.ESQ) | B.TIRO
  return (e.quadro % 24 === 0 ? (dx > 0 ? B.DIR : B.ESQ) : 0) | B.TIRO
}

test('anda, para e não sai da tela', () => {
  const e = vazio()
  anda(e, 60, B.DIR)
  assert.ok(e.jogadores[0]!.x > 5)
  anda(e, 300, B.ESQ)
  assert.ok(e.jogadores[0]!.x >= e.cam + 0.45 - 1e-9)
})

test('pulo comum não alcança a varanda; cima + pulo alcança e baixo + pulo desce', () => {
  const e = vazio(9)
  const j = e.jogadores[0]!
  let topo = 0
  avancar(e, [B.PULO])
  for (let i = 0; i < 90; i++) {
    avancar(e, [0])
    topo = Math.max(topo, j.y)
  }
  assert.ok(topo > 1.3 && topo < ALTURA_VARANDA, `topo ${topo}`)
  assert.equal(j.y, 0)
  avancar(e, [B.CIMA | B.PULO])
  anda(e, 120, 0)
  assert.equal(j.y, ALTURA_VARANDA)
  assert.equal(j.plano, 1)
  avancar(e, [B.BAIXO | B.PULO])
  anda(e, 120, 0)
  assert.equal(j.y, 0)
  assert.equal(j.plano, 0)
})

test('fora da varanda, cima + pulo é um pulo comum; andar para fora dela derruba', () => {
  const e = vazio(2)
  avancar(e, [B.CIMA | B.PULO])
  anda(e, 120, 0)
  assert.equal(e.jogadores[0]!.y, 0)
  const f = vazio(6.2)
  avancar(f, [B.CIMA | B.PULO])
  anda(f, 100, 0)
  assert.equal(f.jogadores[0]!.plano, 1)
  anda(f, 90, B.ESQ)
  assert.equal(f.jogadores[0]!.y, 0)
})

test('segurar pulo não repete o pulo', () => {
  const e = vazio()
  let pulos = 0
  for (let i = 0; i < 200; i++) {
    avancar(e, [B.PULO])
    pulos += e.eventos.filter((v) => v.tipo === 'pulo').length
  }
  assert.equal(pulos, 1)
})

test('abaixar escapa da bala alta e em pé não escapa', () => {
  for (const [botao, morre] of [[0, true], [B.BAIXO, false]] as const) {
    const e = vazio(3)
    e.jogadores[0]!.invencivel = 0
    anda(e, 2, botao)
    e.balas.push({ id: 99, dono: -1, x: 6, y: 1.4, ax: 6, ay: 1.4, vx: -5.4, vy: 0, t: 0 })
    anda(e, 70, botao)
    assert.equal(e.jogadores[0]!.estado === 'morto', morre)
  }
})

test('tiro acerta bandido colado no jogador', () => {
  const e = vazio(3)
  e.bandidos.push({ id: 50, tipo: 'pistoleiro', x: 3.1, y: 0, ax: 3.1, ay: 0, vx: 0, vy: 0, olha: -1, plano: 0, estado: 'espera', fixo: false, distancia: 4, mira: 0, t: 0, passo: 0 })
  avancar(e, [B.TIRO])
  assert.equal(e.bandidos[0]!.estado, 'morre')
})

test('perder todas as vidas acaba o jogo e continuar devolve ao mesmo ponto', () => {
  const e = novoEstado(1)
  anda(e, 60 * 3, B.DIR)
  for (let i = 0; i < 60 * 120 && e.situacao === 'jogando'; i++) avancar(e, [0])
  assert.equal(e.situacao, 'perdeu')
  const cam = e.cam
  continuar(e)
  assert.equal(e.situacao, 'jogando')
  assert.equal(e.cam, cam)
  assert.equal(e.jogadores[0]!.vidas, 3)
})

/** Alguém começando: reage atrasado, erra o desvio e larga o gatilho de vez em quando. */
function novato(e: Estado, lembra: { b: number }): number {
  if (e.quadro % 22 === 0) lembra.b = (e.quadro / 22) % 4 === 3 ? 0 : robo(e, 0)
  return lembra.b
}

test('um novato sofre, mas chega ao fim', (t) => {
  for (const semente of [1, 2, 3]) {
    const e = novoEstado(1, semente)
    const lembra = { b: 0 }
    let continuou = 0
    let mortes = 0
    while (e.situacao !== 'venceu' && e.quadro < 60 * 60 * 15) {
      if (e.situacao === 'perdeu') {
        continuou++
        continuar(e)
      }
      avancar(e, [novato(e, lembra)])
      mortes += e.eventos.filter((v) => v.tipo === 'morte').length
    }
    t.diagnostic(`semente ${semente}: ${e.situacao} em ${(e.quadro / 60).toFixed(0)} s, ${mortes} mortes, ${continuou} continue(s), parada ${e.parada}`)
    assert.equal(e.situacao, 'venceu')
  }
})

test('a fase dá para terminar, sozinho e em dupla', (t) => {
  for (const n of [1, 2]) {
    const e = novoEstado(n, 7)
    let continuou = 0
    while (e.situacao !== 'venceu' && e.quadro < 60 * 60 * 12) {
      if (e.situacao === 'perdeu') {
        continuou++
        continuar(e)
      }
      avancar(e, e.jogadores.map((_, i) => robo(e, i)))
    }
    t.diagnostic(`${n} jogador(es): ${e.situacao} em ${(e.quadro / 60).toFixed(0)} s, ${e.derrubados} bandidos, ${continuou} continue(s)`)
    assert.equal(e.situacao, 'venceu')
  }
})

test('mesmas entradas dão sempre o mesmo jogo', () => {
  const roda = () => {
    const e = novoEstado(2, 42)
    let r = 9
    for (let i = 0; i < 60 * 60; i++) {
      r = (Math.imul(r, 1103515245) + 12345) >>> 0
      avancar(e, [(r >>> 8) & 63, (r >>> 16) & 63])
      if (e.situacao === 'perdeu') continuar(e)
    }
    return JSON.stringify(e)
  }
  assert.equal(roda(), roda())
})

test('aguenta entradas aleatórias sem número inválido nem acúmulo de objetos', () => {
  for (let s = 1; s <= 12; s++) {
    const e = novoEstado(1, s)
    let r = s
    for (let i = 0; i < 60 * 90; i++) {
      r = (Math.imul(r, 1103515245) + 12345) >>> 0
      if (i === 500) entrar(e)
      avancar(e, [(r >>> 8) & 63, (r >>> 16) & 63])
      if (e.situacao === 'perdeu') continuar(e)
      for (const c of [...e.jogadores, ...e.bandidos, ...e.balas, ...e.dinamites]) assert.ok(Number.isFinite(c.x + c.y + c.vx + c.vy))
      assert.ok(e.balas.length < 80 && e.bandidos.length < 60)
    }
  }
})

const ANIMS = Object.fromEntries(['bigode', 'barba', 'pistoleiro', 'olheiro', 'dinamiteiro'].map((a) => [a, JSON.parse(readFileSync(new URL(`../public/arte/${a}.json`, import.meta.url), 'utf8')).anims as Record<string, number[]>]))
const confereDesenhos = (e: Estado) => {
  for (const j of e.jogadores) if (j.estado !== 'fora') assert.ok(ANIMS[j.id ? 'barba' : 'bigode']![poseJogador(j, e.quadro)[0]], `falta o desenho ${poseJogador(j, e.quadro)[0]}`)
  for (const b of e.bandidos) assert.ok(ANIMS[b.tipo]![poseBandido(b, e.quadro)[0]], `falta o desenho ${b.tipo} ${poseBandido(b, e.quadro)[0]}`)
}

test('pousar mirando para baixo não pede desenho que não existe', () => {
  for (const lado of [0, B.DIR]) {
    const e = vazio()
    avancar(e, [B.PULO | lado])
    for (let i = 0; i < 90; i++) {
      avancar(e, [B.BAIXO | B.TIRO | lado])
      confereDesenhos(e)
    }
  }
})

test('todo desenho pedido existe, com dois jogadores apertando de tudo a fase inteira', () => {
  const visto = new Set<string>()
  let vitorias = 0
  for (let s = 1; s <= 30; s++) {
    const e = novoEstado(2, s)
    let r = s
    let botoes = [0, 0]
    for (let i = 0; i < 60 * 180 && e.situacao !== 'venceu'; i++) {
      r = (Math.imul(r, 1103515245) + 12345) >>> 0
      // na maior parte do tempo joga de verdade, para passar por todas as paradas; segura os botões como gente
      if (i % 7 === 0) botoes = r >>> 30 === 0 ? [(r >>> 8) & 63, (r >>> 16) & 63] : [robo(e, 0), robo(e, 1)]
      avancar(e, botoes)
      if (e.situacao === 'perdeu') continuar(e)
      confereDesenhos(e)
      for (const j of e.jogadores) visto.add(poseJogador(j, 0)[0])
    }
    if (e.situacao === 'venceu') vitorias++
  }
  // correr90 e parado45 não acontecem: andando a mira é diagonal, parado é reta
  assert.ok(vitorias > 0, 'nenhuma partida chegou ao fim')
  assert.equal(visto.size, 13, `poses vistas: ${[...visto].join(' ')}`)
})
