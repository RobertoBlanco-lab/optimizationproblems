#!/usr/bin/env python3
"""Cota alta del 13a (versión rígida): comprueba con el núcleo de Lean (decide +kernel) el certificado exportado y
compila el teorema final MoserWorm.UpperBound.Main, ajustado a una máquina con poca memoria.

Autor: Roberto Blanco Gómez, con su motor matemático SyntheticMind (creado por él). Claude: solo asistente.
Basado en scripts/upper/verify.py de Keller (mismo orden: solidez, exportación, módulos generados, teorema).
Fases: (A) módulos generados que no son trozos, de uno en uno (las filas grandes piden ~6 GB);
(B) trozos de hojas con JOBS procesos; los que fallen (p. ej. por memoria) se apuntan; (C) los apuntados, de uno en
uno; (D) Tree, Assembly y el teorema. Cada paso deja su registro en .lake/logs/upper_rigido/.
Uso: verifica_rigido.py CERTIFICADO JOBS
"""
import json
import subprocess
import sys
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT  # noqa: E402

NS = "MoserWorm.UpperBound.Certificate"
GEN = NS + ".Generated"
LOGS = ROOT / ".lake/logs/upper_rigido"


def construye(nombre):
    """lake build de un módulo; devuelve (nombre, ok, segundos). Nunca lanza excepción."""
    t0 = time.time()
    try:
        with open(LOGS / f"{nombre}.log", "w") as f:
            p = subprocess.run(["lake", "build", nombre], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
        return nombre, p.returncode == 0, time.time() - t0
    except Exception as e:      # ningún fallo rompe el programa
        with open(LOGS / f"{nombre}.log", "a") as f:
            f.write(f"\nexcepción: {e!r}\n")
        return nombre, False, time.time() - t0


def eco(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def secuencial(nombres, etiqueta):
    fallos = []
    for i, n in enumerate(nombres):
        _, ok, s = construye(n)
        if not ok:
            fallos.append(n)
        eco(f"{etiqueta} {i + 1}/{len(nombres)} {n.split('.')[-1]}: {'bien' if ok else 'FALLA'} ({s:.0f} s)")
    return fallos


def paralelo(nombres, jobs):
    fallos, hechos = [], 0
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        pendientes = list(nombres)
        activos = {}
        while pendientes or activos:
            while pendientes and len(activos) < jobs:
                n = pendientes.pop(0)
                activos[pool.submit(construye, n)] = n
            listos, _ = wait(activos, return_when=FIRST_COMPLETED)
            for f in listos:
                activos.pop(f)
                n, ok, s = f.result()
                hechos += 1
                if not ok:
                    fallos.append(n)
                if not ok or hechos % 25 == 0:
                    eco(f"trozos {hechos}/{len(nombres)} ({len(fallos)} a repetir); último {n.split('.')[-1]} "
                        f"{'bien' if ok else 'FALLA'} ({s:.0f} s)")
    return fallos


def principal():
    certificados = Path(sys.argv[1]).resolve()
    jobs = int(sys.argv[2])
    LOGS.mkdir(parents=True, exist_ok=True)
    gen = (ROOT / "MoserWorm/UpperBound/Certificate/Generated").resolve()
    man = gen / "manifest.json"
    if not man.exists() or json.loads(man.read_text()).get("complete") is not True:
        from export import export
        eco("exportando el certificado...")
        export(certificados, gen)
    manifest = json.loads(man.read_text())
    nombres = [m["name"] for m in manifest["modules"]]
    trozos = [n for n in nombres if n.split(".")[-1].startswith("Shard")]
    finales = [GEN + ".Tree", GEN + ".Assembly"]
    previos = [n for n in nombres if n not in trozos and n not in finales]
    eco(f"{len(nombres)} módulos: {len(previos)} previos, {len(trozos)} trozos, 2 finales")
    fallos = secuencial([NS + ".GeometricSound"] + previos, "previos")
    if fallos:
        eco(f"PARADA: fallan módulos previos {fallos}")
        return 1
    fallos = paralelo(trozos, jobs)
    if fallos:
        eco(f"repitiendo {len(fallos)} trozos de uno en uno")
        fallos = secuencial(fallos, "repetición")
    if fallos:
        eco(f"PARADA: fallan trozos también de uno en uno: {fallos}")
        return 1
    fallos = secuencial(finales + ["MoserWorm.UpperBound.Main"], "finales")
    if fallos:
        eco(f"PARADA: fallan {fallos}")
        return 1
    eco("COTA ALTA RÍGIDA COMPROBADA EN LEAN (MoserWorm.UpperBound.Main). Registros en " + str(LOGS))
    return 0


if __name__ == "__main__":
    sys.exit(principal())
