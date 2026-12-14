"""CLI: imprime la tabla de evaluación y escribe results.json y results.md."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .juicios import cargar
from .metricas import resumen
from .potencia import efecto_minimo_detectable, tamano_muestra

ANCHO_ETIQUETA = 44


def _fila(etiqueta: str, valor: str) -> str:
    return f"{etiqueta:<{ANCHO_ETIQUETA}} {valor:>12}"


def _f(valor: float, decimales: int = 4) -> str:
    return f"{valor:.{decimales}f}"


def _intervalo(datos: dict) -> str:
    return f"[{_f(datos['limite_inferior'])}, {_f(datos['limite_superior'])}]"


def filas_tabla(datos: dict) -> list[tuple[str, str]]:
    """Pares etiqueta/valor que alimentan la tabla de consola y el informe."""

    def fmt_pct(x: float) -> str:
        return f"{x * 100:.2f}%"

    sesgo = datos["sesgo_posicion"]
    a, b = datos["modelo_a_datos"], datos["modelo_b_datos"]
    boot = datos["bootstrap"]
    kappa = datos["kappa"]
    diferencia = boot["diferencia"]["punto"]
    # psi: proporción de pares informativos (sin empate), insumo del cálculo de potencia
    psi = round(1 - datos["empates"] / datos["juicios_par"], 4) if datos["juicios_par"] else 0.30
    return [
        ("juicios", str(datos["juicios_par"])),
        ("jueces", str(len(datos["jueces"]))),
        ("empates", f"{datos['empates']} ({fmt_pct(datos['empates'] / datos['juicios_par'])})"),
        ("sesgo de posición", f"{sesgo:+.4f}"),
        (f"victorias {datos['modelo_a']} (cruda)", fmt_pct(a["tasa_cruda"])),
        (f"victorias {datos['modelo_a']} (corregida)", fmt_pct(a["tasa"])),
        (f"victorias {datos['modelo_b']} (corregida)", fmt_pct(b["tasa"])),
        (f"IC 95% {datos['modelo_a']}", _intervalo(boot["media_a"])),
        (f"IC 95% {datos['modelo_b']}", _intervalo(boot["media_b"])),
        ("diferencia A - B", f"{diferencia:+.4f}"),
        ("IC 95% de la diferencia", _intervalo(boot["diferencia"])),
        ("kappa entre jueces", f"{kappa['kappa']:.4f} ({kappa['interpretacion']})"),
        ("pares de jueces evaluados", str(kappa["n"])),
        ("pares discordantes (psi)", f"{psi:.4f}"),
        ("tamaño de muestra para 5 pts", str(tamano_muestra(0.05, psi or 0.30))),
        ("efecto mínimo detectable (n actual)", _f(efecto_minimo_detectable(datos["juicios_par"], psi or 0.30))),
    ]


def imprimir_tabla(datos: dict) -> str:
    lineas = [
        f"Modelo A: {datos['modelo_a']}    Modelo B: {datos['modelo_b']}",
        "-" * (ANCHO_ETIQUETA + 13),
    ]
    lineas += [_fila(etiqueta, valor) for etiqueta, valor in filas_tabla(datos)]
    return "\n".join(lineas)


def informe_markdown(datos: dict) -> str:
    filas = "\n".join(f"| {e} | {v} |" for e, v in filas_tabla(datos))
    return (
        f"# Evaluación pareada: {datos['modelo_a']} vs {datos['modelo_b']}\n\n"
        "| Métrica | Valor |\n| --- | ---: |\n"
        f"{filas}\n\n"
        f"Iteraciones de bootstrap: {datos['bootstrap']['iteraciones']} "
        f"(semilla {datos['bootstrap']['semilla']}).\n"
    )


def principal(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="evalpareada",
        description="Evaluación pareada de modelos con corrección de sesgo de posición.",
    )
    parser.add_argument("--archivo", default="data/juicios_demo.csv", help="CSV de juicios")
    parser.add_argument("--salida", default="resultados", help="directorio de salida")
    parser.add_argument("--modelo-a", default=None, help="primer modelo (por defecto, el más frecuente)")
    parser.add_argument("--modelo-b", default=None, help="segundo modelo")
    parser.add_argument("--iteraciones", type=int, default=2000, help="réplicas de bootstrap")
    parser.add_argument("--semilla", type=int, default=20260101, help="semilla del bootstrap")
    args = parser.parse_args(argv)

    try:
        juicios = cargar(args.archivo)
        modelos = sorted({j.modelo_a for j in juicios} | {j.modelo_b for j in juicios})
        if len(modelos) < 2:
            print("se necesitan al menos dos modelos en el archivo", file=sys.stderr)
            return 2
        modelo_a = args.modelo_a or modelos[0]
        modelo_b = args.modelo_b or modelos[1]
        datos = resumen(juicios, modelo_a, modelo_b, args.iteraciones, args.semilla)
    except (FileNotFoundError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    salida = Path(args.salida)
    salida.mkdir(parents=True, exist_ok=True)
    (salida / "results.json").write_text(
        json.dumps(datos, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (salida / "results.md").write_text(informe_markdown(datos), encoding="utf-8")

    print(imprimir_tabla(datos))
    print(f"\nEscrito: {salida / 'results.json'}")
    print(f"Escrito: {salida / 'results.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
