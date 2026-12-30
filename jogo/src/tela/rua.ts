/** Desenha o estado da simulação. Aqui não existe regra de jogo. */
import * as Phaser from 'phaser'
import { alturaJogador, avancar, B, continuar, entrar, HZ, novoEstado, type Bandido, type Estado, type Evento, type Jogador } from '../sim/sim.ts'
import { Gravador, reproduzir, type Replay } from '../sim/replay.ts'
import { Controles } from './controles.ts'
import { poseBandido, poseJogador, type Pose } from './poses.ts'
import { alternarMudo, ligarSom, tocar } from './sons.ts'

const PX = 150 // pixels por metro
const CHAO = 1080 - 1.2 * PX
const FONTE = 'Rye, Georgia, serif'
const HEROIS = ['bigode', 'barba'] as const
const NOMES = ['BIGODE', 'BARBA'] as const
const ATORES = [...HEROIS, 'pistoleiro', 'olheiro', 'dinamiteiro'] as const
const CAMADA = { fundo: 0, rua: 10, sombra: 14, varanda: 20, frente: 30, pessoas: 40, balas: 50, efeitos: 60, placar: 100, aviso: 110 }

interface Folha {
  largura: number
  altura: number
  pe: number
  anims: Record<string, number[]>
}

type Texto = Phaser.GameObjects.Text
type Imagem = Phaser.GameObjects.Image

export class Rua extends Phaser.Scene {
  private estado: Estado = novoEstado(1)
  private controles!: Controles
  private folhas: Record<string, Folha> = {}
  private pessoas = new Map<string, Phaser.GameObjects.Sprite>()
  private objetos = new Map<number, Imagem>()
  private sombras = new Map<string, Imagem>()
  private pedacos: Imagem[] = []
  private fundo!: Imagem
  private placares: Texto[] = []
  private aviso!: Texto
  private seta!: Texto
  private titulo!: Phaser.GameObjects.Container
  private sobra = 0
  private tela: 'titulo' | 'jogo' | 'pausa' | 'botoes' | 'foto' = 'titulo'
  private gravador: Gravador | undefined
  private errou = false
  private recado!: Texto
  /** só as verificações mexem nisto */
  velocidade = 1
  private motivoPausa = ''
  private ligados = 0
  private dicaControle!: Texto
  /** troca de botões: o que já foi escolhido, e se o botão anterior já foi solto */
  private troca: { id: string; escolhas: number[]; solto: boolean } = { id: '', escolhas: [], solto: false }
  private antes: number[] = []
  private paradoDesde = 0

  constructor() {
    super('rua')
  }

  preload(): void {
    const t = this.add.text(960, 540, 'Selando os cavalos...', { fontFamily: FONTE, fontSize: '48px', color: '#3a1d16' }).setOrigin(0.5)
    this.load.once('complete', () => t.destroy())
    this.load.setPath('arte')
    this.load.image('fundo', 'fundo.webp')
    for (let i = 0; i < 5; i++) {
      this.load.image(`rua_${i}`, `rua_${i}.webp`)
      this.load.image(`frente_${i}`, `frente_${i}.webp`)
    }
    for (const a of ATORES) {
      this.load.spritesheet(a, `${a}.webp`, { frameWidth: 480, frameHeight: 450 })
      this.load.json(a, `${a}.json`)
    }
  }

