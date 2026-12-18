# Cota alta del 13a (gusano de Moser sin reflexiones): laboratorio del 15 dic 2026

Autor: Roberto Blanco Gómez, con su motor matemático SyntheticMind (creado por él). Claude: solo asistente.

Objetivo: bajar la cota superior del 13a (en la tabla, π/12 ≈ 0,2618, sector de Wetzel, Panraksa–Wichiramala 2021).
Base: el cuadrilátero de Keller (arXiv:2609.21968), área 0,24633…, cubierta universal ADMITIENDO reflexiones.

## Paso 0: atajo de simetrizar
conv(K ∪ h(K)) con h una isometría que invierte la orientación es cubierta sin reflexiones (si un arco cabe reflejado
en K, cabe girado en h(K)). Mínimo numérico sobre h (3.000 arranques): 0,3090. Peor que π/12: descartado.

## Paso 1: la búsqueda de Keller sin colocaciones reflejadas (lab_alta1_sin_espejo.py)
Dónde usa Keller las reflexiones: (1) la forma normal (`verticalReflection` en NormalForm.lean), que se puede evitar
recorriendo el arco al revés (misma traza, misma longitud); (2) las colocaciones con `mirror` = 1 (732 de 1.463).
- Control con todas las colocaciones: CIERRA, 24.898 nodos, 12.663 hojas (las mismas que su certificado publicado).
- Solo `mirror` = 0 (731 colocaciones): 124 nodos sin resolver en el primer minuto y 2.381 a los 16.018 nodos. Parado.

## Paso 2: los arcos que quedan sin resolver (lab_alta2_candidatos.py, lab_alta2b_contraejemplo.py)
Cada nodo sin resolver trae un arco candidato del programa cónico. Recorriendo los vértices de su envolvente en el
orden óptimo, la longitud coincide con la cota cónica: son arcos de verdad.
CONTRAEJEMPLO (contraejemplo_keller.json): arco poligonal de 41 vértices y longitud 0,983403 < 1.
- Con giro y traslación: holgura máxima −0,001056 (barrido de 200.000 ángulos; cota superior en todo el círculo,
  por Lipschitz, −0,001050). No cabe.
- Reflejado: holgura +0,008564. Cabe.
Conclusión: el cuadrilátero de Keller NO es cubierta universal sin reflexiones (comprobación numérica con margen
acotado; falta la versión exacta). Eso explica que la tabla del 13a siga con π/12.

## Paso 3–4: agrandar K (lab_alta3_agranda.py, lab_alta4_candidatos_eps.py)
Alejando los dos lados lejanos de K una distancia E (normales y coeficientes de escape de Keller sin cambiar):
| E | área | búsqueda sin reflexiones | candidatos que no caben con ningún giro |
|---|---|---|---|
| 1/500 | 0,24840 | 31 sin resolver en 2.225 nodos | — |
| 1/250 | 0,25047 | 31 sin resolver en 2.179 nodos | 7 de 25 (peor: holgura −0,00009) |
| 1/125 | 0,25464 | — | 5 de 25 (peor: cota de longitud 0,99976, holgura −0,00079) |
Los candidatos se adaptan al K agrandado (su longitud sube hacia 1) y la holgura con el mejor giro sigue siendo del
orden de ±0,0007: agrandar los lados lejanos no arregla la orientación. Hace falta otra forma (cambiar las normales,
o un pentágono), es decir, una búsqueda de forma nueva: investigación de coste desconocido. Decisión con Roberto.

## Paso 5 (15 dic): contraejemplo EXACTO con la corona de Keller (contraejemplo_corona.py, contraejemplo_corona.json)
La corona C de Keller (su arco de prueba de la cota baja), c1 = (−7/16, 0), c4 = (−49/128, y), c2 = (49/128, −y),
c3 = (7/16, 0), y = √8745/1024, recorrida c1 → c4 → c2 → c3: longitud EXACTA 109/1024 + 806/1024 + 109/1024 = 1.
- Con ningún giro + traslación cabe en K: en todo giro una de las dos desigualdades del criterio de traslación de Keller
  (Shape.lean, Kquad_translation_criterion) falla, con exceso mínimo 0,00586 (flotante, 20.000 giros).
