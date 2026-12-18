#!/usr/bin/env python3
"""Cota alta del 13a: optimizador de forma (cuadrilátero convexo que cubra SOLO con giros y traslaciones).

Autor: Roberto Blanco Gómez, con su motor matemático SyntheticMind (creado por él). Claude: solo asistente.

Cuadrilátero K = {x : <n_i, x> <= h_i}, i = 0..3, con n_1 = (0, -1), h_0 = h_1 = 0 (el vértice entre los lados 0 y 1 en
el origen) y el mismo tipo que el de Keller (arXiv:2609.21968): los tríos {0,1,2} y {0,1,3} generan el plano con
coeficientes positivos, n_2 = -(a0 n_0 + a1 n_1), n_3 = -(b0 n_0 + b1 n_1), a, b >= 0. Entonces (criterio de traslación de
Keller) un compacto C cabe trasladado en K si y solo si
    a0 s0 + a1 s1 + s2 <= h2   y   b0 s0 + b1 s1 + s3 <= h3,     s_i = soporte de C en la dirección n_i.
Un arco cabe con giro si eso se cumple para el arco girado un ángulo phi. Aquí phi recorre una malla; si un arco cabe en
un ángulo de la malla, cabe de verdad (la malla solo puede perder giros buenos, nunca inventarlos).

Funciones:
  banco_inicial()            arcos de prueba (Keller S, T, U, C, Cm; candidatos de la búsqueda; arcos circulares) y espejos
  forma_optima(banco, ...)   cuadrilátero de área mínima en el que cabe con giro cada arco del banco
  holgura_giro(P, forma)     mejor margen con giro (malla + refinamiento) para un arco
"""
import json
import math
from fractions import Fraction as Q
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

AQUI = Path(__file__).resolve().parent
G_MALLA = 1 << 15                        # ángulos de giro en la malla del optimizador (paso 0,011°)
ANG = 2 * math.pi * np.arange(G_MALLA) / G_MALLA


# ------------------------------------------------------------------ geometría básica (flotante)

def normales(theta):
    """theta: 4 ángulos (rad) -> matriz 4x2 de normales unitarias."""
    th = np.asarray(theta, dtype=float)
    return np.column_stack([np.cos(th), np.sin(th)])


def rayos(N):
    """Coeficientes (a0, a1), (b0, b1) con n2 = -(a0 n0 + a1 n1), n3 = -(b0 n0 + b1 n1). None si el tipo no vale."""
    M = np.column_stack([N[0], N[1]])
    if abs(np.linalg.det(M)) < 1e-9:
        return None
    a = np.linalg.solve(M, -N[2])
    b = np.linalg.solve(M, -N[3])
    if (a < 0).any() or (b < 0).any():
        return None
    return a, b


def vertices(N, h):
    """Vértices de los lados consecutivos (i, i+1)."""
    V = []
    for i in range(4):
        j = (i + 1) % 4
        M = np.array([N[i], N[j]])
        V.append(np.linalg.solve(M, [h[i], h[j]]))
    return np.array(V)


def area_semiplanos(N, h):
    """Área de {x : <n_i, x> <= h_i} recortando un cuadrado grande (robusto aunque un lado sobre)."""
    P = [(-10.0, -10.0), (10.0, -10.0), (10.0, 10.0), (-10.0, 10.0)]
    for n, c in zip(N, h):
        nuevo = []
        for k in range(len(P)):
            p, q = np.array(P[k]), np.array(P[(k + 1) % len(P)])
            dp, dq = p @ n - c, q @ n - c
            if dp <= 0:
                nuevo.append(tuple(p))
            if dp * dq < 0:
                nuevo.append(tuple(p + (q - p) * (dp / (dp - dq))))
        P = nuevo
        if len(P) < 3:
            return 0.0
    P = np.array(P)
    return 0.5 * abs(np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]))


def coef_area(N):
    """Área = c22 h2^2 + c23 h2 h3 + c33 h3^2 cuando el cuadrilátero tiene los 4 lados (h0 = h1 = 0)."""
    def corte(i, j, hi, hj):
        return np.linalg.solve(np.array([N[i], N[j]]), [hi, hj])
    c12 = corte(1, 2, 0.0, 1.0)                # v12 = h2 c12
    c23a, c23b = corte(2, 3, 1.0, 0.0), corte(2, 3, 0.0, 1.0)
    c30 = corte(3, 0, 1.0, 0.0)                # v30 = h3 c30
    cr = lambda u, v: u[0] * v[1] - u[1] * v[0]
    return 0.5 * cr(c12, c23a), 0.5 * (cr(c12, c23b) + cr(c23a, c30)), 0.5 * cr(c23b, c30), (c12, c23a, c23b, c30)


