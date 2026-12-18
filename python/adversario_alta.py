#!/usr/bin/env python3
"""Cota alta del 13a: adversario barato. Busca arcos poligonales de longitud 1 que NO quepan con giro en la forma actual.

Autor: Roberto Blanco Gómez, con su motor matemático SyntheticMind (creado por él). Claude: solo asistente.

Arco de k tramos: longitudes softmax(u) (suman 1) y giros psi_1..psi_{k-1}. Margen de la forma (normales theta, h):
    m(arco) = max_phi min(h2 - A(phi), h3 - B(phi))      (>= 0: cabe girado)
Evolución diferencial vectorizada sobre la población (malla gruesa de phi) y, para los mejores, margen fino con
forma_alta.margen_giro. Solo salen al banco los arcos con margen fino negativo (de verdad no caben).
"""
import math

import numpy as np

import forma_alta as F

G_GRUESA = 2048
PHI = 2 * math.pi * np.arange(G_GRUESA) / G_GRUESA


def vertices_arcos(x, k):
    """x: (pob, 2k-1) -> vértices (pob, k+1, 2) de arcos de longitud 1."""
    u = x[:, :k]
    l = np.exp(u - u.max(axis=1, keepdims=True))
    l /= l.sum(axis=1, keepdims=True)
    giros = np.concatenate([np.zeros((x.shape[0], 1)), x[:, k:]], axis=1)
    rumbo = np.cumsum(giros, axis=1)
    pasos = l[:, :, None] * np.stack([np.cos(rumbo), np.sin(rumbo)], axis=2)
    V = np.concatenate([np.zeros((x.shape[0], 1, 2)), np.cumsum(pasos, axis=1)], axis=1)
    return V - V.mean(axis=1, keepdims=True)


def margen_grueso(V, theta, h, ab):
    """Margen en la malla gruesa para una población de arcos V (pob, m, 2)."""
    (a0, a1), (b0, b1) = ab
    s = []
    for i in range(4):
        d = np.stack([np.cos(theta[i] - PHI), np.sin(theta[i] - PHI)], axis=1)   # (G, 2)
        s.append(np.einsum("gc,pmc->pgm", d, V, optimize=True).max(axis=2))      # (pob, G)
    A = a0 * s[0] + a1 * s[1] + s[2]
    B = b0 * s[0] + b1 * s[1] + s[3]
    return np.minimum(h[2] - A, h[3] - B).max(axis=1)


def evolucion(forma, k, pob=192, generaciones=160, semilla=0):
    """Evolución diferencial (DE/rand/1/bin) que minimiza el margen. Devuelve población final y márgenes."""
    rng = np.random.default_rng(semilla)
    theta, h = forma["theta"], forma["h"]
    ab = F.rayos(F.normales(theta))
    dim = 2 * k - 1
    x = np.concatenate([rng.normal(0, 0.7, (pob, k)), rng.uniform(-math.pi, math.pi, (pob, k - 1))], axis=1)
    f = margen_grueso(vertices_arcos(x, k), theta, h, ab)
    for _ in range(generaciones):
        i = np.arange(pob)
        a, b, c = (rng.permutation(pob) for _ in range(3))
        mut = x[a] + 0.6 * (x[b] - x[c])
        cruce = rng.random((pob, dim)) < 0.8
        cruce[i, rng.integers(0, dim, pob)] = True
        y = np.where(cruce, mut, x)
        fy = margen_grueso(vertices_arcos(y, k), theta, h, ab)
        mejor = fy < f
        x[mejor], f[mejor] = y[mejor], fy[mejor]
    return x, f


def busca(forma, ks=(2, 3, 4, 5, 6, 7), max_nuevos=12, tol=-1e-6, semilla=0, registro=None):
    """Devuelve lista de arcos (vértices) que no caben con giro en la forma (margen fino < tol), sin repetidos."""
    nuevos = []
    for k in ks:
        try:
            x, f = evolucion(forma, k, semilla=semilla + k)
        except Exception as e:             # ningún fallo rompe el bucle
            if registro:
                registro(f"  adversario k={k}: fallo {e}")
            continue
        orden = np.argsort(f)[:6]
        V = vertices_arcos(x[orden], k)
        for v, fg in zip(V, f[orden]):
            if fg > 2e-3:
                continue
            m, phi = F.margen_giro(v, forma["theta"], forma["h"])
            if m < tol and all(abs(m - mm) > 1e-7 for mm, _, _ in nuevos):
                nuevos.append((m, k, v))
        if registro:
            registro(f"  adversario k={k}: mejor margen grueso {f.min():+.6f}; nuevos hasta ahora {len(nuevos)}")
    nuevos.sort(key=lambda t: t[0])
    return [(m, k, v.tolist()) for m, k, v in nuevos[:max_nuevos]]
