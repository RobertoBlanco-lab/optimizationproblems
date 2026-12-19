#!/bin/bash
# remata_lean.sh — pone los dos módulos finales corregidos y termina la comprobación en Lean del 0,256700469.
# Autor: Roberto Blanco Gómez, con su motor matemático SyntheticMind (creado por él). Claude: solo asistente.
# Motivo: el generador heredado cortaba el árbol a profundidad 32 y el de este certificado tiene 46 (ver
# arregla_finales.py). No toca ni recompila ningún trozo. Se ejecuta en ~/lean_rigido_0256700:
#     bash arreglo_19dic/remata_lean.sh
# Se puede repetir. No sube nada a ningún sitio.
REG="lean_0256700.log"
GEN="MoserWorm/UpperBound/Certificate/Generated"
apunta() { echo "$(date '+%Y-%m-%d %H:%M')  $*" | tee -a "$REG"; }
para() { apunta "PARADA: $*"; return 1; }
huella() { sha256sum "$1" | awk '{print $1}'; }

coloca() {   # fichero nuevo, destino, huella que debe tener el destino ANTES del cambio
  local nuevo="$1" destino="$2" antes="$3" h
  [ -f "$nuevo" ] || { para "falta $nuevo"; return 1; }
  [ -f "$destino" ] || { para "falta $destino"; return 1; }
  h="$(huella "$destino")"
  if [ "$h" = "$(huella "$nuevo")" ]; then echo "  $destino: ya estaba puesto"; return 0; fi
  [ "$h" = "$antes" ] || { para "$destino no es el fichero que esperaba (huella $h). No toco nada: avisa."; return 1; }
  [ -f "$destino.antes" ] || cp "$destino" "$destino.antes" || { para "no pude guardar la copia de $destino"; return 1; }
  cp "$nuevo" "$destino" || { para "no pude copiar $nuevo"; return 1; }
  echo "  $destino: cambiado (copia en $destino.antes)"
}

construye() {   # un módulo, con su registro
  local m="$1" r=".lake/logs/upper_rigido/$1.log" t0=$SECONDS
  mkdir -p .lake/logs/upper_rigido
  if lake build "$m" > "$r" 2>&1; then apunta "${m##*.}: bien ($((SECONDS - t0)) s)"; return 0; fi
  apunta "${m##*.}: FALLA ($((SECONDS - t0)) s). Primeras líneas del error:"
  grep -n -m1 "error" "$r" | cut -c1-300 | tee -a "$REG"
  return 1
}

principal() {
  cd "$(dirname "$0")/.." || { echo "PARADA: no puedo entrar en la carpeta del proyecto"; return 1; }
  export PATH="$HOME/.elan/bin:$PATH"
  command -v lake >/dev/null 2>&1 || { para "no encuentro lake"; return 1; }
  [ -f "$GEN/Shard0.lean" ] && [ -f arreglo_19dic/SHA256SUMS ] || { para "esto no es la carpeta del proyecto o falta el arreglo"; return 1; }
  ( cd arreglo_19dic && sha256sum -c --quiet SHA256SUMS ) || { para "los ficheros del arreglo no tienen la huella debida"; return 1; }
  apunta "arreglo del 19 dic: corte de la frontera a profundidad 46"
  # Los dos módulos finales: si los de aquí son los que esperaba, se ponen los nuevos; si no, se corrigen en el sitio.
  if [ "$(huella "$GEN/Tree.lean")" = "dc80c0676226e73691a2f69dc9f1c528205d539201071d369f0d588e4ba94b67" ] && [ "$(huella "$GEN/Assembly.lean")" = "f7fd7902d3e52b65a74f236d493c5060285d39ce24d706c67c63bce8105a4b35" ]; then
    coloca arreglo_19dic/Tree.lean "$GEN/Tree.lean" dc80c0676226e73691a2f69dc9f1c528205d539201071d369f0d588e4ba94b67 || return 1
    coloca arreglo_19dic/Assembly.lean "$GEN/Assembly.lean" f7fd7902d3e52b65a74f236d493c5060285d39ce24d706c67c63bce8105a4b35 || return 1
  elif [ "$(huella "$GEN/Tree.lean")" = "$(huella arreglo_19dic/Tree.lean)" ] && [ "$(huella "$GEN/Assembly.lean")" = "$(huella arreglo_19dic/Assembly.lean)" ]; then
    echo "  Tree y Assembly: ya estaban puestos"
  else
    apunta "Tree o Assembly no son los que esperaba: los corrijo en el sitio con arregla_finales.py"
    python3 arreglo_19dic/arregla_finales.py "$PWD" 2>&1 | tee -a "$REG"
    [ "${PIPESTATUS[0]}" -eq 0 ] || { para "arregla_finales.py no pudo corregirlos"; return 1; }
  fi
  # El manifiesto y el generador solo dejan constancia (no entran en la compilación): si no cuadran, se avisa y se sigue.
  for par in "manifest.json|$GEN/manifest.json|a9fcd3fd4069ba561699b38466bed5ca18bfe9d2e663db140dbb2c8bd649223f" "export.py|scripts/upper/export.py|7b557600236dc58ead901d11fbf2b817abf9ed15476ef9cb5c52b4f2ca14503a"; do
    IFS='|' read -r nuevo destino antes <<< "$par"
    if [ "$(huella "$destino")" = "$antes" ] || [ "$(huella "$destino")" = "$(huella "arreglo_19dic/$nuevo")" ]; then coloca "arreglo_19dic/$nuevo" "$destino" "$antes" || return 1
    else apunta "AVISO: $destino no es el que esperaba; lo dejo como está (no afecta a la compilación)"; fi
  done
  cp arreglo_19dic/arregla_finales.py scripts/upper/arregla_finales.py
  construye MoserWorm.UpperBound.Certificate.Generated.Tree || { para "falla Tree"; return 1; }
  construye MoserWorm.UpperBound.Certificate.Generated.Assembly || { para "falla Assembly"; return 1; }
  construye MoserWorm.UpperBound.Main || { para "falla Main"; return 1; }
  lake env lean Prueba/Enunciado.lean > lean_enunciado_0256700.txt 2>&1 || { para "no pude imprimir el enunciado; mira lean_enunciado_0256700.txt"; return 1; }
  if grep -q "sorryAx" lean_enunciado_0256700.txt; then para "el enunciado depende de sorryAx"; return 1; fi
  grep -q "depends on axioms" lean_enunciado_0256700.txt || { para "no veo la línea de los axiomas"; return 1; }
  apunta "TERMINADO BIEN. Enunciado y axiomas:"
  cat lean_enunciado_0256700.txt | tee -a "$REG"
}

principal "$@"
