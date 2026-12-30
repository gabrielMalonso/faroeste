#!/usr/bin/env bash
# BLEND=1 também salva os .blend.
# Renderiza os três estilos em paralelo. Uso: renderizar.sh [--rascunho] [estilo|estilo-perto ...]
set -u
aqui=$(cd "$(dirname "$0")" && pwd); saida="$aqui/../../renders"; mkdir -p "$saida"
extra=(); nome=final
if [ "${1:-}" = --rascunho ]; then extra=(--rascunho); nome=rascunho; shift; fi
estilos=("$@"); [ $# -eq 0 ] && estilos=(cartum real pixel animacao anime quadrinho recorte anos30 16bits noite poente)
pids=()
for e in "${estilos[@]}"; do
  ( ini=$SECONDS; log="$saida/$e.log"
    timeout 540 blender -b --factory-startup -P "$aqui/cena.py" -- --estilo "${e%-perto}" $([[ $e == *-perto ]] && echo --perto) ${BLEND:+--blend "$aqui/${e%-perto}.blend"} --saida "$saida/${nome}_$e.png" "${extra[@]}" >"$log" 2>&1
    if [[ " pixel 16bits noite poente " == *" $e "* ]] && grep -q PRONTO "$log"; then
      mv "$saida/${nome}_$e.png" "$saida/${nome}_${e}_original.png"
      blender -b --factory-startup -P "$aqui/pos_pixel.py" -- "$saida/${nome}_${e}_original.png" "$saida/${nome}_$e.png" "$e" >"$log" 2>&1
    fi
    if [[ $e == anime* || $e == anos30* ]] && grep -q PRONTO "$log"; then
      blender -b --factory-startup -P "$aqui/pos_filme.py" -- "$saida/${nome}_$e.png" "$saida/${nome}_$e.png" "${e%-perto}" >"$log" 2>&1
    fi
    if grep -q PRONTO "$log"; then echo "$e ok em $((SECONDS-ini))s"; else echo "$e FALHOU"; grep -E 'Error|cena.py|geo.py|materiais.py|rosto.py|pos_pixel.py|pos_filme.py' "$log" | tail -6; exit 1; fi ) &
  pids+=($!)
done
r=0; for p in "${pids[@]}"; do wait "$p" || r=1; done; exit $r
