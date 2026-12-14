"""Métricas de evaluación pareada: sesgo de posición, tasa de victoria, bootstrap y kappa."""

from __future__ import annotations

import random
import statistics
from collections import Counter, defaultdict
from typing import Sequence

from .juicios import Juicio

ESCALA_KAPPA = (
    (0.81, "casi perfecto"),
    (0.61, "sustancial"),
    (0.41, "moderado"),
    (0.21, "aceptable"),
    (0.0, "leve"),
)


def emparejados(juicios: Sequence[Juicio], modelo_a: str, modelo_b: str) -> list[Juicio]:
    """Juicios en los que participan exactamente los dos modelos indicados."""
    return [j for j in juicios if {j.modelo_a, j.modelo_b} == {modelo_a, modelo_b}]


def sesgo_posicion(juicios: Sequence[Juicio]) -> float:
    """Ventaja media de la primera posición: puntaje del primero menos 0.5.

    Un valor positivo indica que los jueces favorecen al modelo listado arriba.
    """
    if not juicios:
        return 0.0
    return statistics.fmean(j.puntaje(j.primero) for j in juicios) - 0.5


def _desbalance(filas: Sequence[Juicio], modelo: str) -> float:
    """Cuántas veces más aparece el modelo primero que segundo (en proporción)."""
    return statistics.fmean(1.0 if j.primero == modelo else -1.0 for j in filas)


def tasa_victoria(juicios: Sequence[Juicio], modelo: str) -> dict | None:
    """Tasa de victoria cruda y corregida por sesgo de posición.

    La corrección resta al puntaje crudo el sesgo multiplicado por el desbalance
    de posiciones del modelo: si el modelo apareció siempre primero, se le
    descuenta el sesgo completo; si estuvo balanceado, no se le descuenta nada.
    """
    filas = [j for j in juicios if modelo in (j.modelo_a, j.modelo_b)]
    if not filas:
        return None
    cruda = statistics.fmean(j.puntaje(modelo) for j in filas)
    corregida = cruda - sesgo_posicion(juicios) * _desbalance(filas, modelo)
    return {
        "n": len(filas),
        "victorias": sum(1 for j in filas if j.puntaje(modelo) == 1.0),
        "derrotas": sum(1 for j in filas if j.puntaje(modelo) == 0.0),
        "empates": sum(1 for j in filas if j.ganador == "empate"),
        "tasa_cruda": cruda,
        "tasa": min(1.0, max(0.0, corregida)),
    }


def _series(juicios: Sequence[Juicio], modelo_a: str, modelo_b: str):
    """Columnas paralelas para remuestrear sin volver a recorrer objetos."""
    filas = emparejados(juicios, modelo_a, modelo_b)
    puntaje_a = [j.puntaje(modelo_a) for j in filas]
    puntaje_b = [j.puntaje(modelo_b) for j in filas]
    pos_a = [1.0 if j.primero == modelo_a else -1.0 for j in filas]
    pos_b = [-x for x in pos_a]
    puntaje_primero = [j.puntaje(j.primero) for j in filas]
    return puntaje_a, puntaje_b, pos_a, pos_b, puntaje_primero


def _tasa(idx: Sequence[int], puntajes, posiciones, puntaje_primero) -> float:
    n = len(idx)
    cruda = sum(puntajes[i] for i in idx) / n
    sesgo = sum(puntaje_primero[i] for i in idx) / n - 0.5
    desbalance = sum(posiciones[i] for i in idx) / n
    return min(1.0, max(0.0, cruda - sesgo * desbalance))


def _percentil(ordenados: Sequence[float], q: float) -> float:
    """Percentil por rango más cercano, sin interpolación."""
    indice = min(len(ordenados) - 1, max(0, int(q * len(ordenados)) - 1))
    return ordenados[indice]