- Demostración exacta en ℚ(√8745): círculo de giros partido en 360 arcos de extremos racionales unit(t); en cada uno,
  una cota inferior LINEAL en el giro w (rayo fijo y un vértice fijo por normal) supera h_r en los dos extremos; como
  w = λu + μv con λ, μ ≥ 0 y λ + μ ≥ 1, la supera en todo el arco. Menos de 1 s.
- El espejo Cm sí cabe (exceso mínimo −0,00198): por eso el certificado de Keller, que admite reflexiones, cierra.
CONSECUENCIA: el cuadrilátero de Keller no es cubierta del 13a. La página del 13a de Tao (copia del 14 dic 2026) lo
pone como cota alta (0,2463322372*) con la nota de que, admitiendo reflexiones, también vale con giros y traslaciones:
ese argumento solo vale para cotas bajas. La cota alta del 13a probada sigue siendo π/12 (PW2021).
(Bibliografía: Panraksa–Wichiramala, arXiv:2611.16204, recorte por una cuerda del sector de Wetzel, área 0,2603092;
 Deng, arXiv:2609.04591, triángulo 0,2578836 con reflexiones. Falta ver si el recorte de PW vale sin reflexiones.)

## Paso 6 (15 dic): bucle dirigido de forma (bucle_alta.py, forma_alta.py, adversario_alta.py, busqueda_alta.py)
Cuadrilátero del tipo de Keller con normales libres (n1 = (0,−1), h0 = h1 = 0); fase barata forma ↔ adversario;
búsqueda exacta de Keller solo sin espejo con el cuadrilátero racional (margen de escala MU = 0,004); candidatos de los
nodos sin resolver ESCALADOS A LONGITUD 1 → banco si no caben con ningún giro, giro nuevo al menú si caben.
Resultados por vuelta en bucle1/ (bucle.log, paradas.log, vuelta_XX.json, estado.json).

### Resultado del bucle (bucle1/): CIERRA en la vuelta 7
| vuelta | MU | área K racional | búsqueda | candidatos que no caben con giro (peor margen) |
|---|---|---|---|---|
| 1 | 0,004 | 0,252522 | 1.006 nodos, 40 sin resolver (tope) | 2 (−0,0029) |
| 2 | 0,004 | 0,253325 | 3.565 nodos, 120 sin resolver (tope) | 51 (−0,0068) |
| 3 | 0,004 | 0,254647 | 6.175 nodos, 120 sin resolver (tope) | 43 (−0,00075) |
| 4 | 0,004 | 0,254117 | 3.142 nodos, 120 sin resolver (tope) | 42 (−0,0027) |
| 5 | 0,004 | 0,254450 | 3.557 nodos, 120 sin resolver (tope) | 74 (−0,0012) |
| 6 | 0,008 | 0,257881 | ÁRBOL ENTERO: 4.843 nodos, 63 sin resolver | 0: todos caben con un giro (−41,21° de K) que el menú no tenía exacto |
| 7 | 0,008 | 0,257869 | **CIERRA: 2.518 nodos, 1.323 hojas, 0 sin resolver** | — |
(Cambios a mano anotados en bucle1/paradas.log: MU 0,004 → 0,008 tras la vuelta 5; regla del menú tras la vuelta 6:
un candidato que cabe con giro da una colocación rot EXACTA en ese giro, porque la malla vrot de 0,5° reparte las
direcciones entre etiquetas vecinas y pierde demasiado. Prueba aparte, prueba_v6.py: el K de la vuelta 6 con esa rot
también CIERRA, 5.069 nodos, 2.688 hojas, área 0,257880714.)

CUADRILÁTERO (vuelta 7, certificado en bucle1/certificado_v07):
  t = (−168093/17696, −1, 5825/13439, 10171/17323)  [normales n_i = ((1−t²)/(1+t²), 2t/(1+t²))]
  h = (0, 0, 29337/62500, 511437/1000000)
  vértices ≈ (0, 0), (0,686561, 0), (0,151849, 0,500941), (−0,141508, 0,664640)
  área = 2835181308845227607734599382372143733461844519463/10994637981119572124087184271329778656000000000000
       ≈ 0,257869455
