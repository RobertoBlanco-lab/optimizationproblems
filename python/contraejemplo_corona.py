#!/usr/bin/env python3
"""Contraejemplo EXACTO: la corona C de Keller (arco de longitud 1) no cabe con ningún giro + traslación en su
cuadrilátero K (arXiv:2609.21968, Teorema 1.1). Por tanto K no es cubierta del 13a (sin reflexiones).

Autor: Roberto Blanco Gómez, con su motor matemático SyntheticMind (creado por él). Claude: solo asistente.

Datos exactos (Keller, scripts/lower/checker.py y scripts/upper/exact.py):
  y = sqrt(8745)/1024;  corona: c1 = (-7/16, 0), c4 = (-49/128, y), c2 = (49/128, -y), c3 = (7/16, 0), recorrida
  c1 -> c4 -> c2 -> c3, tramos 109/1024 + 806/1024 + 109/1024 = 1.
  K = {x : <n_i, x> <= h_i}, n_i = ((1-t_i^2)/(1+t_i^2), 2 t_i/(1+t_i^2)), t = (-631/58, -1, 7/16, 37/56),
  h = (0, 0, 130783/250000, 446199/1000000).
Criterio de traslación (Keller, Shape.lean, Kquad_translation_criterion): un compacto X cabe trasladado en K sii
  a0 s0 + a1 s1 + s2 <= h2  y  b0 s0 + b1 s1 + s3 <= h3,   s_i = sup_{x in X} <n_i, x>,
  con (a0, a1, 1, 0) y (b0, b1, 0, 1) los rayos de Keller (rayA, rayB), a, b >= 0.
Giro por w = (cos phi, sin phi): <n_i, R_w c> es LINEAL en w. Para cada trozo del círculo entre dos puntos racionales
u, v (arco menor) se elige un rayo r y, para cada i del rayo, un punto c_{j(i)}; la cota inferior
  L(w) = sum_i ray_r[i] <n_i, R_w c_{j(i)}>   (<= el lado izquierdo del rayo r, porque s_i >= <n_i, R_w c_j>)
es lineal en w, y todo w del arco es w = lam u + mu v con lam, mu >= 0, lam + mu >= 1 (|w| = 1 <= lam + mu). Si
L(u) > h_r y L(v) > h_r (con h_r > 0), entonces L(w) > h_r en todo el trozo: el giro w no deja que quepa.
Toda la aritmética es exacta en Q(sqrt(8745)). Uso: contraejemplo_corona.py [espejo]
"""
import json
import math
import sys
from fractions import Fraction as Q
from pathlib import Path

D = 8745          # y = sqrt(D)/1024


class QR:
    """a + b*sqrt(D), a, b racionales."""
    __slots__ = ("a", "b")

    def __init__(self, a, b=0):
        self.a, self.b = Q(a), Q(b)

    def __add__(self, o):
        o = o if isinstance(o, QR) else QR(o)
        return QR(self.a + o.a, self.b + o.b)

    __radd__ = __add__

    def __sub__(self, o):
        o = o if isinstance(o, QR) else QR(o)
        return QR(self.a - o.a, self.b - o.b)

    def __neg__(self):
        return QR(-self.a, -self.b)

    def __mul__(self, o):
        if isinstance(o, QR):
            return QR(self.a * o.a + D * self.b * o.b, self.a * o.b + self.b * o.a)
        return QR(self.a * o, self.b * o)

    __rmul__ = __mul__

    def signo(self):
        a, b = self.a, self.b
        if a >= 0 and b >= 0:
            return 0 if a == 0 and b == 0 else 1
        if a <= 0 and b <= 0:
            return -1
        # signos opuestos: compara a^2 con D b^2
        if a > 0:
            return 1 if a * a > D * b * b else (-1 if a * a < D * b * b else 0)
        return 1 if D * b * b > a * a else (-1 if D * b * b < a * a else 0)

    def __float__(self):
        return float(self.a) + float(self.b) * math.sqrt(D)


def unit(t):
    t = Q(t)
    return ((1 - t * t) / (1 + t * t), 2 * t / (1 + t * t))


T = [Q(-631, 58), Q(-1), Q(7, 16), Q(37, 56)]
H = [Q(0), Q(0), Q(130783, 250000), Q(446199, 1000000)]
NK = [unit(t) for t in T]
RAYA = [Q(5541045, 8027539), Q(24427652, 40137695), Q(1), Q(0)]
RAYB = [Q(47299645, 118570699), Q(502233812, 592853495), Q(0), Q(1)]
YQ = QR(0, Q(1, 1024))            # y = sqrt(8745)/1024


def corona(espejo=False):
    c = [(QR(Q(-7, 16)), QR(0)), (QR(Q(-49, 128)), YQ), (QR(Q(49, 128)), -YQ), (QR(Q(7, 16)), QR(0))]
    if espejo:
        c = [(-x, y) for x, y in c]
    return c        # en el orden del recorrido c1, c4, c2, c3


