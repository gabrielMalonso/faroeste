import assert from 'node:assert/strict'
import { mkdtempSync, readdirSync, rmSync } from 'node:fs'
import { request } from 'node:http'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { test } from 'node:test'
import { servir } from '../ferramentas/servidor.ts'

test('o servidor guarda só replays da própria página e não entrega arquivos de fora do jogo', async () => {
  const pasta = mkdtempSync(join(tmpdir(), 'faroeste-'))
  const s = await servir(0, pasta, '127.0.0.1')
  try {
    const manda = (corpo: string, origin = s.url) => fetch(`${s.url}/relatos`, { method: 'POST', body: corpo, headers: { origin } }).then((r) => r.status)
    const bom = JSON.stringify({ formato: 1, id: '20261230-abcd' })
    assert.equal(await manda(bom), 204)
    assert.equal(await manda(bom), 204)
    assert.deepEqual(readdirSync(pasta), ['20261230-abcd.json'])
    assert.equal(await manda(bom, 'https://outro.site'), 403)
    assert.equal(await manda(JSON.stringify({ formato: 1, id: '../../fora' })), 400)
    assert.equal(await manda('isto não é json'), 400)
    // caminho cru, sem o fetch arrumar os ".."
    for (const path of ['/../package.json', '/..%2fpackage.json', '/%']) {
      const status = await new Promise((ok, falha) => request(`${s.url}`, { path }, (r) => { r.resume(); ok(r.statusCode) }).on('error', falha).end())
      assert.ok(status === 404 || status === 400, `${path}: ${status}`)
    }
  } finally {
    s.fechar()
    rmSync(pasta, { recursive: true })
  }
})
