"""Genera el dataset sintético de demostración (juicios pareados).

No usa ningún modelo ni servicio externo: los votos salen de un generador
pseudoaleatorio con semilla fija, así que el CSV es reproducible byte a byte.
"""

from __future__ import annotations

import csv
import random
from pathlib import Path

SEMILLA = 20261213
ITEMS = 40
JUECES = 3
MODELO_A = "modelo-alfa"
MODELO_B = "modelo-beta"
VENTAJA_A = 0.42      # ventaja latente de alfa, en escala logit
SESGO_POSICION = 0.35  # ventaja latente de aparecer primero
PROB_EMPATE = 0.16


def _sigmoide(x: float) -> float:
    import math

    return 1.0 / (1.0 + math.exp(-x))


def generar(ruta: Path, semilla: int = SEMILLA, p_a_primero: float = 0.5) -> int:
    rng = random.Random(semilla)
    calidad = {f"item-{i:02d}": rng.gauss(VENTAJA_A, 1.0) for i in range(1, ITEMS + 1)}
    efecto_juez = {f"juez-{k}": rng.gauss(0.0, 0.25) for k in range(1, JUECES + 1)}
    filas = []
    for item, ventaja in calidad.items():
        for juez, sesgo_juez in efecto_juez.items():
            for _ in range(2):
                orden = "a_primero" if rng.random() < p_a_primero else "b_primero"
                signo = 1.0 if orden == "a_primero" else -1.0
                logit = ventaja + sesgo_juez + SESGO_POSICION * signo + rng.gauss(0.0, 0.6)
                if rng.random() < PROB_EMPATE:
                    ganador = "empate"
                else:
                    ganador = "a" if rng.random() < _sigmoide(logit) else "b"
                filas.append(
                    {
                        "item": item,
                        "modelo_a": MODELO_A,
                        "modelo_b": MODELO_B,
                        "orden": orden,
                        "juez": juez,
                        "ganador": ganador,
                    }
                )
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", newline="", encoding="utf-8") as fh:
        escritor = csv.DictWriter(fh, fieldnames=list(filas[0]), lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(filas)
    return len(filas)


if __name__ == "__main__":
    datos = Path(__file__).resolve().parents[1] / "data"
    balanceado = datos / "juicios_demo.csv"
    sesgado = datos / "juicios_demo_desequilibrado.csv"
    print(f"{balanceado}: {generar(balanceado)} juicios sintéticos")
    # misma señal, pero 8 de cada 10 pares muestran alfa arriba: sirve para
    # verificar que la corrección de sesgo de posición cambia el resultado.
    print(f"{sesgado}: {generar(sesgado, semilla=20261214, p_a_primero=0.8)} juicios sintéticos")