Frente a la tabla del 13a: π/12 ≈ 0,261799 (PW2021, la única cota alta válida sin reflexiones; el 0,24633* de Keller no
vale, paso 5) → 0,257869: −0,00393 (−1,5 %). También por debajo del sector recortado de PW 2026 (0,260309).

## Paso 7 (15 dic): comprobaciones
- verifica_certificado_alta.py (reglas de checkTree/checkLeaf de Keller, Checker.lean, en exacto, desde los ficheros):
  CERTIFICADO VÁLIDO, 1.323 hojas; 835 colocaciones, todas giros puros (matriz ortogonal de determinante 1); tipo de
  Keller (rayos ≥ 0, 4 lados); cuerda máxima² = 1,127 > 1. (El de la vuelta 6: 2.688 hojas, también válido.)
- adversario_final.py (independiente de la maquinaria de Keller): banco entero (588 arcos) margen mínimo +0,0037;
  arcos de Keller S, T, U, C, Cm todos dentro (corona C +0,0159); adversario fuerte (4 semillas × 2–12 tramos ×
  256 × 250 generaciones) peor margen +0,0027. Ningún arco queda fuera.
- Por qué vale sin reflexiones: (1) forma normal: Keller refleja (verticalReflection) cuando el vértice de suelo de
  rango menor queda a la derecha; sin reflejar, se recorre el camino al revés (mismos puntos, misma longitud, rangos
  invertidos) y el par de suelo cambia de papel; (2) todas las colocaciones son giros, así que la contradicción final
  (Kquad_escape) solo usa movimientos rígidos; (3) el criterio de traslación vale para cualquier cuadrilátero de su tipo.
PENDIENTE: compilar en Lean la versión rígida (cambiar NormalForm por la inversión del camino, exigir mirror = false,
constantes nuevas en Spec.lean y Shape.lean). Necesita Lean (torre tras Lebesgue, o los dominios permitidos).

## Paso 8 (15 dic): intento de apretar (bucle2/, modo «apretar», MU 0,006 → bajaría 0,001 en cada cierre)
| vuelta | área K | búsqueda | resultado |
|---|---|---|---|
| 8 | 0,256847 | árbol entero, 3.995 nodos, 80 sin resolver | todos caben con giro: 4 rot nuevas |
| 9 | 0,256847 | 3.996 nodos, 120 sin resolver | todos caben: 4 rot |
| 10 | 0,256847 | 4.710 nodos, 120 sin resolver | 65 arcos nuevos NO caben (peor −0,00024) |
| 11 | 0,257000 | 7.753 nodos, 120 sin resolver | todos caben (ventanas de décimas de grado) |
| 12 | 0,257000 | 14.770 nodos, 120 sin resolver (malla vrot 0,1° en todo el círculo) | todos caben, margen ≤ 0,00175 |
| 13 | 0,257000 | 16.957 nodos, 120 sin resolver | 27 no caben (peor −0,00013); los demás, margen ≤ 0,00024 |
| 14 | 0,257013 | 11.601 nodos, 120 sin resolver | la forma salta a otro cuadrilátero de área casi igual (h2 y h3 intercambiados): 37 no caben (peor −0,0015) |
PARADA (bucle2/paradas.log): con MU 0,006 los arcos más duros quedan a ±0,0015 de caber; la forma oscila entre dos
óptimos de área casi igual y el menú pide giros exactos en ventanas de milésimas de grado. Ganancia posible ≤ 0,0009
(0,3 %) frente al 0,257869 certificado, a más de 1 h por vuelta: se detiene. Se queda el certificado de la vuelta 7.
Para apretar de verdad haría falta otra cosa: margen robusto por arco dentro del optimizador (cada arco del banco con
holgura δ) y región de confianza también en h para que no salte de óptimo, o pasar a pentágonos (criterio de
traslación de Keller generalizado a cinco lados).
Herramienta: la cadena de Lean 4 se puede bajar de GitHub (las descargas de releases funcionan desde la nube);
Mathlib habría que compilarla desde las fuentes (la caché está en dominios bloqueados). Plan en PLAN_LEAN_RIGIDO.md.

