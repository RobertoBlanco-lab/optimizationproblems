#!/usr/bin/env bash
# Cota alta del 13a, cuadrilátero de área 0,256700469: comprobación completa en Lean, pensada para la torre (WSL).
#   bash lanza_lean_torre.sh [PROCESOS]      (6 si no se dice; cada proceso usa hasta unos 3 GB)
# Se puede parar con Ctrl-C y volver a lanzar: lo ya compilado no se repite.
# Autor: Roberto Blanco Gómez, con su motor matemático SyntheticMind (creado por él). Claude: solo asistente.
set -u
REGISTRO="lean_0256700.log"

apunta() { echo "$(date '+%Y-%m-%d %H:%M')  $*" | tee -a "$REGISTRO"; return 0; }

prepara_lean() {      # instala elan (el gestor de versiones de Lean) si no está; la versión la fija lean-toolchain
  export PATH="$HOME/.elan/bin:$PATH"
  if ! command -v lake >/dev/null 2>&1; then
    apunta "instalando elan..."
    curl -sSf https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh | sh -s -- -y --default-toolchain none \
      || { apunta "PARADA: no se pudo instalar elan (¿hay red?)"; return 1; }
    export PATH="$HOME/.elan/bin:$PATH"
  fi
  lake --version >> "$REGISTRO" 2>&1 || { apunta "PARADA: lake no arranca"; return 1; }
  return 0
}

prepara_mathlib() {   # baja Mathlib ya compilada (la revisión exacta de lake-manifest.json)
  if [ ! -d .lake/packages/mathlib/.lake/build/lib ]; then
    apunta "bajando Mathlib compilada (lake exe cache get)..."
    lake exe cache get >> "$REGISTRO" 2>&1 || { apunta "PARADA: falló lake exe cache get; mira $REGISTRO"; return 1; }
  fi
  return 0
}

principal() {
  local procesos="${1:-6}"
  cd "$(dirname "$0")" || { echo "PARADA: no puedo entrar en la carpeta"; return 1; }
  case "$procesos" in ''|*[!0-9]*) echo "PARADA: PROCESOS debe ser un número"; return 1 ;; esac
  command -v python3 >/dev/null 2>&1 || { echo "PARADA: falta python3"; return 1; }
  [ -f certificates/upper_rigido/header.json ] || { echo "PARADA: falta el certificado"; return 1; }
  prepara_lean || return 1
  prepara_mathlib || return 1
  apunta "empiezo la comprobación con $procesos procesos"
  python3 scripts/upper/verifica_rigido.py certificates/upper_rigido "$procesos" 2>&1 | tee -a "$REGISTRO"
  local r="${PIPESTATUS[0]}"
  if [ "$r" -eq 0 ]; then
    apunta "TERMINADO BIEN. Enunciado y axiomas:"
    lake env lean Prueba/Enunciado.lean 2>&1 | tee lean_enunciado_0256700.txt | tee -a "$REGISTRO"
  else
    apunta "PARADA: la comprobación no terminó (código $r). Se puede relanzar: sigue donde iba."
  fi
  return "$r"
}

principal "$@"
