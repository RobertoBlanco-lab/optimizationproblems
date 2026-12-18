#!/usr/bin/env python3
"""Cota alta del 13a: la búsqueda de Keller (arXiv:2609.21968, scripts/upper) sobre un cuadrilátero NUEVO y solo con
colocaciones sin reflexión.

Autor: Roberto Blanco Gómez, con su motor matemático SyntheticMind (creado por él). Claude: solo asistente.

Lo único de Keller que depende del cuadrilátero son T (semitangentes de las normales), H (constantes) y RAYS (los dos
rayos del criterio de traslación). Se cambian EN SITIO (las mismas listas que ven exact.py y search_model.py) en cada
proceso trabajador; las hojas siguen comprobándose con la aritmética exacta de exact.Geometry.valid.
Forma normal sin reflexión: se invierte el sentido de recorrido del arco (misma traza, misma longitud).
"""
import json
import math
import pickle
import zlib
import os
import sys
import time
from collections import deque
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from fractions import Fraction as Q
from multiprocessing import get_context
from pathlib import Path

KELLER = Path("/home/claude/moser/terceros/keller")
sys.path.insert(0, str(KELLER / "scripts/upper"))
sys.path.insert(0, str(KELLER / "scripts"))
import exact            # noqa: E402
import search_model     # noqa: E402

MAX_PROF = 128
TRABAJADOR = None


def rayos_exactos(N):
    (x0, y0), (x1, y1) = N[0], N[1]
    det = x0 * y1 - x1 * y0
    if det == 0:
        raise ValueError("normales 0 y 1 paralelas")

    def sol(v):
        return (v[0] * y1 - x1 * v[1]) / det, (x0 * v[1] - v[0] * y0) / det

    a0, a1 = sol((-N[2][0], -N[2][1]))
    b0, b1 = sol((-N[3][0], -N[3][1]))
    if min(a0, a1, b0, b1) < 0:
        raise ValueError("el cuadrilátero no es del tipo de Keller (rayos negativos)")
    return [[a0, a1, Q(1), Q(0)], [b0, b1, Q(0), Q(1)]]


def configura(T, H):
    """Pone el cuadrilátero (T, H racionales) en los módulos de Keller, cambiando las listas en sitio."""
    T = [Q(t) for t in T]
    H = [Q(x) for x in H]
    if H[0] != 0 or H[1] != 0:
        raise ValueError("h0 = h1 = 0 obligatorio")
    exact.T[:] = T
    exact.H[:] = H
    exact.NORMALS[:] = [exact.unit(t) for t in T]
    exact.RAYS[:] = rayos_exactos(exact.NORMALS)
    assert search_model.T is exact.T and search_model.H is exact.H


def area_exacta(T, H):
    N = [exact.unit(Q(t)) for t in T]
    H = [Q(x) for x in H]
    V = []
    for i in range(4):
        (a1, b1), (a2, b2) = N[i], N[(i + 1) % 4]
        det = a1 * b2 - a2 * b1
        V.append(((H[i] * b2 - H[(i + 1) % 4] * b1) / det, (a1 * H[(i + 1) % 4] - a2 * H[i]) / det))
    for v in V:     # los 4 vértices consecutivos deben estar en K (los 4 lados existen)
        if any(n[0] * v[0] + n[1] * v[1] > h for n, h in zip(N, H)):
            raise ValueError("un lado sobra: el cuadrilátero degenera")
    return abs(sum(V[i][0] * V[(i + 1) % 4][1] - V[(i + 1) % 4][0] * V[i][1] for i in range(4))) / 2, V


def t_de_angulo(phi, den=4000):
    """Semitangente racional de un giro phi (rad) de K."""
    phi = math.remainder(phi, 2 * math.pi)
    if abs(abs(phi) - math.pi) < 1e-9:
        phi = math.copysign(math.pi - 1e-6, phi)
    return str(Q(math.tan(phi / 2)).limit_denominator(den))


def menu(extra_vrot=(), extra_rot=()):
    """Colocaciones sin reflexión: 8 a ras, las 4 de giro de Keller, su malla vrot de 0,5° y las añadidas."""
    cab = json.loads((KELLER / "certificates/upper/header.json").read_text())
    base = [s for s in cab["specs"] if s[-1] == 0]
    specs = [s for s in base if s[0] == "flush"]
    specs += [s for s in base if s[0] == "rot"] + [["rot", t, 0] for t in extra_rot]
    specs += [s for s in base if s[0] == "vrot"] + [["vrot", t, 0] for t in extra_vrot]
    vistos, out = set(), []
    for s in specs:
        clave = json.dumps(s)
        if clave not in vistos:
            vistos.add(clave)
            out.append(s)
    return out


