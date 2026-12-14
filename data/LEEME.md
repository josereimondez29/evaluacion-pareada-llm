# Dataset de demostración

`juicios_demo.csv` es **sintético**. No proviene de ninguna evaluación real de
modelos ni de anotación humana.

- 40 ítems (`item-01` … `item-40`), 3 jueces simulados y 2 observaciones por par.
- 240 filas totales; cada fila es un juicio con `ganador` relativo a
  `modelo_a` / `modelo_b`, independiente del orden de presentación.
- Generado con `scripts/generar_datos_demo.py` (semilla 20261213), sin llamadas
  a modelos externos. Volver a ejecutarlo reproduce el archivo byte a byte.

`juicios_demo_desequilibrado.csv` es el mismo generador con semilla 20261214 y
80% de los pares mostrando `modelo-alfa` primero. Sirve para ver el efecto de la
corrección de sesgo de posición sobre un diseño cargado.

## Columnas

| Columna | Descripción |
| --- | --- |
| `item` | Identificador del ítem comparado |
| `modelo_a` | Primer modelo del par |
| `modelo_b` | Segundo modelo del par |
| `orden` | `a_primero` o `b_primero`: quién se mostró arriba |
| `juez` | Identificador del juez que emitió el voto |
| `ganador` | `a`, `b` o `empate` |