  create(): void {
    for (const a of ATORES) this.folhas[a] = this.cache.json.get(a) as Folha
    this.controles = new Controles(this)
    this.texturas()
    this.fundo = this.add.image(0, -66, 'fundo').setOrigin(0).setScrollFactor(0).setDepth(CAMADA.fundo)
    for (let i = 0; i < 5; i++) {
      this.pedacos.push(
        this.add.image(i * 1920, 0, `rua_${i}`).setOrigin(0).setDepth(CAMADA.rua),
        this.add.image(i * 1920, 0, `frente_${i}`).setOrigin(0).setDepth(CAMADA.frente),
      )
    }
    const estilo = { fontFamily: FONTE, fontSize: '40px', color: '#ffe9b0', stroke: '#2a1210', strokeThickness: 9 }
    this.placares = [
      this.add.text(44, 28, '', estilo),
      this.add.text(1876, 28, '', { ...estilo, align: 'right' }).setOrigin(1, 0),
    ]
    this.aviso = this.add.text(960, 430, '', { ...estilo, fontSize: '92px', strokeThickness: 16, align: 'center' }).setOrigin(0.5)
    this.seta = this.add.text(1800, 470, '➜', { ...estilo, fontSize: '120px', color: '#ffd23f' }).setOrigin(0.5)
    this.recado = this.add.text(960, 1030, '', { ...estilo, fontSize: '32px' }).setOrigin(0.5).setAlpha(0)
    for (const t of [...this.placares, this.aviso, this.seta, this.recado]) t.setScrollFactor(0).setDepth(CAMADA.placar)
    this.montarTitulo()
    // fechou ou recarregou no meio da partida
    window.addEventListener('pagehide', () => {
      if (this.gravador && this.gravador.quadros > 300 && this.estado.situacao === 'jogando') void this.guardarReplay('saiu')
    })
    this.input.keyboard?.on('keydown', (ev: KeyboardEvent) => this.tecla(ev))
  }

  /**
   * Desenha as peças pequenas numa imagem só. Com poucas imagens e nenhum Graphics na cena, o quadro inteiro vai
   * para a placa de vídeo num lote só. Isso também reduz (não zera) uma piscada rara do Chrome com NVIDIA em OpenGL no Linux, que às vezes
   * perde um lote; não acontece com Vulkan nem no Mac (Metal).
   */
  private texturas(): void {
    const g = this.make.graphics({}, false)
    const pecas: [string, number, number, number, number][] = []
    const peca = (nome: string, x: number, y: number, w: number, h: number, desenho: () => void) => {
      pecas.push([nome, x, y, w, h])
      g.save()
      g.translateCanvas(x, y)
      desenho()
      g.restore()
    }
    const estrela = (cor: number, r: number, pontas: number, dentro: number, c: number) => {
      const p: Phaser.Math.Vector2[] = []
      for (let i = 0; i < pontas * 2; i++) {
        const a = (Math.PI * i) / pontas - Math.PI / 2
        const q = i % 2 ? r * dentro : r
        p.push(new Phaser.Math.Vector2(c + Math.cos(a) * q, c + Math.sin(a) * q))
      }
      g.fillStyle(cor).fillPoints(p, true)
    }
    peca('explosao', 2, 2, 200, 200, () => {
      estrela(0x2a1210, 100, 9, 0.62, 100); estrela(0xf07a1e, 90, 9, 0.62, 100); estrela(0xffd23f, 66, 9, 0.62, 100); estrela(0xfff6d2, 38, 9, 0.62, 100)
    })
    peca('estrela', 210, 2, 92, 92, () => {
      estrela(0x2a1210, 44, 5, 0.52, 46); estrela(0xe8b13c, 36, 5, 0.52, 46)
      g.fillStyle(0xfff0b8).fillCircle(46, 46, 9)
    })
    // clarão do tiro, com a boca do cano à esquerda
    peca('clarao', 310, 2, 112, 80, () => {
      const f = (cor: number, k: number) => g.fillStyle(cor).fillPoints([[0, 40], [34, 22], [26, 2], [56, 24], [112, 40], [56, 56], [26, 78], [34, 58]].map(([x, y]) => new Phaser.Math.Vector2(x! * k, 40 + (y! - 40) * k)), true)
      f(0xffd23f, 1); f(0xfff6d2, 0.6)
    })
    peca('dinamite', 210, 100, 66, 54, () => {
      g.fillStyle(0x2a1210).fillRoundedRect(0, 10, 66, 34, 10).fillStyle(0xd8352a).fillRoundedRect(5, 15, 56, 24, 7).fillStyle(0xf4d9a0).fillRect(20, 15, 9, 24).fillRect(38, 15, 9, 24)
    })
    // vida extra: chapéu
    peca('vida', 310, 90, 90, 70, () => {
      g.fillStyle(0x2a1210).fillEllipse(45, 52, 90, 30).fillRoundedRect(20, 4, 50, 48, 14).fillStyle(0xd8a552).fillEllipse(45, 52, 78, 19).fillRoundedRect(26, 10, 38, 40, 10).fillStyle(0x7c2b22).fillRect(26, 38, 38, 9)
    })
    peca('bala', 210, 164, 48, 18, () => {
      g.fillStyle(0x2a1210).fillEllipse(24, 9, 48, 18).fillStyle(0xffd23f).fillEllipse(24, 9, 40, 11).fillStyle(0xfff6d2).fillEllipse(30, 9, 22, 6)
    })
    // bala do bandido: maior e vermelha, para dar para ver chegando
    peca('bala_inimiga', 266, 164, 34, 34, () => {
      g.fillStyle(0x2a1210).fillCircle(17, 17, 17).fillStyle(0xf0442c).fillCircle(17, 17, 13).fillStyle(0xffd9a0).fillCircle(13, 13, 5.5)
    })
    peca('poeira', 410, 90, 40, 40, () => g.fillStyle(0xf6dcae).fillCircle(20, 20, 20))
    peca('faisca', 410, 140, 24, 24, () => g.fillStyle(0xff8a1e).fillCircle(12, 12, 12).fillStyle(0xfff6d2).fillCircle(12, 12, 7))
    peca('sombra', 310, 170, 150, 24, () => g.fillStyle(0x3a1d2a).fillEllipse(75, 12, 150, 24))
    g.generateTexture('pecas', 464, 204)
    g.destroy()
    const imagem = this.textures.get('pecas')
    for (const [nome, x, y, w, h] of pecas) imagem.add(nome, 0, x, y, w, h)
  }

