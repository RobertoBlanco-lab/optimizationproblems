# Lean kernel check of the 0.2567004688 certificate: COMPLETE (19 December 2026)

The run of `lean_rigido/lanza_lean_torre.sh` on the author's workstation (Ubuntu under WSL, Lean 4.33.1, Mathlib
v4.33.1) finished on 19 December 2026 at 20:56 CET and printed

    upper_bound : IsConvexRigidUniversalCover Kquad ∧ MeasureTheory.volume Kquad = ENNReal.ofReal ↑areaK
    optimalArea_upper_bound : optimalRigidArea ≤ ENNReal.ofReal ↑areaK
    'MoserWorm.upper_bound' depends on axioms: [propext, Classical.choice, Quot.sound]

with `areaK = 317782408562042256759696368212683994370699 / 1237950246312769767926301266911000000000000`
(= 0.2567004687858...), `tLit = (-28076/1851, -1, 856/1997, 337/635)` and `hLit 2, hLit 3 = 98801/200000,
493577/1000000`.

Files:
- `registros/lean_0256700.log` — the full log of the run, as written by the scripts, unedited
  (SHA-256 `0f63fbe705d043b5b246b6ece29166a48d561319e49477eaba739ad9bd54615b`).
- `registros/lean_enunciado_0256700.txt` — the output of `lake env lean Prueba/Enunciado.lean`
  (SHA-256 `f143e758920f999b71491bbc63ec53dd1fbd055a6570dbe6fe9232c9332b74c9`).

## What was checked
- The hand-written part of the project up to `GeometricSound`, and the 17 generated preliminary modules (data,
  header, labels, orientations, tries and 12 row modules).
- 6,991 leaf shards of two leaves each (13,982 leaves): every one accepted by the kernel (`decide +kernel`); none
  failed and none had to be repeated. The run was started three times (17 December 23:03 with 2 processes;
  18 December 10:26 and 10:56 with 4); a restart does not repeat what is already compiled. The last shard finished on
  19 December at about 18:33.
- The three final modules `Generated.Tree`, `Generated.Assembly` and `MoserWorm.UpperBound.Main`. `Main.lean` ends
  with `audit_axioms`, which makes the build fail if the theorems use any axiom other than the three above.

## One stop, and its fix (19 December)
At the first attempt the final modules failed in `Generated/Tree.lean`:

    Tactic `rfl` failed: The left-hand side
      kCutFrontier 32 ktreeData [] (0, 54, 0, 54)
    is not definitionally equal to the right-hand side
      obs0 ++ (obs1 ++ (obs2 ++ ...

Cause. The exporter inherited from Keller's project cuts the certificate tree at the fixed depth 32. The tree of this
certificate has depth 46 (1,686 of its 13,982 leaves lie deeper than 32), so below the cut the frontier computed by
Lean consists of whole subtrees, not of the leaves listed in the shards. The tree of the previous quadrilateral
(3,649 leaves) has depth 22, which is why this had not shown up. No shard was affected.

Fix, in `scripts/upper/export.py` only (no hand-written `.lean` file changed):
1. the cut depth is the depth of the tree, D = max(32, depth), which is 46 here;
2. the assembly theorem `checkCert_of_kernel … D` asks for the leaf obligations with fuel 1000 − D = 954, while the
   shards prove them with fuel 968. On a leaf, `checkTree` does not depend on the fuel as long as it is positive
   (lemma `checkTree_leaf_fuel`, generated in `Assembly.lean`), and the kernel checks that the whole frontier
   consists of leaves (`frontierLeaves`, generated in `Tree.lean`, `decide +kernel`).
With D = 32 the exporter writes the same Lean files as before (checked on the certificate of version 1: all 1,840
generated modules are identical byte for byte).

On the workstation the two generated files were replaced by the output of the fixed exporter (identical byte for
byte to what `scripts/upper/arregla_finales.py` produces from the old files), and only `Tree` (734 s), `Assembly`
(63 s) and `Main` (28 s) were compiled; the shards were not touched. The lines "arreglo del 19 dic" in the log come
from the small script that did this (`registros/remata_lean_19dic.sh`, kept here as a record). That script was run
three times (19:52, 20:06 and 20:55); the second and third runs found the three modules already compiled, which is
why they report 10 to 12 seconds each.

The two lines "PARADA: no pude imprimir el enunciado" (20:06 and 20:07) are not about the proof: the three final
modules had already compiled, and `Prueba/Enunciado.lean`, which only prints the statement, did not open the
namespace of `tLit` and `hLit`. It was fixed and the statement was printed at 20:56.

## Reproducing
`cd lean_rigido && bash lanza_lean_torre.sh 4` exports the certificate with the fixed exporter and checks everything.
On the author's workstation, which was doing other work at the same time, the shards took about 43 and a half hours
(17 December 23:03 to 19 December 18:33; 2 processes during the first 11 hours, 4 afterwards); each shard needs up
to about 3 GB of memory.