def lados_completos(N, h2, h3, cs):
    """¿Los 4 vértices consecutivos cumplen las 4 restricciones? (vectorizado en h2, h3)."""
    c12, c23a, c23b, c30 = cs
    tol = 1e-12
    v12 = np.multiply.outer(h2, c12)
    v23 = np.multiply.outer(h2, c23a) + np.multiply.outer(h3, c23b)
    v30 = np.multiply.outer(h3, c30)
    ok = (v12 @ N[3] <= h3 + tol) & (v30 @ N[2] <= h2 + tol)
    ok &= (v23 @ N[0] <= tol) & (v23 @ N[1] <= tol)
    return ok


# ------------------------------------------------------------------ arcos

def soporte_malla(P):
    """Soporte del conjunto de puntos P en los ángulos de la malla ANG."""
    P = np.asarray(P, dtype=float)
    P = P - P.mean(axis=0)
    out = np.empty(G_MALLA)
    paso = 4096
    for k in range(0, G_MALLA, paso):
        a = ANG[k:k + paso]
        out[k:k + paso] = (np.outer(np.cos(a), P[:, 0]) + np.outer(np.sin(a), P[:, 1])).max(axis=1)
    return out


def soporte_en(Hm, angulos):
    """Soporte interpolado (lineal) en ángulos cualesquiera a partir de la tabla Hm de la malla."""
    x = np.mod(np.asarray(angulos), 2 * math.pi) * (G_MALLA / (2 * math.pi))
    i0 = np.floor(x).astype(np.int64) % G_MALLA
    f = x - np.floor(x)
    return (1 - f) * Hm[i0] + f * Hm[(i0 + 1) % G_MALLA]


def AB_arco(Hm, theta, ab):  # (una sola tabla; se conserva para comprobaciones)
    """A(phi), B(phi) del arco girado phi (phi en la malla), para normales theta y rayos ab."""
    (a0, a1), (b0, b1) = ab
    # soporte del arco girado phi en la dirección theta_i = soporte del arco en theta_i - phi
    s = [soporte_en(Hm, theta[i] - ANG) for i in range(4)]
    return a0 * s[0] + a1 * s[1] + s[2], b0 * s[0] + b1 * s[1] + s[3]


def longitud(P):
    P = np.asarray(P, dtype=float)
    return float(np.sum(np.linalg.norm(np.diff(P, axis=0), axis=1)))


def espejo(P):
    P = np.asarray(P, dtype=float)
    return np.column_stack([-P[:, 0], P[:, 1]])


def arcos_keller():
    r3 = math.sqrt(3)
    S = [(-0.5, 0.0), (0.5, 0.0)]
    T = [(-0.25, -r3 / 12), (0.25, -r3 / 12), (0.0, r3 / 6)]
    s, c = math.sin(math.pi * 11 / 24), math.cos(math.pi * 11 / 24)
    s2, c2 = math.sin(math.pi * 11 / 12), math.cos(math.pi * 11 / 12)
    k = 1 / 12
    U = [(-(3 + 2 * c + c2) * k, -(2 * s + s2) * k), ((1 - 2 * c - c2) * k, -(2 * s + s2) * k),
         ((1 + 2 * c - c2) * k, (2 * s - s2) * k), ((1 + 2 * c + 3 * c2) * k, (2 * s + 3 * s2) * k)]
    y = math.sqrt(8745) / 1024
    C = [(-7 / 16, 0.0), (49 / 128, -y), (7 / 16, 0.0), (-49 / 128, y)]
    return {"S": S, "T": T, "U": U, "C": C}


def arco_circular(alfa, n=64):
    """Arco de circunferencia de longitud 1 y ángulo central alfa (rad), n vértices."""
    R = 1 / alfa
    t = np.linspace(-alfa / 2, alfa / 2, n)
    return np.column_stack([R * np.sin(t), R * np.cos(t)])


def banco_inicial():
    banco = []

    def mete(nombre, P, origen):
        banco.append({"nombre": nombre, "puntos": np.asarray(P, dtype=float).tolist(), "origen": origen})
        banco.append({"nombre": nombre + "_espejo", "puntos": espejo(P).tolist(), "origen": origen})

    for k, P in arcos_keller().items():
        mete("keller_" + k, P, "arcos de prueba de Keller (cota baja)")
    for grados in (60, 90, 120, 150, 180, 210, 240, 270, 300, 330):
        mete(f"circular_{grados}", arco_circular(math.radians(grados)), "arco circular de longitud 1")
    d = json.loads((AQUI / "candidatos.json").read_text())
    vistos = set()
    for i, c in enumerate(d["candidatos"]):
        clave = round(c["cota_largo"], 6)
        if clave in vistos:
            continue
        vistos.add(clave)
        mete(f"cand_keller_{i+1}", c["puntos"], "nodo sin resolver de la búsqueda de Keller sin espejo")
    ce = json.loads((AQUI / "contraejemplo_keller.json").read_text())
    mete("contraejemplo_keller", ce["vertices_en_orden"], "contraejemplo: no cabe girado en el K de Keller")
    return banco