  private montarTitulo(): void {
    const t = (y: number, texto: string, tam: number, cor = '#ffe9b0', x = 960) =>
      this.add.text(x, y, texto, { fontFamily: FONTE, fontSize: `${tam}px`, color: cor, stroke: '#2a1210', strokeThickness: Math.max(6, tam * 0.16), align: 'center', lineSpacing: 10 }).setOrigin(0.5)
    const veu = this.add.rectangle(960, 540, 1920, 1080, 0x1c1018, 0.3)
    const painel = this.add.rectangle(960, 800, 1660, 440, 0x24120f, 0.86).setStrokeStyle(6, 0xe8b13c)
    const chamada = t(515, 'Aperte TIRO para começar', 54, '#ffd23f')
    this.tweens.add({ targets: chamada, alpha: 0.35, duration: 620, yoyo: true, repeat: -1 })
    const lista = (x: number, texto: string) => t(735, texto, 33, '#ffe9b0', x)
    this.dicaControle = t(882, '', 33, '#9fe0c8')
    this.titulo = this.add.container(0, 0, [
      veu, painel, t(225, 'FAROESTE', 210, '#ffb43a'), t(385, 'Confusão em Bigode City', 54), chamada,
      lista(560, 'UM JOGADOR\nAndar e mirar: setas ou WASD\nTiro: Z, J ou F (pode segurar)\nPulo: X, K, G ou espaço'),
      lista(1360, 'DOIS JOGADORES: aperte ENTER\nBigode: WASD, tiro F, pulo G\nBarba: setas, tiro vírgula, pulo ponto\nou um controle para cada um'),
      this.dicaControle,
      t(968, 'Cima + pulo: sobe na varanda    Baixo + pulo: desliza ou desce    P: pausa     M: som     R: guardar replay', 28, '#ffd23f'),
    ]).setScrollFactor(0).setDepth(CAMADA.aviso)
  }

  private tecla(ev: KeyboardEvent): void {
    if (ev.repeat) return
    ligarSom()
    if (ev.code === 'KeyM') alternarMudo()
    if (this.tela === 'botoes') {
      if (ev.code === 'Escape') this.tela = 'titulo'
      return
    }
    if (ev.code === 'KeyC' && this.tela === 'titulo' && this.ligados) {
      this.tela = 'botoes'
      this.troca = { id: '', escolhas: [], solto: false }
    }
    if (ev.code === 'KeyP' || ev.code === 'Escape') this.pausar()
    if (ev.code === 'Enter') this.segundo()
    if (ev.code === 'KeyR' && this.gravador) void this.guardarReplay('pedido')
  }