## Paso 9 (15 dic): COTA ALTA RÍGIDA COMPROBADA EN LEAN (lean_rigido/)
- Lean 4.33.1 bajado de GitHub y Mathlib v4.33.1 compilada desde las fuentes en la nube (2.594 módulos).
- Versión rígida del proyecto de Keller (13 ficheros cambiados, ver cambios_frente_a_keller.diff y LEEME_RIGIDO.md):
  definiciones nuevas IsRigidMotion / CoversRigid / IsConvexRigidUniversalCover / optimalRigidArea; compacidad con
  parámetros (u, t) en esfera × K; forma normal sin reflexión (se intercambian los vértices de suelo y se recorre el
  camino al revés: ShortestVertexPath.reverse, FloorPolygon.revIdx); escape solo con giros (isDetOne, determinante 1);
  constantes del cuadrilátero de la vuelta 7.
- Certificado de la vuelta 7 exportado con trozos de 2 hojas (662 trozos + 27 de filas): TODOS pasan decide +kernel;
  Tree, Assembly y Main compilan. Auditoría de Keller: solo propext, Classical.choice, Quot.sound.
- Enunciado comprobado:
  upper_bound : IsConvexRigidUniversalCover Kquad ∧ volume Kquad = ENNReal.ofReal areaK
  optimalArea_upper_bound : optimalRigidArea ≤ ENNReal.ofReal areaK
  areaK = 2835181308845227607734599382372143733461844519463/10994637981119572124087184271329778656000000000000
        ≈ 0,257869455
  IsRigidMotion g := ∃ u t, ‖u‖ = 1 ∧ ∀ z, g z = u * z + t   (giro + traslación, sin reflexiones)

## Paso 10 (15 dic, noche): PARADA por bibliografía antes de redactar el artículo
Página del 13a de Tao (copia de las 17:06 UTC del 15 dic), actualizada el 14 dic:
- Gu2026 (14 dic): cuadrilátero de lados distintos, solo giros + traslaciones, área 0,257574723012771… (< 0,257575),
  comprobado en aritmética exacta con Python (dos formas), SIN Lean.
  github.com/FireflySentinel/optimization-constants-llm-experiment, commit a7dcaf1, carpeta moser-worm-cover.
  K = {x ≥ α|y|, x − βy ≤ X c−, x + βy ≤ X c+} (cuña simétrica + dos lados lejanos de distinta altura).
- Tanaka (10 dic, Lean 4, github.com/truth-mines/moser-worm-direct-cover, commit 8c9f6fe): (1) prueba en Lean que el
  cuadrilátero de Keller NO es cubierta con giros y traslaciones (kellerQuad_not_mem_directCovers); (2) cometa
  simétrica con certificado de 3.367 hojas, cota 6586486847528767067/25548294529600000000 ≈ 0,2578053, en Lean.
- La página ya quitó el 0,24633* de Keller del 13a (comentario del 14 dic).
CONSECUENCIA: nuestra cota 0,257869455 (Lean) queda por encima de Tanaka (0,2578053, Lean) y de Gu (0,2575747); el
contraejemplo de la corona confirma algo ya demostrado en Lean por Tanaka. No es récord: no se redacta el artículo.
arXiv: descartado por Roberto (moderación rechazó BV 7.5 y MOS).

