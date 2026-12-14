"""Carga y validación de juicios pareados."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

ORDENES = ("a_primero", "b_primero")
GANADORES = ("a", "b", "empate")
COLUMNAS = ("item", "modelo_a", "modelo_b", "orden", "juez", "ganador")


@dataclass(frozen=True)
class Juicio:
    """Un juicio pareado: un juez compara dos modelos sobre un ítem."""

    item: str
    modelo_a: str
    modelo_b: str
    orden: str
    juez: str
    ganador: str

    @property
    def primero(self) -> str:
        return self.modelo_a if self.orden == "a_primero" else self.modelo_b

    @property
    def segundo(self) -> str:
        return self.modelo_b if self.orden == "a_primero" else self.modelo_a

    def puntaje(self, modelo: str) -> float:
        """Puntaje de victoria del modelo: 1 victoria, 0 derrota, 0.5 empate."""
        if modelo not in (self.modelo_a, self.modelo_b):
            raise ValueError(f"el modelo {modelo!r} no participa en el juicio de {self.item!r}")
        if self.ganador == "empate":
            return 0.5
        return 1.0 if self.ganador == "a" and modelo == self.modelo_a else (
            1.0 if self.ganador == "b" and modelo == self.modelo_b else 0.0
        )


def cargar(ruta: str | Path) -> list[Juicio]:
    """Lee un CSV de juicios y falla con número de línea ante datos inválidos."""
    ruta = Path(ruta)
    if not ruta.is_file():
        raise FileNotFoundError(f"no existe el archivo de juicios: {ruta}")
    with ruta.open(newline="", encoding="utf-8") as fh:
        lector = csv.DictReader(fh)
        faltantes = [c for c in COLUMNAS if c not in (lector.fieldnames or [])]
        if faltantes:
            raise ValueError(f"faltan columnas en el CSV: {', '.join(faltantes)}")
        juicios: list[Juicio] = []
        for numero, fila in enumerate(lector, start=2):
            valores = {c: (fila.get(c) or "").strip() for c in COLUMNAS}
            vacias = [c for c, v in valores.items() if not v]
            if vacias:
                raise ValueError(f"línea {numero}: campos vacíos: {', '.join(vacias)}")
            if valores["orden"] not in ORDENES:
                raise ValueError(f"línea {numero}: orden inválido {valores['orden']!r}")
            if valores["ganador"] not in GANADORES:
                raise ValueError(f"línea {numero}: ganador inválido {valores['ganador']!r}")
            if valores["modelo_a"] == valores["modelo_b"]:
                raise ValueError(f"línea {numero}: los dos modelos son el mismo")
            juicios.append(Juicio(**valores))
    if not juicios:
        raise ValueError("el archivo de juicios no contiene filas")
    return juicios