  private pausar(motivo = ''): void {
    if (this.tela === 'jogo') this.tela = 'pausa'
    else if (this.tela === 'pausa' && !motivo) this.tela = 'jogo'
    this.motivoPausa = motivo
  }

  /** Começa em dupla ou põe mais alguém na partida. */
  private segundo(): void {
    if (this.tela === 'titulo') this.comecar(2)
    else if (this.tela === 'jogo' && this.estado.jogadores.length < 2 && this.estado.situacao === 'jogando') {
      this.gravador?.acao('entrar')
      entrar(this.estado)
    }
  }

  /** Manda a partida gravada para o servidor do jogo. Sem ele (no `pnpm dev`, por exemplo), não faz nada. */
  async guardarReplay(motivo: string, detalhe?: string): Promise<string | undefined> {
    const g = this.gravador
    if (!g) return undefined
    const corpo = new Blob([JSON.stringify(g.fechar(this.estado, motivo, detalhe))], { type: 'application/json' })
    if (motivo === 'saiu') navigator.sendBeacon('relatos', corpo)
    else {
      const ok = await fetch('relatos', { method: 'POST', body: corpo }).then((r) => r.ok, () => false)
      if (motivo === 'pedido') {
        this.recado.setText(ok ? 'Replay guardado!' : 'Não consegui guardar o replay').setAlpha(1)
        this.tweens.add({ targets: this.recado, alpha: 0, delay: 1400, duration: 500 })
      }
    }
    return g.replay.id
  }

  /** Mostra uma partida gravada, parada no quadro pedido. */
  fotografar(replay: Replay, quadro: number): void {
    this.estado = reproduzir(replay, quadro)
    this.gravador = undefined
    this.tela = 'foto'
  }

  /** Start: no título começa, no jogo pausa; num segundo controle, faz o segundo jogador entrar. */
  private lerStart(): void {
    const ligados = this.controles.aparelhos().length
    if (ligados < this.ligados && this.tela === 'jogo') this.pausar('O controle desligou')
    this.ligados = ligados
    for (const i of this.controles.pausas()) {
      ligarSom()
      if (this.tela === 'titulo') this.comecar(1)
      else if (this.tela === 'jogo' && i > 0 && this.estado.jogadores.length < 2) this.segundo()
      else if (this.tela !== 'botoes') this.pausar()
    }
  }

  private trocarBotoes(): void {
    const { escolhas } = this.troca
    const agora = this.controles.crus().filter((c) => !this.troca.id || c.id === this.troca.id)
    if (!agora.length) this.troca.solto = true
    else if (this.troca.solto && !escolhas.includes(agora[0]!.botao)) {
      this.troca.id = agora[0]!.id
      this.troca.solto = false
      escolhas.push(agora[0]!.botao)
    }
    if (escolhas.length === 3 && this.troca.solto) {
      this.controles.guardar(this.troca.id, { tiro: [escolhas[0]!], pulo: [escolhas[1]!], pausa: [escolhas[2]!] })
      this.controles.pausas()
      this.tela = 'titulo'
    }
  }

  private comecar(jogadores: number): void {
    const semente = (Date.now() & 0x7fffffff) || 1
    this.estado = novoEstado(jogadores, semente)
    this.gravador = new Gravador(semente, jogadores, `${new Date().toISOString().slice(0, 19).replace(/\D/g, '')}-${Math.random().toString(36).slice(2, 6).padEnd(4, '0')}`, __VERSAO__, __REGRAS__)
    this.errou = false
    this.tela = 'jogo'
    ligarSom()
    this.sobra = 0
    this.paradoDesde = 0
  }

  /** Um erro aqui dentro faria o Phaser parar de vez: melhor perder um quadro e deixar o aviso no console. */
  override update(_agora: number, delta: number): void {
    try {
      this.quadroDoJogo(delta)
    } catch (erro) {
      console.error('erro no quadro', erro)
      if (!this.errou) void this.guardarReplay('erro', erro instanceof Error ? (erro.stack ?? erro.message) : String(erro))
      this.errou = true
    }
  }

