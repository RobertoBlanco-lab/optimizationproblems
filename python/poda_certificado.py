#!/usr/bin/env python3
"""Cota alta del 13a: poda del menú de un certificado. Quita las colocaciones vrot que el árbol no usa (no añaden
etiquetas) y renumera árbol y filas de escape. El resultado se vuelve a comprobar con verifica_certificado_alta.py.
Autor: Roberto Blanco Gómez, con su motor matemático SyntheticMind (creado por él). Claude: solo asistente.
Uso: poda_certificado.py ORIGEN DESTINO"""
import gzip, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import busqueda_alta as BA

def principal():
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    dst.mkdir(parents=True, exist_ok=True)
    cab = json.loads((src / "header.json").read_text())
    man = json.loads((src / "manifest.json").read_text())
    arbol = json.loads(gzip.open(src / "tree.json.gz", "rt").read())
    usados = set()
    pila = [arbol]
    while pila:
        n = pila.pop()
        if n[0] == "p":
            usados.add(n[1]); pila += [n[2], n[3]]
        elif n[0] == "s":
            pila += [h for _, h in n[1]]
    specs = cab["specs"]
    guarda = [i for i, s in enumerate(specs) if s[0] != "vrot" or i in usados]
    nuevo = {v: k for k, v in enumerate(guarda)}
    BA.configura(cab["t"], cab["h"])
    g0 = BA.exact.Geometry(specs)
    specs2 = [specs[i] for i in guarda]
    g1 = BA.exact.Geometry(specs2)
    assert (g0.n, g0.kR, g0.kL) == (g1.n, g1.kR, g1.kL), "la poda cambia las etiquetas"
    n2 = g0.n ** 2
    pila = [arbol]
    while pila:
        n = pila.pop()
        if n[0] == "p":
            n[1] = nuevo[n[1]]; pila += [n[2], n[3]]
        elif n[0] == "s":
            pila += [h for _, h in n[1]]
    with gzip.open(dst / "tree.json.gz", "wt") as f:
        f.write(json.dumps(arbol))
    for nombre in man["files"]:
        with gzip.open(src / nombre, "rt") as fi, gzip.open(dst / nombre, "wt") as fo:
            for linea in fi:
                i, den, items = json.loads(linea)
                for it in items:
                    if it[0] > n2:
                        m, r = divmod(it[0] - n2 - 1, 2)
                        it[0] = n2 + 1 + 2 * nuevo[m] + r
                fo.write(json.dumps([i, den, items]) + "\n")
    cab["specs"] = specs2
    (dst / "header.json").write_text(json.dumps(cab))
    (dst / "manifest.json").write_text(json.dumps(man))
    print(f"colocaciones {len(specs)} -> {len(specs2)} (usadas en el árbol: {len(usados)})")

principal()
