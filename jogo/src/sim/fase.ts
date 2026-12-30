/** Desenho da fase 1: onde ficam as varandas e quando cada bandido aparece. */

export type TipoBandido = 'pistoleiro' | 'olheiro' | 'dinamiteiro'

export interface Chegada {
  /** aparece quando a borda esquerda da tela passa deste ponto da rua, em metros */
  cam: number
  tipo: TipoBandido
  lado: 'esq' | 'dir'
  /** posição fixa numa varanda; sem isso, chega andando pela rua */
  varanda?: number
}

/** Varandas em que dá para subir: [início, fim] em metros. Saloon, hotel e cadeia. */
export const PLATAFORMAS: readonly (readonly [number, number])[] = [
  [5.5, 13.85],
  [26.0, 34.35],
  [54.5, 62.85],
]

const p = (cam: number, lado: 'esq' | 'dir' = 'dir'): Chegada => ({ cam, tipo: 'pistoleiro', lado })
const d = (cam: number, lado: 'esq' | 'dir' = 'dir'): Chegada => ({ cam, tipo: 'dinamiteiro', lado })
const o = (cam: number, varanda: number): Chegada => ({ cam, tipo: 'olheiro', lado: 'dir', varanda })
const dv = (cam: number, varanda: number): Chegada => ({ cam, tipo: 'dinamiteiro', lado: 'dir', varanda })

export const FASE: readonly Chegada[] = [
  // chegada na cidade
  p(0.3), p(1.6), o(2.2, 12.6), p(3.6), p(4.4, 'esq'),
  // armazém e caixa d'água
  p(6.5), d(7.6), p(9), p(9.2, 'esq'), p(11), d(12.2), p(12.6),
  // hotel, com gente nas duas alturas
  o(15.5, 27.4), p(16.2), o(18, 32.8), p(18.6), p(19.4, 'esq'), dv(21, 33.4), p(22.4), p(23.2),
  // banco e carroça
  p(25.5), p(25.8), d(27.4), p(28.6, 'esq'), p(30), d(31.6), p(32), p(33.4, 'esq'), p(35), p(35.3),
  // barbearia
  d(37), p(38.4), p(39.6), p(40.2, 'esq'), d(42), p(43), p(43.4), o(45, 56), p(46.4), p(47.2, 'esq'), d(48.6),
]

export interface Parada {
  cam: number
  ondas: readonly (readonly Chegada[])[]
}

/** Pontos em que a tela trava até as ondas de bandidos acabarem. A última é a frente da cadeia, o fim da fase. */
export const PARADAS: readonly Parada[] = [
  { cam: 4.8, ondas: [[p(0), p(0, 'esq'), o(0, 7.2)], [p(0), o(0, 12.4), p(0, 'esq')]] },
  { cam: 14, ondas: [[p(0), d(0, 'esq')], [p(0), p(0, 'esq'), d(0)]] },
  { cam: 25, ondas: [[o(0, 27), o(0, 33.4), p(0)], [dv(0, 30.4), p(0, 'esq'), p(0)], [o(0, 28), p(0), p(0, 'esq'), d(0)]] },
  { cam: 38.5, ondas: [[p(0), p(0, 'esq'), d(0)], [d(0, 'esq'), p(0), p(0)]] },
  {
    cam: 51.2,
    ondas: [
      [p(0), p(0, 'esq'), o(0, 57)],
      [d(0), p(0), p(0, 'esq'), o(0, 61.4)],
      [dv(0, 56.4), o(0, 61.6), p(0), p(0, 'esq'), d(0, 'esq')],
    ],
  },
]
