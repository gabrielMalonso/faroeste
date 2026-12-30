/** Abre o jogo no Chrome, joga de verdade pelo teclado e tira fotos. Uso: node testes/navegador.mjs <url> <pasta> */
import { mkdirSync } from 'node:fs'
import { chromium } from 'playwright-core'
const [, , url = 'http://localhost:4173', pasta = '/tmp/faroeste'] = process.argv
mkdirSync(pasta, { recursive: true })
// sem tela ligada, o Chrome só usa a placa de vídeo com estas opções
const nav = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--use-angle=gl-egl', '--ignore-gpu-blocklist'], ignoreDefaultArgs: ['--disable-gpu', '--enable-unsafe-swiftshader'] })
const erros = []
const abrir = async () => {
  const p = await nav.newPage({ viewport: { width: 1600, height: 900 } })
  p.on('pageerror', (e) => erros.push(String(e)))
  p.on('console', (m) => m.type() === 'error' && erros.push(m.text()))
  p.on('response', (r) => r.status() >= 400 && erros.push(`${r.status()} ${r.url()}`))
  await p.goto(url)
  await p.waitForFunction(() => globalThis.__faroeste?.scene?.getScene('rua')?.titulo, null, { timeout: 15000 })
  await p.waitForTimeout(400)
  return p
}
const le = (p) => p.evaluate(() => {
  const { estado: e, tela } = globalThis.__faroeste.scene.getScene('rua').depuracao
  const j = e.jogadores.map((q) => ({ x: +q.x.toFixed(2), y: q.y, plano: q.plano, estado: q.estado, vidas: q.vidas, pontos: q.pontos }))
  return { tela, sit: e.situacao, quadro: e.quadro, cam: +e.cam.toFixed(1), bandidos: e.bandidos.length, j }
})
const foto = (p, n) => p.screenshot({ path: `${pasta}/${n}.png` })
const diz = (n, v) => console.log(n, JSON.stringify(v))
const garante = (c, m) => { if (!c) erros.push(`FALHOU: ${m}`) }