# ------------------------------------------------------------------ optimización de la forma

def tablas(banco):
    """Soportes del banco en la malla: matriz (arcos x malla) y su copia invertida (para giros por desplazamiento)."""
    Hs = np.array([soporte_malla(a["puntos"]) for a in banco])
    return {"H": Hs, "R": np.ascontiguousarray(Hs[:, ::-1])}


def AB_todos(tab, theta, ab):
    """A, B (arcos x malla) para todos los arcos. Como theta_i - phi_k = theta_i - 2*pi*k/G, la interpolación tiene
    fracción común y el índice es (q - k) mod G: un desplazamiento circular de la tabla invertida."""
    (a0, a1), (b0, b1) = ab
    R = tab["R"]
    s = []
    for i in range(4):
        x = (theta[i] % (2 * math.pi)) * (G_MALLA / (2 * math.pi))
        q = int(math.floor(x))
        f = x - q
        # columna k -> H[(q - k) mod G] = R[(k - q - 1) mod G] ;  H[(q + 1 - k) mod G] = R[(k - q - 2) mod G]
        s.append((1 - f) * np.roll(R, q + 1, axis=1) + f * np.roll(R, q + 2, axis=1))
    return a0 * s[0] + a1 * s[1] + s[2], b0 * s[0] + b1 * s[1] + s[3]


def mejor_h(theta, Hs, ancho=0.12, malla_h=1500, devuelve_giros=False):
    """Para normales fijas: (área mínima, h2, h3). None si el tipo no vale o no hay solución."""
    N = normales(theta)
    ab = rayos(N)
    if ab is None:
        return None
    A, B = AB_todos(Hs, theta, ab)   # Hs: el dict de tablas()
    h2_min = float(A.min(axis=1).max())
    h3_min = float(B.min(axis=1).max())
    h2s = np.linspace(h2_min, h2_min + ancho, malla_h)
    F = np.full(malla_h, h3_min)
    escaleras = []
    tope = h2_min + ancho
    for j in range(A.shape[0]):
        m = A[j] <= tope
        Am, Bm = A[j][m], B[j][m]
        o = np.argsort(Am, kind="stable")
        Am, Bm = Am[o], np.minimum.accumulate(Bm[o])
        idx = np.searchsorted(Am, h2s, side="right") - 1
        F = np.maximum(F, np.where(idx >= 0, Bm[np.maximum(idx, 0)], np.inf))
        escaleras.append((Am, Bm))
    c22, c23, c33, cs = coef_area(N)
    finito = np.isfinite(F)
    if not finito.any():
        return None
    Fz = np.where(finito, F, 0.0)
    ar = np.where(finito, c22 * h2s ** 2 + c23 * h2s * Fz + c33 * Fz ** 2, np.inf)
    malos = finito & ~lados_completos(N, h2s, Fz, cs)
    for k in np.nonzero(malos)[0]:
        ar[k] = area_semiplanos(N, [0, 0, h2s[k], F[k]])
    k = int(np.argmin(ar))
    lo, hi = h2s[max(k - 1, 0)], h2s[min(k + 1, malla_h - 1)]
    cand = [h2s[k]]
    for Am, _ in escaleras:
        a, b = np.searchsorted(Am, [lo, hi])
        cand.extend(Am[a:b].tolist())
    cand = np.unique(np.array(cand))
    Fc = np.full(len(cand), h3_min)
    for Am, Bm in escaleras:
        idx = np.searchsorted(Am, cand, side="right") - 1
        Fc = np.maximum(Fc, np.where(idx >= 0, Bm[np.maximum(idx, 0)], np.inf))
    fin = np.isfinite(Fc)
    Fz = np.where(fin, Fc, 0.0)
    arc = np.where(fin, c22 * cand ** 2 + c23 * cand * Fz + c33 * Fz ** 2, np.inf)
    for k in np.nonzero(fin & ~lados_completos(N, cand, Fz, cs))[0]:
        arc[k] = area_semiplanos(N, [0, 0, cand[k], Fc[k]])
    j = int(np.argmin(arc))
    return float(arc[j]), float(cand[j]), float(Fc[j])


