/** Percorre as telas do jogo no Chrome pelo teclado e com controles simulados. Uso: node ferramentas/navegador.mjs [url] */
import { abrirChrome, abrirJogo, endereco, folha } from './chrome.ts'
const { url, fechar } = await endereco(process.argv[2])
const nav = await abrirChrome()
const erros = []
const fotos = []
const abrir = () => abrirJogo(nav, url, erros)
const le = (p) => p.evaluate(() => {
  const { estado: e, tela } = globalThis.__faroeste.scene.getScene('rua').depuracao
  const j = e.jogadores.map((q) => ({ x: +q.x.toFixed(2), y: q.y, plano: q.plano, estado: q.estado, vidas: q.vidas, pontos: q.pontos }))
  return { tela, sit: e.situacao, t: e.t, quadro: e.quadro, cam: +e.cam.toFixed(1), bandidos: e.bandidos.length, j }
})
const foto = async (p, nome) => { const imagem = await p.screenshot({ type: 'jpeg', quality: 82 }); fotos.push({ nome, imagem }) }
/** Espera o jogo chegar numa situação, em vez de contar com o relógio. */
const ate = async (p, oque, serve, ms = 6000) => {
  const fim = Date.now() + ms
  while (Date.now() < fim) {
    if (serve(await le(p))) return
    await p.waitForTimeout(40)
  }
  erros.push(`FALHOU: ${oque}`)
}
/** Espera o jogo desenhar alguns quadros: com a máquina ocupada, milissegundos não garantem que ele viu a tecla. */
const quadros = (p, n = 4) => p.evaluate((n) => new Promise((ok) => { const f = () => (n-- > 0 ? requestAnimationFrame(f) : ok()); f() }), n)
const aperta = async (p, tecla) => { await p.keyboard.down(tecla); await quadros(p); await p.keyboard.up(tecla); await quadros(p) }
const diz = (n, v) => console.log(n, JSON.stringify(v))
const garante = (c, m) => { if (!c) erros.push(`FALHOU: ${m}`) }

/** Pula e pousa mirando para cada lado, atirando, no chão e na varanda. Foi assim que o jogo já congelou uma vez. */
async function pousos() {
  const p = await abrir()
  await aperta(p, 'KeyF')
  await p.evaluate(() => { globalThis.__faroeste.scene.getScene('rua').velocidade = 2 })
  const noChao = (s) => s.j[0].y === 0 || s.j[0].y === 3.4
  await p.keyboard.down('KeyF')
  for (const x of [2, 9]) {
    for (const mira of [['KeyS'], ['KeyS', 'KeyD'], ['KeyS', 'KeyA'], ['KeyW'], ['KeyW', 'KeyD'], ['KeyA'], []]) {
      await p.evaluate((x) => { const j = globalThis.__faroeste.scene.getScene('rua').depuracao.estado.jogadores[0]; Object.assign(j, { x, invencivel: 999, estado: 'normal' }) }, x)
      await p.keyboard.down('KeyG')
      await ate(p, `pular mirando ${mira}`, (s) => !noChao(s), 2000)
      await p.keyboard.up('KeyG')
      for (const m of mira) await p.keyboard.down(m)
      await ate(p, `pousar mirando ${mira}`, noChao, 2000)
      await quadros(p, 6)
      for (const m of mira) await p.keyboard.up(m)
      await quadros(p)
    }
  }
  const q = (await le(p)).quadro
  await quadros(p, 10)
  garante((await le(p)).quadro > q, 'o jogo continua andando depois dos pousos')
}

/** Aperta de tudo por alguns segundos; o jogo não pode parar nem registrar erro. */
async function aleatorio() {
  const p = await abrir()
  await aperta(p, 'Enter')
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
  await aperta(p, 'KeyZ')
  await p.waitForTimeout(200)
  let s = await le(p)
  garante(s.tela === 'jogo' && s.j.length === 1, 'tiro começa com 1 jogador')
  await p.keyboard.down('ArrowRight'); await p.keyboard.down('KeyZ')
  await p.waitForTimeout(1900)
  await foto(p, '2-rua')
  s = await le(p); diz('rua', s)
  garante(s.j[0].x > 6, 'seta anda')
  await p.keyboard.up('ArrowRight'); await p.keyboard.down('ArrowUp'); await p.waitForTimeout(80)
  await aperta(p, 'KeyX')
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
  await p.evaluate(() => {
    const e = globalThis.__faroeste.scene.getScene('rua').depuracao.estado
    const j = e.jogadores[0]
    j.invencivel = 0
    e.balas.push({ id: 99999, dono: -1, x: j.x + 1.5, y: j.y + 1, ax: j.x + 1.5, ay: j.y + 1, vx: -5.4, vy: 0, t: 0 })
  })
  await ate(p, 'bala de bandido derruba o jogador', (s) => s.j[0].estado === 'morto')
  await p.waitForTimeout(350); await foto(p, '5-morte'); diz('morte', await le(p))
}

/** Adianta a simulação com as próprias regras do jogo para fotografar pontos do meio e o fim. */
async function adiantado(n) {
  const p = await abrir()
  await aperta(p, n === 2 ? 'Enter' : 'KeyF')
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
    await ate(p, 'limpar a última onda vence', (s) => s.sit === 'venceu' && s.t > 75); await foto(p, '8-vitoria')
    diz('vitoria', await le(p))
    await aperta(p, 'KeyF'); await ate(p, 'depois da vitória volta ao título', (s) => s.tela === 'titulo')
    await p.waitForTimeout(150); await aperta(p, 'KeyF'); await ate(p, 'tiro começa outra partida', (s) => s.tela === 'jogo')
    await p.evaluate(() => { const j = globalThis.__faroeste.scene.getScene('rua').depuracao.estado.jogadores[0]; Object.assign(j, { vidas: 0, estado: 'morto', t: 90 }) })
    await ate(p, 'sem vidas, perde', (s) => s.sit === 'perdeu' && s.t > 75); await foto(p, '9-perdeu')
    await aperta(p, 'KeyF'); await ate(p, 'tiro continua', (s) => s.sit === 'jogando' && s.j[0].vidas === 3)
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
  const toque = async (i, b) => { await muda(i, { b: [b] }); await quadros(p); await muda(i, {}); await quadros(p) }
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
for (const r of await Promise.allSettled([sozinho(), adiantado(2), adiantado(1), comControle(), aleatorio(), pousos()])) if (r.status === 'rejected') erros.push(String(r.reason))
await folha(nav, fotos.sort((a, b) => parseInt(a.nome) - parseInt(b.nome)), 'verificacao/telas.png')
await nav.close()
fechar()
console.log(erros.length ? `ERROS:\n${[...new Set(erros)].join('\n')}` : 'navegador: tudo certo')
process.exit(erros.length ? 1 : 0)
