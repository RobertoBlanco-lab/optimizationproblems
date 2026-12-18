# Status of the Lean kernel check of the 0.2567004688 certificate

The exact rational replay (`registros/verificacion_exacta_v11.txt`) is complete: the certificate is VALID.

The Lean 4 kernel check of the same certificate is IN PROGRESS and NOT finished at the time of this release.
It runs `lean_rigido/lanza_lean_torre.sh` (i.e. `scripts/upper/verifica_rigido.py certificates/upper_rigido 2`)
on the author's workstation. The certificate is exported as 6,991 shards of two leaves each, plus 18 preliminary
modules (rows, orientations, placements).

Progress reported by the run on 18 December 2026, 10:07 CET:
- preliminary modules: 18 of 18 compiled;
- leaf shards: 1,475 of 6,991 checked by the kernel, 0 failed, 0 to be repeated.

Until the run prints the final theorem and its axioms, the statement "checked by the Lean kernel" applies only to
the 0.2570002373... quadrilateral of version 1 of this record (whose Lean check is complete), not to this one.
This file will be replaced by the full log and the printed statement in a later version of the record.
