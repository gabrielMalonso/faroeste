/** Abre o jogo num Chrome sem janela, no Linux ou no Mac. */
import { existsSync, mkdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { chromium, type Browser, type Page } from 'playwright-core'
import type { Replay } from '../src/sim/replay.ts'
import { servir } from './servidor.ts'

export async function abrirChrome(): Promise<Browser> {
  if (process.platform !== 'linux') return chromium.launch({ channel: 'chrome' })
  // sem tela ligada, o Chrome do Linux só usa a placa de vídeo com estas opções
  return chromium.launch({ channel: 'chrome', args: ['--use-angle=gl-egl', '--ignore-gpu-blocklist'], ignoreDefaultArgs: ['--disable-gpu', '--enable-unsafe-swiftshader'] })
}

export async function abrirJogo(nav: Browser, url: string, erros: string[], tamanho = { width: 1600, height: 900 }): Promise<Page> {
  const p = await nav.newPage({ viewport: tamanho })
  p.on('pageerror', (e) => erros.push(String(e)))
  p.on('console', (m) => m.type() === 'error' && erros.push(m.text()))
  p.on('response', (r) => r.status() >= 400 && erros.push(`${r.status()} ${r.url()}`))
  await p.goto(url)
  await p.waitForFunction('globalThis.__faroeste?.scene?.getScene("rua")?.titulo', null, { timeout: 15000 })
  await p.waitForTimeout(400)
  return p
}

/** Usa o endereço dado ou sobe um servidor só para esta verificação. */
export async function endereco(url?: string): Promise<{ url: string; fechar: () => void }> {
  if (url) return { url, fechar: () => undefined }
  if (!existsSync(new URL('../dist/index.html', import.meta.url))) throw new Error('falta o build: rode pnpm build')
  return servir(0, join('verificacao', 'relatos'), '127.0.0.1')
}

/** Junta fotos legendadas numa imagem só, para olhar tudo de uma vez. */
export async function folha(nav: Browser, fotos: { nome: string; imagem: Buffer }[], arquivo: string, colunas = 3): Promise<void> {
  const p = await nav.newPage({ viewport: { width: colunas * 640 + 20, height: 400 } })
  const texto = (s: string) => s.replace(/[&<]/g, (c) => (c === '&' ? '&amp;' : '&lt;'))
  await p.setContent(`<body style="margin:10px;background:#222;color:#fff;font:20px sans-serif;display:grid;grid-template-columns:repeat(${colunas},1fr);gap:10px">${fotos.map((f) => `<div><img style="width:100%;display:block" src="data:image/jpeg;base64,${f.imagem.toString('base64')}">${texto(f.nome)}</div>`).join('')}`)
  await p.evaluate('Promise.all([...document.images].map((i) => i.decode()))')
  await p.screenshot({ path: arquivo, fullPage: true })
  await p.close()
}

/** Desenha no jogo os quadros pedidos de uma partida gravada. */
export async function fotografar(p: Page, replay: Replay, quadros: { quadro: number; nome: string }[]): Promise<{ nome: string; imagem: Buffer }[]> {
  const fotos = []
  for (const m of quadros) {
    await p.evaluate(`globalThis.__faroeste.scene.getScene("rua").fotografar(${JSON.stringify(replay)}, ${m.quadro})`)
    await p.evaluate('new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(ok))))')
    fotos.push({ nome: `${(m.quadro / 60).toFixed(1)} s · ${m.nome}`, imagem: await p.screenshot({ type: 'jpeg', quality: 82 }) })
  }
  return fotos
}

export function guardar(arquivo: string, conteudo: unknown): void {
  mkdirSync('verificacao', { recursive: true })
  writeFileSync(join('verificacao', arquivo), JSON.stringify(conteudo, null, 1))
}
