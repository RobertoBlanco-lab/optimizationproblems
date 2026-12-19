# Cota alta del 13a en Lean: versión rígida (sin reflexiones) del proyecto de Keller

Autor: Roberto Blanco Gómez, con su motor matemático SyntheticMind (creado por él). Claude: solo asistente.
Base: Keller, «Moser's worm problem», arXiv:2609.21968, código MoserWorm (commit 9a33941), Lean 4.33.1 + Mathlib v4.33.1.

## Qué demuestra
`MoserWorm.upper_bound : IsConvexRigidUniversalCover Kquad ∧ volume Kquad = ENNReal.ofReal areaK`
- `IsConvexRigidUniversalCover K`: K convexo y todo arco de longitud 1 cabe en K con un MOVIMIENTO RÍGIDO
  `z ↦ u * z + t`, `‖u‖ = 1` (giro + traslación, sin reflexiones): la definición de la constante 13a de la tabla de Tao.
- `Kquad`: el cuadrilátero de la vuelta 11 del bucle 3 (área fija), t = (−28076/1851, −1, 856/1997, 337/635),
  h = (0, 0, 98801/200000, 493577/1000000), área exacta `areaK` ≈ 0,256700469. (La versión 1 de este registro
  llevaba el de la vuelta 4, de área ≈ 0,257000237, comprobado entero por el núcleo de Lean.)
- `optimalArea_upper_bound : optimalRigidArea ≤ areaK`.

## Cambios frente a Keller (todo lo demás es su código, sin tocar)
- `Common/Defs.lean`: nuevas definiciones `IsRigidMotion`, `CoversRigid`, `IsRigidUniversalCover`,
  `IsConvexRigidUniversalCover`, `optimalRigidArea` (las de Keller, con reflexiones, se mantienen para su cota baja).
- `UpperBound/Rigid.lean` (nuevo): composición, inversa, traslaciones y giros son rígidos; `rigidMotionOf`.
- `UpperBound/FiniteWitness.lean`: `CoversSet` pasa a movimientos rígidos; la compacidad se hace con los parámetros
  `(u, t)` en `esfera unidad × K`; `exists_isometry_map_pair` da un movimiento rígido; camino al revés
  `ShortestVertexPath.reverse` (misma longitud, `pathLen_natExt_rev`).
- `UpperBound/NormalForm.lean`: `normal_form_exists_rigid`, `normal_form_exists_extreme_rigid`,
  `floorPolygon_exists_rigid`, `FloorPolygon.revIdx`. Donde Keller compone con `verticalReflection`, aquí se
  intercambian los dos vértices de suelo y luego se recorre el camino al revés. `normalized_witness_exists` usa esto.
- `UpperBound/Escape.lean`, `Shape.lean`: el escape se exige solo para giros (`isDetOne`: determinante 1);
  `matrixLinear_rot`: una matriz ortogonal de determinante 1 es multiplicar por un complejo unitario.
- `Certificate/Spec.lean`: `isDetOne`; constantes nuevas `tLit`, `hLit`, `rayA`, `rayB`. `Shape.lean`: `vK`, `areaK`.
- `Certificate/RealSound.lean`, `GeometricSound.lean`, `Main.lean`: hipótesis nueva `hrot` (todas las colocaciones
  del certificado son giros), comprobada por el núcleo en `Generated/Orientations.lean` (`rotOK_list`).
- `scripts/upper/exact.py`, `export.py`: constantes nuevas; el exportador genera `rotOK_list` y `rotOK`.

## Cómo se comprueba
```
cd lean_rigido
lake build MoserWorm.UpperBound.Main      # compila la prueba y comprueba el certificado con decide +kernel
```
El certificado exportado está en `MoserWorm/UpperBound/Certificate/Generated/` (166 trozos de 8 hojas, 1.323 hojas),
sacado de `certificates/upper_rigido/` (= `cota_alta/bucle1/certificado_v07`).

## Comprobación hecha en la nube (15 dic 2026), máquina de 2 núcleos y 8 GB
- Lean 4.33.1 bajado de GitHub; Mathlib v4.33.1 compilada desde las fuentes (2.594 módulos), porque su caché está
  en dominios bloqueados.
- Toda la cadena de solidez en versión rígida compila sin errores (`GeometricSound`, 2.642 módulos).
- Certificado: con trozos de 8 hojas (lo de Keller) un trozo pide 5,5–6 GB; aquí se exportó con `SHARD_SIZE = 2`
  (662 trozos, unos 2,9 GB y 20 s cada uno) y se comprobó con `scripts/upper/verifica_rigido.py CERT 2`
  (filas de uno en uno, trozos de dos en dos, los que fallen se repiten de uno en uno). En una máquina con más memoria
  vale el `SHARD_SIZE = 8` original y `verify.py`.
- Registros de cada módulo en `.lake/logs/upper_rigido/`.

## Actualización del 16 dic 2026: cuadrilátero de área 0,257000237 (récord)
- Constantes de `Spec.lean`, `Shape.lean` y `scripts/upper/exact.py` cambiadas al cuadrilátero de la vuelta 4 del bucle 3.
- Certificado: `certificates/upper_rigido/` (= `cota_alta/bucle3/certificado_v04_podado`): 3.649 hojas, 242 colocaciones,
  todas giros; podado con `poda_certificado.py` (se quitan las colocaciones de la malla que el árbol no usa).
