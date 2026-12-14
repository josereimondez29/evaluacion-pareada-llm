"""Tamaño de muestra y efecto mínimo detectable para comparaciones pareadas.

Aproximación normal para proporciones apareadas (Lachin): la varianza del
estadístico depende sobre todo de la proporción de pares discordantes ``psi``,
no de las tasas de victoria en sí.
"""

from __future__ import annotations

import math


def _cdf_normal(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def cuantil_normal(p: float) -> float:
    """Cuantil de la normal estándar por bisección sobre la CDF (error < 1e-9)."""
    if not 0.0 < p < 1.0:
        raise ValueError("la probabilidad debe estar entre 0 y 1")
    bajo, alto = -8.0, 8.0
    for _ in range(80):
        medio = (bajo + alto) / 2
        if _cdf_normal(medio) < p:
            bajo = medio
        else:
            alto = medio
    return (bajo + alto) / 2


def tamano_muestra(delta: float, psi: float = 0.30, alfa: float = 0.05, potencia: float = 0.80) -> int:
    """Pares de juicios necesarios para detectar ``delta`` de diferencia absoluta.

    ``psi`` es la proporción esperada de pares donde los modelos no empatan ni
    coinciden; 0.30 es un valor conservador para modelos de calidad cercana.
    """
    if not 0.0 < delta < 1.0:
        raise ValueError("delta debe estar entre 0 y 1")
    if not 0.0 < psi <= 1.0:
        raise ValueError("psi debe estar entre 0 y 1")
    z_alfa = cuantil_normal(1 - alfa / 2)
    z_potencia = cuantil_normal(potencia)
    return math.ceil((z_alfa + z_potencia) ** 2 * psi / delta**2)


def efecto_minimo_detectable(
    n: int, psi: float = 0.30, alfa: float = 0.05, potencia: float = 0.80
) -> float:
    """Diferencia absoluta más pequeña detectable con ``n`` pares."""
    if n < 2:
        raise ValueError("se requieren al menos 2 pares")
    if not 0.0 < psi <= 1.0:
        raise ValueError("psi debe estar entre 0 y 1")
    z_alfa = cuantil_normal(1 - alfa / 2)
    z_potencia = cuantil_normal(potencia)
    return (z_alfa + z_potencia) * math.sqrt(psi / n)