## Paso 11 (15–16 dic): bucle 3, ÁREA FIJA y máxima holgura (bucle3_alta.py, bucle3/) — RÉCORD
Idea: fijar el área por debajo de Gu (0,257574723) y buscar el cuadrilátero que da más holgura al peor arco del banco
(forma_alta.forma_area_fija), partiendo de la forma de Gu (lab_alta5_gu: Gu contiene los 848 arcos, margen +0,0028).
| vuelta | área exacta | búsqueda | resultado |
|---|---|---|---|
| 1 | 0,257400552 | 120 sin resolver (todos caben) | 8 rot al menú |
| 2 | 0,257400648 | 5.637 nodos, 2.926 hojas | CIERRA, verificado; adversario final: ningún arco fuera (+0,0021) |
| 3 | 0,257300393 | 3.085 hojas | CIERRA, verificado |
| 4 | 0,257000237 | 7.053 nodos, 3.649 hojas | CIERRA, verificado (certificado_v04; podado a las colocaciones usadas) |
| 5–6 | 0,2567 | v5: 120 sin resolver; v6: árbol entero, 14.164 nodos, 6 sin resolver (todos caben) | sigue |
K (vuelta 4): T y H en bucle3/vuelta_04.json; área = 45521993650134585009493133019791463302431/177128216378403622048419159600000000000000.
poda_certificado.py: quita las vrot que el árbol no usa (4.954 → ~230 colocaciones) y renumera; se re-verifica.
Bibliografía de diciembre: Khandhawit arXiv:2612.00211 (mínimo exacto de S+T+corona = 0,2253034: contraste para la cota
baja; trata las dos quiralidades); Ognissanti arXiv:2612.07404 (H(t), arcos duros con cuerda 0,6–0,7).
Pendiente: Lean del mejor cierre; búsqueda global de la forma; laboratorio de pentágonos.
lab_alta7 (primer intento, 0,2545): FALLIDO por error mío: optimizaba solo con 8 arcos 'duros' y la forma se iba lejos (dejaba fuera hasta el segmento). Corregido: comprueba con el banco entero. Además el núcleo mató un proceso por memoria al correr a la vez que Lean: no se corre nada pesado junto al Lean.

## Paso 12 (16 dic): 0,257000237 COMPROBADA EN LEAN; hallazgo sobre el banco
- Lean (lean_verifica_v04.log): 14 módulos previos, 1.825 trozos de 2 hojas, Tree, Assembly y Main: todos bien.
  upper_bound : IsConvexRigidUniversalCover Kquad ∧ volume Kquad = areaK; axiomas propext, Classical.choice, Quot.sound.
- Tabla de Tao revisada el 16 dic: propuesta abierta n.º 931 (D. Wright, 15 dic, 0,257547688*, retoque del de Gu).
  Nuestra cota sigue por debajo. arXiv/Zenodo de diciembre: nada mejor.
- HALLAZGO: adversario_final sobre el banco daba 9 arcos «fuera». No son arcos unidad: el camino más corto por los
  vértices de su casco mide 1,054–1,058 (forma_alta.camino_minimo_casco, programación dinámica por intervalos). Los
  candidatos de la búsqueda se escalaban con la cota de longitud del programa cónico, que es solo cota inferior.
  Banco normalizado a longitud verdadera 1 (banco_normalizado.json): ningún arco fuera, margen mínimo +0,00175.
  CONSECUENCIA: el banco estaba endurecido de más; con el banco limpio el bucle de área fija puede bajar más.
- lab_alta6 (pentágono): recortar la punta de la cuña da holgura +0,0054 frente a +0,0013 del cuadrilátero a igual
  área 0,2570 (con el banco sin limpiar). lab_alta7, primer intento, fallido por error mío (ver arriba); corregido.
- Textos preparados: Moser/publicar_13a_alta (ZENODO_13a_alta.md, PROPUESTA_TAO_13a_alta.md, paquete tar.gz).

## Paso 13 (16 dic): PUBLICADO en Zenodo, DOI 10.5281/zenodo.25270153. Rama local preparada para la tabla de Tao (13a-upper-0.2570002373), sin enviar.

## Paso 14 (16 dic): propuesta enviada a la tabla de Tao: https://github.com/teorth/optimizationproblems/pull/942 (13a, 0,2570002373*, [BG2026-13a]); sin conflictos con main. Zenodo: 10.5281/zenodo.25270153.

## Paso 15 (16 dic): CIERRE a 0,256700469 con el banco limpio (bucle 3, vuelta 11)
- K: t = (−28076/1851, −1, 856/1997, 337/635), h = (0, 0, 98801/200000, 493577/1000000);
  área exacta 317782408562042256759696368212683994370699/1237950246312769767926301266911000000000000 = 0,256700468786…