  private quadroDoJogo(delta: number): void {
    if (this.tela === 'botoes') this.trocarBotoes()
    else this.lerStart()
    const e = this.estado
    const sozinho = this.tela === 'titulo' || this.tela === 'botoes' || e.jogadores.length < 2
    const entradas = this.controles.ler(sozinho ? 1 : 2)
    const apertou = (b: number) => entradas.some((v, i) => v & b && !((this.antes[i] ?? 0) & b))
    if (this.tela === 'titulo' && apertou(B.TIRO | B.PULO)) this.comecar(1)
    else if (this.tela === 'jogo' && e.situacao !== 'jogando' && e.t > 70 && apertou(B.TIRO)) {
      if (e.situacao === 'perdeu') {
        this.gravador?.acao('continuar')
        continuar(e)
      }
      else {
        this.tela = 'titulo'
        this.estado = novoEstado(1)
        this.gravador = undefined
      }
    }
    this.antes = entradas
    if (this.tela === 'jogo') {
      this.sobra = Math.min(this.sobra + (delta / 1000) * this.velocidade, 0.1 * this.velocidade)
      while (this.sobra >= 1 / HZ) {
        this.sobra -= 1 / HZ
        this.gravador?.passo(entradas)
        avancar(this.estado, entradas)
        for (const ev of this.estado.eventos) {
          this.efeito(ev)
          if (ev.tipo === 'fim' || ev.tipo === 'vitoria') void this.guardarReplay(this.estado.situacao)
        }
      }
    }
    this.desenhar(this.tela === 'jogo' ? this.sobra * HZ : 1)
  }

  // ---------------------------------------------------------------- desenho
  private desenhar(k: number): void {
    const e = this.estado
    const cam = e.acam + (e.cam - e.acam) * k
    this.cameras.main.scrollX = cam * PX
    this.fundo.x = -cam * PX * 0.085
    for (const q of this.pedacos) q.setVisible(q.x > cam * PX - 1920 && q.x < cam * PX + 1920)
    const vistos = new Set<string>()
    if (this.tela !== 'titulo' && this.tela !== 'botoes') for (const j of e.jogadores) this.desenharJogador(j, k, vistos)
    for (const b of e.bandidos) this.desenharBandido(b, k, vistos)
    for (const [chave, s] of this.pessoas) {
      if (!vistos.has(chave)) {
        s.destroy()
        this.pessoas.delete(chave)
        this.sombras.get(chave)?.destroy()
        this.sombras.delete(chave)
      }
    }
    this.desenharObjetos(k)
    this.desenharPlacar()
  }

  private pessoa(chave: string, ator: string, vistos: Set<string>): Phaser.GameObjects.Sprite {
    vistos.add(chave)
    let s = this.pessoas.get(chave)
    if (!s) {
      s = this.add.sprite(0, 0, ator).setOrigin(0.5, 1 - this.folhas[ator]!.pe)
      this.pessoas.set(chave, s)
      this.sombras.set(chave, this.add.image(0, 0, 'pecas', 'sombra').setDepth(CAMADA.sombra))
    }
    return s
  }

  private quadro(ator: string, [anim, i]: Pose): number {
    const anims = this.folhas[ator]!.anims
    const a = anims[anim] ?? anims.parado0!
    return a[Math.max(0, Math.floor(i)) % a.length]!
  }

  private colocar(chave: string, c: { x: number; y: number; ax: number; ay: number }, k: number, olha: number, plano: number): void {
    const x = c.ax + (c.x - c.ax) * k
    const y = c.ay + (c.y - c.ay) * k
    this.pessoas.get(chave)!.setPosition(x * PX, CHAO - y * PX).setFlipX(olha < 0).setDepth(plano === 1 ? CAMADA.varanda : CAMADA.pessoas)
    const alto = Math.min(1, Math.max(0, y) / 3)
    this.sombras.get(chave)!.setVisible(plano === 0).setPosition(x * PX + 8, CHAO + 2).setScale(1 - alto * 0.45).setAlpha(0.38 * (1 - alto * 0.6))
  }

