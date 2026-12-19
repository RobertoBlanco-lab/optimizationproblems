# An upper bound C_13a < 0.2567005 for Moser's worm problem under rotations and translations

Author: Roberto Blanco Gómez (ORCID 0009-0004-6946-8389). Version 3, 19 December 2026 (version 2 of 18 December 2026
with the Lean kernel check completed).

> This branch of `RobertoBlanco-lab/optimizationproblems` holds only the package of this result (certificate, checkers
> and Lean project). It shares no history with the table repository. Zenodo: version 3 of the record,
> DOI 10.5281/zenodo.25428536, holds the archive of version 2 unchanged (`moser_13a_upper_0256700.tar.gz`, SHA-256
> `501d242af0cd19b953c5b5d42042315ae825cb055f170e5bbb838a148c2d9c07`; version 2 is DOI 10.5281/zenodo.25376725) plus
> `lean_complete_2026-12-19.tar.gz`, which holds the files added or changed since then (extract it over the first).

**Claim.** The convex quadrilateral K = {x : <n_i, x> <= h_i, i = 0..3}, with
n_i = ((1 - t_i^2)/(1 + t_i^2), 2 t_i/(1 + t_i^2)), t = (-28076/1851, -1, 856/1997, 337/635),
h = (0, 0, 98801/200000, 493577/1000000), contains a rotated and translated copy (no reflection) of every planar
arc of length 1. Its area is

    317782408562042256759696368212683994370699/1237950246312769767926301266911000000000000 = 0.2567004687858...

Vertices (approx.): (0, 0), (0.716398, 0), (0.312778, 0.384307), (-0.086699, 0.654666).

**Status of the verification (read this first).**
- Exact rational replay of the certificate in Python: COMPLETE, certificate valid (13,982 leaves, 369 placements,
  none of them a reflection). Log: `registros/verificacion_exacta_v11.txt`.
- Lean 4 kernel check of the same certificate: COMPLETE (19 December 2026). All 6,991 leaf shards (13,982 leaves)
  were accepted by the kernel, none failed, and the final theorems compile with the axioms `propext`,
  `Classical.choice`, `Quot.sound` only. Full log: `registros/lean_0256700.log`; printed statement:
  `registros/lean_enunciado_0256700.txt`; account of the run: `registros/LEAN_STATUS.md`.
- One thing changed in the Lean export with respect to version 2: the inherited exporter cut the certificate tree at
  the fixed depth 32, and this tree has depth 46. The exporter now cuts at the depth of the tree and generates a
  short lemma for the leaves (see `registros/LEAN_STATUS.md`). No hand-written Lean file changed.
- Version 1 of this record (DOI 10.5281/zenodo.25270153) contains the previous quadrilateral, of area
  0.2570002373..., also checked completely by the Lean kernel. The Lean code here is the same except for the
  constants of the shape (`tLit`, `hLit` in `Certificate/Spec.lean`), the certificate and the exporter.

## Contents
- `lean_rigido/` — Lean 4 project (Lean 4.33.1, Mathlib v4.33.1). Derived from E. Keller's code
  (https://github.com/ethan-keller/moser-worm-improved-bounds, arXiv:2609.21968, Apache-2.0; his LICENSE is kept).
  Changed files are listed in `registros/cambios_frente_a_keller.diff` (regenerated for this version; the copy in
  version 2 was by mistake the one of version 1, with the previous constants) and described in
  `lean_rigido/LEEME_RIGIDO.md` (in Spanish). The certificate is in `lean_rigido/certificates/upper_rigido/`. Its
  Lean export (`MoserWorm/UpperBound/Certificate/Generated/`, about 500 MB) is not included: the checking script
  regenerates it.
- `python/` — the programs that found the shape (`bucle3_alta.py`, `forma_alta.py`, `adversario_alta.py`,
  `busqueda_alta.py`), the exact replay of a certificate (`verifica_certificado_alta.py`), the pruning of unused
  placements (`poda_certificado.py`), the independent adversarial test (`adversario_final.py`), and the exact check
  that Keller's crown arc does not fit in Keller's quadrilateral under rotations and translations
  (`contraejemplo_corona.py`). `busqueda_alta.py` needs Keller's `scripts/upper` (cvxpy, clarabel).
- `registros/` — logs: every round of the loop with its stops (`bucle.log`, `paradas.log`, `vuelta_NN.json`; the
  quadrilateral of this release is round 11), the exact replay, and the Lean check: its full log, the printed
  statement and an account of the run (`LEAN_STATUS.md`).

## How to check
1. Python (exact rational replay of the certificate, independent of Lean, about 2 minutes):
   `python3 python/verifica_certificado_alta.py lean_rigido/certificates/upper_rigido` (after pointing `KELLER` in
   `busqueda_alta.py` to a copy of Keller's repository). It follows the rules of `checkTree`/`checkLeaf` of the Lean
   checker: every placement is orthogonal with determinant 1; the tree splits are disjoint and cover their parent
   cell; at each leaf the multipliers are nonnegative, the forces add up to zero, the norms are within the bound and
   the length bound equals 1 exactly.
2. Lean (full proof): `cd lean_rigido && bash lanza_lean_torre.sh 4`
   (it installs Lean if needed, fetches the Mathlib cache and runs
   `scripts/upper/verifica_rigido.py certificates/upper_rigido 4`). Each kernel check needs about 3 GB of memory; the
   run reported here took about 43 and a half hours on a machine that was doing other work.
   Final theorems: `MoserWorm.upper_bound : IsConvexRigidUniversalCover Kquad ∧ volume Kquad = ENNReal.ofReal areaK`
   and `MoserWorm.optimalArea_upper_bound : optimalRigidArea ≤ ENNReal.ofReal areaK`. A rigid motion is
   `z ↦ u * z + t` with `‖u‖ = 1` (`MoserWorm/Common/Defs.lean`).

## What is new with respect to Keller's proof
Keller's theorem allows reflections. Here: (1) in the normal form, instead of reflecting, the two floor vertices
exchange roles and the shortest path is traversed backwards (the device also used by A. Gu, 14 Dec 2026); (2) every
placement of the certificate is checked to be a rotation (orthogonal, determinant 1); (3) the finite-to-compact
step is done over rotations and translations. The quadrilateral is new: it was found by a search loop at fixed area
(round 11 of the loop, target area 0.2567), starting from the bank of hard arcs of the previous rounds.

## Declarations
The author conceived and directed this work and takes full responsibility for it. SyntheticMind, the mathematical
engine used in his research, was created by the author. The AI system Claude (Anthropic) was used as an assistant
(programming, running computations, adapting the Lean code, drafting); it is not an author.
