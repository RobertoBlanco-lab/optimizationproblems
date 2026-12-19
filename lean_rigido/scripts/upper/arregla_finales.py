#!/usr/bin/env python3
"""arregla_finales.py — corrige los módulos finales (Tree y Assembly) del certificado rígido en Lean.

Autor: Roberto Blanco Gómez, con su motor matemático SyntheticMind (creado por él). Claude: solo asistente.

Motivo (parada del 19 dic 2026 en la torre): los 6.991 trozos compilan, pero Tree falla en `frontierEq` con
«rfl failed: not definitionally equal». Causa: el generador heredado corta el árbol a profundidad fija 32
(`kCutFrontier 32`) y el árbol de este certificado tiene profundidad 46: por debajo del corte, la frontera de Lean son
subárboles enteros y no las hojas que listan los trozos (1.686 de las 13.982 hojas están a más de 32).

Arreglo, sin tocar ni recompilar ningún trozo:
  1. el corte pasa a ser la profundidad real del árbol, D (se calcula de tree.json.gz);
  2. el teorema de ensamblado pide las obligaciones con combustible 1000 − D, y los trozos las dan con 968. Para una
     HOJA el combustible es indiferente mientras sea positivo (la rama `.leaf` de `checkTree` no lo usa): se demuestra
     ese lema (`checkTree_leaf_fuel`), se comprueba con el núcleo que toda la frontera son hojas (`frontierLeaves`,
     `decide +kernel`) y con eso se pasa de 968 a 1000 − D.
Solo cambian Generated/Tree.lean y Generated/Assembly.lean (copia .antes de cada uno). Se puede repetir: si ya está
aplicado, no hace nada.

Uso: python3 scripts/upper/arregla_finales.py [CARPETA_DEL_PROYECTO]
"""
import gzip, json, sys
from pathlib import Path


def profundidad(arbol):
    """Profundidad máxima del árbol (número de nodos internos sobre la hoja más honda), sin recursión."""
    mayor, pila = 0, [(arbol, 0)]
    while pila:
        nodo, d = pila.pop()
        if nodo[0] == "l":
            mayor = max(mayor, d)
        elif nodo[0] == "p":
            pila.append((nodo[2], d + 1)); pila.append((nodo[3], d + 1))
        elif nodo[0] == "s":
            pila.extend((hijo, d + 1) for _, hijo in nodo[1])
        else:
            raise ValueError("nodo de árbol desconocido")
    return mayor


def cambia(texto, viejo, nuevo, veces=1):
    if texto.count(viejo) != veces:
        raise ValueError(f"esperaba {veces} vez/veces «{viejo[:60]}» y hay {texto.count(viejo)}")
    return texto.replace(viejo, nuevo)


LEMA_TREE = '''
/-- Whether a kernel tree is a leaf. -/
def kIsLeaf : KTree → Bool
  | .leaf _ => true
  | _ => false

/-- The cut depth is at least the depth of the tree: every frontier obligation is a leaf. -/
theorem frontierLeaves : (kCutFrontier {D} ktreeData [] {RECT}).all
    (fun ob => kIsLeaf ob.1) = true := by decide +kernel
'''

LEMA_ASSEMBLY = '''/-- On a leaf, `checkTree` does not depend on the (positive) fuel. -/
private theorem checkTree_leaf_fuel (ctx : Ctx) (f g : ℕ) (t : KTree) (h : kIsLeaf t = true)
    (as : List (ℕ × Fin 2)) (r : ℕ × ℕ × ℕ × ℕ) :
    checkTree ctx (f + 1) (decodeTree t) as r = checkTree ctx (g + 1) (decodeTree t) as r := by
  cases t with
  | leaf mu => rw [decodeTree]; simp only [checkTree]
  | pl m c0 c1 => simp [kIsLeaf] at h
  | split cells => simp [kIsLeaf] at h

'''

