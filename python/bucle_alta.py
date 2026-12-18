#!/usr/bin/env python3
"""Cota alta del 13a: bucle dirigido forma -> adversario -> búsqueda de Keller (solo giros) -> banco / menú.

Autor: Roberto Blanco Gómez, con su motor matemático SyntheticMind (creado por él). Claude: solo asistente.

Cada vuelta:
  1. Fase barata: cuadrilátero de área mínima que contenga con giro todos los arcos del banco (forma_alta), y adversario
     (adversario_alta) que busca arcos de longitud 1 que no quepan; se repite hasta que el adversario no encuentra nada.
  2. Se pasa a racionales con un margen de escala MU y se lanza la búsqueda exacta de Keller (busqueda_alta) solo con
     colocaciones sin reflexión.
  3. Si cierra: certificado (cota alta nueva = área exacta del cuadrilátero). Si no: los nodos sin resolver traen arcos
     candidatos; los que no caben con ningún giro van al banco (con su espejo) y los que caben con un giro que el menú
     no tiene dan colocaciones nuevas (rot si van justos, vrot si no).
Paradas (registradas en paradas.log): cierre, área por encima de la cota vigente, fallos del programa cónico, límite de
profundidad, excepciones. Mínimo 10 vueltas salvo cierre o área por encima del tope.
Uso: bucle_alta.py DIRECTORIO VUELTAS [MU]
"""
import json
import math
import sys
import time
import traceback
from fractions import Fraction as Q
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import forma_alta as F          # noqa: E402
import adversario_alta as AD    # noqa: E402
import busqueda_alta as BA      # noqa: E402

TOPE_AREA = 0.2603092           # cota vigente más baja de una cubierta conocida (sector recortado, PW 2026); π/12 en la tabla
MAX_SUB = 2                     # vueltas forma <-> adversario por vuelta
BUSQ = {"hilos": 2, "max_nodos": 150000, "max_sin": 120, "max_seg": 5400}
MAX_ROT_VUELTA, MAX_VROT_VUELTA, MAX_ROT_TOTAL = 8, 400, 60
PASO_MU, MU_MIN = 0.001, 0.001    # modo «apretar»: tras cada cierre se baja MU en PASO_MU hasta MU_MIN


