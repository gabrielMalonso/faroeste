# Faroeste

Jogo de tiro lateral de faroeste para jogar com amigos, no Windows, Mac e Linux. Nome provisório.
Personagens, cenário e arte são originais: nada aqui vem de outro jogo.

## Etapas

| # | Escopo | Estado |
| --- | --- | --- |
| 1 | Estudo de estilo: escolhido o **cartum** | ✅ |
| 2 | Arte do jogo: 2 heróis, 3 bandidos, rua de Bigode City | ✅ |
| 3 | Primeira versão local no navegador, 1 ou 2 jogadores | 🔄 em teste |
| 4 | Ajustes depois de jogar | na fila |
| 5 | Online por link (Convex para a sala, WebRTC para a partida) | na fila |
| 6 | Fase completa: chefe, manada, música | na fila |

## Jogar

Precisa do Node 24 e do pnpm.

```bash
cd jogo && pnpm install
pnpm dev      # desenvolvimento, recarrega sozinho
pnpm jogar    # versão final em http://localhost:4173, guardando os replays
```

No Linux de casa o jogo fica no ar pelo serviço `faroeste` (`systemctl --user status|stop faroeste`), até reiniciar a máquina.

## Verificar

```bash
pnpm verificar          # tudo, em menos de um minuto; fotos em jogo/verificacao/
pnpm dificuldade 200    # robôs jogam 1.200 partidas sem tela e mostram onde se morre
pnpm robo               # um robô joga a fase inteira no Chrome
pnpm replay             # lista as partidas guardadas
pnpm replay ultimo --fotos   # conta a última partida, com foto de cada momento
```

Toda partida fica gravada em `jogo/relatos/` (só nesta máquina, fora do git): a semente e os botões de cada quadro. O jogo
grava quando a partida termina, quando dá erro, quando a página fecha e quando alguém aperta R.

As regras ficam em `jogo/src/sim/` (sem tela nem som, 60 passos por segundo, mesmas entradas = mesmo jogo, pensando no
online). `jogo/src/sim/fase.ts` diz onde cada bandido aparece. `jogo/src/tela/` cuida do desenho, teclas e sons.

## Pastas

- `estudos/01-estilo/`: primeira rodada (cartum, realista, pixel, animação 3D, anime).
- `estudos/02-cartoon-e-pixel/`: segunda rodada, seis variações de cartoon e pixel art.
- `estudos/03-trem/`: perseguição a cavalo ao lado do trem, imagem e vídeo.
- `estudos/04-primeira-versao/`: fotos da primeira versão jogável.
- `jogo/`: o jogo (TypeScript + Phaser). `jogo/public/arte/` é gerada por `arte/jogo/gerar.sh`.
- `arte/jogo/`: scripts que geram personagens e rua para o jogo.
- `arte/estudo-estilo/`: scripts que montam a cena no Blender. Também guarda os `.blend` gerados.
- `renders/`: saídas temporárias (fora do git).

## Renderizar

Precisa do Blender 5.3 no PATH. O estilo realista usa placa NVIDIA (OptiX).

```bash
arte/estudo-estilo/renderizar.sh                # todos, em qualidade final
arte/estudo-estilo/renderizar.sh --rascunho     # mais rápido
arte/estudo-estilo/renderizar.sh anime anime-perto   # só alguns; -perto é o close do herói
arte/estudo-estilo/animar.sh cartum              # vídeo da perseguição (ou cartumtarde)
```

## Licença

[MIT](LICENSE).
