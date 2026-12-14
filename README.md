# evaluacion-pareada-llm

Arnés de evaluación A/B para modelos de lenguaje a partir de juicios pareados:
corrige el sesgo de posición, calcula intervalos de confianza por bootstrap,
mide el acuerdo entre jueces con kappa de Cohen y estima cuántos juicios hacen
falta para detectar una diferencia real.

Sin dependencias externas: solo biblioteca estándar de Python 3.11 o superior.
Sin llamadas a modelos: el arnés consume juicios ya emitidos.

## Arquitectura

```mermaid
flowchart LR
    CSV["CSV de juicios<br/>item, modelo_a, modelo_b, orden, juez, ganador"]
    CARGA["juicios.cargar<br/>validación fila por fila"]
    RES["metricas.resumen"]
    SESGO["sesgo de posición<br/>puntaje del primero - 0.5"]
    TASA["tasa de victoria<br/>cruda y corregida"]
    BOOT["bootstrap percentil<br/>2000 réplicas"]
    KAPPA["kappa de Cohen<br/>acuerdo entre jueces"]
    POT["potencia<br/>tamaño de muestra y MDE"]
    CLI["cli.principal"]
    TABLA["tabla en consola"]
    JSON[("results.json")]
    MD[("results.md")]

    CSV --> CARGA --> RES
    RES --> SESGO
    RES --> TASA
    SESGO --> TASA
    RES --> BOOT
    RES --> KAPPA
    RES --> POT
    TASA --> CLI
    BOOT --> CLI
    KAPPA --> CLI
    POT --> CLI
    CLI --> TABLA
    CLI --> JSON
    CLI --> MD
```

## Instalación y uso

```bash
make install   # crea .venv e instala pytest
make test      # corre la suite
make demo      # ejecuta el arnés sobre el dataset de demostración
```

Equivalente sin `make`:

```bash
python3 -m venv .venv && .venv/bin/pip install pytest
PYTHONPATH=src .venv/bin/python -m evalpareada --archivo data/juicios_demo.csv --salida resultados
```

Opciones del CLI:

| Opción | Por defecto | Descripción |
| --- | --- | --- |
| `--archivo` | `data/juicios_demo.csv` | CSV de juicios |
| `--salida` | `resultados` | Directorio donde escribir `results.json` y `results.md` |
| `--modelo-a` / `--modelo-b` | los dos primeros del archivo | Par a comparar |
| `--iteraciones` | `2000` | Réplicas de bootstrap |
| `--semilla` | `20260101` | Semilla del bootstrap (resultado reproducible) |

## Formato de entrada

| Columna | Valores |
| --- | --- |
| `item` | Identificador del ítem comparado |
| `modelo_a` | Primer modelo del par |
| `modelo_b` | Segundo modelo del par |
| `orden` | `a_primero` o `b_primero` |
| `juez` | Identificador del juez |
| `ganador` | `a`, `b` o `empate`, siempre relativo a `modelo_a` / `modelo_b` |

`ganador` no depende del orden en pantalla: si el juez vio `b` arriba y eligió
`b`, la fila dice `b` con `orden=b_primero`. Esto evita que el sesgo de posición
se cuele en la codificación.

## Métricas

- **Sesgo de posición**: promedio del puntaje del modelo listado primero menos
  0.5. Positivo significa que los jueces favorecen al de arriba.
- **Corrección**: `tasa_corregida = tasa_cruda - sesgo * desbalance`, donde
  `desbalance` es la fracción de apariciones del modelo en primera posición menos
  la fracción en segunda. Un diseño perfectamente balanceado deja la tasa intacta;
  un diseño cargado hacia una posición descuenta la ventaja medida.
- **Bootstrap**: remuestreo de juicios con reemplazo y recálculo del sesgo en cada
  réplica; devuelve IC percentil al 95% para cada modelo y para la diferencia.
- **Kappa de Cohen**: sobre pares de jueces que evaluaron el mismo ítem, con la
  etiqueta normalizada al nombre del modelo. Se interpreta con la escala de
  Landis y Koch.
- **Potencia**: aproximación normal para proporciones apareadas (Lachin),
  `n = (z_alfa + z_beta)^2 * psi / delta^2`, con `psi` estimado como la proporción
  de pares sin empate.

