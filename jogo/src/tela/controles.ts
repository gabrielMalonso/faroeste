/** Junta teclado e controles e devolve os botões de cada jogador como um número. */
import * as Phaser from 'phaser'
import { B } from '../sim/sim.ts'
import { apertado, lerAparelho, mapaDe, type Mapa } from './gamepad.ts'

const GUARDADO = 'faroeste.controles'

const ESQUERDA: Record<string, number> = { KeyA: B.ESQ, KeyD: B.DIR, KeyW: B.CIMA, KeyS: B.BAIXO, KeyF: B.TIRO, KeyG: B.PULO }
const SOLO: Record<string, number> = {
  ...ESQUERDA, KeyJ: B.TIRO, KeyK: B.PULO, Space: B.PULO,
  ArrowLeft: B.ESQ, ArrowRight: B.DIR, ArrowUp: B.CIMA, ArrowDown: B.BAIXO, KeyZ: B.TIRO, KeyX: B.PULO,
}
const DIREITA: Record<string, number> = {
  ArrowLeft: B.ESQ, ArrowRight: B.DIR, ArrowUp: B.CIMA, ArrowDown: B.BAIXO, Comma: B.TIRO, Period: B.PULO, Numpad1: B.TIRO, Numpad2: B.PULO,
}

export class Controles {
  private apertadas = new Set<string>()
  /** botões trocados pelo jogador, por modelo de controle */
  private salvos: Record<string, Mapa> = {}
  private pausaAntes = new Set<number>()

  constructor(cena: Phaser.Scene) {
    try {
      this.salvos = JSON.parse(localStorage.getItem(GUARDADO) ?? '{}')
    } catch {
      // sem armazenamento ou com dado estragado, fica no mapa de fábrica
    }
    const baixa = (ev: KeyboardEvent) => {
      if (ev.metaKey || ev.ctrlKey || ev.altKey) return
      if (ev.code in SOLO || ev.code in DIREITA) ev.preventDefault()
      this.apertadas.add(ev.code)
    }
    const sobe = (ev: KeyboardEvent) => this.apertadas.delete(ev.code)
    const solta = () => this.apertadas.clear()
    window.addEventListener('keydown', baixa)
    window.addEventListener('keyup', sobe)
    window.addEventListener('blur', solta)
    cena.events.once(Phaser.Scenes.Events.DESTROY, () => {
      window.removeEventListener('keydown', baixa)
      window.removeEventListener('keyup', sobe)
      window.removeEventListener('blur', solta)
    })
  }

  private teclas(mapa: Record<string, number>): number {
    let r = 0
    for (const c of this.apertadas) r |= mapa[c] ?? 0
    return r
  }

  /** Controles ligados. O navegador só mostra um controle depois que alguém aperta um botão nele. */
  aparelhos(): Gamepad[] {
    return [...(navigator.getGamepads?.() ?? [])].filter((g): g is Gamepad => !!g?.connected && g.buttons.length >= 4)
  }

  ler(jogadores: number): number[] {
    const c = this.aparelhos().map((g) => lerAparelho(g, mapaDe(g, this.salvos)))
    if (jogadores < 2) return [c.reduce((s, v) => s | v, this.teclas(SOLO))]
    return [this.teclas(ESQUERDA) | (c[0] ?? 0), this.teclas(DIREITA) | (c[1] ?? 0)]
  }

  /** Posição dos controles que acabaram de apertar Start. */
  pausas(): number[] {
    const novas: number[] = []
    const agora = new Set<number>()
    // o Mac às vezes mostra o mesmo controle duas vezes; um Start enquanto outro está apertado não conta
    const outroPreso = this.pausaAntes.size > 0
    this.aparelhos().forEach((g, i) => {
      if (!mapaDe(g, this.salvos).pausa.some((n) => apertado(g, n))) return
      agora.add(g.index)
      if (!outroPreso && !novas.length) novas.push(i)
    })
    this.pausaAntes = agora
    return novas
  }

  /** Todos os botões apertados agora, para a tela de trocar botões. */
  crus(): { id: string; botao: number }[] {
    return this.aparelhos().flatMap((g) => g.buttons.flatMap((_, n) => (apertado(g, n) ? [{ id: g.id, botao: n }] : [])))
  }

  guardar(id: string, mapa: Mapa): void {
    this.salvos[id] = mapa
    try {
      localStorage.setItem(GUARDADO, JSON.stringify(this.salvos))
    } catch {
      // vale só até fechar a aba
    }
  }

  vibrar(jogador: number, ms: number, forca: number): void {
    const motor = this.aparelhos()[jogador]?.vibrationActuator
    motor?.playEffect?.('dual-rumble', { duration: ms, strongMagnitude: forca, weakMagnitude: forca * 0.6 }).catch(() => undefined)
  }
}