def forma_optima(Hs, theta0, reinicios=6, semilla=1, registro=None, paso_grados=3.0):
    """Minimiza el área sobre las normales (theta_1 = -90° fija). Devuelve dict con theta, h, área."""
    rng = np.random.default_rng(semilla)

    def objetivo(x):
        th = [x[0], -math.pi / 2, x[1], x[2]]
        r = mejor_h(th, Hs)
        return r[0] if r is not None else 1.0

    mejor = None
    x0s = [np.array([theta0[0], theta0[2], theta0[3]])]
    for _ in range(reinicios - 1):
        x0s.append(x0s[0] + rng.normal(0, math.radians(paso_grados), 3))
    for x0 in x0s:
        try:
            r = minimize(objetivo, x0, method="Nelder-Mead",
                         options={"xatol": 1e-6, "fatol": 1e-8, "maxfev": 260, "initial_simplex":
                                  [x0] + [x0 + math.radians(paso_grados) * np.eye(3)[i] for i in range(3)]})
        except Exception as e:          # ningún fallo rompe el bucle
            if registro:
                registro(f"  aviso: Nelder-Mead falló desde {np.degrees(x0)}: {e}")
            continue
        if registro:
            registro(f"  reinicio: área {r.fun:.6f} en {np.round(np.degrees(r.x), 4)}")
        if mejor is None or r.fun < mejor.fun:
            mejor = r
    th = [mejor.x[0], -math.pi / 2, mejor.x[1], mejor.x[2]]
    area, h2, h3 = mejor_h(th, Hs)
    return {"theta": th, "h": [0.0, 0.0, h2, h3], "area": area}


# ------------------------------------------------------------------ comprobación por arco

def margen_giro(P, theta, h, n=1 << 14, refina=40):
    """max sobre phi de min(h2 - A(phi), h3 - B(phi)) para el arco P (>= 0: cabe). Devuelve (margen, phi)."""
    N = normales(theta)
    ab = rayos(N)
    (a0, a1), (b0, b1) = ab
    P = np.asarray(P, dtype=float)
    P = P - P.mean(axis=0)

    def marg(phis):
        phis = np.atleast_1d(phis)
        s = [(np.outer(np.cos(theta[i] - phis), P[:, 0]) + np.outer(np.sin(theta[i] - phis), P[:, 1])).max(axis=1)
             for i in range(4)]
        A = a0 * s[0] + a1 * s[1] + s[2]
        B = b0 * s[0] + b1 * s[1] + s[3]
        return np.minimum(h[2] - A, h[3] - B)

    phis = 2 * math.pi * np.arange(n) / n
    m = marg(phis)
    k = int(np.argmax(m))
    p0, v0, paso = phis[k], m[k], 2 * math.pi / n
    for _ in range(refina):
        for p in (p0 - paso, p0 + paso):
            v = float(marg(p)[0])
            if v > v0:
                p0, v0 = p, v
        paso /= 2
    return float(v0), float(p0 % (2 * math.pi))


def holgura_uniforme(P, theta, h, phi):
    """Margen uniforme (todas las desigualdades a la vez, con la mejor traslación) del arco girado phi."""
    from scipy.optimize import linprog
    N = normales(theta)
    P = np.asarray(P, dtype=float)
    c, s = math.cos(phi), math.sin(phi)
    Pg = P @ np.array([[c, s], [-s, c]])
    lim = np.asarray(h) - (Pg @ N.T).max(axis=0)
    r = linprog([0, 0, -1], A_ub=np.column_stack([N, np.ones(4)]), b_ub=lim, bounds=[(None, None)] * 3,
                method="highs")
    return -r.fun if r.status == 0 else -np.inf


# ------------------------------------------------------------------ racionalizar

def a_racional(forma, margen=0.0, den_t=20000, den_h=1000000):
    """T_i = tan(theta_i / 2) racional, h hacia arriba con escala (1 + margen). Devuelve T, H (Fraction)."""
    T = []
    for i, th in enumerate(forma["theta"]):
        if i == 1:
            T.append(Q(-1))
        else:
            T.append(Q(math.tan(th / 2)).limit_denominator(den_t))
    H = [Q(0), Q(0)]
    for x in forma["h"][2:]:
        v = x * (1 + margen)
        H.append(Q(math.ceil(v * den_h), den_h))
    return T, H


def theta_de_T(T):
    return [2 * math.atan(float(t)) for t in T]


