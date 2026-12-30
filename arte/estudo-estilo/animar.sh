#!/usr/bin/env bash
# Vídeo em volta contínua da perseguição. Uso: animar.sh [estilo] [processos]
# Três processos usam ~4,8 GB de vídeo. Rode um estilo por vez: sem memória, o Blender grava quadros vazios.
set -eu
aqui=$(cd "$(dirname "$0")" && pwd); saida="$aqui/../../renders"; e=${1:-cartum}; n=${2:-3}
q="$saida/quadros_$e"; mkdir -p "$q"; pids=()
for ((i=0;i<n;i++)); do
  timeout 280 blender -b --factory-startup -P "$aqui/cena.py" -- --estilo "$e" --cena trem --saida "$q" --anima "$i/$n" >"$saida/anima_${e}_$i.log" 2>&1 & pids+=($!)
done
for p in "${pids[@]}"; do wait "$p"; done
[ "$(ls "$q"/0*.png | wc -l)" -eq 36 ] || { echo "faltam quadros"; grep -h Error "$saida"/anima_"$e"_*.log; exit 1; }
# cada quadro tem de parecer com o seguinte (inclusive o último com o primeiro)
for ((i=0;i<36;i++)); do
  a=$(printf %03d $i); b=$(printf %03d $(((i+1)%36)))
  { d=$(/usr/bin/compare -metric RMSE "$q/$a.png" "$q/$b.png" null: 2>&1 | sed 's/.*(\(.*\))/\1/') || true; awk -v d="$d" -v a="$a" 'BEGIN{if (d+0>0.18) print "quadro destoante: " a " (" d ")"}'; } &
done > "$q/erros.txt"; wait
[ -s "$q/erros.txt" ] && { cat "$q/erros.txt"; exit 1; }
ffmpeg -y -loglevel error -stream_loop 5 -framerate 24 -i "$q/%03d.png" -c:v libx264 -crf 17 -pix_fmt yuv420p -movflags +faststart "$saida/trem_$e.mp4"
echo "PRONTO $saida/trem_$e.mp4"