/** Aperta de tudo por alguns segundos; o jogo não pode parar nem registrar erro. */
async function aleatorio() {
  const p = await abrir()
  await p.keyboard.press('Enter', { delay: 60 })
  const teclas = ['KeyA', 'KeyD', 'KeyD', 'KeyW', 'KeyS', 'KeyF', 'KeyG', 'ArrowLeft', 'ArrowRight', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Comma', 'Period']
  let antes = 0
  for (let i = 0; i < 100; i++) {
    const t = teclas[Math.floor(Math.random() * teclas.length)]
    await (Math.random() < 0.55 ? p.keyboard.down(t) : p.keyboard.up(t))
    await p.waitForTimeout(90)
    if (i % 20 === 19) { const q = (await le(p)).quadro; garante(q > antes, 'o jogo continua andando'); antes = q }
  }
  diz('aleatorio', await le(p))
}

async function sozinho() {
  const p = await abrir()
  await foto(p, '1-titulo')
  await p.keyboard.press('KeyZ', { delay: 60 })
  await p.waitForTimeout(200)
  let s = await le(p)
  garante(s.tela === 'jogo' && s.j.length === 1, 'tiro começa com 1 jogador')
  await p.keyboard.down('ArrowRight'); await p.keyboard.down('KeyZ')
  await p.waitForTimeout(1900)
  await foto(p, '2-rua')
  s = await le(p); diz('rua', s)
  garante(s.j[0].x > 6, 'seta anda')
  await p.keyboard.up('ArrowRight'); await p.keyboard.down('ArrowUp'); await p.waitForTimeout(80)
  await p.keyboard.press('KeyX', { delay: 60 })
  await p.waitForTimeout(350); await foto(p, '3-subindo')
  await p.waitForTimeout(900)
  s = await le(p); diz('varanda', s)
  garante(s.j[0].plano === 1 || s.j[0].estado !== 'normal', 'cima + pulo sobe na varanda')
  await foto(p, '4-varanda')
  await p.keyboard.up('ArrowUp')
  await p.keyboard.press('KeyP'); await p.waitForTimeout(100)
  const q1 = (await le(p)).quadro; await p.waitForTimeout(300)
  garante((await le(p)).quadro === q1, 'pausa congela')
  await p.keyboard.press('KeyP')
  // medida de fluidez com o jogo rodando
  diz('fluidez', await p.evaluate(() => new Promise((ok) => {
    const t = []; let a = performance.now()
    const f = (n) => { t.push(n - a); a = n; t.length < 180 ? requestAnimationFrame(f) : ok({ mediaMs: +(t.reduce((x, y) => x + y) / t.length).toFixed(1), piorMs: +Math.max(...t.slice(5)).toFixed(1) }) }
    requestAnimationFrame(f)
  })))
  await p.keyboard.up('KeyZ')
  for (let i = 0; i < 60; i++) { if ((await le(p)).j[0].estado === 'morto') break; await p.waitForTimeout(150) }
  await p.waitForTimeout(350); await foto(p, '5-morte'); diz('morte', await le(p))
}

/** Adianta a simulação com as próprias regras do jogo para fotografar pontos do meio e o fim. */
async function adiantado(n) {
  const p = await abrir()
  await p.keyboard.press(n === 2 ? 'Enter' : 'KeyF', { delay: 60 })
  await p.waitForTimeout(150)
  garante((await le(p)).j.length === n, `${n} jogadores`)
  if (n === 2) {
    await p.keyboard.down('KeyD'); await p.keyboard.down('ArrowRight'); await p.keyboard.down('Comma'); await p.keyboard.down('KeyF')
    await p.waitForTimeout(1500); await foto(p, '6-dupla')
    const s = await le(p); diz('dupla', s)
    garante(s.j[0].x > 4 && s.j[1].x > 4, 'os dois andam com teclas próprias')
  } else {
    // leva a partida a cada parada, joga um pouco ali e fotografa
    const paradas = [[14, 1], [25, 2], [38.5, 3], [51.2, 4]]
    for (const [cam, n] of paradas) {
      await p.evaluate(([cam, n]) => {
        const e = globalThis.__faroeste.scene.getScene('rua').depuracao.estado
        Object.assign(e, { cam, acam: cam, parada: n, onda: -1, t: 40, bandidos: [], balas: [], dinamites: [], proximaChegada: 999 })
        Object.assign(e.jogadores[0], { x: cam + 5, y: 0, invencivel: 0, vidas: 3, estado: 'normal' })
      }, [cam, n])
      await p.waitForTimeout(700); await p.keyboard.down('KeyF'); await p.waitForTimeout(2300)
      await foto(p, `7-parada${n}`); await p.keyboard.up('KeyF')
    }
    await p.evaluate(() => { const e = globalThis.__faroeste.scene.getScene('rua').depuracao.estado; Object.assign(e, { bandidos: [], balas: [], dinamites: [], onda: 2 }); e.jogadores[0].estado = 'normal' })
    await p.waitForTimeout(1900); await foto(p, '8-vitoria')
    let s = await le(p); diz('vitoria', s); garante(s.sit === 'venceu', 'limpar a última onda vence')
    await p.keyboard.press('KeyF', { delay: 60 }); await p.waitForTimeout(200)
    garante((await le(p)).tela === 'titulo', 'depois da vitória volta ao título')
    await p.keyboard.press('KeyF', { delay: 60 }); await p.waitForTimeout(100)
    await p.evaluate(() => { const j = globalThis.__faroeste.scene.getScene('rua').depuracao.estado.jogadores[0]; Object.assign(j, { vidas: 0, estado: 'morto', t: 90 }) })
    await p.waitForTimeout(1700); await foto(p, '9-perdeu')
    garante((await le(p)).sit === 'perdeu', 'sem vidas, perde')
    await p.keyboard.press('KeyF', { delay: 60 }); await p.waitForTimeout(200)
    s = await le(p); garante(s.sit === 'jogando' && s.j[0].vidas === 3, 'tiro continua')
  }
}
/** Controles simulados no navegador, no formato do GameSir (genérico) e no de um Xbox. */
async function comControle() {
  const p = await abrir()
  const muda = (i, d) => p.evaluate(([i, d]) => {
    const base = i === 0 ? { id: 'GameSir (Vendor: 3537 Product: 103c)', mapping: '', n: 15, axes: [0, 0, 0, 0, -1, -1, 0, 0] } : { id: 'Xbox (STANDARD GAMEPAD)', mapping: 'standard', n: 17, axes: [0, 0, 0, 0] }
    globalThis.__gp ??= [null, null, null, null]
    navigator.getGamepads = () => globalThis.__gp
    globalThis.__gp[i] = d && { id: base.id, mapping: base.mapping, index: i, connected: true, axes: d.axes ?? base.axes, buttons: Array.from({ length: base.n }, (_, k) => ({ pressed: !!d.b?.includes(k), value: d.b?.includes(k) ? 1 : 0 })) }
  }, [i, d])
  const toque = async (i, b) => { await muda(i, { b: [b] }); await p.waitForTimeout(90); await muda(i, {}); await p.waitForTimeout(90) }
  await muda(0, {}); await p.waitForTimeout(150); await foto(p, '10-titulo-controle')
  // trocar botões: tiro no 4, pulo no 3, pausa no 10
  await p.keyboard.press('KeyC'); await p.waitForTimeout(120); await foto(p, '11-trocar-botoes')
  for (const b of [4, 3, 10]) await toque(0, b)
  let s = await le(p); garante(s.tela === 'titulo', 'trocar botões volta ao título sem começar a partida')
  await p.evaluate(() => localStorage.clear()); await p.reload(); await p.waitForFunction(() => globalThis.__faroeste?.scene?.getScene('rua')?.titulo); await p.waitForTimeout(300)
  await muda(0, {}); await p.waitForTimeout(100)
  await toque(0, 11); s = await le(p); garante(s.tela === 'jogo' && s.j.length === 1, 'Start começa')
  const x0 = s.j[0].x
  await muda(0, { b: [3], axes: [0, 0, 0, 0, -1, -1, 1, 0] }); await p.waitForTimeout(700)
  s = await le(p); garante(s.j[0].x > x0 + 1.5, 'cruz do GameSir anda')
  garante(await p.evaluate(() => globalThis.__faroeste.scene.getScene('rua').depuracao.estado.balas.some((b) => b.dono === 0)), 'X do GameSir atira')
  await toque(0, 11); garante((await le(p)).tela === 'pausa', 'Start pausa')
  await toque(0, 11); garante((await le(p)).tela === 'jogo', 'Start despausa')
  await muda(1, {}); await toque(1, 9); s = await le(p); garante(s.j.length === 2 && s.tela === 'jogo', 'Start do segundo controle entra na partida')
  const [a, b] = s.j.map((j) => j.x)
  await muda(1, { b: [15] }); await p.waitForTimeout(400); s = await le(p)
  garante(s.j[1].x > b + 0.7 && Math.abs(s.j[0].x - a) < 0.05, 'cada controle move só o seu')
  await muda(1, null); await p.waitForTimeout(100); garante((await le(p)).tela === 'pausa', 'controle que cai pausa'); await foto(p, '12-controle-caiu')
  diz('controle', await le(p))
}
for (const r of await Promise.allSettled([sozinho(), adiantado(2), adiantado(1), comControle(), aleatorio()])) if (r.status === 'rejected') erros.push(String(r.reason))
await nav.close()
console.log(erros.length ? `ERROS:\n${[...new Set(erros)].join('\n')}` : 'navegador: tudo certo')
process.exit(erros.length ? 1 : 0)
