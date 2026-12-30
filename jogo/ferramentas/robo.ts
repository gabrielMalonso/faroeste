/**
 * Um robô joga a fase inteira no Chrome, apertando as teclas de verdade, com o jogo em velocidade dobrada.
 * Confere travamento, erros e fluidez, e se a partida gravada dá o mesmo resultado fora do navegador.
 * Uso: node ferramentas/robo.ts [url]
 */
import { mkdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import type { Estado } from '../src/sim/sim.ts'
import { B } from '../src/sim/sim.ts'
import { reproduzir, resumir, type Replay } from '../src/sim/replay.ts'
import { abrirChrome, abrirJogo, endereco, folha, fotografar, guardar } from './chrome.ts'
import { decidir, momentos, mortesDoQuadro } from './robos.ts'

const TECLAS: [number, string][] = [[B.ESQ, 'ArrowLeft'], [B.DIR, 'ArrowRight'], [B.CIMA, 'ArrowUp'], [B.BAIXO, 'ArrowDown'], [B.TIRO, 'KeyZ'], [B.PULO, 'KeyX']]
const TEMPO = 75_000
const erros: string[] = []
const { url, fechar } = await endereco(process.argv[2])
const nav = await abrirChrome()
try {
  mkdirSync('verificacao', { recursive: true })
  const p = await abrirJogo(nav, url, erros)
  await p.keyboard.press('KeyZ', { delay: 60 })
  await p.evaluate(`(() => {
    globalThis.__faroeste.scene.getScene('rua').velocidade = 2
    const t = (globalThis.__tempos = []); let a = performance.now()
    const f = (n) => { t.push(n - a); a = n; requestAnimationFrame(f) }; requestAnimationFrame(f)
  })()`)
  const comeco = Date.now()
  let antes = 0
  let ultimoQuadro = -1
  let andouEm = Date.now()
  let e: Estado
  do {
    e = (await p.evaluate('globalThis.__faroeste.scene.getScene("rua").depuracao.estado')) as Estado
    if (e.quadro !== ultimoQuadro) andouEm = Date.now()
    else if (Date.now() - andouEm > 1500) {
      erros.push(`o jogo congelou no quadro ${e.quadro}`)
      break
    }
    ultimoQuadro = e.quadro
    // no "perdeu", solta e aperta o tiro para continuar
    const quer = e.situacao === 'perdeu' ? (Math.floor(Date.now() / 200) % 2 ? B.TIRO : 0) : e.situacao === 'venceu' ? 0 : decidir(e, 0)
    for (const [b, tecla] of TECLAS) if ((quer ^ antes) & b) await (quer & b ? p.keyboard.down(tecla) : p.keyboard.up(tecla))
    antes = quer
    await p.waitForTimeout(35)
  } while (e.situacao !== 'venceu' && Date.now() - comeco < TEMPO)
  if (e.situacao !== 'venceu') erros.push(`o robô não terminou a fase: ${e.situacao}, parada ${e.parada + 1}, onda ${e.onda + 1}`)

  const tempos = ((await p.evaluate('globalThis.__tempos')) as number[]).slice(5).sort((a, b) => a - b)
  const mediaMs = tempos.reduce((a, b) => a + b, 0) / tempos.length
  const p99 = tempos[Math.floor(tempos.length * 0.99)]!
  if (mediaMs > 20) erros.push(`lento: ${mediaMs.toFixed(1)} ms por quadro (o normal é 16,7)`)

  // a partida que o jogo guardou precisa dar o mesmo resultado aqui
  const id = (await p.evaluate('globalThis.__faroeste.scene.getScene("rua").guardarReplay("robo")')) as string
  await p.waitForTimeout(400)
  const replay = JSON.parse(readFileSync(join(process.argv[3] ?? join('verificacao', 'relatos'), `${id}.json`), 'utf8')) as Replay
  let mortes = 0
  const refeito = resumir(reproduzir(replay, Infinity, (q) => void (mortes += mortesDoQuadro(q).length)))
  if (refeito !== replay.resumo) erros.push(`o replay saiu diferente do navegador:\n  lá:   ${replay.resumo}\n  aqui: ${refeito}`)
  guardar('robo.json', replay)
  console.log(`robô: ${e.situacao} em ${(e.quadro / 60).toFixed(0)} s de jogo, ${mortes} morte(s), ${mediaMs.toFixed(1)} ms por quadro (99%: ${p99.toFixed(1)}), replay ${refeito === replay.resumo ? 'igual' : 'DIFERENTE'}`)

  const album = await abrirJogo(nav, url, erros, { width: 960, height: 540 })
  await folha(nav, await fotografar(album, replay, momentos(replay)), join('verificacao', 'robo.png'))
} catch (erro) {
  erros.push(String(erro))
} finally {
  await nav.close()
  fechar()
}
if (erros.length) console.log(`ERROS:\n${[...new Set(erros)].join('\n')}`)
process.exitCode = erros.length ? 1 : 0