- Árbol: 27.672 nodos, 13.982 hojas, 0 sin resolver. Repetición exacta (verifica_certificado_alta.py): VÁLIDO.
  Podado 4.984 → 369 colocaciones (bucle3/certificado_v11_podado): VÁLIDO, todas sin reflexión, kR 54, kL 54.
- PENDIENTE: Lean. Con trozos de 2 hojas son unos 7.000 trozos; en la máquina de 2 núcleos y 8 GB no cabe junto al bucle
  y serían del orden de 19 h. Hacerlo en la torre cuando acabe Lebesgue. Hasta entonces NO es resultado publicado.
- PARADAS y adaptación: (a) vueltas 9 y 10: el árbol no cabe en 90 min → tope de búsqueda 4 h; ojo, el tope se lee al
  arrancar el proceso, hay que relanzar para que cambie. (b) vuelta 11: reinicio del entorno a los 39 min →
  busqueda_alta.busca guarda un punto cada 4 min (logs_vNN/punto.pkl, clave = sha256 de la cabecera) y bucle3 guarda
  la forma de la vuelta (en_curso.json); al relanzar se reanuda donde iba.
- 0,2564: la forma existe (holgura +0,001708; adversario: ningún arco fuera). Vuelta 12: 120 nodos sin resolver, todos
  con giro 5,630–5,634 rad y margen 0,0006–0,0009 → 4 rot + 17 vrot al menú, 0 arcos al banco. Vuelta 13 en curso.
  La holgura baja unas 0,0003 por cada 0,0003 de área: el límite de los cuadriláteros con este banco ronda 0,2546.

## Paso 16 (16 dic): respuesta en la propuesta 942 y rama conjunta
- Piden (CONTRIBUTING, «When a constant already has an open pull request»): una sola rama para la casilla 13a alta,
  sacada de main actual, con las filas de la 931 (Wright, [NW2026-13a], 15 dic) y la nuestra ([BG2026-13a], 16 dic);
  y la casilla del README redondeada HACIA ARRIBA: 0,2570002374 (0,2570002373 queda por debajo del valor exacto).
- Hecho, con el sí de Roberto: rama 13a-upper-0.2570002373 del fork reescrita sobre main ae29142 (commit de Wright con
  su autoría 3c6515d + el nuestro 3f29bf2). La 942 muestra 2 commits, 3 ficheros, +9 −1. check_pages.py: 0 errores.
- Falta: comentario de aviso en la 942 (lo pega Roberto en Edge; yo no puedo escribir en ese repositorio).
- REGLA para lo siguiente: en la casilla del README, cota superior redondeada hacia arriba e inferior hacia abajo.

## Paso 17 (16 dic): 0,2564 con cuadrilátero NO cierra; pentágono medido con el banco limpio
- Bucle 3, vueltas 12–17 a 0,2564: árbol completo de 55.408 nodos con 99 sin resolver, todos en giros 140–143°.
  Diagnóstico: los candidatos del programa lineal en esos nodos son conjuntos de puntos de longitud verdadera 1,02–1,21
  que caben en K por 0,0001. La cota de longitud es floja ahí; hacen falta más direcciones (rot), no colocaciones.
- Mejoras de algoritmo que quedan en el código: puntos de guardado y reanudación (busqueda_alta.busca), hojas
  comprimidas en memoria, vueltas de REPARACIÓN (el árbol se conserva y solo se reintentan los nodos sin resolver con
  vrot nuevas), y colocación en el giro exacto del candidato sin escalar (Bucle3.clasifica).
- OJO, dos medidas de holgura distintas: la del bucle (mín de h2−A, h3−B) y la de los laboratorios de pentágonos
  (encogimiento uniforme, lab_alta6.margen_banco_todos). No se comparan entre sí. En la de encogimiento:
  cuadrilátero 0,2570 (v4) +0,00072; 0,2567 (v11) +0,00082; 0,2564 (v16) +0,00070.
