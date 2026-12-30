/** Escolhe a animação e o quadro de cada personagem. Sem Phaser, para o teste conferir que todo desenho pedido existe. */
import type { Bandido, Jogador } from '../sim/sim.ts'

export type Pose = [animacao: string, quadro: number]

export function poseJogador(j: Jogador, relogio: number): Pose {
  if (j.estado === 'morto') return ['morrer', Math.min(4, j.t / 6)]
  if (j.estado === 'venceu') return ['vitoria', 0]
  if (j.estado === 'desliza') return ['deslizar', 0]
  if (!j.chao) return [`pular${j.mira}`, j.vy > 0 ? 0 : 1]
  if (j.agachado) return ['agachado', relogio / 26]
  return j.andando ? [`correr${j.mira}`, (j.passo / 2.06) * 8] : [`parado${j.mira}`, relogio / 26]
}

export function poseBandido(b: Bandido, relogio: number): Pose {
  if (b.estado === 'morre') return ['morrer', Math.min(4, b.t / 6)]
  if (b.estado === 'cai') return ['cair', b.t < 14 ? 0 : 1]
  if (b.estado === 'anda') return ['correr0', (b.passo / 2.06) * 8]
  if (b.estado === 'arremessa') return ['arremesso', b.t < 24 ? 0 : b.t < 33 ? 1 : 2]
  const mira = b.estado !== 'mira' ? 0 : b.mira > 24 ? 45 : b.mira < -24 ? -45 : 0
  return [`parado${mira}`, relogio / 26]
}