class Bucle:
    def __init__(self, dirsal, mu):
        self.dir = Path(dirsal)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.mu = mu
        self.log = open(self.dir / "bucle.log", "a", buffering=1)
        self.paradas = open(self.dir / "paradas.log", "a", buffering=1)
        est = self.dir / "estado.json"
        if est.exists():
            e = json.loads(est.read_text())
            self.banco, self.extra_rot, self.extra_vrot = e["banco"], e["extra_rot"], e["extra_vrot"]
            self.theta, self.vuelta, self.mu = e["theta"], e["vuelta"], e.get("mu", mu)
            self.historial = e.get("historial", [])
        else:
            self.banco = F.banco_inicial()
            self.extra_rot, self.extra_vrot = [], []
            self.theta = F.theta_de_T(BA.exact.T)
            self.vuelta = 0
            self.historial = []
        self.tab = F.tablas(self.banco)

    # -------------------------------------------------------------- utilidades
    def r(self, msg):
        linea = f"[{time.strftime('%H:%M:%S')}] {msg}"
        print(linea, flush=True)
        self.log.write(linea + "\n")

    def parada(self, tipo, detalle):
        linea = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] vuelta {self.vuelta}: PARADA {tipo}: {detalle}"
        self.paradas.write(linea + "\n")
        self.r(linea)

    def guarda(self):
        e = {"banco": self.banco, "extra_rot": self.extra_rot, "extra_vrot": self.extra_vrot, "theta": self.theta,
             "vuelta": self.vuelta, "mu": self.mu, "historial": self.historial}
        tmp = self.dir / "estado.json.tmp"
        tmp.write_text(json.dumps(e))
        tmp.replace(self.dir / "estado.json")

    def mete_arco(self, nombre, P, origen):
        P = np.asarray(P, dtype=float)
        # normaliza a longitud VERDADERA 1: camino más corto por los vértices del casco (no la cota del programa cónico)
        L = F.camino_minimo_casco(P)
        if L > 1e-9:
            c = P.mean(axis=0)
            P = c + (P - c) / L
        self.banco.append({"nombre": nombre, "puntos": P.tolist(), "origen": origen})
        self.banco.append({"nombre": nombre + "_espejo", "puntos": F.espejo(P).tolist(), "origen": origen})

    # -------------------------------------------------------------- fase barata
    def optimiza(self):
        """Forma óptima con los arcos activos; comprueba todo el banco y reactiva los que no quepan."""
        forma = {"theta": self.theta, "h": None}
        activos = np.arange(len(self.banco))
        if self.historial:
            prev = self.historial[-1].get("forma_float")
            if prev:
                m = F.margenes_banco(self.tab, prev)
                activos = np.nonzero(m < 0.015)[0]
                activos = np.union1d(activos, np.arange(min(10, len(self.banco))))   # arcos de Keller siempre
        for intento in range(4):
            # entorno local (paso 1°, sin reinicios): el banco se endurece en una sola cuenca en vez de saltar
            forma = F.forma_optima(F.sub_tablas(self.tab, activos), self.theta, reinicios=1,
                                   semilla=self.vuelta * 10 + intento, paso_grados=1.0)
            m = F.margenes_banco(self.tab, forma)
            fuera = np.nonzero(m < -1e-9)[0]
            if len(fuera) == 0:
                break
            activos = np.union1d(activos, fuera)
            self.r(f"    reactivo {len(fuera)} arcos del banco que no cabían")
        self.theta = list(map(float, forma["theta"]))
        return forma, len(activos)

    def fase_barata(self):
        for sub in range(MAX_SUB):
            t0 = time.time()
            forma, nact = self.optimiza()
            nuevos = AD.busca(forma, semilla=1000 * self.vuelta + 17 * sub)
            self.r(f"  sub {sub}: área {forma['area']:.6f}, normales {np.round(np.degrees(forma['theta']), 3).tolist()}, "
                   f"h {np.round(forma['h'][2:], 6).tolist()}, banco {len(self.banco)} (activos {nact}), "
                   f"adversario {len(nuevos)} arcos (peor {nuevos[0][0] if nuevos else 0:+.6f}), {time.time()-t0:.0f} s")
            if not nuevos:
                return forma
            for j, (m, k, V) in enumerate(nuevos):
                self.mete_arco(f"adv_v{self.vuelta}_s{sub}_{j}", V, f"adversario: {k} tramos, margen {m:+.6f}")
            self.tab = F.tablas(self.banco)
        forma, _ = self.optimiza()
        return forma

    # -------------------------------------------------------------- búsqueda exacta
    def busqueda(self, forma):
        T, H = F.a_racional(forma, margen=self.mu)
        area, _ = BA.area_exacta(T, H)
        self.r(f"  K racional: T {[str(t) for t in T]}, H {[str(x) for x in H]}, área {float(area):.6f} (MU {self.mu})")
        if float(area) > TOPE_AREA:
            self.parada("AREA", f"área {float(area):.6f} > {TOPE_AREA}: con esta forma no se mejora la cota")
            return None, T, H, area
        specs = BA.menu(self.extra_vrot, self.extra_rot)
        cab = BA.cabecera(T, H, specs)
        self.r(f"  menú: {len(specs)} colocaciones (rot extra {len(self.extra_rot)}, vrot extra {len(self.extra_vrot)}), "
               f"etiquetas kR {cab['kR']}, kL {cab['kL']}")
        res = BA.busca(cab, BUSQ["hilos"], BUSQ["max_nodos"], BUSQ["max_sin"], BUSQ["max_seg"],
                       self.dir / f"logs_v{self.vuelta:02d}", eco=self.r)
        res["cabecera"] = cab
        return res, T, H, area

    def clasifica(self, res, T, H):
        th = F.theta_de_T(T)
        h = [float(x) for x in H]
        nuevos_banco = nuevos_rot = nuevos_vrot = 0
        vistos = []
        resumen = []
        for c in res["candidatos"]:
            if c["puntos"] is None:
                self.parada("SOLVER", f"nodo {c['nodo']} sin resolver ({c['motivo']}) y sin candidato")
                continue
            if c["motivo"] != "no excluding placement":
                self.parada("MOTIVO", f"nodo {c['nodo']}: {c['motivo']} (cota de longitud {c['cota_largo']})")
            P = np.unique(np.round(np.array(c["puntos"]), 12), axis=0)
            # el candidato admite un recorrido de longitud cota_largo < 1: escalado a longitud 1 sigue siendo arco unidad
            Lv = F.camino_minimo_casco(P)          # longitud verdadera mínima de un arco por esos puntos
            if Lv > 1e-9:
                cen = P.mean(axis=0)
                P = cen + (P - cen) / Lv
            m, phi = F.margen_giro(P, th, h)
            clave = (round(m, 7), round(c["cota_largo"] or 0, 7))
            if clave in vistos:
                continue
            vistos.append(clave)
            resumen.append({"nodo": c["nodo"], "cota_largo": c["cota_largo"], "margen_giro": m, "phi": phi})
            if m < 0:
                self.mete_arco(f"busq_v{self.vuelta}_{c['nodo']}", P, f"nodo sin resolver, cota de longitud "
                               f"{c['cota_largo']:.6f} (escalado a 1), margen con giro {m:+.6f}")
                nuevos_banco += 1
            else:
                # cabe con un giro que el menú no aprovecha. Su ventana de giros buenos es estrecha (décimas de grado):
                # mini-malla vrot de 0,05° alrededor (no añade etiquetas) y una rot exacta si no hay ninguna a < 0,3°
                alfa = math.degrees(-phi)
                def ang(u):
                    return math.degrees(2 * math.atan(float(Q(u))))
                if not any(abs(math.remainder(alfa - ang(u), 360)) < 0.3 for u in self.extra_rot) \
                        and nuevos_rot < MAX_ROT_VUELTA and len(self.extra_rot) < MAX_ROT_TOTAL:
                    self.extra_rot.append(BA.t_de_angulo(math.radians(alfa)))
                    nuevos_rot += 1
                for k in range(-4, 5):
                    t = BA.t_de_angulo(math.radians(round((alfa + 0.05 * k) * 20) / 20))
                    if nuevos_vrot < MAX_VROT_VUELTA and t not in self.extra_vrot:
                        self.extra_vrot.append(t)
                        nuevos_vrot += 1
        if nuevos_banco:
            self.tab = F.tablas(self.banco)
        return nuevos_banco, nuevos_rot, nuevos_vrot, resumen

    # -------------------------------------------------------------- vuelta
    def una_vuelta(self):
        self.vuelta += 1
        self.r(f"=== VUELTA {self.vuelta} ===")
        t0 = time.time()
        forma = self.fase_barata()
        res, T, H, area = self.busqueda(forma)
        info = {"vuelta": self.vuelta, "forma_float": {k: (list(map(float, v)) if k != "area" else float(v))
                                                     for k, v in forma.items()},
                "T": [str(t) for t in T], "H": [str(x) for x in H], "area_exacta": str(area),
                "area": float(area), "mu": self.mu, "banco": len(self.banco)}
        if res is None:
            info["resultado"] = "área por encima del tope"
            self.historial.append(info)
            self.guarda()
            return "tope"
        info.update({k: res[k] for k in ("cierra", "nodos", "hojas", "sin_resolver", "en_cola", "motivo_parada",
                                          "segundos")})
        self.r(f"  búsqueda: {res['nodos']} nodos, {res['hojas']} hojas, {res['sin_resolver']} sin resolver, "
               f"{res['en_cola']} en cola, parada: {res['motivo_parada']}, {res['segundos']} s")
        if res["cierra"]:
            self.r(f"  *** CIERRA: el cuadrilátero de área {float(area):.9f} cubre todo arco unidad SOLO con giros ***")
            self.parada("CIERRE", f"área exacta {area} = {float(area):.9f}")
            destino = self.escribe_certificado(res)
            info["verificacion"] = self.verifica(destino)
            info["resultado"] = "CIERRA"
            self.historial.append(info)
            self.guarda()
            return "cierra"
        nb, nr, nv, resumen = self.clasifica(res, T, H)
        info.update({"nuevos_banco": nb, "nuevos_rot": nr, "nuevos_vrot": nv, "candidatos": resumen})
        self.r(f"  candidatos: {nb} al banco (no caben con giro), {nr} giros rot y {nv} vrot al menú; "
               f"vuelta en {time.time()-t0:.0f} s")
        if res["sin_resolver"] == 0 and res["motivo_parada"] in ("tope de tiempo", "tope de nodos"):
            self.parada("INCOMPLETA", f"búsqueda cortada por {res['motivo_parada']} sin nodos sin resolver; "
                        f"se repite con el mismo MU")
        elif nb == 0 and nr == 0 and nv == 0:
            self.parada("SIN_AVANCE", "los candidatos no aportan ni arcos ni giros nuevos; se sube MU")
            self.mu = round(self.mu * 1.5 + 0.001, 6)
        info["resultado"] = "sigue"
        self.historial.append(info)
        (self.dir / f"vuelta_{self.vuelta:02d}.json").write_text(json.dumps(info, indent=1))
        self.guarda()
        return "sigue"

    def escribe_certificado(self, res):
        sys.path.insert(0, str(BA.KELLER / "scripts/upper"))
        import generate
        destino = self.dir / f"certificado_v{self.vuelta:02d}"
        generate.write_certificate(destino, res["cabecera"], res["arbol"])
        self.r(f"  certificado escrito en {destino}")
        return destino

    def verifica(self, destino):
        """Re-comprobación exacta desde los ficheros (verifica_certificado_alta.py) en un proceso aparte."""
        import subprocess
        try:
            p = subprocess.run([sys.executable, str(AQUI / "verifica_certificado_alta.py"), str(destino)],
                               capture_output=True, text=True, timeout=3600)
            ok = p.returncode == 0 and "CERTIFICADO VÁLIDO" in p.stdout
            self.r(f"  verificación: {'VÁLIDO' if ok else 'FALLA'}: {p.stdout.strip().splitlines()[0] if p.stdout else p.stderr[-300:]}")
            if not ok:
                self.parada("VERIFICACION", (p.stdout + p.stderr)[-500:].replace("\n", " | "))
            return "VÁLIDO" if ok else "FALLA"
        except Exception as e:      # ningún fallo rompe el bucle
            self.parada("VERIFICACION", repr(e))
            return "FALLA"


def principal():
    dirsal, vueltas = Path(sys.argv[1]), int(sys.argv[2])
    mu = float(sys.argv[3]) if len(sys.argv) > 3 else 0.004
    apretar = len(sys.argv) > 4 and sys.argv[4] == "apretar"
    b = Bucle(dirsal, mu)
    if apretar:
        b.mu = mu           # en modo apretar manda el MU de la orden
    b.r(f"inicio: banco {len(b.banco)} arcos, vuelta {b.vuelta}, MU {b.mu}, tope {TOPE_AREA}")
    hechas = 0
    while hechas < vueltas:
        try:
            r = b.una_vuelta()
        except Exception:
            b.parada("EXCEPCION", traceback.format_exc().replace("\n", " | "))
            b.guarda()
            r = "sigue"
        hechas += 1
        if r == "cierra" and apretar:
            nuevo = round(b.mu - PASO_MU, 6)
            if nuevo < MU_MIN:
                b.parada("APRETADO", f"cierre con MU {b.mu}: no se baja más (mínimo {MU_MIN})")
                break
            b.r(f"  apretar: MU {b.mu} -> {nuevo}")
            b.mu = nuevo
            b.guarda()
            continue
        if r in ("cierra", "tope"):
            break
    b.r("fin del bucle")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
