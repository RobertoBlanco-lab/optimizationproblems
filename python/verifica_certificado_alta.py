#!/usr/bin/env python3
"""Cota alta del 13a: re-comprobación del certificado ESCRITO (ficheros), con las reglas de checkTree/checkLeaf de
Keller (MoserWorm/UpperBound/Certificate/Checker.lean), en aritmética exacta.

Autor: Roberto Blanco Gómez, con su motor matemático SyntheticMind (creado por él). Claude: solo asistente.

Comprueba: (1) todas las colocaciones son SIN reflexión (mirror = 0) y ortogonales; (2) el cuadrilátero es del tipo
de Keller (rayos >= 0, los 4 lados existen) y tiene una cuerda > 1 (contiene un segmento unidad); (3) el árbol:
colocación no repetida en la rama y sus dos rayos; divisiones dentro de la celda madre, disjuntas y que la cubren
(cardinal); (4) cada hoja: filas válidas (S d p con d != p, N, E m r con (m, r) asignada en la rama), multiplicadores
>= 0, fuerzas que suman cero, las cuatro familias de normas <= cota (Geometry.valid) y cota LB = 1 exacta.
Uso: verifica_certificado_alta.py DIRECTORIO_CERTIFICADO
"""
import gzip
import json
import sys
from fractions import Fraction as Q
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import busqueda_alta as BA      # noqa: E402

exact = BA.exact


def lee_gz(p, lineas=False):
    with gzip.open(p, "rt") as f:
        return [json.loads(x) for x in f] if lineas else json.loads(f.read())


def principal():
    d = Path(sys.argv[1])
    cab = json.loads((d / "header.json").read_text())
    man = json.loads((d / "manifest.json").read_text())
    T, H, specs = cab["t"], cab["h"], cab["specs"]
    # (1) colocaciones
    assert all(s[-1] == 0 for s in specs), "hay colocaciones con reflexión"
    # (2) cuadrilátero
    BA.configura(T, H)
    area, V = BA.area_exacta(T, H)
    for i, n in enumerate(exact.NORMALS):
        assert n[0] ** 2 + n[1] ** 2 == 1
    diag = max((V[i][0] - V[j][0]) ** 2 + (V[i][1] - V[j][1]) ** 2 for i in range(4) for j in range(i + 1, 4))
    assert diag > 1, "ninguna cuerda de longitud > 1"
    g = exact.Geometry(specs)
    for s in specs:
        (a, b), (c, e) = exact.matrix(s)
        assert a * a + b * b == 1 and c * c + e * e == 1 and a * c + b * e == 0 and a * e - b * c == 1, \
            f"la colocación {s} no es un giro"
    assert (g.kR, g.kL) == (cab["kR"], cab["kL"])
    # (3)-(4) árbol y hojas
    arbol = lee_gz(d / "tree.json.gz")
    hojas = {}
    for nombre in man["files"]:
        for i, den, items in lee_gz(d / nombre, lineas=True):
            hojas[i] = (den, items)
    assert len(hojas) == cab["leaves"]
    n_lab = g.n
    vistas = 0
    pila = [(arbol, (), (0, g.kR, 0, g.kL), 0)]
    while pila:
        nodo, asign, rect, prof = pila.pop()
        assert prof <= 1000
        if nodo[0] == "p":
            m = nodo[1]
            assert 0 <= m < len(specs) and all(mm != m for mm, _ in asign), "colocación repetida o inexistente"
            pila.append((nodo[2], asign + ((m, 0),), rect, prof + 1))
            pila.append((nodo[3], asign + ((m, 1),), rect, prof + 1))
        elif nodo[0] == "s":
            lo, hi, qlo, qhi = rect
            celdas = [tuple(c) for c, _ in nodo[1]]
            for a, b, c, e in celdas:
                assert lo <= a <= b <= hi and qlo <= c <= e <= qhi, "celda fuera de la madre"
            for i in range(len(celdas)):
                for j in range(i + 1, len(celdas)):
                    a, b, c, e = celdas[i]
                    a2, b2, c2, e2 = celdas[j]
                    assert b < a2 or b2 < a or e < c2 or e2 < c, "celdas solapadas"
            assert sum((b - a + 1) * (e - c + 1) for a, b, c, e in celdas) == (hi - lo + 1) * (qhi - qlo + 1)
            for c, hijo in nodo[1]:
                pila.append((hijo, asign, tuple(c), prof + 1))
        elif nodo[0] == "l":
            den, items = hojas[nodo[1]]
            claves = [k for k, _ in items]
            pesos = [nn for _, nn in items]
            assert den > 0 and all(w >= 0 for w in pesos)
            for k in claves:
                if k < n_lab ** 2:
                    dd, p = divmod(k, n_lab)
                    assert dd != p
                elif k > n_lab ** 2:
                    m, r = divmod(k - n_lab ** 2 - 1, 2)
                    assert (m, r) in asign, "fila de escape de una colocación no asignada"
            filas = g.integer_rows(claves)
            assert g.valid(pesos, filas, list(rect)), f"hoja {nodo[1]} no válida"
            LB = sum(Q(w, den) * (-g.row(k)[1]) for k, w in zip(claves, pesos))
            assert LB >= 1, f"hoja {nodo[1]}: LB {LB} < 1"
            vistas += 1
        else:
            raise AssertionError(f"nodo desconocido {nodo[0]}")
    assert vistas == cab["leaves"]
    print(f"CERTIFICADO VÁLIDO: {vistas} hojas, {len(specs)} colocaciones todas sin reflexión, "
          f"etiquetas kR {g.kR} kL {g.kL}")
    print(f"T = {T}\nH = {H}\nárea exacta = {area}\n          = {float(area):.12f}\ndiagonal^2 máx = {float(diag):.6f}")
    print("vértices:", [(float(x), float(y)) for x, y in V])
    return 0


if __name__ == "__main__":
    sys.exit(principal())