def comprueba_datos():
    # rayos de Keller: n2 = -(a0 n0 + a1 n1), n3 = -(b0 n0 + b1 n1), coeficientes >= 0
    for ray, k in ((RAYA, 2), (RAYB, 3)):
        s = [ray[0] * NK[0][c] + ray[1] * NK[1][c] + NK[k][c] for c in range(2)]
        assert s == [0, 0] and min(ray) >= 0, "rayos"
    # longitud del arco: |c1 c4| = |c2 c3| = 109/1024, |c4 c2| = 806/1024 (cuadrados exactos)
    c = corona()
    def d2(p, q):
        dx, dy = p[0] - q[0], p[1] - q[1]
        return dx * dx + dy * dy
    assert d2(c[0], c[1]).b == 0 and d2(c[0], c[1]).a == Q(109, 1024) ** 2
    assert d2(c[1], c[2]).b == 0 and d2(c[1], c[2]).a == Q(806, 1024) ** 2
    assert d2(c[2], c[3]).b == 0 and d2(c[2], c[3]).a == Q(109, 1024) ** 2
    return Q(109 + 806 + 109, 1024)


def girado(w, p):
    """R_w p con w = (cos, sin) racional."""
    return (p[0] * w[0] - p[1] * w[1], p[0] * w[1] + p[1] * w[0])


def L(w, r, js, pts):
    ray = RAYA if r == 0 else RAYB
    tot = QR(0)
    for i in range(4):
        if ray[i] == 0:
            continue
        q = girado(w, pts[js[i]])
        tot = tot + ray[i] * (q[0] * NK[i][0] + q[1] * NK[i][1])
    return tot


def mejor_eleccion(wm, pts):
    """En un punto (flotante) elige rayo y puntos que dan la mayor cota (lado izquierdo - h)."""
    mejor = None
    for r, ray in ((0, RAYA), (1, RAYB)):
        js = []
        tot = 0.0
        for i in range(4):
            if ray[i] == 0:
                js.append(0)
                continue
            vals = []
            for j, p in enumerate(pts):
                q = (float(p[0]) * wm[0] - float(p[1]) * wm[1], float(p[0]) * wm[1] + float(p[1]) * wm[0])
                vals.append(q[0] * float(NK[i][0]) + q[1] * float(NK[i][1]))
            j = max(range(len(pts)), key=lambda k: vals[k])
            js.append(j)
            tot += float(ray[i]) * vals[j]
        exceso = tot - float(H[2 + r])
        if mejor is None or exceso > mejor[0]:
            mejor = (exceso, r, js)
    return mejor


def trozo_ok(u, v, pts, prof=0, salida=None):
    """Comprueba el arco menor u -> v; si no basta, lo parte por un punto racional intermedio."""
    au, av = math.atan2(float(u[1]), float(u[0])), math.atan2(float(v[1]), float(v[0]))
    if av < au:
        av += 2 * math.pi
    am = (au + av) / 2
    exceso, r, js = mejor_eleccion((math.cos(am), math.sin(am)), pts)
    if L(u, r, js, pts).__sub__(H[2 + r]).signo() > 0 and (L(v, r, js, pts) - H[2 + r]).signo() > 0:
        salida.append({"desde": [str(u[0]), str(u[1])], "hasta": [str(v[0]), str(v[1])], "rayo": r, "puntos": js})
        return True
    if prof > 30 or exceso <= 0:
        return False
    t = Q(math.tan(am / 2)).limit_denominator(10 ** 9) if abs(am - math.pi) > 1e-12 else None
    m = unit(t) if t is not None else (Q(-1), Q(0))
    return trozo_ok(u, m, pts, prof + 1, salida) and trozo_ok(m, v, pts, prof + 1, salida)


def principal():
    espejo = len(sys.argv) > 1 and sys.argv[1] == "espejo"
    largo = comprueba_datos()
    pts = corona(espejo)
    # margen flotante para informar
    min_exceso = min(mejor_eleccion((math.cos(2 * math.pi * k / 20000), math.sin(2 * math.pi * k / 20000)), pts)[0]
                     for k in range(20000))
    print(f"{'espejo de la ' if espejo else ''}corona: longitud exacta {largo}; menor exceso sobre los giros "
          f"(flotante, 20.000 ángulos) {min_exceso:+.6f}")
    if min_exceso <= 0:
        print("hay giros en los que cabe: no es contraejemplo (como se espera para el espejo)")
        return 0
    # puntos racionales de partida: (-1, 0) y unit(t) para 360 ángulos
    W = [(Q(-1), Q(0))]
    for k in range(1, 360):
        phi = -math.pi + 2 * math.pi * k / 360
        W.append(unit(Q(math.tan(phi / 2)).limit_denominator(10 ** 6)))
    W.append((Q(-1), Q(0)))
    salida = []
    ok = all(trozo_ok(W[k], W[k + 1], pts, 0, salida) for k in range(len(W) - 1))
    print(f"comprobación exacta: {'TODOS' if ok else 'NO todos'} los trozos ({len(salida)}) dan un rayo violado")
    if ok:
        Path(__file__).with_name("contraejemplo_corona.json").write_text(json.dumps({
            "enunciado": "la corona C de Keller (longitud 1) no cabe con giro + traslación en su cuadrilátero K",
            "corona": [["-7/16", "0"], ["-49/128", "sqrt(8745)/1024"], ["49/128", "-sqrt(8745)/1024"], ["7/16", "0"]],
            "longitud": str(largo), "t": [str(t) for t in T], "h": [str(x) for x in H],
            "exceso_minimo_flotante": min_exceso, "trozos": salida}, indent=0))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(principal())