  private desenharJogador(j: Jogador, k: number, vistos: Set<string>): void {
    if (j.estado === 'fora') return
    const ator = HEROIS[j.id % 2]!
    const s = this.pessoa(`j${j.id}`, ator, vistos)
    s.setFrame(this.quadro(ator, poseJogador(j, this.estado.quadro)))
    this.colocar(`j${j.id}`, j, k, j.olha, j.plano)
    s.setAlpha(j.invencivel > 0 && j.estado !== 'venceu' && Math.floor(this.estado.quadro / 5) % 2 ? 0.35 : 1)
    // coice do revólver
    if (j.recarga > 5 && j.estado !== 'morto') s.x -= j.olha * 5
  }

  private desenharBandido(b: Bandido, k: number, vistos: Set<string>): void {
    const s = this.pessoa(`b${b.id}`, b.tipo, vistos)
    s.setFrame(this.quadro(b.tipo, poseBandido(b, this.estado.quadro)))
    // quem despenca da varanda passa na frente do corrimão
    this.colocar(`b${b.id}`, b, k, b.olha, b.estado === 'cai' ? 0 : b.plano)
    s.setAlpha(b.estado === 'morre' && b.t > 60 ? Math.max(0, 1 - (b.t - 60) / 25) : 1)
    // pisca antes de atirar: é o aviso para o jogador
    if (b.estado === 'mira' && b.t > 24 && b.t < 38 && Math.floor(b.t / 4) % 2 === 0) s.setTint(0xffb0a0)
    else s.clearTint()
  }

  private desenharObjetos(k: number): void {
    const e = this.estado
    const vistos = new Set<number>()
    const pega = (id: number, textura: string, camada: number) => {
      vistos.add(id)
      let o = this.objetos.get(id)
      if (!o) {
        o = this.add.image(0, 0, 'pecas', textura).setDepth(camada)
        this.objetos.set(id, o)
      }
      return o
    }
    const px = (c: { x: number; ax: number }) => (c.ax + (c.x - c.ax) * k) * PX
    const py = (c: { y: number; ay: number }) => CHAO - (c.ay + (c.y - c.ay) * k) * PX
    for (const b of e.balas) pega(b.id, b.dono < 0 ? 'bala_inimiga' : 'bala', CAMADA.balas).setPosition(px(b), py(b)).setRotation(Math.atan2(-b.vy, b.vx))
    for (const d of e.dinamites) {
      const o = pega(d.id, 'dinamite', CAMADA.balas).setPosition(px(d), py(d) - 16)
      if (!d.parada) o.setRotation(d.t * 0.24)
      else o.setRotation(0).setScale(1 + (d.t > 24 ? 0.12 * Math.abs(Math.sin(d.t * 0.6)) : 0))
      pega(-d.id, 'faisca', CAMADA.balas + 1).setPosition(o.x + Math.cos(o.rotation) * 38, o.y + Math.sin(o.rotation) * 38 - 6).setScale(0.7 + (e.quadro % 3) * 0.25)
    }
    for (const i of e.itens) {
      const o = pega(i.id, i.tipo, CAMADA.balas).setPosition(px(i), py(i) - 42 - Math.sin(i.t * 0.08) * 6)
      o.setAlpha(i.t > 560 && Math.floor(i.t / 6) % 2 ? 0.3 : 1)
    }
    for (const [id, o] of this.objetos) {
      if (!vistos.has(id)) {
        o.destroy()
        this.objetos.delete(id)
      }
    }
  }