def bootstrap(
    juicios: Sequence[Juicio],
    modelo_a: str,
    modelo_b: str,
    iteraciones: int = 2000,
    alfa: float = 0.05,
    semilla: int = 20260101,
) -> dict:
    """IC percentil por bootstrap para la tasa de cada modelo y su diferencia.

    Remuestrea juicios completos con reemplazo y recalcula el sesgo de posición
    en cada réplica, para que el intervalo incluya su incertidumbre.
    """
    puntaje_a, puntaje_b, pos_a, pos_b, puntaje_primero = _series(juicios, modelo_a, modelo_b)
    n = len(puntaje_a)
    if n == 0:
        raise ValueError("no hay juicios para ese par de modelos")
    if iteraciones < 100:
        raise ValueError("se requieren al menos 100 iteraciones de bootstrap")
    rng = random.Random(semilla)
    tasas_a, tasas_b, diferencias = [], [], []
    for _ in range(iteraciones):
        idx = [rng.randrange(n) for _ in range(n)]
        ta = _tasa(idx, puntaje_a, pos_a, puntaje_primero)
        tb = _tasa(idx, puntaje_b, pos_b, puntaje_primero)
        tasas_a.append(ta)
        tasas_b.append(tb)
        diferencias.append(ta - tb)

    def intervalo(valores: list[float]) -> dict:
        valores.sort()
        return {
            "punto": statistics.fmean(valores),
            "limite_inferior": _percentil(valores, alfa / 2),
            "limite_superior": _percentil(valores, 1 - alfa / 2),
        }

    return {
        "n": n,
        "iteraciones": iteraciones,
        "semilla": semilla,
        "media_a": intervalo(tasas_a),
        "media_b": intervalo(tasas_b),
        "diferencia": intervalo(diferencias),
    }


def kappa_cohen(pares: Sequence[tuple[str, str]]) -> dict:
    """Kappa de Cohen sobre pares de etiquetas de dos jueces."""
    n = len(pares)
    if n == 0:
        return {"n": 0, "kappa": None, "acuerdo_observado": None, "acuerdo_esperado": None}
    observado = sum(1 for x, y in pares if x == y) / n
    cx = Counter(x for x, _ in pares)
    cy = Counter(y for _, y in pares)
    esperado = sum(cx[c] * cy[c] for c in set(cx) | set(cy)) / n**2
    if esperado >= 1.0:
        kappa = 1.0 if observado >= 1.0 else 0.0
    else:
        kappa = (observado - esperado) / (1 - esperado)
    return {
        "n": n,
        "kappa": kappa,
        "acuerdo_observado": observado,
        "acuerdo_esperado": esperado,
    }


def interpretar_kappa(kappa: float | None) -> str:
    if kappa is None:
        return "sin datos"
    for umbral, texto in ESCALA_KAPPA:
        if kappa >= umbral:
            return texto
    return "pobre"


def kappa_jueces(juicios: Sequence[Juicio]) -> dict:
    """Acuerdo entre jueces sobre el mismo ítem, normalizado por nombre de modelo.

    Si un juez votó dos veces el mismo ítem (ambos órdenes), se usa la etiqueta
    mayoritaria; un empate técnico entre sus votos cuenta como empate.
    """
    votos: dict[tuple[str, frozenset[str]], dict[str, list[str]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for j in juicios:
        etiqueta = {"a": j.modelo_a, "b": j.modelo_b}.get(j.ganador, "empate")
        votos[(j.item, frozenset((j.modelo_a, j.modelo_b)))][j.juez].append(etiqueta)

    pares: list[tuple[str, str]] = []
    items_con_acuerdo = 0
    for por_juez in votos.values():
        if len(por_juez) < 2:
            continue
        items_con_acuerdo += 1
        resumen = {}
        for juez, etiquetas in por_juez.items():
            frecuente, veces = Counter(etiquetas).most_common(1)[0]
            resumen[juez] = frecuente if veces * 2 > len(etiquetas) else "empate"
        nombres = sorted(resumen)
        for i in range(len(nombres)):
            for k in range(i + 1, len(nombres)):
                pares.append((resumen[nombres[i]], resumen[nombres[k]]))

    resultado = kappa_cohen(pares)
    resultado["items_con_acuerdo"] = items_con_acuerdo
    resultado["interpretacion"] = interpretar_kappa(resultado["kappa"])
    return resultado


def resumen(
    juicios: Sequence[Juicio],
    modelo_a: str,
    modelo_b: str,
    iteraciones: int = 2000,
    semilla: int = 20260101,
) -> dict:
    """Todas las métricas del par de modelos en un solo diccionario."""
    filas = emparejados(juicios, modelo_a, modelo_b)
    datos_a = tasa_victoria(filas, modelo_a)
    datos_b = tasa_victoria(filas, modelo_b)
    if datos_a is None or datos_b is None:
        raise ValueError("algún modelo no aparece en los juicios")
    return {
        "modelo_a": modelo_a,
        "modelo_b": modelo_b,
        "juicios": len(juicios),
        "juicios_par": len(filas),
        "empates": sum(1 for j in filas if j.ganador == "empate"),
        "jueces": sorted({j.juez for j in filas}),
        "sesgo_posicion": sesgo_posicion(filas),
        "modelo_a_datos": datos_a,
        "modelo_b_datos": datos_b,
        "bootstrap": bootstrap(juicios, modelo_a, modelo_b, iteraciones, semilla=semilla),
        "kappa": kappa_jueces(filas),
    }
