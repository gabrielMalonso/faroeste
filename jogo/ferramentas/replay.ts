/**
 * Conta o que aconteceu numa partida gravada.
 * Uso: node ferramentas/replay.ts               lista as últimas
 *      node ferramentas/replay.ts ultimo|<arquivo ou id> [--fotos] [--quadro N]
 */
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { parseArgs } from 'node:util'
import { reproduzir, resumir, type Replay } from '../src/sim/replay.ts'
import { momentos } from './robos.ts'
import { regras } from './versao.ts'

const { positionals: [qual], values } = parseArgs({ allowPositionals: true, options: { fotos: { type: 'boolean' }, quadro: { type: 'string' } } })
const PASTA = 'relatos'
const ler = (f: string) => JSON.parse(readFileSync(f, 'utf8')) as Replay
const recentes = existsSync(PASTA) ? readdirSync(PASTA).filter((f) => f.endsWith('.json')).map((f) => join(PASTA, f)).sort((a, b) => statSync(b).mtimeMs - statSync(a).mtimeMs) : []
const seg = (q: number) => `${(q / 60).toFixed(1)} s`

if (!qual) {
  if (!recentes.length) console.log('nenhuma partida guardada ainda')
  for (const f of recentes.slice(0, 15)) {
    const r = ler(f)
    console.log(`${r.id}  ${statSync(f).mtime.toLocaleString('pt-BR')}  ${seg(r.passos.reduce((s, p) => s + p[0]!, 0)).padStart(8)}  ${r.avisos.map((a) => a.motivo).join(', ')}${r.regras === regras() ? '' : '  (regras antigas)'}`)
  }
} else {
  const arquivo = qual === 'ultimo' ? recentes[0] : existsSync(qual) ? qual : join(PASTA, `${qual}.json`)
  if (!arquivo) throw new Error('nenhuma partida guardada ainda')
  const r = ler(arquivo)
  console.log(`${arquivo}: versão ${r.versao}, ${r.jogadores} jogador(es) no começo`)
  if (r.regras !== regras()) console.log(`ATENÇÃO: gravado com outras regras. Para rever igual: git switch --detach ${r.versao.replace('+', '')}`)
  const fim = reproduzir(r)
  if (resumir(fim) !== r.resumo) console.log(`ATENÇÃO: a reprodução saiu diferente\n  no jogo: ${r.resumo}\n  aqui:    ${resumir(fim)}`)
  const lista = momentos(r)
  const linhas = [...lista.map((m) => ({ q: m.quadro, t: m.nome })), ...r.acoes.map((a) => ({ q: a.q, t: `>> ${a.tipo}` })), ...r.avisos.map((a) => ({ q: a.q, t: `!! ${a.motivo}${a.detalhe ? `: ${a.detalhe}` : ''}` }))]
  for (const l of linhas.sort((a, b) => a.q - b.q)) console.log(`${seg(l.q).padStart(9)}  q${l.q}  ${l.t}`)
  if (values.quadro) console.log(JSON.stringify(reproduzir(r, Number(values.quadro)), null, 1))
  if (values.fotos) {
    const { abrirChrome, abrirJogo, endereco, folha, fotografar } = await import('./chrome.ts')
    const erros: string[] = []
    const s = await endereco()
    const nav = await abrirChrome()
    const q = Number(values.quadro)
    const quadros = values.quadro ? [-45, -30, -15, -8, -4, 0, 4, 8, 15].map((d) => ({ quadro: Math.max(1, q + d), nome: `q${q + d}` })) : lista
    await folha(nav, await fotografar(await abrirJogo(nav, s.url, erros, { width: 960, height: 540 }), r, quadros), join('verificacao', 'replay.png'))
    await nav.close()
    s.fechar()
    console.log(erros.length ? `erros: ${erros.join('; ')}` : 'fotos em verificacao/replay.png')
  }
}
