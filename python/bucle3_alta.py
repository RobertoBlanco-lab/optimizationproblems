#!/usr/bin/env python3
"""Cota alta del 13a, bucle 3: ÁREA FIJA por debajo de la mejor conocida (Gu, 0,257574723…) y máxima holgura.

Autor: Roberto Blanco Gómez, con su motor matemático SyntheticMind (creado por él). Claude: solo asistente.

Objetivo acotado de antemano: área A* en [0,2570, 0,25757) (por debajo de Gu 2026; Tanaka 2026 0,2578053 en Lean).
Cada vuelta (método dirigible: directo = forma -> arcos que no caben; inverso = arcos difíciles -> forma):
  1. Forma: con el área fija en A*, el cuadrilátero que da MÁS holgura al peor arco del banco (forma_area_fija).
     Holgura negativa = con ese banco no hay cuadrilátero de área A*: PARADA NO_SOLUCION (se sube A* un paso, sin
     pasar de A_MAX; si tampoco, parada definitiva).
  2. Adversario barato contra esa forma; los arcos que no caben, al banco con su espejo.
  3. Racionales (semitangentes con denominador <= 2000, h hacia arriba a 1e-6) con área exacta < cota de Gu.
  4. Búsqueda exacta de Keller solo con giros; candidatos escalados a longitud 1: al banco si no caben con ningún
     giro, colocación nueva al menú si caben (rot exacta + mini-malla vrot).
Paradas en paradas.log; mínimo 10 vueltas salvo cierre o no-solución definitiva.
Uso: bucle3_alta.py DIRECTORIO VUELTAS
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
import bucle_alta as B1         # noqa: E402

COTA_GU = Q(257574723012771029951990, 10 ** 24)     # cota inferior del área de Gu: hay que quedar por debajo
A_INICIAL, A_PASO, A_MAX = 0.2574, 0.00005, 0.25755
PASO_APRETAR, MAX_SIN_CIERRE = 0.0003, 12
B1.BUSQ.update({"max_sin": 2000, "max_seg": 14400, "max_nodos": 150000})


class Bucle3(B1.Bucle):
    def __init__(self, dirsal):
        super().__init__(dirsal, 0.0)
        e = json.loads((self.dir / "estado.json").read_text())
        self.r_h = e.get("r_h", 1.0)
        self.area_obj = e.get("area_obj", A_INICIAL)

    def guarda(self):
        super().guarda()
        p = self.dir / "estado.json"
        e = json.loads(p.read_text())
        e.update({"r_h": self.r_h, "area_obj": self.area_obj})
        tmp = self.dir / "estado.json.tmp"
        tmp.write_text(json.dumps(e))
        tmp.replace(p)

    def optimiza(self):
        while True:
            forma = F.forma_area_fija(self.tab, self.theta, self.r_h, self.area_obj, registro=self.r)
            if forma["holgura"] >= 0:
                break
            self.parada("NO_SOLUCION", f"con {len(self.banco)} arcos no hay cuadrilátero de área {self.area_obj} "
                        f"(holgura máxima {forma['holgura']:+.6f})")
            if self.historial and any(h.get("resultado") == "CIERRA" for h in self.historial):
                raise StopIteration(f"ya hay cierre; con este banco no hay cuadrilátero de área {self.area_obj}")
            if self.area_obj + A_PASO > A_MAX + 1e-12:
                raise StopIteration("no-solución por debajo de la cota de Gu con este banco")
            self.area_obj = round(self.area_obj + A_PASO, 6)
            self.r(f"  subo el área objetivo a {self.area_obj}")
        self.theta = list(map(float, forma["theta"]))
        self.r_h = forma["h"][3] / forma["h"][2]
        return forma, len(self.banco)

    def fase_barata(self):
        for sub in range(3):
            t0 = time.time()
            forma, _ = self.optimiza()
            nuevos = AD.busca(forma, semilla=1000 * self.vuelta + 17 * sub)
            self.r(f"  sub {sub}: área {forma['area']:.6f}, holgura {forma['holgura']:+.6f}, banco {len(self.banco)}, "
                   f"adversario {len(nuevos)} arcos (peor {nuevos[0][0] if nuevos else 0:+.6f}), {time.time()-t0:.0f} s")
            if not nuevos:
                return forma
            for j, (m, k, V) in enumerate(nuevos):
                self.mete_arco(f"adv3_v{self.vuelta}_s{sub}_{j}", V, f"adversario: {k} tramos, margen {m:+.6f}")
            self.tab = F.tablas(self.banco)
        forma, _ = self.optimiza()
        return forma

    def busqueda(self, forma, fijo=None, rep=None):
        if fijo:
            T, H = [Q(x) for x in fijo["T"]], [Q(x) for x in fijo["H"]]
        else:
            T = [Q(math.tan(t / 2)).limit_denominator(2000) if i != 1 else Q(-1) for i, t in enumerate(forma["theta"])]
            th = F.theta_de_T(T)
            hh = F.h_para_area(th, self.r_h, self.area_obj)
            H = [Q(0), Q(0), Q(math.ceil(hh[0] * 1e6), 10 ** 6), Q(math.ceil(hh[1] * 1e6), 10 ** 6)]
            (self.dir / "en_curso.json").write_text(json.dumps({
                "vuelta": self.vuelta, "area_obj": self.area_obj, "T": [str(t) for t in T], "H": [str(x) for x in H],
                "forma": {"theta": list(map(float, forma["theta"])), "h": list(map(float, forma["h"])),
                          "area": float(forma["area"]), "holgura": float(forma["holgura"])}}))
        area, _ = BA.area_exacta(T, H)
        self.r(f"  K racional: T {[str(t) for t in T]}, H {[str(x) for x in H]}, área {float(area):.9f}")
        if area >= COTA_GU:
            self.parada("AREA", f"el redondeo deja el área {float(area):.9f} >= Gu; se baja el área objetivo un poco")
            self.area_obj = round(self.area_obj - A_PASO / 5, 7)
            return None, T, H, area
        specs = BA.menu(self.extra_vrot, rep["rot"] if rep else self.extra_rot)
        cab = BA.cabecera(T, H, specs)
        self.rot_usadas = list(rep["rot"]) if rep else list(self.extra_rot)
        self.r(f"  menú: {len(specs)} colocaciones (rot extra {len(self.extra_rot)}), etiquetas kR {cab['kR']} kL {cab['kL']}")
        res = BA.busca(cab, B1.BUSQ["hilos"], B1.BUSQ["max_nodos"], B1.BUSQ["max_sin"], B1.BUSQ["max_seg"],
                       self.dir / f"logs_v{self.vuelta:02d}", eco=self.r, reparar_de=rep["punto"] if rep else None)
        res["cabecera"] = cab
        return res, T, H, area

    def clasifica(self, res, T, H):
        """Antes de la regla general: si el candidato SIN ESCALAR ya cabe en K (margen pequeño, ventana de giros de
        centésimas de grado), la colocación que lo excluye es el giro exacto de ese candidato, no el del arco escalado."""
        th = F.theta_de_T(T)
        h = [float(x) for x in H]
        exactas = 0
        try:
            for c in res["candidatos"]:
                if c.get("puntos") is None:
                    continue
                P = np.unique(np.round(np.array(c["puntos"]), 12), axis=0)
                m0, phi0 = F.margen_giro(P, th, h)
                if m0 <= 2e-5:
                    continue
                alfa = math.degrees(-phi0)
                for dk in (0.0, -0.004, 0.004):
                    t = BA.t_de_angulo(math.radians(alfa + dk))
                    if t not in self.extra_vrot:
                        self.extra_vrot.append(t)
                        exactas += 1
        except Exception as e:
            self.r(f"  aviso en las colocaciones exactas: {e}")
        nb, nr, nv, resumen = super().clasifica(res, T, H)
        if exactas:
            self.r(f"  colocaciones vrot en el giro exacto del candidato sin escalar: {exactas}")
        return nb, nr, nv + exactas, resumen

    def una_vuelta(self):
        self.vuelta += 1
        self.r(f"=== VUELTA {self.vuelta} (área objetivo {self.area_obj}) ===")
        t0 = time.time()
        fijo = None
        try:
            fc = self.dir / "en_curso.json"
            if fc.exists():
                g = json.loads(fc.read_text())
                if g.get("vuelta") == self.vuelta and g.get("area_obj") == self.area_obj:
                    fijo = g
        except Exception as e:
            self.r(f"  en_curso.json ilegible ({e}); se rehace la forma")
        rep = None
        try:
            fr = self.dir / "reparar.json"
            if fr.exists():
                g = json.loads(fr.read_text())
                if g.get("area_obj") == self.area_obj and g.get("banco") == len(self.banco) and Path(g["punto"]).exists():
                    rep = g
        except Exception as e:
            self.r(f"  reparar.json ilegible ({e}); vuelta normal")
        if rep and not fijo:
            fijo = {"T": rep["T"], "H": rep["H"], "forma": rep["forma"]}
            self.r(f"  VUELTA DE REPARACIÓN sobre el árbol de la vuelta {rep['vuelta']} (mismo K; solo colocaciones vrot nuevas)")
        if fijo:
            forma = fijo["forma"]
            if not rep:
                self.r("  se reanuda la vuelta con la forma guardada (en_curso.json)")
        else:
            forma = self.fase_barata()
        res, T, H, area = self.busqueda(forma, fijo, rep)
        self.rep_usada = rep
        try:
            (self.dir / "en_curso.json").unlink(missing_ok=True)
        except Exception:
            pass
        info = {"vuelta": self.vuelta, "area_obj": self.area_obj, "holgura_banco": forma["holgura"],
                "forma_float": {"theta": list(map(float, forma["theta"])), "h": list(map(float, forma["h"])),
                                "area": float(forma["area"])},
                "T": [str(t) for t in T], "H": [str(x) for x in H], "area_exacta": str(area), "area": float(area),
                "banco": len(self.banco)}
        if res is None:
            info["resultado"] = "redondeo por encima de Gu"
            self.historial.append(info)
            self.guarda()
            return "sigue"
        info.update({k: res[k] for k in ("cierra", "nodos", "hojas", "sin_resolver", "en_cola", "motivo_parada",
                                          "segundos")})
        self.r(f"  búsqueda: {res['nodos']} nodos, {res['hojas']} hojas, {res['sin_resolver']} sin resolver, "
               f"{res['en_cola']} en cola, parada: {res['motivo_parada']}, {res['segundos']} s")
        if res["cierra"]:
            self.r(f"  *** CIERRA: área {float(area):.9f} < Gu {float(COTA_GU):.9f} ***")
            self.parada("CIERRE", f"área exacta {area} = {float(area):.12f}")
            destino = self.escribe_certificado(res)
            info["verificacion"] = self.verifica(destino)
            info["resultado"] = "CIERRA"
            self.historial.append(info)
            (self.dir / f"vuelta_{self.vuelta:02d}.json").write_text(json.dumps(info, indent=1))
            self.guarda()
            return "cierra"
        nb, nr, nv, resumen = self.clasifica(res, T, H)
        info.update({"nuevos_banco": nb, "nuevos_rot": nr, "nuevos_vrot": nv, "candidatos": resumen})
        self.r(f"  candidatos: {nb} al banco, {nr} rot y {nv} vrot al menú; vuelta en {time.time()-t0:.0f} s")
        # ¿la vuelta siguiente puede ser de reparación? Sí si no entra ningún arco al banco y esta vuelta mejora
        try:
            fr = self.dir / "reparar.json"
            ant = getattr(self, "rep_usada", None)
            progreso = ant is None or res["sin_resolver"] + res["en_cola"] < ant.get("faltan", 10 ** 9)
            if nb == 0 and progreso and res["sin_resolver"] + res["en_cola"] > 0:
                fr.write_text(json.dumps({
                    "vuelta": self.vuelta, "area_obj": self.area_obj, "banco": len(self.banco),
                    "T": [str(t) for t in T], "H": [str(x) for x in H], "rot": self.rot_usadas,
                    "faltan": res["sin_resolver"] + res["en_cola"],
                    "punto": str(self.dir / f"logs_v{self.vuelta:02d}" / "punto.pkl"),
                    "forma": {"theta": list(map(float, forma["theta"])), "h": list(map(float, forma["h"])),
                              "area": float(forma["area"]), "holgura": float(forma["holgura"])}}))
                self.r(f"  la vuelta siguiente será de reparación (faltan {res['sin_resolver'] + res['en_cola']} nodos)")
            else:
                fr.unlink(missing_ok=True)
                if ant is not None:
                    self.parada("REPARACION", "la reparación con vrot no avanza; vuelta completa con las rot nuevas")
        except Exception as e:
            self.r(f"  no se pudo preparar la reparación: {e}")
        if res["sin_resolver"] == 0 and res["motivo_parada"] in ("tope de tiempo", "tope de nodos"):
            self.parada("INCOMPLETA", f"búsqueda cortada por {res['motivo_parada']} sin nodos sin resolver")
        info["resultado"] = "sigue"
        self.historial.append(info)
        (self.dir / f"vuelta_{self.vuelta:02d}.json").write_text(json.dumps(info, indent=1))
        self.guarda()
        return "sigue"


def principal():
    b = Bucle3(Path(sys.argv[1]))
    vueltas = int(sys.argv[2])
    b.cierres = [(h["vuelta"], h["area_obj"]) for h in b.historial if h.get("resultado") == "CIERRA"]
    b.r(f"inicio bucle 3: banco {len(b.banco)}, vuelta {b.vuelta}, área objetivo {b.area_obj}, cota de Gu "
        f"{float(COTA_GU):.12f}")
    for _ in range(vueltas):
        try:
            r = b.una_vuelta()
        except StopIteration as e:
            b.parada("NO_SOLUCION_DEFINITIVA", str(e))
            b.guarda()
            break
        except Exception:
            b.parada("EXCEPCION", traceback.format_exc().replace("\n", " | "))
            b.guarda()
            r = "sigue"
        if r == "cierra":
            # modo apretar: se guarda el cierre y se baja el área objetivo un paso
            b.cierres = getattr(b, "cierres", []) + [(b.vuelta, b.area_obj)]
            b.sin_cierre = 0
            b.area_obj = round(b.area_obj - PASO_APRETAR, 6)
            b.r(f"  apretar: nuevo área objetivo {b.area_obj}")
            b.guarda()
            continue
        b.sin_cierre = getattr(b, "sin_cierre", 0) + 1
        if getattr(b, "cierres", None) is not None and b.sin_cierre >= MAX_SIN_CIERRE:
            b.parada("APRETADO", f"{MAX_SIN_CIERRE} vueltas sin cierre con área {b.area_obj}; queda el último cierre")
            break
    b.r("fin del bucle 3")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
