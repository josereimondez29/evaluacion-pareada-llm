PY := .venv/bin/python
export PYTHONPATH := src

.PHONY: install test demo datos limpio

install:
	python3 -m venv .venv
	.venv/bin/pip install --quiet --upgrade pip
	.venv/bin/pip install --quiet pytest

test:
	$(PY) -m pytest -q

demo:
	$(PY) -m evalpareada --archivo data/juicios_demo.csv --salida resultados

datos:
	$(PY) scripts/generar_datos_demo.py

limpio:
	rm -rf resultados .pytest_cache
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
