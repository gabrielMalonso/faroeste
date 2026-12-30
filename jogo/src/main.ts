import '@fontsource/rye/latin-400.css'
import '@fontsource/rye/latin-ext-400.css'
import * as Phaser from 'phaser'
import { Rua } from './tela/rua.ts'

// a fonte precisa estar pronta antes do primeiro texto
await document.fonts.load('40px Rye', 'FAROESTE ção').catch(() => undefined)

const jogo = new Phaser.Game({
  type: Phaser.AUTO,
  parent: 'jogo',
  width: 1920,
  height: 1080,
  backgroundColor: '#8fd0e0',
  scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH },
  audio: { noAudio: true }, // os sons são gerados em tela/sons.ts
  scene: [Rua],
})
Object.assign(globalThis, { __faroeste: jogo })
