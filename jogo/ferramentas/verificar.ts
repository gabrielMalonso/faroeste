/** Roda todas as verificações, em paralelo quando dá. Uso: pnpm verificar */
import { spawn } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'

mkdirSync('verificacao', { recursive: true })
interface Resultado { nome: string; ok: boolean; s: number; saida: string }
const rodar = (nome: string, comando: string, ...args: string[]) =>
  new Promise<Resultado>((ok) => {
    const t = Date.now()
    let saida = ''
    const f = spawn(comando, args, { timeout: 110_000 })
    f.stdout.on('data', (d) => (saida += d))
    f.stderr.on('data', (d) => (saida += d))
    f.on('error', (e) => (saida += e))
    f.on('close', (codigo) => {
      const r = { nome, ok: codigo === 0, s: (Date.now() - t) / 1000, saida: saida.trim() }
      console.log(`${r.ok ? '✅' : '❌'} ${nome} (${r.s.toFixed(1)} s)`)
      ok(r)
    })
  })
const no = process.execPath
const bin = (n: string) => join('node_modules', '.bin', n)
const noNavegador = async () => {
  const build = await rodar('build', bin('vite'), 'build')
  if (!build.ok) return [build]
  return [build, ...(await Promise.all([rodar('telas no navegador', no, 'ferramentas/navegador.mjs'), rodar('robô joga a fase', no, 'ferramentas/robo.ts')]))]
}
const todos = (await Promise.all([rodar('tipos', bin('tsc'), '--noEmit'), rodar('regras', no, '--test', '--test-reporter=dot', 'testes/*.test.ts'), rodar('dificuldade', no, 'ferramentas/dificuldade.ts', '60'), noNavegador()])).flat()
for (const r of todos) if (!r.ok || r.nome === 'dificuldade' || r.nome === 'robô joga a fase') console.log(`\n--- ${r.nome}\n${r.saida.slice(-3500)}`)
const ruins = todos.filter((r) => !r.ok)
console.log(ruins.length ? `\nFALHOU: ${ruins.map((r) => r.nome).join(', ')}` : '\nTudo certo. Fotos para olhar: verificacao/telas.png e verificacao/robo.png')
process.exitCode = ruins.length ? 1 : 0