def margenes_banco(tab, forma):
    """Margen (malla) de cada arco del banco en la forma: max_phi min(h2 - A, h3 - B)."""
    th, h = forma["theta"], forma["h"]
    ab = rayos(normales(th))
    A, B = AB_todos(tab, th, ab)
    return np.minimum(h[2] - A, h[3] - B).max(axis=1)


def sub_tablas(tab, idx):
    idx = np.asarray(idx)
    return {"H": tab["H"][idx], "R": tab["R"][idx]}


# ------------------------------------------------------------------ área fija, máxima holgura (bucle 3)

def h_para_area(theta, r, area_obj):
    """Con normales theta y cociente r = h3/h2, el h2 que da el área objetivo. None si el tipo no vale."""
    N = normales(theta)
    if rayos(N) is None or r <= 0:
        return None
    c22, c23, c33, cs = coef_area(N)
    a1 = c22 + c23 * r + c33 * r * r
    if a1 <= 0:
        return None
    h2 = math.sqrt(area_obj / a1)
    h3 = r * h2
    if not lados_completos(N, np.array([h2]), np.array([h3]), cs)[0]:
        a1 = area_semiplanos(N, [0, 0, 1.0, r])
        h2 = math.sqrt(area_obj / a1)
        h3 = r * h2
    return h2, h3


def forma_area_fija(tab, theta0, r0, area_obj, paso_grados=1.0, maxfev=500, registro=None):
    """Maximiza la holgura del peor arco del banco con el área fija. Devuelve forma con 'holgura'."""
    def forma_de(x):
        th = [x[0], -math.pi / 2, x[1], x[2]]
        hh = h_para_area(th, math.exp(x[3]), area_obj)
        if hh is None:
            return None
        return {"theta": th, "h": [0.0, 0.0, hh[0], hh[1]]}

    def objetivo(x):
        f = forma_de(x)
        if f is None:
            return 1.0
        try:
            return -float(margenes_banco(tab, f).min())
        except Exception:
            return 1.0

    x0 = np.array([theta0[0], theta0[2], theta0[3], math.log(r0)])
    paso = np.array([math.radians(paso_grados)] * 3 + [0.01])
    r = minimize(objetivo, x0, method="Nelder-Mead",
                 options={"xatol": 1e-7, "fatol": 1e-8, "maxfev": maxfev,
                          "initial_simplex": [x0] + [x0 + paso[i] * np.eye(4)[i] for i in range(4)]})
    f = forma_de(r.x)
    f["holgura"] = -float(r.fun)
    f["area"] = area_semiplanos(normales(f["theta"]), f["h"])
    if registro:
        registro(f"  área fija {area_obj}: holgura {f['holgura']:+.6f}, normales "
                 f"{np.round(np.degrees(f['theta']), 3).tolist()}, h {np.round(f['h'][2:], 6).tolist()}")
    return f


# ------------------------------------------------------------------ longitud verdadera de un «arco candidato»

def camino_minimo_casco(P):
    """Longitud del camino abierto más corto que visita todos los vértices del casco convexo de P.
    En posición convexa el camino óptimo no se cruza y lo visitado es siempre un intervalo del orden cíclico
    (el mismo hecho que usa la forma normal), así que basta una programación dinámica por intervalos, O(n^2).
    Cualquier arco cuya envolvente convexa contenga a P mide al menos esto."""
    from scipy.spatial import ConvexHull
    P = np.asarray(P, dtype=float)
    try:
        H = P[ConvexHull(P).vertices]
    except Exception:
        d = P - P.mean(axis=0)
        return float(np.linalg.norm(P[:, None] - P[None], axis=2).max())
    n = len(H)
    if n <= 2:
        return float(np.linalg.norm(H[0] - H[-1]))
    D = np.linalg.norm(H[:, None] - H[None], axis=2)
    # estado: intervalo cíclico [i, i+L] visitado, extremo actual = izquierda (0) o derecha (1)
    INF = float("inf")
    izq = np.zeros(n)
    der = np.zeros(n)                       # L = 0: intervalo {i}
    for L in range(1, n):
        ni = np.full(n, INF)
        nd = np.full(n, INF)
        for i in range(n):
            j = (i + L) % n
            # llegar a [i, j] terminando en i: desde [i+1, j] (extremo i+1 o j)
            a = (i + 1) % n
            ni[i] = min(izq[a] + D[a, i], der[a] + D[j, i])
            # terminando en j: desde [i, j-1] (extremo i o j-1)
            b = (j - 1) % n
            nd[i] = min(izq[i] + D[i, j], der[i] + D[b, j])
        izq, der = ni, nd
    return float(min(izq.min(), der.min()))
