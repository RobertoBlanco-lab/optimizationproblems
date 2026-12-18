#!/usr/bin/env python3
"""Cota alta del 13a: prueba independiente del cuadrilátero final. Si el certificado es correcto, NINGÚN arco de
longitud 1 puede quedarse fuera con todos los giros. Se atacan: el banco entero (arcos difíciles de todas las vueltas),
los arcos de Keller (corona C incluida) y un adversario fuerte (evolución diferencial, 2 a 12 tramos, varias semillas).
Autor: Roberto Blanco Gómez, con su motor matemático SyntheticMind (creado por él). Claude: solo asistente.
Uso: adversario_final.py DIRECTORIO_CERTIFICADO BANCO(estado.json)"""
import json, math, sys, time
from fractions import Fraction as Q
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import forma_alta as F, adversario_alta as AD

def principal():
    cab = json.loads((Path(sys.argv[1]) / "header.json").read_text())
    forma = {"theta": F.theta_de_T([Q(t) for t in cab["t"]]), "h": [float(Q(x)) for x in cab["h"]]}
    banco = json.loads(Path(sys.argv[2]).read_text())["banco"]
    t0 = time.time()
    ms = [(F.margen_giro(a["puntos"], forma["theta"], forma["h"])[0], a["nombre"]) for a in banco]
    ms.sort()
    print(f"banco: {len(banco)} arcos; margen mínimo {ms[0][0]:+.6f} ({ms[0][1]}); negativos: {sum(m < 0 for m, _ in ms)}"
          f"  [{time.time()-t0:.0f} s]", flush=True)
    for k, P in F.arcos_keller().items():
        for nombre, PP in ((k, P), (k + "_espejo", F.espejo(P))):
            print(f"  Keller {nombre}: margen {F.margen_giro(PP, forma['theta'], forma['h'])[0]:+.6f}")
    peor = (np.inf, None)
    for semilla in range(4):
        for k in range(2, 13):
            x, f = AD.evolucion(forma, k, pob=256, generaciones=250, semilla=100 * semilla + k)
            for v in AD.vertices_arcos(x[np.argsort(f)[:4]], k):
                m, _ = F.margen_giro(v, forma["theta"], forma["h"])
                if m < peor[0]:
                    peor = (m, k, v.tolist())
        print(f"  adversario semilla {semilla}: peor margen fino hasta ahora {peor[0]:+.6f} ({peor[1]} tramos) "
              f"[{time.time()-t0:.0f} s]", flush=True)
    Path("adversario_final.json").write_text(json.dumps({"certificado": sys.argv[1], "banco_min": ms[0],
                                                          "adversario_peor": peor}, indent=1))
    print("RESULTADO:", "ningún arco queda fuera" if peor[0] >= 0 and ms[0][0] >= 0 else "HAY ARCOS FUERA", flush=True)

principal()
