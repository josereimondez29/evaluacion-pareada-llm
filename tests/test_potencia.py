import pytest

from evalpareada.potencia import cuantil_normal, efecto_minimo_detectable, tamano_muestra


def test_cuantiles_normal_conocidos():
    assert cuantil_normal(0.975) == pytest.approx(1.959964, abs=1e-6)
    assert cuantil_normal(0.80) == pytest.approx(0.841621, abs=1e-6)
    assert cuantil_normal(0.5) == pytest.approx(0.0, abs=1e-9)


def test_cuantil_rechaza_probabilidad_invalida():
    with pytest.raises(ValueError):
        cuantil_normal(1.5)


def test_tamano_muestra_formula_referencia():
    # (1.95996 + 0.84162)^2 * 0.30 / 0.05^2 = 941.9 -> 942 pares
    assert tamano_muestra(0.05) == 942


def test_tamano_muestra_crece_al_reducir_el_efecto():
    assert tamano_muestra(0.02) > tamano_muestra(0.05) > tamano_muestra(0.10)


def test_tamano_muestra_rechaza_delta_fuera_de_rango():
    with pytest.raises(ValueError):
        tamano_muestra(0.0)


def test_efecto_minimo_detectable_coherente_con_tamano_muestra():
    n = tamano_muestra(0.05)
    assert efecto_minimo_detectable(n) <= 0.05


def test_mde_decrece_con_mas_datos():
    assert efecto_minimo_detectable(1000) < efecto_minimo_detectable(200)
