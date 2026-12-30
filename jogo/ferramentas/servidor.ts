/** Serve a pasta dist e guarda os replays que o jogo manda. Uso: node ferramentas/servidor.ts [porta] */
import { mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { createServer } from 'node:http'
import type { AddressInfo } from 'node:net'
import { extname, join, resolve, sep } from 'node:path'
import { fileURLToPath } from 'node:url'

const RAIZ = fileURLToPath(new URL('..', import.meta.url))
const TIPOS: Record<string, string> = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json; charset=utf-8', '.webp': 'image/webp', '.woff2': 'font/woff2',
}
const MAIOR_REPLAY = 3_000_000
const MAX_REPLAYS = 2000

export function servir(porta = 0, relatos = join(RAIZ, 'relatos'), host?: string): Promise<{ url: string; relatos: string; fechar: () => void }> {
  const dist = resolve(RAIZ, 'dist')
  mkdirSync(relatos, { recursive: true })
  const servidor = createServer((req, res) => {
    const responde = (status: number, corpo: string | Buffer = '', tipo = 'text/plain; charset=utf-8', cache = 'no-cache') => {
      res.writeHead(status, { 'content-type': tipo, 'cache-control': cache, 'x-content-type-options': 'nosniff' })
      res.end(req.method === 'HEAD' ? undefined : corpo)
    }
    let caminho: string
    try {
      caminho = decodeURIComponent(new URL(req.url ?? '/', 'http://x').pathname)
    } catch {
      return responde(400)
    }
    if (req.method === 'POST' && caminho === '/relatos') {
      // só a própria página do jogo pode mandar
      const origem = req.headers.origin
      if (!origem || !URL.canParse(origem) || new URL(origem).host !== req.headers.host) return responde(403)
      const partes: Buffer[] = []
      let tamanho = 0
      req.on('data', (p: Buffer) => {
        tamanho += p.length
        if (tamanho > MAIOR_REPLAY) req.destroy()
        else partes.push(p)
      })
      req.on('end', () => {
        try {
          const r = JSON.parse(Buffer.concat(partes).toString('utf8')) as { formato?: number; id?: unknown }
          if (r.formato !== 1 || typeof r.id !== 'string' || !/^[a-z0-9-]{8,40}$/.test(r.id)) return responde(400)
          if (readdirSync(relatos).length >= MAX_REPLAYS) return responde(507)
          // a mesma partida regrava o próprio arquivo
          writeFileSync(join(relatos, `${r.id}.json`), JSON.stringify(r))
          responde(204)
        } catch {
          responde(400)
        }
      })
      return
    }
    if (req.method !== 'GET' && req.method !== 'HEAD') return responde(405)
    const arquivo = resolve(dist, `.${caminho === '/' ? '/index.html' : caminho}`)
    if (!arquivo.startsWith(dist + sep)) return responde(404)
    try {
      responde(200, readFileSync(arquivo), TIPOS[extname(arquivo)] ?? 'application/octet-stream', caminho.startsWith('/assets/') ? 'max-age=31536000, immutable' : 'no-cache')
    } catch {
      responde(404)
    }
  })
  return new Promise((ok, falha) => {
    servidor.once('error', falha)
    servidor.listen(porta, host, () => ok({ url: `http://localhost:${(servidor.address() as AddressInfo).port}`, relatos, fechar: () => { servidor.close(); servidor.closeAllConnections() } }))
  })
}

if (import.meta.main) {
  const s = await servir(Number(process.argv[2] ?? 4173))
  console.log(`jogo em ${s.url}, replays em ${s.relatos}`)
}