def cabecera(T, H, specs):
    configura(T, H)
    g = exact.Geometry(specs)
    return {"schema": 1, "t": [str(Q(t)) for t in T], "h": [str(Q(x)) for x in H], "kR": g.kR, "kL": g.kL,
            "specs": specs, "leaves": 0, "complete": False}


def _inicia(cab, registro):
    global TRABAJADOR
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["OMP_NUM_THREADS"] = "1"
    sys.stdout = sys.stderr = open(registro, "a", buffering=1)
    configura(cab["t"], cab["h"])
    TRABAJADOR = search_model.Model(cab)


def _expande(estado):
    d = TRABAJADOR.expand(estado)
    puntos = valor = None
    if d[0] == "unresolved":
        try:
            p = TRABAJADOR.solve(estado[0], estado[1])
            if p is not None:
                valor, puntos = float(p[0]), p[2].tolist()
        except Exception as e:      # el candidato es opcional; el nodo sigue sin resolver
            print("candidato no extraído:", e)
    return d, valor, puntos


def busca(cab, hilos, max_nodos, max_sin, max_seg, dir_log, eco=print, reparar_de=None):
    """BFS paralela. Devuelve dict con nodos (árbol), estadísticas y candidatos de los nodos sin resolver."""
    dir_log = Path(dir_log)
    dir_log.mkdir(parents=True, exist_ok=True)
    nodos = [["pending", [[], [0, cab["kR"], 0, cab["kL"]], [], []], 0]]
    pend, corriendo = deque([0]), {}
    hechos = sin = 0
    cands = []
    t0 = ultimo = time.monotonic()
    # PUNTO DE GUARDADO: si el proceso se corta, la búsqueda del mismo K y menú se reanuda donde iba
    import hashlib
    clave = hashlib.sha256(json.dumps(cab, sort_keys=True).encode()).hexdigest()
    f_punto = dir_log / "punto.pkl"
    ult_punto = time.monotonic()

    def guarda_punto():
        try:
            g = {"clave": clave, "cab": cab, "nodos": nodos, "hechos": hechos, "sin": sin, "cands": cands,
                 "pend": sorted(list(pend) + list(corriendo.values())), "segundos": time.monotonic() - t0}
            tmp = dir_log / "punto.tmp"
            with open(tmp, "wb") as fh:          # directo a disco: sin copia entera en memoria
                pk = pickle.Pickler(fh, protocol=pickle.HIGHEST_PROTOCOL)
                pk.fast = True                   # sin tabla de referencias: no hay objetos compartidos ni ciclos
                pk.dump(g)
            os.replace(tmp, f_punto)
        except Exception as e:
            eco(f"    no se pudo guardar el punto: {e}")
    motivo = None
    pool = ProcessPoolExecutor(max_workers=hilos, mp_context=get_context("fork"), initializer=_inicia,
                               initargs=(cab, str(dir_log / "trabajadores.log")))
    # los trabajadores se arrancan ANTES de cargar el punto de guardado: así nacen pequeños y no heredan el árbol
    try:
        import concurrent.futures as _cf
        _cf.wait([pool.submit(os.getpid) for _ in range(4 * hilos)], timeout=300)
    except Exception as e:
        eco(f"    aviso al arrancar los trabajadores: {e}")
    try:
        if f_punto.exists():
            with open(f_punto, "rb") as fh:
                g = pickle.load(fh)
            if g.get("clave") == clave:
                nodos, hechos, sin, cands = g["nodos"], g["hechos"], g["sin"], g["cands"]
                for k in range(len(nodos)):     # puntos antiguos: hojas sin comprimir
                    if nodos[k][0] == "l":
                        nodos[k] = ["Z", zlib.compress(pickle.dumps(nodos[k], protocol=pickle.HIGHEST_PROTOCOL), 1)]
                del g["nodos"]
                import gc
                gc.collect()
                pend = deque(g["pend"])
                t0 = time.monotonic() - g["segundos"]
                eco(f"    búsqueda REANUDADA del punto de guardado: {hechos} nodos, {len(pend)} en cola, "
                    f"{g['segundos'] / 60:.1f} min")
    except Exception as e:                      # un punto de guardado ilegible no impide buscar desde cero
        eco(f"    punto de guardado no aprovechable ({e}); se busca desde cero")
    # REPARACIÓN: se parte del árbol de la vuelta anterior (mismo K, mismas etiquetas, menú anterior como prefijo del
    # nuevo) y solo se reintentan sus nodos sin resolver y lo que quedara en cola
    if reparar_de is not None and hechos == 0:
        try:
            with open(reparar_de, "rb") as fh:
                g = pickle.load(fh)
            ca = g["cab"]
            n_ant = len(ca["specs"])
            if not (ca["t"] == cab["t"] and ca["h"] == cab["h"] and ca["kR"] == cab["kR"] and ca["kL"] == cab["kL"]
                    and cab["specs"][:n_ant] == ca["specs"]):
                raise ValueError("el árbol anterior no es compatible con este menú")
            nodos = g["nodos"]
            reint = [k for k in range(len(nodos)) if nodos[k][0] == "unresolved" and len(nodos[k]) >= 4]
            perdidos = sum(1 for n in nodos if n[0] == "unresolved" and len(n) < 4)
            if perdidos:
                raise ValueError(f"{perdidos} nodos sin resolver no guardaron su estado")
            for k in reint:
                nodos[k] = ["pending", nodos[k][2], nodos[k][3]]
            pend = deque(sorted(set(g["pend"]) | set(reint)))
            hechos, sin, cands = g["hechos"], 0, []
            t0 = time.monotonic()
            eco(f"    REPARACIÓN: árbol anterior de {hechos} nodos; se reintentan {len(reint)} sin resolver y "
                f"{len(g['pend'])} en cola, con {len(cab['specs']) - n_ant} colocaciones nuevas")
            del g
        except Exception as e:
            eco(f"    reparación no aplicable ({e}); se busca desde cero")
            nodos = [["pending", [[], [0, cab["kR"], 0, cab["kL"]], [], []], 0]]
            pend, hechos, sin, cands = deque([0]), 0, 0, []
            t0 = time.monotonic()
    try:
        while pend or corriendo:
            if hechos >= max_nodos:
                motivo = "tope de nodos"
                break
            if sin >= max_sin:
                motivo = "tope de nodos sin resolver"
                break
            if time.monotonic() - t0 > max_seg:
                motivo = "tope de tiempo"
                break
            while pend and len(corriendo) < hilos:
                i = pend.popleft()
                if nodos[i][2] > MAX_PROF:
                    nodos[i] = ["unresolved", "depth limit", nodos[i][1], nodos[i][2]]
                    sin += 1
                    continue
                corriendo[pool.submit(_expande, nodos[i][1])] = i
            if not corriendo:
                break
            listos, _ = wait(corriendo, timeout=1, return_when=FIRST_COMPLETED)
            for fut in sorted(listos, key=lambda f: corriendo[f]):
                i = corriendo.pop(fut)
                d, valor, puntos = fut.result()
                prof = nodos[i][2]
                estado = nodos[i][1]

                def hijo(st):
                    nodos.append(["pending", st, prof + 1])
                    return len(nodos) - 1
                ini = len(nodos)
                if d[0] == "p":
                    nodos[i] = ["p", d[1], *[hijo(x) for x in d[2:]]]      # 2 hijos con 4 lados; uno por rayo con m lados
                elif d[0] == "s":
                    nodos[i] = ["s", [[r, hijo(st)] for r, st in d[1]]]
                elif d[0] == "unresolved":   # guarda su estado: una vuelta de reparación lo reintenta con más menú
                    nodos[i] = ["unresolved", d[1], estado, prof]
                elif d[0] == "l":      # hoja: sus multiplicadores se guardan comprimidos (el árbol entero no cabe si no)
                    nodos[i] = ["Z", zlib.compress(pickle.dumps(d, protocol=pickle.HIGHEST_PROTOCOL), 1)]
                else:
                    nodos[i] = d
                pend.extend(range(ini, len(nodos)))
                hechos += 1
                if d[0] == "unresolved":
                    sin += 1
                    cands.append({"nodo": i, "motivo": d[1], "cota_largo": valor, "puntos": puntos,
                                  "asignadas": estado[0]})
            if time.monotonic() - ult_punto > 600:
                guarda_punto()
                ult_punto = time.monotonic()
            if time.monotonic() - ultimo > 60:
                eco(f"    búsqueda: {hechos} nodos, {len(pend)} en cola, {sin} sin resolver, "
                    f"{(time.monotonic() - t0) / 60:.1f} min")
                ultimo = time.monotonic()
    finally:
        procesos = list((getattr(pool, "_processes", None) or {}).values())
        for f in corriendo:
            f.cancel()
        for p in procesos:
            if p.is_alive():
                p.terminate()
        pool.shutdown(wait=False, cancel_futures=True)
    cierra = not pend and not corriendo and sin == 0 and motivo is None
    if cierra:
        try:
            f_punto.unlink(missing_ok=True)
        except Exception:
            pass
    else:
        guarda_punto()                           # también sirve de árbol de partida para una vuelta de reparación
    hojas = sum(1 for n in nodos if n[0] in ("l", "Z"))
    if cierra:                                   # solo al cerrar se devuelven las hojas a su forma normal
        for k in range(len(nodos)):
            if nodos[k][0] == "Z":
                nodos[k] = pickle.loads(zlib.decompress(nodos[k][1]))
    return {"cierra": cierra, "nodos": hechos, "hojas": hojas, "sin_resolver": sin, "en_cola": len(pend),
            "motivo_parada": motivo, "segundos": round(time.monotonic() - t0, 1), "candidatos": cands,
            "arbol": nodos if cierra else None}
