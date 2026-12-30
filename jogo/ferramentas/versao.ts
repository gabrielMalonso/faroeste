import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'

const raiz = new URL('..', import.meta.url)

/** Impressão digital das regras do jogo; muda quando a simulação ou o desenho da fase mudam. */
export function regras(): string {
  const h = createHash('sha256')
  for (const f of ['src/sim/sim.ts', 'src/sim/fase.ts']) h.update(readFileSync(new URL(f, raiz)))
  return h.digest('hex').slice(0, 10)
}

export function versao(): string {
  try {
    const git = (...a: string[]) => execFileSync('git', a, { cwd: raiz, encoding: 'utf8' }).trim()
    return git('rev-parse', '--short', 'HEAD') + (git('status', '--porcelain', '--', 'src') ? '+' : '')
  } catch {
    return 'sem-git'
  }
}
