/** Joga centenas de partidas sem tela e mostra onde e como se morre. Uso: node ferramentas/dificuldade.ts [partidas por linha] */
import { mkdirSync, writeFileSync } from 'node:fs'
import { reproduzir, resumir } from '../src/sim/replay.ts'
import { PARADAS } from '../src/sim/fase.ts'
import { jogarSozinho, NIVEIS, type Nivel } from './robos.ts'

const n = Number(process.argv[2] ?? 200)
const meio = (l: number[]) => l.toSorted((a, b) => a - b)[l.length >> 1] ?? 0
let falhas = 0
console.log(`${n} partidas por linha; mortes e tempo por partida\n`)
console.log(['nível   ', 'jog.', 'tempo', 'mortes', 'sem continuar', 'por dinamite', ...PARADAS.map((_, i) => `parada ${i + 1}`)].join(' | '))
for (const nivel of Object.keys(NIVEIS) as Nivel[]) {
  for (const jogadores of [1, 2]) {
    const ps = Array.from({ length: n }, (_, i) => jogarSozinho(nivel, jogadores, i + 1))
    for (const p of ps) {
      const travou = p.estado.situacao !== 'venceu'
      if (!travou && resumir(reproduzir(p.replay)) === p.replay.resumo) continue
      falhas++
      mkdirSync('verificacao', { recursive: true })
      writeFileSync(`verificacao/${p.replay.id}.json`, JSON.stringify(p.replay))
      console.log(`  ${travou ? 'NÃO TERMINOU' : 'REPLAY DIFERENTE'}: verificacao/${p.replay.id}.json (parada ${p.estado.parada + 1}, onda ${p.estado.onda + 1})`)
    }
    const mortes = ps.flatMap((p) => p.mortes)
    const pct = (a: number, b: number) => `${b ? Math.round((100 * a) / b) : 0}%`
    console.log(
      [
        nivel.padEnd(8), `${jogadores}   `, `${Math.round(meio(ps.map((p) => p.estado.quadro)) / 60)} s`.padStart(5), (mortes.length / n).toFixed(1).padStart(6),
        pct(ps.filter((p) => !p.continuou).length, n).padStart(13), pct(mortes.filter((m) => m.causa === 'dinamite').length, mortes.length).padStart(12),
        ...PARADAS.map((_, i) => (mortes.filter((m) => m.parada === i).length / n).toFixed(1).padStart(8)),
      ].join(' | '),
    )
  }
}
if (falhas) console.log(`\n${falhas} partida(s) com problema`)
process.exitCode = falhas ? 1 : 0