- Comprobación con `scripts/upper/verifica_rigido.py certificates/upper_rigido 2`: 14 módulos previos, 1.825 trozos de
  2 hojas, Tree, Assembly y Main: todos bien, ninguno repetido. Registro: `lean_verifica_v04.log`.
- `#print axioms MoserWorm.upper_bound`: propext, Classical.choice, Quot.sound.

## Actualización del 17 dic 2026: cuadrilátero de área 0,256700469 (vuelta 11 del bucle 3)
- `Spec.lean` (tLit, hLit, rayA, rayB), `Shape.lean` (vK, areaK) y `scripts/upper/exact.py` (T, H, RAYS) cambiados a
  t = (−28076/1851, −1, 856/1997, 337/635), h = (0, 0, 98801/200000, 493577/1000000);
  área exacta 317782408562042256759696368212683994370699/1237950246312769767926301266911000000000000.
- `certificates/upper_rigido`: certificado podado de la vuelta 11 (13.982 hojas, 369 colocaciones, kR 54, kL 54),
  comprobado en exacto con `verifica_certificado_alta.py`. Las huellas SHA256 de `manifest.json` están rehechas
  (la poda no las actualizaba).
- ESTADO: en la máquina de 2 núcleos se ha compilado la parte que depende del cuadrilátero
  (`MoserWorm.UpperBound.Certificate.GeometricSound`, 2.642 módulos), la exportación (7.010 módulos, 6.991 trozos de
  2 hojas) y el trozo 0 (15 s, menos de 2 GB). FALTA la comprobación completa: `bash lanza_lean_torre.sh 6`.
  Hasta que termine con «TERMINADO BIEN», 0,256700469 NO está demostrado en Lean.

## Actualización del 18 dic 2026: cuadrilátero de área 0,256700469
- Constantes de `Spec.lean`, `Shape.lean` y `scripts/upper/exact.py` cambiadas al cuadrilátero de la vuelta 11 del bucle 3.
- Certificado: `certificates/upper_rigido/` (= `cota_alta/bucle3/certificado_v11_podado`): 13.982 hojas, 369 colocaciones,
  todas sin reflexión. Repetición exacta en Python: VÁLIDO. Comprobación con el núcleo de Lean: EN CURSO (véase
  `registros/LEAN_STATUS.md`); hasta que termine, la frase «comprobado por el núcleo de Lean» vale solo para la versión 1.

## Actualización del 19 dic 2026: comprobación en Lean del 0,256700469 TERMINADA
- Los 6.991 trozos (13.982 hojas) pasaron el núcleo de Lean; ninguno falló ni hubo que repetirlo. Los tres módulos
  finales fallaron la primera vez en `Generated/Tree.lean` (`frontierEq`: «rfl failed … not definitionally equal»).
- Causa: el exportador heredado corta el árbol del certificado a profundidad fija 32 (`kCutFrontier 32`,
  `kCutTop … 32`, `checkCert_of_kernel … 32`). El árbol de este certificado tiene profundidad 46 (1.686 de sus hojas
  están a más de 32): por debajo del corte la frontera de Lean son subárboles enteros y no las hojas que listan los
  trozos. El árbol del cuadrilátero anterior (3.649 hojas) tiene profundidad 22 y por eso no se vio. Ningún trozo
  quedó afectado.
- Arreglo, solo en `scripts/upper/export.py` (no cambia ningún fichero `.lean` escrito a mano): el corte es la
  profundidad del árbol, D = máx(32, profundidad). Si D > 32, `Tree.lean` define `kIsLeaf` y comprueba con el núcleo
  `frontierLeaves` (toda la frontera son hojas), y `Assembly.lean` lleva el lema `checkTree_leaf_fuel` (en una hoja,
  `checkTree` no depende del combustible mientras sea positivo) para pasar de las obligaciones de los trozos
  (combustible 968) a las que pide `checkCert_of_kernel … D` (combustible 1000 − D = 954). Con D = 32 el exportador
  escribe los mismos ficheros Lean que antes (comprobado con el certificado de la versión 1: los 1.840 módulos
  generados salen idénticos byte a byte).
- `scripts/upper/arregla_finales.py`: aplica ese mismo cambio a un `Tree.lean` y un `Assembly.lean` ya exportados con
  el exportador antiguo, sin tocar ni recompilar los trozos (da ficheros idénticos byte a byte a los del exportador
  nuevo). Es lo que se usó en la máquina donde corría la comprobación.
- `Prueba/Enunciado.lean`: faltaba abrir `UpperBound.Certificate` para imprimir `tLit` y `hLit`.
- Resultado (19 dic 2026, 20:56): `Tree` (734 s), `Assembly` y `Main` compilan; `#print axioms MoserWorm.upper_bound`:
  propext, Classical.choice, Quot.sound. Registro completo: `registros/lean_0256700.log`; enunciado impreso:
  `registros/lean_enunciado_0256700.txt`; explicación en inglés: `registros/LEAN_STATUS.md`.
