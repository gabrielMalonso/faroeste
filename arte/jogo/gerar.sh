#!/usr/bin/env bash
# Gera a arte do jogo e copia para jogo/public/arte. Uso: gerar.sh [fase] [bigode barba pistoleiro olheiro dinamiteiro]
set -u
raiz=$(cd "$(dirname "$0")/../.." && pwd); cd "$raiz"; dest=jogo/public/arte; mkdir -p "$dest" renders/logs
itens=("$@"); [ $# -eq 0 ] && itens=(fase bigode barba pistoleiro olheiro dinamiteiro)
webp(){ ffmpeg -y -loglevel error -i "$1" -c:v libwebp -quality "${3:-88}" -compression_level 4 "$2"; }
um(){
  local q=$1 ini=$SECONDS
  if [ "$q" = fase ]; then args=(--cena fase --saida renders/fase); else args=(--cena sprites --ator "$q" --saida renders/sprites); fi
  timeout 170 blender -b --factory-startup -P arte/estudo-estilo/cena.py -- --estilo cartum "${args[@]}" >"renders/logs/$q.log" 2>&1
  grep -q PRONTO "renders/logs/$q.log" || { echo "$q FALHOU"; grep -E 'Error|\.py", line' "renders/logs/$q.log" | tail -5; return 1; }
  if [ "$q" = fase ]; then
    for f in renders/fase/*.png; do webp "$f" "$dest/$(basename "${f%.png}").webp" 90 & done; wait
  else
    /usr/bin/montage "renders/sprites/$q"/0*.png -background none -tile 8x -geometry +0+0 "renders/sprites/$q.png"
    webp "renders/sprites/$q.png" "$dest/$q.webp"; cp "renders/sprites/$q/folha.json" "$dest/$q.json"
  fi
  echo "$q ok em $((SECONDS-ini))s"
}
# até 3 Blenders por vez: mais que isso falta memória de vídeo
pids=()
for q in "${itens[@]}"; do
  while [ "$(jobs -rp | wc -l)" -ge 3 ]; do wait -n; done
  um "$q" & pids+=($!)
done
r=0; for p in "${pids[@]}"; do wait "$p" || r=1; done; exit $r