  private desenharPlacar(): void {
    const e = this.estado
    const jogando = this.tela !== 'titulo' && this.tela !== 'botoes'
    this.titulo.setVisible(this.tela === 'titulo')
    this.dicaControle.setText(
      this.ligados
        ? `${this.ligados > 1 ? `${this.ligados} controles ligados` : 'Controle ligado'}: X atira, A pula, Start pausa     C: trocar botões`
        : 'Tem controle? Ligue e aperte qualquer botão nele',
    )
    this.placares.forEach((t, i) => {
      const j = e.jogadores[i]
      t.setVisible(jogando)
      if (j) t.setText(`${NOMES[i]}   $ ${j.pontos}\nVidas: ${Math.max(0, j.vidas)}${j.duplo ? '   ★ tiro duplo' : ''}`)
      else t.setText('Enter: segundo jogador')
      t.setAlpha(j ? 1 : 0.6)
    })
    const total = e.jogadores.reduce((s, j) => s + j.pontos, 0)
    this.aviso.setText(
      this.tela === 'botoes'
        ? `TROCAR BOTÕES\nAperte no controle:\n${['TIRO', 'PULO', 'PAUSA', 'pronto!'][this.troca.escolhas.length]}`
        : this.tela === 'pausa' ? `PAUSA${this.motivoPausa ? `\n${this.motivoPausa}` : ''}` : !jogando ? '' : e.situacao === 'perdeu' ? 'OS BANDIDOS VENCERAM\nTIRO para continuar' : e.situacao === 'venceu' ? `BIGODE CITY ESTÁ SALVA!\nRecompensa: $ ${total}\nTIRO para voltar` : '',
    )
    // seta de "siga em frente" quando a tela esvazia
    const vazio = jogando && e.situacao === 'jogando' && e.bandidos.length === 0 && e.onda < 0
    this.paradoDesde = vazio ? this.paradoDesde + 1 : 0
    this.seta.setVisible(this.paradoDesde > 80 && Math.floor(this.time.now / 320) % 2 === 0)
  }

  private efeito(ev: Evento): void {
    tocar(ev)
    const x = ev.x * PX
    const y = CHAO - ev.y * PX
    if (ev.tipo === 'tiro') {
      const c = this.add.image(x, y, 'pecas', 'clarao').setOrigin(0, 0.5).setRotation(-ev.angulo).setScale(ev.bandido ? 0.75 : 0.6).setDepth(CAMADA.efeitos)
      this.time.delayedCall(55, () => c.destroy())
    } else if (ev.tipo === 'morte') {
      for (const j of this.estado.jogadores) if (j.estado === 'morto' && j.t <= 1) this.controles.vibrar(j.id, 320, 0.9)
    } else if (ev.tipo === 'explosao') {
      for (const j of this.estado.jogadores) this.controles.vibrar(j.id, 160, 0.45)
      const c = this.add.image(x, y, 'pecas', 'explosao').setDepth(CAMADA.efeitos).setScale(0.5).setAngle(Math.random() * 60)
      this.tweens.add({ targets: c, scale: 2.1, angle: '+=30', duration: 170, ease: 'Quad.out', onComplete: () => this.tweens.add({ targets: c, alpha: 0, scale: 2.3, duration: 190, onComplete: () => c.destroy() }) })
      this.nuvem(x, y, 12, 170)
      this.cameras.main.shake(180, 0.006)
    } else if (ev.tipo === 'acerto') {
      const c = this.add.image(x, y, 'pecas', 'explosao').setDepth(CAMADA.efeitos).setScale(0.28)
      this.tweens.add({ targets: c, scale: 0.55, alpha: 0, duration: 170, onComplete: () => c.destroy() })
    } else if (ev.tipo === 'pouso' || ev.tipo === 'pulo') this.nuvem(x, y, 4, 60)
    else if (ev.tipo === 'pontos') {
      const t = this.add.text(x, y, `$${ev.valor}`, { fontFamily: FONTE, fontSize: '36px', color: '#ffe27a', stroke: '#2a1210', strokeThickness: 8 }).setOrigin(0.5).setDepth(CAMADA.efeitos)
      this.tweens.add({ targets: t, y: y - 80, alpha: 0, duration: 800, ease: 'Quad.out', onComplete: () => t.destroy() })
    }
  }

  private nuvem(x: number, y: number, n: number, alcance: number): void {
    for (let i = 0; i < n; i++) {
      const a = Math.random() * Math.PI
      const c = this.add.image(x, y, 'pecas', 'poeira').setDepth(CAMADA.efeitos - 1).setScale(0.3 + Math.random() * 0.6).setAlpha(0.9)
      this.tweens.add({ targets: c, x: x + Math.cos(a) * alcance * (0.5 + Math.random()), y: y - Math.sin(a) * alcance * 0.5, scale: 0.05, duration: 260 + Math.random() * 260, ease: 'Quad.out', onComplete: () => c.destroy() })
    }
  }

  /** usado só nos testes no navegador */
  get depuracao(): { estado: Estado; tela: string; alturaJogador: typeof alturaJogador } {
    return { estado: this.estado, tela: this.tela, alturaJogador }
  }
}
