# Faroeste

Jogo de tiro lateral no navegador. Código, comentários e textos em português. Comece pelo `README.md`.

## Antes de dizer que ficou pronto

1. Rode `pnpm verificar` em `jogo/`. Tem que terminar em "Tudo certo".
2. **Olhe** `jogo/verificacao/telas.png` e `jogo/verificacao/robo.png`. Os testes não veem arte torta, texto cortado ou personagem sumido.
3. Mexeu em `src/sim/`? Compare `pnpm dificuldade 200` antes e depois e conte a diferença no PR.

## Quando alguém disser que algo deu errado jogando

Veja `pnpm replay`, depois `pnpm replay <id> --fotos`. Para um instante: `--quadro N` (mostra o estado; com `--fotos`, os quadros em volta).
Replay de regras antigas só roda no commit em que foi gravado; o comando diz qual.
Defeito corrigido vira teste que falha sem a correção.

## Regras da casa

- `src/sim/` não conhece tela, som, relógio nem `Math.random`: mesmas entradas, mesmo jogo. O online depende disso.
- Tudo que muda a partida fora dos botões (alguém entrar, continuar) precisa ir para o `Gravador`.
- Nos testes de navegador, espere pelo estado do jogo (`ate`, `quadros`), nunca por milissegundos, e não dependa de sorte.
- A escolha de desenho fica em `src/tela/poses.ts`, para o teste conferir que cada pose existe.
- Arte em `public/arte/` é gerada por `arte/jogo/gerar.sh`; não edite à mão.
- Nada de arte, nome, som ou ROM de outro jogo.