- lab_alta7 corregido (banco limpio de 982 arcos, adversario propio, holgura estable en una vuelta):
  pentágono 0,2564: +0,001904, normales [−170,34; −90; 49,70; 63,28; −140,31]°, h [0; 0; 0,47975; 0,51311; −0,05066]
  pentágono 0,2550: +0,001126, normales [−171,02; −90; 44,62; 58,86; −145,35]°, h [0; 0; 0,49839; 0,49812; −0,04738]
  pentágono 0,2540: +0,000649, normales [−170,30; −90; 43,80; 59,23; −147,19]°, h [0; 0; 0,49635; 0,49723; −0,04497]
  El quinto lado recorta la punta de la cuña (lados 0 y 1). Vale unas 0,0024 de área: holgura 0,0008 hacia 0,2543.
- lab_alta8 (las cuatro esquinas con reinicios): parado, es lento (14 min por reinicio) y partía peor que lab_alta7.
- PLAN PENTÁGONO (decidido con Roberto): (1) búsqueda exacta con m lados: el criterio de traslación pasa de 2 rayos a
  los tríos de normales positivamente dependientes (en este pentágono son 4: (2,0,1), (2,4,1), (3,0,1), (3,4,1));
  los nodos de colocación pasan de 2 hijos a tantos como tríos; (2) comprobador exacto en Python; (3) bucle de área
  fija; (4) Lean para cinco lados. Riesgo: con 4 hijos por colocación el árbol puede crecer más que con 2.
- Decidido también: 0,2567 queda como resultado del cuadrilátero; su Lean, en la torre cuando acabe Lebesgue.

## Paso 18 (16 dic): buscador de m lados hecho y probado; el PENTÁGONO NO es viable tal cual
- Código nuevo: penta/exact_m.py y penta/search_model_m.py (los de Keller generalizados: un rayo por cada trío de
  normales positivamente dependiente; un hijo por trío en los nodos de colocación), busqueda_m.py (tríos exactos,
  área con los lados en orden cíclico, menú con los lados nuevos a ras, escritura del certificado con nodos de
  cualquier número de hijos), prueba_m_control.py, lab_penta1.py, lab_penta2_knuth.py.
- CONTROLES: con el cuadrilátero publicado los tríos son exactamente los dos rayos de Keller y el área coincide;
  el buscador de m lados decide lo mismo que el de Keller en 40 de 40 nodos.
- lab_penta1, pentágono de lab_alta7 a 0,2564 (4 tríos: (0,1,2), (0,1,3), (1,2,4), (1,3,4); kR 87, kL 113):
  en 31 min, 7.543 nodos hechos y 9.691 en cola, solo 2 sin resolver, pero el árbol se abre en abanico.
  Nodos por nivel (cuadrilátero 0,2567 / cuadrilátero 0,2564 / pentágono 0,2564):
  nivel 4: 32 / 36 / 180;  nivel 6: 118 / 136 / 1.401;  nivel 7: 151 / 173 / 3.485;  nivel 8: 132 / 192 / >7.751.
  El cuadrilátero da árboles hondos y estrechos (46–58 niveles, pico de 2.000–3.300 nodos por nivel); el pentágono
  crece unas 2,4–3,4 veces por nivel desde el principio. Los cuatro hijos de cada colocación se comportan igual
  (ninguno es trivial): mitad hojas, un tercio vuelve a ser colocación.
- lab_penta2 (estimador de Knuth): no sirve para cifras absolutas (cola muy pesada: en el control da 8.757 ± 3.327
  frente a 27.672 reales con 1.500 descensos). Con 120 descensos el pentágono sale 11 veces el cuadrilátero.
- LECCIÓN: la holgura frente al banco dice que la forma existe, pero NO predice el tamaño del árbol. La previsión
  «el pentágono cierra hacia 0,2545» se apoyaba en esa holgura y no se sostiene.
- PARADA: no se sigue al Lean de cinco lados. Ideas que quedan apuntadas, sin probar: (a) casos disjuntos (en el hijo
  r, además de «trío r violado», «tríos anteriores cumplidos»: filas de escape al revés, tipo de fila nuevo en el
  comprobador); (b) menú propio del pentágono (el usado viene de los bucles del cuadrilátero).
