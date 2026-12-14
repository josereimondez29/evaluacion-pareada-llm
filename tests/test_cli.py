import json

from evalpareada.cli import imprimir_tabla, principal


def escribir_csv(ruta, filas):
    lineas = ["item,modelo_a,modelo_b,orden,juez,ganador"]
    for item, ganador, orden, juez in filas:
        lineas.append(f"{item},modelo-a,modelo-b,{orden},{juez},{ganador}")
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def test_cli_escribe_json_y_markdown(tmp_path, capsys):
    csv_path = tmp_path / "juicios.csv"
    filas = []
    for n in range(20):
        filas.append((f"i{n}", "a" if n % 2 else "empate", "a_primero", "juez-1"))
        filas.append((f"i{n}", "b" if n % 3 else "a", "b_primero", "juez-2"))
    escribir_csv(csv_path, filas)
    salida = tmp_path / "resultados"

    codigo = principal(
        ["--archivo", str(csv_path), "--salida", str(salida), "--iteraciones", "200"]
    )

    assert codigo == 0
    datos = json.loads((salida / "results.json").read_text(encoding="utf-8"))
    assert datos["juicios_par"] == 40
    assert 0.0 <= datos["modelo_a_datos"]["tasa"] <= 1.0
    assert datos["bootstrap"]["iteraciones"] == 200
    markdown = (salida / "results.md").read_text(encoding="utf-8")
    assert markdown.startswith("# Evaluación pareada")
    assert "| Métrica | Valor |" in markdown
    assert "victorias modelo-a (corregida)" in capsys.readouterr().out


def test_cli_falla_con_archivo_inexistente(tmp_path, capsys):
    codigo = principal(["--archivo", str(tmp_path / "nada.csv"), "--salida", str(tmp_path)])
    assert codigo == 2
    assert "error:" in capsys.readouterr().err


def test_tabla_cabe_en_lineas_legibles():
    datos = {
        "modelo_a": "modelo-a",
        "modelo_b": "modelo-b",
        "juicios": 10,
        "juicios_par": 10,
        "empates": 2,
        "jueces": ["juez-1"],
        "sesgo_posicion": 0.03,
        "modelo_a_datos": {"victorias": 5, "derrotas": 3, "empates": 2, "tasa_cruda": 0.6, "tasa": 0.57, "n": 10},
        "modelo_b_datos": {"victorias": 3, "derrotas": 5, "empates": 2, "tasa_cruda": 0.4, "tasa": 0.43, "n": 10},
        "bootstrap": {
            "iteraciones": 200,
            "semilla": 1,
            "media_a": {"punto": 0.57, "limite_inferior": 0.4, "limite_superior": 0.7},
            "media_b": {"punto": 0.43, "limite_inferior": 0.3, "limite_superior": 0.6},
            "diferencia": {"punto": 0.14, "limite_inferior": -0.1, "limite_superior": 0.35},
        },
        "kappa": {"n": 4, "kappa": 0.5, "interpretacion": "moderado"},
    }
    tabla = imprimir_tabla(datos)
    assert "Modelo A: modelo-a" in tabla
    assert "kappa entre jueces" in tabla
    assert all(len(linea) <= 80 for linea in tabla.splitlines())