PUENTE = '''

private theorem all_obligations : ∀ ob ∈ kCutFrontier {D} ktreeData []
    {RECT}, checkTree (decodeCtx kctxData) {FUEL}
      (decodeTree ob.1) ob.2.1 ob.2.2 = true := by
  intro ob hob
  have hl : kIsLeaf ob.1 = true := (List.all_eq_true.mp frontierLeaves) ob hob
  exact (checkTree_leaf_fuel (decodeCtx kctxData) {FUEL1} 967 ob.1 hl ob.2.1 ob.2.2).trans
    (all_obligations968 ob hob)
'''


def principal(raiz):
    raiz = Path(raiz).resolve()
    gen = raiz / "MoserWorm/UpperBound/Certificate/Generated"
    f_tree, f_asm = gen / "Tree.lean", gen / "Assembly.lean"
    f_arbol = raiz / "certificates/upper_rigido/tree.json.gz"
    for f in (f_tree, f_asm, f_arbol):
        if not f.exists():
            print(f"PARADA: falta {f}"); return 1
    with gzip.open(f_arbol, "rt") as f:
        D = profundidad(json.load(f))
    if not (1 <= D <= 900):
        print(f"PARADA: profundidad {D} fuera de lo previsto"); return 1
    tree, asm = f_tree.read_text(), f_asm.read_text()
    if "frontierLeaves" in tree and "all_obligations968" in asm:
        print(f"ya estaba aplicado (profundidad {D}); no cambio nada"); return 0
    if D <= 32:
        print(f"PARADA: la profundidad es {D} <= 32; el fallo no es este"); return 1
    try:
        import re
        m = re.search(r"kCutFrontier 32 ktreeData \[\] (\(0, \d+, 0, \d+\)) =", tree)
        if not m: raise ValueError("no encuentro el enunciado de frontierEq")
        rect = m.group(1)
        tree = cambia(tree, "theorem topOK : kCutTop kctxData.eRows.length 32 ktreeData []", f"theorem topOK : kCutTop kctxData.eRows.length {D} ktreeData []")
        tree = cambia(tree, "theorem frontierEq : kCutFrontier 32 ktreeData []", f"theorem frontierEq : kCutFrontier {D} ktreeData []")
        fin = "\nend MoserWorm.UpperBound.Certificate.Generated"
        tree = cambia(tree, fin, LEMA_TREE.replace("{D}", str(D)).replace("{RECT}", rect) + fin)
        viejo = ("private theorem all_obligations : ∀ ob ∈ kCutFrontier 32 ktreeData []\n"
                 f"    {rect}, checkTree (decodeCtx kctxData) 968\n")
        nuevo = (LEMA_ASSEMBLY + f"private theorem all_obligations968 : ∀ ob ∈ kCutFrontier {D} ktreeData []\n"
                 f"    {rect}, checkTree (decodeCtx kctxData) 968\n")
        asm = cambia(asm, viejo, nuevo)
        # el puente va justo después de la demostración de all_obligations968, que acaba en «exact acceptedN»
        m = re.search(r"\n  exact accepted(\d+)\n", asm)
        if not m or len(re.findall(r"\n  exact accepted\d+\n", asm)) != 1: raise ValueError("no encuentro el final de all_obligations")
        puente = PUENTE.rstrip("\n").replace("{D}", str(D)).replace("{RECT}", rect).replace("{FUEL1}", str(999 - D)).replace("{FUEL}", str(1000 - D))
        asm = asm[:m.end() - 1] + puente + asm[m.end() - 1:]
        asm = cambia(asm, "  checkCert_of_kernel kCertData kctxData 32 (by omega)\n", f"  checkCert_of_kernel kCertData kctxData {D} (by omega)\n")
    except ValueError as e:
        print(f"PARADA: {e}. No he cambiado nada."); return 1
    for f, t in ((f_tree, tree), (f_asm, asm)):
        copia = f.with_suffix(".lean.antes")
        if not copia.exists(): copia.write_text(f.read_text())
        f.write_text(t)
    print(f"hecho: corte a profundidad {D}, combustible de las hojas {1000 - D}; copias .antes guardadas")
    return 0


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]))
