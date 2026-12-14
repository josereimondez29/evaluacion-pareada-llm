import pytest

from evalpareada.juicios import Juicio, cargar
from evalpareada.metricas import (
    bootstrap,
    interpretar_kappa,
    kappa_cohen,
    kappa_jueces,
    resumen,
    sesgo_posicion,
    tasa_victoria,
)


def juicio(item, ganador, orden="a_primero", juez="juez-1", a="modelo-a", b="modelo-b"):
    return Juicio(item=item, modelo_a=a, modelo_b=b, orden=orden, juez=juez, ganador=ganador)


def test_sesgo_posicion_nulo_con_victorias_balanceadas():
    # el primero gana una vez y pierde otra: no hay ventaja de posición
    filas = [juicio("i1", "a"), juicio("i2", "b", "a_primero")]
    assert sesgo_posicion(filas) == pytest.approx(0.0)


def test_sesgo_posicion_detecta_ventaja_del_primero():
    filas = [juicio(f"i{n}", "a") for n in range(10)]
    assert sesgo_posicion(filas) == pytest.approx(0.5)


def test_correccion_descuenta_sesgo_si_el_modelo_siempre_va_primero():
    # a gana todo estando siempre arriba: la mitad de esa ventaja es posición.
    filas = [juicio(f"i{n}", "a") for n in range(10)]
    datos = tasa_victoria(filas, "modelo-a")
    assert datos["tasa_cruda"] == pytest.approx(1.0)
    assert datos["tasa"] == pytest.approx(0.5)


def test_correccion_no_altera_un_diseno_balanceado():
    filas = []
    for n in range(10):
        filas.append(juicio(f"i{n}", "a", "a_primero"))
        filas.append(juicio(f"i{n}", "a", "b_primero"))
    datos = tasa_victoria(filas, "modelo-a")
    assert datos["tasa"] == pytest.approx(datos["tasa_cruda"])


def test_tasa_victoria_cuenta_empates_como_medio_punto():
    filas = [juicio("i1", "a"), juicio("i2", "empate"), juicio("i3", "b"), juicio("i4", "empate")]
    datos = tasa_victoria(filas, "modelo-a")
    assert datos["victorias"] == 1
    assert datos["empates"] == 2
    assert datos["n"] == 4


def test_bootstrap_es_reproducible_y_ordena_limites():
    filas = [juicio(f"i{n}", "a" if n % 3 else "b", "a_primero" if n % 2 else "b_primero") for n in range(40)]
    uno = bootstrap(filas, "modelo-a", "modelo-b", iteraciones=200, semilla=7)
    otro = bootstrap(filas, "modelo-a", "modelo-b", iteraciones=200, semilla=7)
    assert uno == otro
    dif = uno["diferencia"]
    assert dif["limite_inferior"] <= dif["punto"] <= dif["limite_superior"]
    assert dif["limite_inferior"] < dif["limite_superior"]


def test_bootstrap_rechaza_pocas_iteraciones():
    filas = [juicio("i1", "a"), juicio("i2", "b")]
    with pytest.raises(ValueError):
        bootstrap(filas, "modelo-a", "modelo-b", iteraciones=10)


def test_kappa_cohen_valor_calculado_a_mano():
    resultado = kappa_cohen([("x", "x"), ("x", "y"), ("y", "y")])
    assert resultado["acuerdo_observado"] == pytest.approx(2 / 3)
    # po = 2/3, pe = (2*1 + 1*2)/9 = 4/9, kappa = (2/9)/(5/9) = 0.4
    assert resultado["acuerdo_esperado"] == pytest.approx(4 / 9)
    assert resultado["kappa"] == pytest.approx(0.4)


def test_kappa_cohen_acuerdo_perfecto():
    assert kappa_cohen([("a", "a"), ("b", "b"), ("a", "a")])["kappa"] == pytest.approx(1.0)


def test_kappa_sin_pares_devuelve_none():
    resultado = kappa_cohen([])
    assert resultado["n"] == 0
    assert resultado["kappa"] is None
    assert interpretar_kappa(None) == "sin datos"


def test_kappa_jueces_normaliza_por_nombre_de_modelo():
    # juez-1 dice "a" con a primero; juez-2 dice "b" con b primero: misma preferencia.
    filas = [
        juicio("i1", "a", "a_primero", "juez-1"),
        juicio("i1", "b", "b_primero", "juez-2"),
        juicio("i2", "b", "a_primero", "juez-1"),
        juicio("i2", "a", "b_primero", "juez-2"),
    ]
    resultado = kappa_jueces(filas)
    assert resultado["items_con_acuerdo"] == 2
    assert resultado["kappa"] == pytest.approx(-1.0)


def test_resumen_incluye_todas_las_claves():
    filas = [juicio(f"i{n}", "a" if n % 2 else "empate", "a_primero" if n % 2 else "b_primero") for n in range(20)]
    datos = resumen(filas, "modelo-a", "modelo-b", iteraciones=150)
    for clave in ("sesgo_posicion", "bootstrap", "kappa", "modelo_a_datos", "modelo_b_datos"):
        assert clave in datos
    assert datos["juicios_par"] == 20


def test_cargar_valida_columnas_y_valores(tmp_path):
    ruta = tmp_path / "juicios.csv"
    ruta.write_text(
        "item,modelo_a,modelo_b,orden,juez,ganador\n"
        "i1,modelo-a,modelo-b,a_primero,juez-1,a\n"
        "i2,modelo-a,modelo-b,b_primero,juez-1,empate\n",
        encoding="utf-8",
    )
    juicios = cargar(ruta)
    assert len(juicios) == 2
    assert juicios[1].primero == "modelo-b"

    ruta.write_text(
        "item,modelo_a,modelo_b,orden,juez,ganador\ni1,modelo-a,modelo-b,arriba,juez-1,a\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="orden inválido"):
        cargar(ruta)


def test_cargar_rechaza_archivo_vacio(tmp_path):
    ruta = tmp_path / "vacio.csv"
    ruta.write_text("item,modelo_a,modelo_b,orden,juez,ganador\n", encoding="utf-8")
    with pytest.raises(ValueError, match="no contiene filas"):
        cargar(ruta)
