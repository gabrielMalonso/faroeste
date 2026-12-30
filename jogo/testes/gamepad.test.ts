import assert from 'node:assert/strict'
import { test } from 'node:test'
import { B } from '../src/sim/sim.ts'
import { lerAparelho, mapaDe, type Aparelho } from '../src/tela/gamepad.ts'

const aparelho = (mapping: string, nBotoes: number, axes: number[], ...apertados: number[]): Aparelho => ({
  id: 'teste', mapping, axes, buttons: Array.from({ length: nBotoes }, (_, i) => ({ pressed: apertados.includes(i), value: apertados.includes(i) ? 1 : 0 })),
})
const le = (a: Aparelho) => lerAparelho(a, mapaDe(a))
const xbox = (axes: number[], ...b: number[]) => le(aparelho('standard', 17, axes, ...b))
/** GameSir Tarantula 8K como o Linux mostra: 15 botões, 8 eixos, gatilhos parados em -1. */
const gamesir = (x: number, y: number, hx: number, hy: number, ...b: number[]) => le(aparelho('', 15, [x, y, 0, 0, -1, -1, hx, hy], ...b))

test('Xbox e PlayStation: X/RB/RT atiram, A/B pulam, cruz e alavanca andam', () => {
  const z = [0, 0, 0, 0]
  for (const b of [2, 5, 7]) assert.equal(xbox(z, b), B.TIRO)
  for (const b of [0, 1]) assert.equal(xbox(z, b), B.PULO)
  assert.deepEqual([12, 13, 14, 15].map((b) => xbox(z, b)), [B.CIMA, B.BAIXO, B.ESQ, B.DIR])
  for (const b of [3, 4, 6, 8, 9, 10, 11]) assert.equal(xbox(z, b), 0)
  assert.equal(xbox([1, 0, 0, 0]), B.DIR)
  assert.equal(xbox([0.7, -0.7, 0, 0]), B.DIR | B.CIMA)
})

test('alavanca parada ou quase reta não vaza para outra direção', () => {
  assert.equal(xbox([0.2, -0.2, 0, 0]), 0)
  assert.equal(xbox([0.95, 0.25, 0, 0]), B.DIR)
  assert.equal(xbox([-0.2, -0.9, 0, 0]), B.CIMA)
})

test('GameSir em modo genérico no Linux', () => {
  assert.equal(gamesir(0, 0, 0, 0), 0)
  for (const b of [3, 7, 9]) assert.equal(gamesir(0, 0, 0, 0, b), B.TIRO)
  for (const b of [0, 1]) assert.equal(gamesir(0, 0, 0, 0, b), B.PULO)
  assert.equal(gamesir(0, 0, 0, 0, 11), 0)
  assert.equal(gamesir(0, 0, 1, -1), B.DIR | B.CIMA)
  assert.equal(gamesir(-1, 0, 0, 0), B.ESQ)
})

test('controle genérico no Mac: a cruz vem num eixo só', () => {
  const cruz = (v: number) => le(aparelho('', 15, [0, 0, 0, 0, 0, 0, 0, 0, 0, v]))
  const p = (n: number) => -1 + (n * 2) / 7
  assert.deepEqual([0, 1, 2, 3, 4, 5, 6, 7].map((n) => cruz(p(n))), [B.CIMA, B.CIMA | B.DIR, B.DIR, B.DIR | B.BAIXO, B.BAIXO, B.BAIXO | B.ESQ, B.ESQ, B.ESQ | B.CIMA])
  assert.equal(cruz(1.2857), 0)
})

test('botões trocados pelo jogador valem mais que o mapa de fábrica', () => {
  const a = aparelho('standard', 17, [0, 0, 0, 0], 3)
  assert.equal(lerAparelho(a, mapaDe(a, { teste: { tiro: [3], pulo: [2], pausa: [8] } })), B.TIRO)
})
