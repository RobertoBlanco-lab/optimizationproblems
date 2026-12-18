#!/usr/bin/env python3
"""Lab alta 5: el cuadrilátero de Gu (14 dic 2026, área 0,2575747) pasado por nuestro banco de arcos difíciles y el
adversario. Bibliografía: Gu, moser-worm-cover/PROOF.md (commit a7dcaf1); Tanaka, moser-worm-direct-cover (8c9f6fe).
Autor: Roberto Blanco Gómez, con su motor matemático SyntheticMind (creado por él). Claude: solo asistente.
Datos de Gu (PROOF.md, sección 1): alpha = T(r1), beta = T(r2), T(r) = 2r/(1-r^2), X, c-, c+;
K = {x >= alpha|y|, x - beta y <= X c-, x + beta y <= X c+}. Convención nuestra: n0 = cuña de arriba, n1 = cuña de
abajo (h0 = h1 = 0 en el vértice), n2 = lado lejano '-', n3 = lado lejano '+'."""
import json, math, sys, time
from fractions import Fraction as Q
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import forma_alta as F, adversario_alta as AD

def forma_gu():
    T = lambda r: 2 * r / (1 - r * r)
    al = T(Q(369935572053982755159273, 10**24)); be = T(Q(56499927566924380440651, 10**24))
    X = Q(180127033, 359790000); cm = Q(998646336333913070409, 10**21); cp = Q(9987233678537167165811, 10**22)
    t, e = (cm + cp) / 2, (cp - cm) / 2
    area = X * X / (al + be) * (t * t - al / be * e * e)
    a, b = float(al), float(be)
    N = [(-1, a), (-1, -a), (1, -b), (1, b)]
    th = [math.atan2(y, x) for x, y in N]
    H = [0.0, 0.0, float(X * cm) / math.hypot(1, b), float(X * cp) / math.hypot(1, b)]
    giro = -math.pi / 2 - th[1]                 # n1 -> (0, -1)
    th = [x + giro for x in th]
    th = [math.remainder(x, 2 * math.pi) for x in th]
    th[2] = th[2] % (2 * math.pi); th[3] = th[3] % (2 * math.pi)
    if th[0] > th[1]:
        th[0] -= 2 * math.pi
    return {"theta": th, "h": H, "area_exacta": float(area)}

def principal():
    g = forma_gu()
    Nf = F.normales(g["theta"])
    print("Gu: grados", np.round(np.degrees(g["theta"]), 4).tolist(), "h", np.round(g["h"], 6).tolist())
    print("  rayos", F.rayos(Nf), " área (semiplanos)", F.area_semiplanos(Nf, g["h"]), " área exacta", g["area_exacta"])
    banco = json.loads(Path("bucle2/estado.json").read_text())["banco"]
    t0 = time.time()
    tab = F.tablas(banco)
    m = F.margenes_banco(tab, g)
    o = np.argsort(m)
    print(f"  banco ({len(banco)} arcos): margen mínimo {m[o[0]]:+.6f} ({banco[o[0]]['nombre']}), "
          f"negativos {int((m < 0).sum())}, percentil 1 % {np.percentile(m, 1):+.6f}  [{time.time()-t0:.0f} s]")
    for k in o[:5]:
        fino = F.margen_giro(banco[k]["puntos"], g["theta"], g["h"])[0]
        print(f"    {banco[k]['nombre']}: malla {m[k]:+.6f}, fino {fino:+.6f}")
    for k, P in F.arcos_keller().items():
        print(f"  Keller {k}: {F.margen_giro(P, g['theta'], g['h'])[0]:+.6f}  espejo "
              f"{F.margen_giro(F.espejo(P), g['theta'], g['h'])[0]:+.6f}")
    peor = (9, None)
    for s in range(2):
        for k in range(2, 11):
            x, f = AD.evolucion(g, k, pob=256, generaciones=200, semilla=50 * s + k)
            for v in AD.vertices_arcos(x[np.argsort(f)[:3]], k):
                mm = F.margen_giro(v, g["theta"], g["h"])[0]
                if mm < peor[0]:
                    peor = (mm, k)
    print(f"  adversario: peor margen {peor[0]:+.6f} ({peor[1]} tramos)  [{time.time()-t0:.0f} s]")
    Path("lab_alta5_gu.json").write_text(json.dumps({"forma_gu": g, "banco_min": float(m[o[0]]),
        "banco_peor": banco[o[0]]["nombre"], "negativos": int((m < 0).sum()), "adversario": peor[0]}, indent=1))

principal()