## Resultados reales (`make demo`)

Dataset de demostración balanceado: 240 juicios, 3 jueces, ambos órdenes.

```
Modelo A: modelo-alfa    Modelo B: modelo-beta
---------------------------------------------------------
juicios                                               240
jueces                                                  3
empates                                       37 (15.42%)
sesgo de posición                                 -0.0021
victorias modelo-alfa (cruda)                      62.29%
victorias modelo-alfa (corregida)                  62.28%
victorias modelo-beta (corregida)                  37.72%
IC 95% modelo-alfa                           [0.5666, 0.6787]
IC 95% modelo-beta                           [0.3212, 0.4330]
diferencia A - B                                  +0.2444
IC 95% de la diferencia                      [0.1331, 0.3575]
kappa entre jueces                           0.0525 (leve)
pares de jueces evaluados                             120
pares discordantes (psi)                           0.8458
tamaño de muestra para 5 pts                         2656
efecto mínimo detectable (n actual)                0.1663
```

Como el diseño es balanceado, `desbalance` es cero y la corrección no mueve la
tasa: 62.29% cruda frente a 62.28% corregida. El sesgo medido es -0.0021, es decir
prácticamente nulo.

La corrección sí actúa cuando el diseño está cargado. Con
`data/juicios_demo_desequilibrado.csv` (8 de cada 10 pares muestran alfa arriba):

```
sesgo de posición                                 +0.1438
victorias modelo-alfa (cruda)                      68.96%
victorias modelo-alfa (corregida)                  59.85%
IC 95% de la diferencia                      [0.1031, 0.2933]
kappa entre jueces                           0.1687 (leve)
```

9.11 puntos porcentuales de la ventaja aparente eran posición, no calidad.

## Decisiones

1. **Corrección lineal del sesgo en vez de un modelo logit o IRT.** Restar
   `sesgo * desbalance` es una línea de código, no requiere optimización y se
   explica en una frase. Supone que el sesgo es aditivo y constante entre ítems;
   un modelo de respuesta aleatoria (Bradley-Terry con efecto de posición) sería
   más fiel con diseños muy irregulares, a cambio de dependencias y ajuste
   iterativo.
2. **Bootstrap percentil por rango más cercano, sin interpolación.** Con 2000
   réplicas la diferencia frente a una interpolación lineal es despreciable,
   y el índice se lee de un vistazo. Alternativa descartada: BCa, que corrige
   sesgo y curtosis del estimador pero triplica el código y necesita un segundo
   nivel de remuestreo.
3. **`psi` se estima de los datos, no se fija.** El cálculo de potencia usa la
   proporción real de pares sin empate. El valor por defecto de 0.30 solo se usa
   cuando el dataset está vacío de pares informativos. Efecto secundario: con
   `psi` observado alto (0.85), la muestra necesaria para 5 puntos crece a 2656
   pares, un número incómodo pero honesto.
4. **Dataset sintético con semilla fija en lugar de juicios reales.** Permite
   correr la demo sin claves de API ni coste, y el archivo se reproduce byte a
   byte. El costo es que los números de la tabla describen un generador, no la
   calidad de ningún modelo de lenguaje: no sirven como ranking.

## Pruebas

```
$ .venv/bin/python -m pytest -q
........................                                                 [100%]
24 passed in 0.07s
```

Cubren: sesgo nulo y sesgo máximo, corrección con desbalance y sin desbalance,
empates como medio punto, reproducibilidad del bootstrap, kappa con valor
calculado a mano, normalización de etiquetas por nombre de modelo, validación del
CSV con número de línea, fórmula de tamaño de muestra y coherencia entre tamaño
de muestra y MDE.

## Limitaciones

- Un solo par de modelos por ejecución; para varios pares, correr el comando por
  par y comparar los `results.json`.
- El bootstrap asume que los juicios son intercambiables; con ítems agrupados por
  tema conviene remuestrear por ítem, no por fila.
- Kappa requiere al menos dos jueces sobre el mismo ítem; con un solo juez
  devuelve `null`.

## Licencia

MIT. Ver `LICENSE`.
